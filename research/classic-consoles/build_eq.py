"""Generate standalone audition effects. Each slider has a stable host parameter ID."""
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parent
FX = ROOT / "Effects" / "Ehrin Classics"
FX.mkdir(parents=True, exist_ok=True)
CORE = (ROOT / "eq-core.jsfx-inc").read_text()


def scalar_sections(count):
    """Keep the first four active stereo sections in scalar EEL variables."""
    loads = ["hot_count=bank[0];"]
    saves = []
    stages = []
    for i in range(min(4, count)):
        base = 1 + 9*i
        names = [f"s{i}_{field}" for field in ("b0","b1","b2","a1","a2","l1","r1","l2","r2")]
        loads.extend(f"{name}=bank[{base+j}];" for j,name in enumerate(names))
        saves.extend(f"bank[{base+j}]={names[j]};" for j in range(5,9))
        b0,b1,b2,a1,a2,l1,r1,l2,r2 = names
        stages.append(f"""hot_count>{i} ? (
          yl={b0}*l+{l1}; yr={b0}*r+{r1};
          {l1}={b1}*l-{a1}*yl+{l2}; {r1}={b1}*r-{a1}*yr+{r2};
          {l2}={b2}*l-{a2}*yl; {r2}={b2}*r-{a2}*yr;
          l=yl; r=yr;);""")
    if count>4:
        stages.append("""hot_count>4 ? (
          p=active_bank+37;
          loop(hot_count-4,
            yl=p[0]*l+p[5]; yr=p[0]*r+p[6];
            p[5]=p[1]*l-p[3]*yl+p[7]; p[6]=p[1]*r-p[3]*yr+p[8];
            p[7]=p[2]*l-p[4]*yl; p[8]=p[2]*r-p[4]*yr; l=yl; r=yr; p+=9;););""")
    return ("function load_hot(bank) ("+" ".join(loads)+");\n"
            +"function save_hot(bank) ("+" ".join(saves)+");\n"
            +"function process_hot(l,r) local(p,yl,yr) ("+"\n".join(stages)
            +" result_l=l; result_r=r;);")


