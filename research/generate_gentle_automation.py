"""Check settled low-frequency audio during small continuous control moves."""
from pathlib import Path
import sys
root=Path(__file__).parent;sys.path.insert(0,str(root/'libs'))
import numpy as np
from scipy.io import wavfile
runtime=root.parent/'tests/runtime';sr=44100;t=np.arange(sr*12)/sr
x=.001*np.sin(2*np.pi*31*t)
wavfile.write(runtime/'gentle-input.wav',sr,np.column_stack((x,x)).astype('float32'))
source=(root/'prototypes/console_prewarp.jsfx').read_text()
driver='''
teststep=floor(testclock/.005);
teststep!=lastteststep && testclock>1 ? (
 lastteststep=teststep;slider1=60;slider2=.5+.05*sin(testclock*2*$pi);dirty=1;
);
'''
for variant in ('sos','matrix'):
 text=source.replace('@block\n','@block\n'+driver).replace('@sample\n','@sample\ntestclock+=1/srate;\n')
 text=text.replace('desc:Ehrin Research - Prewarped SSL Circuits','desc:Ehrin Research - Gentle '+variant)
 if variant=='matrix':
  text=text.replace('base[394] ? process_sos(x,ch,base) : ','')
  text=text.replace(' && !active[394] && !nextbank[394]','')
 (runtime/f'Effects/Ehrin/gentle_{variant}.jsfx').write_text(text)
lua=(root.parent/'tests/render_automation_stress.lua').read_text()
lua=lua.replace("{'sos','matrix','clear'}","{'sos','matrix'}").replace('automation_','gentle_').replace('automation-input.wav','gentle-input.wav').replace('automation-stress-files.tsv','gentle-automation-files.tsv').replace('Automation Stress.rpp','Gentle Automation.rpp')
lua=lua.replace("R.TrackFX_SetParam(tr,fx,12,model);", "R.TrackFX_SetParam(tr,fx,0,60);R.TrackFX_SetParam(tr,fx,1,.5);R.TrackFX_SetParam(tr,fx,12,model);")
(root.parent/'tests/render_gentle_automation.lua').write_text(lua)
