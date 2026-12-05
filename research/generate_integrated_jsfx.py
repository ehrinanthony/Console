"""Assemble validated circuit kernels with compatible controls and transitions.

Writes research prototypes only. Installation follows separate verification.
"""
from pathlib import Path
import re,json,subprocess,sys
root=Path(__file__).parent
for script in ('generate_circuit_jsfx.py','generate_pink_jsfx.py','generate_stereo_compressor.py'):
    subprocess.run([sys.executable,str(root/script)],check=True)
e=(root/'prototypes/e_circuit_probe.jsfx').read_text()
p=(root/'prototypes/pink_circuit_probe.jsfx').read_text()
c=(root/'prototypes/bus_stereo_probe.jsfx').read_text()
header=(root.parent/'Package/Effects/Ehrin/console_eq.jsfx').read_text().split('@init')[0]
header=header.replace('desc:Ehrin Console EQ / Sub Master','desc:Ehrin Research - Integrated SSL Circuits')
text=header+e[e.index('@init'):e.index('function setup()')]
text+=p[p.index('function pink_LF_0'):p.index('function setup()')]
comp=c[c.index('@init')+len('@init'):c.index('setup();\n@slider')]
comp=re.sub(r'mem_set_values\((\d+),',lambda m:f'mem_set_values({int(m[1])+30000},',comp)
comp=comp.replace('table=10000+','table=40000+')
comp=comp.replace('function setup()', 'function comp_setup()')
comp=re.sub(r'\bslider([1-7])\b',lambda m:{'1':'threshold_cal','2':'slider19','3':'slider20','4':'slider21','5':'1','6':'0','7':'1'}[m[1]],comp)
auto=next(v for v in json.loads((root/'hardware-auto-decay-inspection.json').read_text()) if v['permutation']=='p011')
comp=comp.replace('dt=1/srate;',f'slider20==4?(cf={auto["effective_fast_uf"]*1e-6:.14f};cs={auto["effective_slow_uf"]*1e-6:.14f};);\n dt=1/srate;')
cal=json.loads((root/'hardware-fir-calibration.json').read_text())
threshold=next(v['threshold_dB'] for v in json.loads((root/'hardware-data/metadata/metadata_permutation.json').read_text()) if v['permutation_id']=='p009')
calzero=cal['input_calibration_db']-(-18-threshold)
comp=comp.replace('ra=slider19',f'threshold_cal={calzero:.14f}-slider17;\n ra=slider19',1)
comp=comp.replace('logscale=threshold_cal','logscale_target=threshold_cal')
comp=comp.replace('nvt=.045263;', '''lastrelease!=slider20 ? (c1+=c2;c2=0;lastrelease=slider20;);
 smooth=exp(-1/(srate*.005));makeup_target=exp(slider18*log(10)/20);
 nvt=.045263;''')
text+=comp
text+='''
// Frequency values are nominal panel markings mapped to the original pot range.
function frequency_pot(f,lo,hi,total) ( max(0,min(total,total*(hi/f-1)/(hi/lo-1))); );
// Reverse audio taper: preserves the physical endpoints and useful Q travel.
function q_pot(position) ( (1-pow(10,-1.3*max(0,min(1,position))))/(1-pow(10,-1.3)); );
function bank_setup(base) local(model,lr,mr,hr,fr,qm,qh,total) (
 model=floor(slider13+.5);total=model==2?47000:50000;
 lr=frequency_pot(slider1,30,450,total);mr=frequency_pot(slider4,200,2500,total);
 hr=frequency_pot(slider7,600,7000,total);fr=frequency_pot(slider10,1500,16000,total);
 qm=q_pot(slider6);qh=q_pot(slider9);
 model==2 ? (
  pink_LF_0(base,-slider2,lr,0);
  slider14?pink_LMF_1(base+30,slider5,mr,qm):pink_LMF_0(base+30,slider5,mr,qm);
  slider15?pink_HMF_1(base+60,slider8,hr,qh):pink_HMF_0(base+60,slider8,hr,qh);
  pink_HF_0(base+90,-slider11,fr,0);
 ) : model==1 ? (
  slider14?net_1_0_1(base,slider2,lr,slider5,mr,qm):net_1_0_0(base,slider2,lr,slider5,mr,qm);
  slider15?net_1_1_1(base+100,slider11,fr,slider8,hr,qh):net_1_1_0(base+100,slider11,fr,slider8,hr,qh);
 ) : (
  slider14?net_0_0_1(base,slider2,lr,slider5,mr,qm):net_0_0_0(base,slider2,lr,slider5,mr,qm);
  slider15?net_0_1_1(base+100,slider11,fr,slider8,hr,qh):net_0_1_0(base+100,slider11,fr,slider8,hr,qh);
 );
 base[390]=model;base[391]=slider14;base[392]=slider15;
);
function process_bank(x,ch,base) local(st) (
 st=base+200+ch*40;
 base[390]==2 ? process_pink(process_pink(process_pink(process_pink(x,base,st),base+30,st+10),base+60,st+20),base+90,st+30)
 : process_net(process_net(x,base,st),base+100,st+16);
);
function initialize() (
 active=0;nextbank=500;bank_setup(active);comp_setup();
 memset(200,0,80);memset(700,0,80);fade=1;dirty=0;
 eqmix=slider16;compmix=(slider13==2 && slider22);makeup=makeup_target;logscale=logscale_target;
 fade_step=1/max(1,srate*.02);lastsr=srate;
 control_cache=1000;i=0;loop(15,control_cache[i]=slider(i+1);i+=1;);
);
initialize();
@slider
i=0;loop(15,
 control_cache[i]!=slider(i+1) ? (dirty=1;control_cache[i]=slider(i+1););
 i+=1;
);
comp_setup();
@block
lastsr!=srate ? initialize();
dirty && fade>=1 ? (
 nextbank=500-active;bank_setup(nextbank);
 active[390]==nextbank[390] && active[391]==nextbank[391] ? memcpy(nextbank+200,active+200,80) : memset(nextbank+200,0,80);
 fade=0;dirty=0;comp_setup();
);
slider23=gr;sliderchange(slider23);
@sample
logscale=logscale_target+(logscale-logscale_target)*smooth;
makeup=makeup_target+(makeup-makeup_target)*smooth;
'''
sample=c.split('@sample\n')[1].split('spl0*=gain;')[0]
text+='(slider13==2 || compmix>.00000001) ? (\n'+sample+'\n) : (gr=0;gain=1;oldl=spl0;oldr=spl1;);\n'
text+='''
compmix=(slider13==2 && slider22)+(compmix-(slider13==2 && slider22))*smooth;
gain=1+compmix*(gain*makeup-1);spl0*=gain;spl1*=gain;
wet0=process_bank(spl0,0,active);wet1=process_bank(spl1,1,active);
fade<1 ? (
 new0=process_bank(spl0,0,nextbank);new1=process_bank(spl1,1,nextbank);
 wet0+=fade*(new0-wet0);wet1+=fade*(new1-wet1);
 fade=min(1,fade+fade_step);fade>=1?active=nextbank;
);
eqmix=slider16+(eqmix-slider16)*smooth;
spl0+=eqmix*(wet0-spl0);spl1+=eqmix*(wet1-spl1);
'''
(root/'prototypes/console_v5.jsfx').write_text(text)
print('Integrated prototype',len(text),'bytes; threshold calibration',calzero)