class Panel:
    def __init__(self, name):
        self.name = name
        self.sliders = []
        self.lists = []
        self.setup = []
        self.independent = []
        self.visibility = []

    def knob(self, label, low, high, default, increment):
        number = len(self.sliders) + 1
        self.sliders.append(f"slider{number}:{default}<{low},{high},{increment}>{label}")
        return f"slider{number}"

    def choice(self, label, values, default=0, captions=None):
        number = len(self.sliders) + 1
        labels = ",".join(map(str, captions or values))
        self.sliders.append(f"slider{number}:{default}<0,{len(values)-1},1{{{labels}}}>{label}")
        start = 1024 + 32 * number
        self.lists.extend(f"{start}[{i}]={v};" for i,v in enumerate(values))
        return f"{start}[min({len(values)-1},max(0,floor(slider{number}+.5)))]"

    def switch(self, name, default=0, captions=("Out","In")):
        return self.choice(name,[0,1],default,captions)

    def emit(self, filename):
        state = self.switch("EQ", 1)
        design_sliders=list(range(1,len(self.sliders)+1))
        color = self.switch("Input transformer", 1)
        drive = self.knob("Input drive (dB)",-24,24,0,.1)
        trim = self.knob("Output trim (dB)",-24,24,0,.1)
        quality = self.switch("Transformer solver",0,("Reference","Economy"))
        # Nominal LF corners and 50 Hz flux scaling, not unit measurements.
        fc,flux_level={"2448-EQ.jsfx":(3,.65),"610A-EQ.jsfx":(7,.45),
            "8024-EQ.jsfx":(3,.70),"A-Range-EQ.jsfx":(5,.90),
            "ISA110-EQ.jsfx":(2,.50)}[filename]
        is_isa=filename=="ISA110-EQ.jsfx"
        fit=json.loads((ROOT/"isa-transformer-fit.json").read_text()) if is_isa else None
        term=f"1+{fit['linear_abs']:.12g}*abs(z)+{fit['cubic']:.12g}*z*z" if fit else "1+z*z"
        derivative=f"1+{2*fit['linear_abs']:.12g}*abs(z)+{3*fit['cubic']:.12g}*z*z" if fit else "1+3*z*z"
        linear=fit["linear_abs"] if fit else 0
        cubic=fit["cubic"] if fit else 1
        build = "\n".join(self.setup)
        core=CORE
        api=filename=="2448-EQ.jsfx"
        if api:
            design_sliders.append(len(self.sliders))
        design_changed=" || ".join(f"slider{n}!=7500[{n}]" for n in design_sliders)
        remember_design=" ".join(f"7500[{n}]=slider{n};" for n in design_sliders)
        extra_init=""
        if api:
            from api_correction import FUNCTIONS, weights
            core="function init_matrix() local(j,k,theta,ptr) ("+weights()+" matrix_ready=1;);\n"+FUNCTIONS+core
            core=core.replace(" : section(1,p1,p2,b0,b1,b2);"," : section(1,p1,p2,b0,b1,b2);\n    remember(0,hz,db,q);")
            core=core.replace("section(dc+n*t,dc-n*t,0,1+t,1-t,0);",
                              "section(dc+n*t,dc-n*t,0,1+t,1-t,0); remember(high ? 2 : 1,hz,db,0);")
            extra_init="matrix_ready=0;"
        core += "\n"+scalar_sections(2 if filename=="610A-EQ.jsfx" else 13)
        intro = "\n".join(self.sliders)
        lists = "\n".join(self.lists)
        visibility = "\n".join(self.visibility)
        body = f"""desc:Console Lab - {self.name}
tags: EQ
options:maxmem=8192
{intro}
in_pin:Left
in_pin:Right
out_pin:Left
out_pin:Right
@init
{core}
function magnetize(v) instance(history,loss) local(rhs,z,y,delta) (
  // Trapezoidal integration of e = d(flux)/dt + winding loss.
  // The cubic magnetizing current gives level-dependent inductance.
  rhs=history+step*v;
  z=rhs-step*loss;
  !economy || abs(z)>stiff_limit ? (
    delta=(z+scaled_loss*z*({term})-rhs)/(1+scaled_loss*({derivative}));
    z-=delta;
    abs(delta)>0.000000000001 ? (
      delta=(z+scaled_loss*z*({term})-rhs)/(1+scaled_loss*({derivative}));
      z-=delta;
      abs(delta)>0.000000000001 ? loop(2,z-=(z+scaled_loss*z*({term})-rhs)/(1+scaled_loss*({derivative})););
    );
  );
  loss=damping*z*({term}); y=v-loss;
  history=rhs+step*(y-loss); y;
);
function configure() (
  memset(write_bank,0,256);
  {"nref=0;" if api else ""}
  {chr(10).join(self.independent)}
  {state} ? (
    {build}
  );
  {"nref>0 ? (!matrix_ready ? init_matrix(); correction(); ) : (write_bank[143]=1; write_bank[153]=8; write_bank[154]=1;);" if api else ""}
);
{lists}
{extra_init}
step=$pi*50/({flux_level}*srate); damping={fc}*{flux_level}/50;
scaled_loss=step*damping;
limit_term=.025/scaled_loss-1;
stiff_limit=limit_term<=0 ? -1 : limit_term/({linear}+sqrt({linear}^2+3*{cubic}*limit_term));
slew=1-exp(-1/(.005*srate));
gain=10^({drive}/20); output_gain=10^({trim}/20); wet={color};
economy={quality}; active_bank=0; write_bank=active_bank; configure(); load_hot(active_bank);
{remember_design} pending=0; fade=0;
fade_length=max(16,ceil(.008*srate));
@slider
({design_changed}) ? (pending=1; {remember_design});
gain_target=10^({drive}/20); output_target=10^({trim}/20);
wet_target={color}; economy={quality};
{visibility}
@block
{"pdc_delay=8; pdc_bot_ch=0; pdc_top_ch=2;" + chr(10) if api else ""}pending && fade==0 ? (
  save_hot(active_bank); write_bank=256-active_bank; configure(); fade=fade_length; pending=0;
);
moving=abs(gain_target-gain)+abs(output_target-output_gain)+abs(wet_target-wet)>0.000000000001;
!moving ? (gain=gain_target; output_gain=output_target; wet=wet_target;);
@sample
moving ? (gain+=(gain_target-gain)*slew; output_gain+=(output_target-output_gain)*slew;
wet+=(wet_target-wet)*slew;);
spl0*=gain; spl1*=gain;
spl0+=wet*(magL.magnetize(spl0)-spl0); spl1+=wet*(magR.magnetize(spl1)-spl1);
fade>0 ? process_stereo(active_bank,spl0,spl1) : process_hot(spl0,spl1); {"fir_stereo(active_bank);" if api else ""}
left=result_l; right=result_r;
fade>0 ? (
  mix=(fade_length-fade+1)/fade_length;
  process_stereo(write_bank,spl0,spl1);
  {"fir_stereo(write_bank);" if api else ""}
  left+=mix*(result_l-left); right+=mix*(result_r-right);
  fade-=1; fade==0 ? (active_bank=write_bank; load_hot(active_bank););
);
spl0=left*output_gain; spl1=right*output_gain;
"""
        if api:
            body=body.replace('in_pin:Left','slider26:-120<-120,24,0.01>-Input meter (dB)\nin_pin:Left',1)
            body=body.replace('@init\n','@init\ninput_meter_peak=0; input_meter_decay=exp(-1/(.3*srate)); slider26=-120;\n',1)
            body=body.replace('@block\n','@block\nslider26=max(-120,20*log10(max(.000001,input_meter_peak)));\n',1)
            body=body.replace('@sample\n','@sample\ninput_meter_peak=max(max(abs(spl0),abs(spl1)),input_meter_peak*input_meter_decay);\n',1)
        (FX / filename).write_text(body,encoding="utf-8")


