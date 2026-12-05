from pathlib import Path
import sys,json
root=Path(__file__).parent;sys.path.insert(0,str(root/'libs'))
import numpy as np
from scipy.io import wavfile
rows=[];signals={}
for line in (root.parent/'tests/automation-stress-files.tsv').read_text().splitlines():
 setting,path=line.split('\t');sr,y=wavfile.read(path);signals[setting]=y
 assert np.isfinite(y).all()
 row=dict(setting=setting,peak=float(abs(y[:,0]).max()),rms=float(np.sqrt(np.mean(y[:,0].astype(float)**2))),max_sample_step=float(abs(np.diff(y[:,0])).max()),silent_right_peak=float(abs(y[:,1]).max()))
 rows.append(row)
for row in rows:
 variant,model=row['setting'].split(',');ref=signals['matrix,'+model][:,0];y=signals[row['setting']][:,0]
 row['difference_from_matrix_rms']=float(np.sqrt(np.mean((y.astype(float)-ref)**2)))
 print(row)
(root/'automation-stress-inspection.json').write_text(json.dumps(rows,indent=2))
