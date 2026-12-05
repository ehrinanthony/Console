"""Standalone stereo-linked submaster response prototypes."""
from build_eq import Panel, FX


def build(model):
    p=Panel(model)
    inp=p.knob("Input trim (dB)",-20,20,0,.1)
    makeup=p.knob("Output gain (dB)",-20,20,0,.1)
    feedback, knee, auto, tilt, rms="0","3","0","0","0"
    if model=="2254":
        ratio=p.choice("Compression ratio",[1.5,2,3,4,6],1)
        threshold=p.knob("Threshold (dBu)",-20,10,0,2)
        attack="5"
        release=p.choice("Recovery",[400,800,1500,100],1,["400 ms","800 ms","1.5 s","Auto"])
        auto=f"({release}==100)"
        feedback,knee="1","6"
    elif model=="176":
        ratio=p.choice("Compression ratio",[2,4,8,12],1)
        threshold="0"  # input trim drives the fixed threshold
        attack=p.knob("Attack (ms)",.1,1,.4,.01)
        release=p.knob("Release (ms)",27,527,150,1)
        feedback,knee="1","8"
    elif model=="2500":
        ratio=p.choice("Compression ratio",[1.5,2,3,4,6,10,1000],1,
                       ["1.5","2","3","4","6","10","Limit"])
        threshold=p.knob("Threshold (dBu)",-20,20,0,.1)
        attack=p.choice("Attack (ms)",[.03,.1,.3,1,3,10,30],4)
        times=p.choice("Release",[50,100,200,500,1000,2000,0],2,
                       ["50 ms","100 ms","200 ms","500 ms","1 s","2 s","Variable"])
        var=p.knob("Variable release (ms)",50,3000,200,1)
        release=f"({times}>0 ? {times} : {var})"
        feedback=p.switch("Detection path",0,("New - feedforward","Old - feedback"))
        knee=p.choice("Knee",[0,3,6],1,["Hard","Medium","Soft"])
        tilt=p.choice("Detector weighting",[0,1,2],0,["Normal","Medium","Loud"])
        rms="1"
    elif model=="CB9146":
        ratio=p.knob("Compression ratio",1,20,4,.1)
        threshold="-20"
        attack=p.knob("Attack (ms)",.02,200,1,.01)
        release=p.knob("Release (ms)",25,500,120,1)
        feedback,knee="1","2"
    elif model=="ISA130":
        ratio=p.choice("Compression ratio",[1.5,2,3,5,10,1000],1,
                       ["1.5","2","3","5","10","Limit"])
        # Forte Suite documents the virtual panel scale in dBFS.
        threshold=p.choice("Threshold (dBFS)",[-50,-40,-30,-20,-16,-10],3)
        attack=p.knob("Attack (ms)",.1,100,10,.1)
        release=p.knob("Release (ms)",100,4000,300,1)
        auto=p.switch("Auto release")
        rms="1"
    else:
        raise ValueError(model)
    enabled=p.switch("Compressor",1)
    code=f"""desc:Console Lab - {model} stereo compressor study
tags: dynamics compressor
{chr(10).join(p.sliders)}
in_pin:Left
in_pin:Right
out_pin:Left
out_pin:Right
@init
ext_gr_meter=0;
{chr(10).join(p.lists)}
function emphasis(x) instance(lo,mid,hi) (
  lo+=lp1*(x-lo); mid+=lp2*(x-mid); hi+=lp3*(x-hi);
  // Three staggered shelves approximate the detector tilt. Unity at Normal.
  x+weight*((x-lo)*.45+(x-mid)*.9+(x-hi)*1.8-x*.65);
);
lp1=1-exp(-2*$pi*120/srate); lp2=1-exp(-2*$pi*1000/srate);
lp3=1-exp(-2*$pi*6300/srate);
smooth=1-exp(-1/(.005*srate)); slow=1-exp(-1/(1.5*srate));
power_coeff=1-exp(-1/(.0004*srate)); wet={enabled};
input_gain=10^({inp}/20); output_gain=10^({makeup}/20); last_gain=1;
@slider
input_target=10^({inp}/20); output_target=10^({makeup}/20);
wet_target={enabled}; ratio={ratio}; fb={feedback}; knee={knee};
threshold={threshold}{"" if model=="ISA130" else "-22"}; weight={tilt}*.5; auto_mode={auto};
attack=1-exp(-1000/(srate*{attack})); release=1-exp(-1000/(srate*{release}));
rms_mode={rms};
@block
ext_gr_meter=20*log10(max(0.0000000001,1+wet*(last_gain-1)));
@sample
input_gain+=smooth*(input_target-input_gain); output_gain+=smooth*(output_target-output_gain);
wet+=smooth*(wet_target-wet);
l=spl0*input_gain; r=spl1*input_gain;
detector_gain=fb ? last_gain : 1;
dl=detL.emphasis(l*detector_gain); dr=detR.emphasis(r*detector_gain);
power=max(dl*dl,dr*dr); rms_power+=power_coeff*(power-rms_power);
level=10*log10(max(0.00000000000000000001,rms_mode ? rms_power*2 : power));
over=level-threshold;
knee>0 && abs(over)<knee*.5 ? over=(over+knee*.5)^2/(2*knee) : over=max(over,0);
// At equilibrium a feedback detector sees input minus gain reduction.
slope=fb ? ratio-1 : 1-1/ratio;
target=over*slope;
memory+=slow*(reduction-memory);
recovery=auto_mode ? release/(1+.5*min(30,memory)) : release;
speed=target>reduction ? attack : recovery;
// Limit feedback loop movement at the sub-sample attack settings.
fb ? speed=min(speed,1/ratio);
reduction+=speed*(target-reduction);
last_gain=10^(-min(160,reduction)/20);
spl0=l*(1+wet*(last_gain-1))*output_gain;
spl1=r*(1+wet*(last_gain-1))*output_gain;
"""
    (FX/f"{model}-Bus.jsfx").write_text(code,encoding="utf-8")


if __name__=="__main__":
    for model in ("2254","176","2500","CB9146","ISA130"):
        build(model)
