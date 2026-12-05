from pathlib import Path
from circuit_reference import np
from e_series_reference import e_pair
from scipy.io import wavfile
from scipy.signal import freqz
import json

root=Path(__file__).parent
cal=json.loads((root/'e-calibration.json').read_text())
def trim(b,h,o):return next(r['trim_ohms'] for r in cal if r['black']==b and r['high']==h and r['outer']==o)
rows=[]
for line in (root.parent/'tests/circuit-probe-files.tsv').read_text().splitlines():
 name,file,elapsed=line.split('\t');_,model,bell=name.split('_');model=int(model);bell=int(bell)
 sr,data=wavfile.read(file);assert np.isfinite(data).all()
 if np.issubdtype(data.dtype,np.integer):data=data/float(2**(data.dtype.itemsize*8-1))
 start=round(sr*.1);impulse=data[start:,0]/.25
 f=np.geomspace(20,20000,1000)
 _,h=freqz(impulse,[1],worN=f,fs=sr)
 analog_f=sr/np.pi*np.tan(np.pi*f/sr)
 ref=np.ones(len(f),dtype=complex)
 for high in (True,False):
  c=e_pair(bool(model),high,.7,-.5,12000,6000,.8,bool(bell),trim(bool(model),high,True),trim(bool(model),high,False))
  ref*=c.solve(analog_f,'out')
 error=float(np.max(abs(20*np.log10(abs(h/ref)))))
 phase=float(np.max(abs(np.angle(h/ref))*180/np.pi))
 assert error<.001 and phase<.01,(name,error,phase)
 rows.append(dict(name=name,max_db_error=error,max_phase_degrees=phase,render_seconds=float(elapsed),audio_seconds=len(data)/sr))
(root/'native-e-circuit-validation.json').write_text(json.dumps(rows,indent=2))
print(json.dumps(rows,indent=2))
