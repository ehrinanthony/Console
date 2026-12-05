"""Actual rendered impulse response against the full original Pink AC model."""
from circuit_reference import *
from scipy.io import wavfile
from scipy.signal import freqz
import json

root=Path(__file__).parent;cal=json.loads((root/'pink-calibration.json').read_text());rows=[]
for line in (root.parent/'tests/pink-circuit-files.tsv').read_text().splitlines():
    setting,file,elapsed=line.split('\t');shift,sign=map(int,setting.split(','))
    sr,y=wavfile.read(file)
    if y.dtype.kind=='i':y=y.astype(float)/2**(y.dtype.itemsize*8-1)
    assert np.isfinite(y).all()
    f=np.geomspace(20,20000,1000);warped=sr/np.pi*np.tan(np.pi*f/sr)
    _,h=freqz(y[round(sr*.1):,0]/.25,[1],worN=f,fs=sr)
    circuits=[pink_lf(-sign*.7,12000),pink_mid(-sign*.5,6000,.8,False,bool(shift),trim=cal['LMF']),pink_mid(-sign*.5,6000,.8,True,bool(shift),trim=cal['HMF']),pink_hf(-sign*.7,12000)]
    ref=np.prod([c.solve(warped,'out') for c in circuits],axis=0)
    err=float(np.max(abs(20*np.log10(abs(h/ref)))));phase=float(np.max(abs(np.angle(h/ref))*180/np.pi))
    row=dict(setting=setting,max_error_db=err,max_phase_degrees=phase,render_seconds=float(elapsed));rows.append(row);print(row)
    assert err<.002 and phase<.02,row
(root/'native-pink-validation.json').write_text(json.dumps(rows,indent=2))
