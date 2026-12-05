from pathlib import Path
import sys,json
root=Path(__file__).parent;sys.path.insert(0,str(root/'libs'))
import numpy as np
from scipy.io import wavfile
lines=(root.parent/'tests/internal-robustness-files.tsv').read_text().splitlines();assert len(lines)==8
sr,x=wavfile.read(root.parent/'tests/runtime/robustness-input.wav');rows=[];outputs={}
for line in lines:
 setting,path=line.split('\t');mode,shift=map(int,setting.split(','));rate,y=wavfile.read(path);assert rate==sr and np.isfinite(y).all()
 assert len(y)>=len(x);y=y[:len(x)];outputs[mode,shift]=y
 peak=float(abs(y).max());stereo=float(abs(y[:,1]+.25*y[:,0]).max());tail=float(abs(y[round(sr*8.2):]).max())
 row=dict(mode=mode,shift=shift,peak=peak,stereo_link_error=stereo,silence_tail_peak=tail)
 assert peak<1.02*abs(x).max()*10**(15/20) and stereo<1e-6 and tail<1e-12,row
 rows.append(row)
comparisons=[]
for mode in range(4):
 for index in range(7):
  a=round(sr*(.4+index));b=round(sr*(.9+index))
  p=[float(np.sqrt(np.mean(outputs[mode,shift][a:b,0].astype(float)**2))) for shift in (2,3)]
  comparisons.append(dict(mode=mode,segment=index,four_vs_eight_x_rms_db=float(20*np.log10(p[0]/p[1]))))
for shift in (2,3):
 # Bypass still passes through REAPER's host resampling filter; inspect RMS.
 errors=[]
 for index in range(7):
  a=round(sr*(.4+index));b=round(sr*(.9+index))
  errors.append(float(20*np.log10(np.linalg.norm(outputs[0,shift][a:b,0])/np.linalg.norm(x[a:b,0]))))
 assert max(map(abs,errors))<.05,errors
(root/'internal-robustness-validation.json').write_text(json.dumps(dict(cases=rows,rate_comparisons=comparisons),indent=2))
print('PASS eight overload/bypass/silence cases; max stereo error',max(r['stereo_link_error'] for r in rows),'max 4x/8x level difference',max(abs(r['four_vs_eight_x_rms_db']) for r in comparisons))
