from pathlib import Path
import json,shutil
from circuit_reference import np
from scipy.io import wavfile
root=Path(__file__).resolve().parent.parent
out=root/'ReaEQ Prototype';out.mkdir(exist_ok=True)
runtime=root/'tests/runtime'
installed=Path.home()/'AppData/Roaming/REAPER/Effects/Ehrin/console_eq.jsfx'
shutil.copyfile(installed,runtime/'Effects/Ehrin/reaeq_reference.jsfx')
scenes=[
 ('Flat',[200,0,.5,1000,0,.68,3000,0,.68,8000,0,.5,0,0]),
 ('Warmth',[100,.3,.5,400,-.2,.5,3000,.15,.5,10000,.2,.5,0,0]),
 ('Vocal',[100,-.2,.5,500,-.35,.65,3500,.35,.65,12000,.25,.5,0,0]),
 ('Drum',[60,.5,.5,400,-.5,.75,2000,.2,.65,8000,-.25,.5,1,1]),
 ('Air',[200,0,.5,1000,0,.68,3000,0,.68,12000,.55,.5,0,0]),
 ('Narrow Cuts',[200,0,.5,800,-.65,.95,3000,-.45,.95,8000,0,.5,1,1]),
 ('Extreme',[30,1,.5,2500,-1,1,7000,1,1,16000,-1,.5,1,1]),
 ('Broad Boost',[400,.6,.5,2500,.6,.1,600,.6,.1,1500,.6,.5,0,0]),
]
cases=[]
for model in (0,1):
 for label,values in scenes:
  cases.append(dict(id=len(cases),name=('Black' if model else 'Brown')+' '+label,model=model,settings=values[:12]+[model]+values[12:]+[1,0,0,4,4,1,0,0,0]))
(out/'cases.json').write_text(json.dumps(cases,indent=2))
lua='return {\n'+''.join('{id='+str(c['id'])+',name='+json.dumps(c['name'])+',settings={'+','.join(map(str,c['settings']))+'}},\n' for c in cases)+'}\n'
(out/'cases.lua').write_text(lua)
for sr in (44100,48000):
 audio=np.zeros((sr*2,2),dtype='float32');audio[0]=[.01,.005]
 wavfile.write(out/f'Impulse {sr}.wav',sr,audio)
print('Prepared 16 Brown/Black test settings and isolated reference DSP.')
