"""Separate host-filter response, implementation error and analog-target error."""
from circuit_reference import *
from e_series_reference import e_pair
from scipy.io import wavfile
from scipy.signal import freqz
from copy import deepcopy
import json
root=Path(__file__).parent
cal=json.loads((root/'e-calibration.json').read_text());pc=json.loads((root/'pink-calibration.json').read_text())
def trim(b,h,o):return next(v['trim_ohms'] for v in cal if v['black']==b and v['high']==h and v['outer']==o)
def pot(f,lo,hi,total):return np.clip(total*(hi/f-1)/(hi/lo-1),0,total)
q=(1-10**(-1.3*.68))/(1-10**(-1.3));rows=[];dry={}
assert len((root.parent/'tests/internal-eq-files.tsv').read_text().splitlines())==21,'Render incomplete'
for line in (root.parent/'tests/internal-eq-files.tsv').read_text().splitlines():
    setting,file=line.split('\t');model,shape,shift=map(int,setting.split(','))
    sr,y=wavfile.read(file);assert y.dtype.kind=='f' and np.isfinite(y).all()
    f=np.geomspace(20,20000,400)
    _,h=freqz(y[:,0]/.25,[1],worN=f,fs=sr)
    if model<0:dry[shift]=h;continue
    h/=dry[shift];rate=sr*2**shift;warped=rate/np.pi*np.tan(np.pi*f/rate)
    total=47000 if model==2 else 50000
    lr,mr,hr,fr=[pot(*a,total) for a in ((200,30,450),(1000,200,2500),(3000,600,7000),(8000,1500,16000))]
    if model==2:
        circuits=[pink_lf(-.7,lr),pink_mid(-.5,mr,q,False,bool(shape),trim=pc['LMF']),pink_mid(-.5,hr,q,True,bool(shape),trim=pc['HMF']),pink_hf(-.7,fr)]
    else:
        circuits=[e_pair(bool(model),False,.7,-.5,lr,mr,q,bool(shape),trim(bool(model),False,True),trim(bool(model),False,False)),e_pair(bool(model),True,.7,-.5,fr,hr,q,bool(shape),trim(bool(model),True,True),trim(bool(model),True,False))]
    analog=np.prod([c.solve(f,'out') for c in circuits],axis=0)
    converted=[]
    for index,c in enumerate(circuits):
        d=deepcopy(c);parts=[]
        for name,a,b,g,cap in d.parts:
            if model<2:
                anchor=((200 if index==0 else 8000) if name.startswith('e') else (1000 if index==0 else 3000) if name.startswith('m') else 0)
            else:anchor=(200,1000/(3 if shape else 1),3000*(3 if shape else 1),8000)[index]
            factor=(np.pi*anchor/rate)/np.tan(np.pi*anchor/rate) if anchor else 1
            parts.append((name,a,b,g,cap*factor))
        d.parts=parts;converted.append(d.solve(warped,'out'))
    ref=np.prod(converted,axis=0)
    err=float(np.max(abs(20*np.log10(abs(h/ref)))));phase=float(np.max(abs(np.angle(h/ref))*180/np.pi))
    # Native coefficient export independently matches the discrete model to
    # 1e-10 dB. Host oversampling is not an ideal brick-wall interpolation:
    # EQ-dependent image rejection does not cancel perfectly against dry FX.
    row=dict(setting=setting,host_render_vs_discrete_max_db=err,host_render_vs_discrete_max_phase_degrees=phase,analog_max_error_db=float(np.max(abs(20*np.log10(abs(h/analog))))),full_path_analog_max_error_db=float(np.max(abs(20*np.log10(abs(h*dry[shift]/analog))))));rows.append(row);print(row,flush=True)
    assert err<.05 and phase<.5,row
assert len(rows)==18
(root/'internal-eq-validation.json').write_text(json.dumps(rows,indent=2))
