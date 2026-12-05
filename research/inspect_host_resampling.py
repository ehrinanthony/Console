from circuit_reference import np
from scipy.io import wavfile
from pathlib import Path
import json
root=Path(__file__).parent;rows=[]
for line in (root.parent/'tests/final-eq-files.tsv').read_text().splitlines():
 setting,path=line.split('\t');model,shape,shift=map(int,setting.split(','))
 if model!=-1:continue
 sr,y=wavfile.read(path);freq=np.array([1000,10000,16000,17500,19000,20000])
 bins=np.rint(freq*len(y)/sr).astype(int);f=bins*sr/len(y)
 h=np.fft.rfft(y[:,0])[bins]/.25*np.exp(2j*np.pi*f*.1)
 row=dict(sr=sr,shift=shift,frequencies_hz=f.tolist(),gain_db=(20*np.log10(abs(h))).tolist(),phase_degrees=(np.angle(h)*180/np.pi).tolist())
 rows.append(row);print(row)
(root/'host-resampling-inspection.json').write_text(json.dumps(rows,indent=2))