def api():
    p=Panel("2448 EQ - 550A and 550B")
    model=p.switch("Module",0,("550A","550B"))
    for variant, bands in enumerate((
        ([50,100,200,300,400],[400,800,1500,3000,5000],[5000,7000,10000,12500,15000]),
        ([30,40,50,100,200,300,400],[75,150,180,240,500,700,1000],
         [800,1500,3000,5000,8000,10000,12500],[2500,5000,7000,10000,12500,15000,20000]))):
        first=len(p.sliders)+1
        prefix=("550A","550B")[variant]
        p.setup.append(f"{model}=={variant} ? (")
        labels=("Low","Mid","High") if variant==0 else ("Low","Low mid","High mid","High")
        for i,(band,frequencies) in enumerate(zip(labels,bands)):
            hz=p.choice(f"{prefix} {band} frequency (Hz)",frequencies)
            db=p.choice(f"{prefix} {band} gain (dB)",[-12,-9,-6,-4,-2,0,2,4,6,9,12],5)
            # One octave at 6 dB is a published 550 design anchor. Other
            # bandwidths are an interpolation pending independent 550A/B sweeps.
            peak=f"bell({hz},{db},sqrt(2)*sqrt((abs({db})+2)/8))"
            shelf_hz=hz
            if variant==0:
                # Tokyo Dawn published a measured 550A fit. Convert its shelf pole
                # to the half-gain frequency required by our digital design.
                mag=f"abs({db})"
                peak=f"bell({hz},{db},(.256+.05026*{mag}-.002014*({mag}^2)))"
                radius=f"(10^({mag}/40))"
                shelf_hz=(f"({hz}*{radius}/(50*(.002387+.0007859*{mag})))" if i==0
                          else f"({hz}*(435.361+213.105*{mag})/(5000*{radius}))")
            if i in (0,len(bands)-1):
                shape=p.switch(f"{prefix} {band} shape",0,("Bell","Shelf"))
                p.setup.append(f"{shape} ? shelf({shelf_hz},{db},{int(i>0)}) : {peak};")
            else:
                p.setup.append(f"{peak};")
        if variant==0:
            bp=p.switch("550A bandpass")
            p.setup.append(f"{bp} ? (cut(50,1,1); cut(15000,0,1););")
        p.setup.append(");")
        for number in range(first,len(p.sliders)+1):
            p.visibility.append(f"slider_show(slider{number},{model}=={variant});")
    p.emit("2448-EQ.jsfx")


