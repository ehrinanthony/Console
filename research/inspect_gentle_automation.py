from pathlib import Path
import sys,json
root=Path(__file__).parent;sys.path.insert(0,str(root/'libs'))
import numpy as np
from scipy.io import wavfile
from scipy.signal import hilbert
lines=(root.parent/'tests/gentle-automation-files.tsv').read_text().splitlines();assert len(lines)==6
signals={}
for line in lines:
 setting,path=line.split('\t');sr,y=wavfile.read(path);signals[setting]=y[:,0].astype(float)
rows=[]
for model in range(3):
 actual=signals[f'sos,{model}'];ref=signals[f'matrix,{model}'];mask=(np.arange(len(ref))/sr>2)&(np.arange(len(ref))/sr<10)
 envelope=np.abs(hilbert(actual));reference=np.abs(hilbert(ref));error=20*np.log10(envelope[mask]/reference[mask])
 row=dict(model=model,max_envelope_difference_db=float(abs(error).max()),rms_envelope_difference_db=float(np.sqrt(np.mean(error**2))),rms_signal_difference_relative=float(np.sqrt(np.mean((actual[mask]-ref[mask])**2)/np.mean(ref[mask]**2))))
 print(row);rows.append(row)
(root/'gentle-automation-inspection.json').write_text(json.dumps(rows,indent=2))
