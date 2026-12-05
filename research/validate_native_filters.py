from filter_reference import *
from pathlib import Path
from scipy.io import wavfile
from copy import deepcopy
import json
root=Path(__file__).parent
lines=(root.parent/'tests/filter-circuit-files.tsv').read_text().splitlines();assert len(lines)==18
rows=[]
for line in lines:
 setting,path=line.split('\t');model,hp,lp=map(int,setting.split(','));sr,y=wavfile.read(path);assert sr==176400
 bins=np.unique(np.rint(np.geomspace(20,20000,800)*len(y)/sr).astype(int));f=bins*sr/len(y)
 h=np.fft.rfft(y[:,0])[bins]/.25*np.exp(2j*np.pi*f*.1)
 target=np.ones(len(f),dtype=complex);analog=target.copy()
 for enabled,high,freq in ((hp>20,True,hp),(lp<20000,False,lp)):
  if enabled:
   c=(highpass if high else lowpass)(model,nominal_resistance(model,high,freq));analog*=c.solve(f,'out')
   factor=(np.pi*freq/sr)/np.tan(np.pi*freq/sr)
   c.parts=[(n,a,b,g,cap*factor) for n,a,b,g,cap in c.parts]
   target*=c.solve(sr/np.pi*np.tan(np.pi*f/sr),'out')
 error=20*np.log10(abs(h/target));phase=np.angle(h/target)*180/np.pi
 row=dict(setting=setting,max_db=float(abs(error).max()),max_phase_degrees=float(abs(phase).max()),analog_max_db=float(abs(20*np.log10(abs(h/analog))).max()))
 print(row,flush=True);rows.append(row)
 assert np.isfinite(y).all() and row['max_db']<.002 and row['max_phase_degrees']<.02
(root/'native-filter-validation.json').write_text(json.dumps(rows,indent=2))
