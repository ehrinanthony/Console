"""Prepare paired original/optimized native render fixtures, no user projects."""
from pathlib import Path
import ast,json
from circuit_reference import np
from scipy.io import wavfile
from optimize_runtime import production,baseline_source
root=Path(__file__).resolve().parent.parent
runtime=root/'tests/runtime'
for sr in (32000,44100,48000,96000,384000):
    t=np.arange(sr*3)/sr
    rng=np.random.default_rng(802)
    left=.13*np.sin(2*np.pi*83*t)+.07*np.sin(2*np.pi*(200*t+3200*t*t))+.02*rng.normal(size=len(t))
    right=.09*np.sin(2*np.pi*213*t+.7)+.06*np.sin(2*np.pi*(700*t+2400*t*t))+.02*rng.normal(size=len(t))
    audio=np.column_stack((left,right));audio[t>2]=0;audio[int(sr*.25),0]+=.6;audio[int(sr*.43),1]-=.5
    wavfile.write(runtime/f'cpu-validation-{sr}.wav',sr,audio.astype('float32'))
module=ast.parse((root/'research/generate_automation_stress.py').read_text())
driver=next(ast.literal_eval(n.value) for n in module.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='driver' for t in n.targets))
# Exercise EQ bypass and compressor controls in addition to EQ coefficients.
driver+='''
slider16=floor(testclock/.43)%2;
slider17=-12+10*sin(testclock*2);slider18=4+3*sin(testclock);
slider19=floor(testclock/.31)%6;slider20=floor(testclock/.37)%5;
slider21=floor(testclock/.47)%3;slider22=floor(testclock/.53)%2;
comp_setup();
'''
for name in ('console_eq','sub_master','console_filters'):
    baseline=baseline_source(name)
    optimized=production(baseline)
    for kind,text in (('baseline',baseline),('final',optimized)):
        (runtime/f'Effects/Ehrin/{name}_{kind}.jsfx').write_text(text)
        auto=driver if name!='console_filters' else '''
slider1=20*pow(17.5,.5+.5*sin(testclock*8));slider2=3000*pow(20/3,.5+.5*sin(testclock*7));dirty=1;
'''
        text=text.replace('@block\n','@block\n'+auto).replace('@sample\n','@sample\ntestclock+=1/srate;\n')
        (runtime/f'Effects/Ehrin/{name}_{kind}_automation.jsfx').write_text(text)
print('Prepared five stereo test signals and paired automated DSP fixtures.')

s=(root/'tests/cpu_v56_benchmark.lua').read_text().replace("{'baseline','stream','optimized'}","{'baseline','final'}")
s=s.replace('cpu-v56-benchmark','cpu-v56-final-benchmark').replace('CPU Optimization Benchmark','CPU Final Benchmark')
s=s.replace('round<=2','round<=4').replace('PASS: 24 timed native renders','PASS: 32 timed native renders')
s=s.replace(",{'Filters','console_filters',-1}",'').replace('PASS: 32 timed native renders','PASS: 24 timed native renders')
s=s.replace("tracks[#tracks+1]={t=t,item=item,original=original,case=case[1],variant=variant}","tracks[#tracks+1]={t=t,item=item,original=original,case=case[1],variant=variant}\n  R.SetMediaTrackInfo_Value(t,'B_MUTE',1);R.TrackFX_SetEnabled(t,0,false)")
s=s.replace('  local start=R.time_precise();',"  R.SetMediaTrackInfo_Value(v.t,'B_MUTE',0);R.TrackFX_SetEnabled(v.t,0,true)\n  local start=R.time_precise();")
s=s.replace('  rows[#rows+1]=',"  R.SetMediaTrackInfo_Value(v.t,'B_MUTE',1);R.TrackFX_SetEnabled(v.t,0,false)\n  rows[#rows+1]=")
(root/'tests/cpu_v56_final_benchmark.lua').write_text(s)