def ua():
    p=Panel("610-A Green Board EQ")
    lf=p.choice("100 Hz shelf (dB)",[-6,0,6],1)
    hf=p.choice("10 kHz shelf (dB)",[-6,0,3,6],1)
    p.setup.extend([f"shelf(100,{lf},0);",f"shelf(10000,{hf},1);"])
    p.emit("610A-EQ.jsfx")


def neve():
    p=Panel("8024 - 1073 EQ")
    low=p.choice("Low shelf (Hz)",[35,60,110,220],2)
    lg=p.knob("Low shelf gain (dB)",-16,16,0,.1)
    mid=p.choice("Presence (Hz)",list(range(6)),2,[360,700,1600,3200,4800,7200])
    mg=p.knob("Presence gain (dB)",-18,18,0,.1)
    hg=p.knob("12 kHz shelf gain (dB)",-16,16,0,.1)
    hp=p.choice("High pass (Hz)",[0,50,80,160,300],0,["Off",50,80,160,300])
    p.setup.extend([f"cut({hp},1,3);",f"shelf({low},{lg},0);",f"shelf(12000,{hg},1);"])
    for i,(l,c) in enumerate([(2,100e-9),(1,47e-9),(.45,22e-9),(.2,12.2e-9),(.2,4.7e-9),(.2,2.42e-9)]):
        p.setup.append(f"{mid}=={i} ? presence({l},{c:.12f},{mg});")
    p.emit("8024-EQ.jsfx")


def trident():
    p=Panel("A-Range EQ")
    for i,fs in enumerate(([50,80,100,150],[250,500,1000,2000],[3000,5000,7000,9000],[8000,10000,12000,15000])):
        name=("Low","Low mid","High mid","High")[i]
        f=p.choice(name+" frequency (Hz)",fs)
        g=p.knob(name+" gain (dB)",-15,15,0,.1)
        p.setup.append(f"shelf({f},{g},{int(i==3)});" if i in (0,3) else f"bell({f},{g},1);")
    for f in (25,50,100,9000,12000,15000):
        highpass=int(f<1000)
        switch=p.switch(f"{'High' if highpass else 'Low'} pass {f} Hz")
        p.setup.append(f"{switch} ? cut({f},{highpass},{3 if highpass else 2});")
    p.emit("A-Range-EQ.jsfx")


def focusrite():
    p=Panel("ISA 110 EQ")
    for name,values,high in (("Low",[33,56,95,160,270,460],0),("High",[3300,4700,6800,10000,15000,18000],1)):
        f=p.choice(name+" shelf frequency (Hz)",values)
        g=p.knob(name+" shelf gain (dB)",-16,16,0,.1)
        p.setup.append(f"shelf({f},{g},{high});")
    for name,lo in (("Low mid",40),("High mid",600)):
        f=p.knob(name+" frequency (Hz)",lo,lo*10,lo*3,1)
        mul=p.choice(name+" range",[1,3],0,["x1","x3"])
        g=p.knob(name+" gain (dB)",-16,16,0,.1)
        q=p.knob(name+" Q",.6,6,1,.01)
        p.setup.append(f"bell({f}*{mul},{g},{q});")
    for highpass,fs in ((1,[36,60,105,185,330]),(0,[3900,5600,8200,12000,16000])):
        f=p.choice(("High" if highpass else "Low")+" pass (Hz)",[0]+fs,0,["Off"]+fs)
        p.independent.append(f"cut({f},{highpass},3);")
    p.emit("ISA110-EQ.jsfx")


if __name__=="__main__":
    for build in (api,neve,ua,trident,focusrite):
        build()
