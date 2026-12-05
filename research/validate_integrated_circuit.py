"""Validate combined processor control mapping and full EQ signal path."""
from circuit_reference import *
from e_series_reference import e_pair
from scipy.io import wavfile
from scipy.signal import freqz
import json

root=Path(__file__).parent
cal=json.loads((root/'e-calibration.json').read_text());pc=json.loads((root/'pink-calibration.json').read_text())
def trim(b,h,o):return next(v['trim_ohms'] for v in cal if v['black']==b and v['high']==h and v['outer']==o)
def pot(f,lo,hi,total):return np.clip(total*(hi/f-1)/(hi/lo-1),0,total)
q=(1-10**(-1.3*.68))/(1-10**(-1.3));rows=[]
for line in (root.parent/'tests/integrated-circuit-files.tsv').read_text().splitlines():
    setting,file,elapsed=line.split('\t');model,shape=map(int,setting.split(','))
    sr,y=wavfile.read(file);assert y.dtype.kind=='f' and np.isfinite(y).all()
    f=np.geomspace(20,20000,400);warped=sr/np.pi*np.tan(np.pi*f/sr)
    _,h=freqz(y[round(sr*.1):,0]/.25,[1],worN=f,fs=sr)
    total=47000 if model==2 else 50000
    lr,mr,hr,fr=[pot(*a,total) for a in ((200,30,450),(1000,200,2500),(3000,600,7000),(8000,1500,16000))]
    if model==2:
        circuits=[pink_lf(-.7,lr),pink_mid(-.5,mr,q,False,bool(shape),trim=pc['LMF']),pink_mid(-.5,hr,q,True,bool(shape),trim=pc['HMF']),pink_hf(-.7,fr)]
    else:
        circuits=[e_pair(bool(model),False,.7,-.5,lr,mr,q,bool(shape),trim(bool(model),False,True),trim(bool(model),False,False)),e_pair(bool(model),True,.7,-.5,fr,hr,q,bool(shape),trim(bool(model),True,True),trim(bool(model),True,False))]
    ref=np.prod([c.solve(warped,'out') for c in circuits],axis=0)
    err=float(np.max(abs(20*np.log10(abs(h/ref)))));phase=float(np.max(abs(np.angle(h/ref))*180/np.pi))
    row=dict(setting=setting,max_error_db=err,max_phase_degrees=phase,render_seconds=float(elapsed));rows.append(row);print(row,flush=True)
    assert err<.002 and phase<.02,row
(root/'integrated-circuit-validation.json').write_text(json.dumps(rows,indent=2))
