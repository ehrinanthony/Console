"""Compare model curves with independent 1991 SSL G384 measurements.

Dataset: Thompson & Heilemann 2026, DOI 10.60593/ur.d.31892026,
CC-BY-4.0. Only input-level calibration is fitted here, not individual curves.
"""
from compressor_dynamics import *
from scipy.optimize import brentq,least_squares
from scipy.io import wavfile
from pathlib import Path
import json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

root=Path(__file__).parent;data=root/'hardware-data'
meta=json.loads((data/'metadata/metadata_permutation.json').read_text())
phases=np.sin((np.arange(256)+.5)*np.pi/512)

def steady(amplitude,ratio,ra=820,rr=180000,vca=VCA_DB_PER_V,level_scale=1):
    c=detector_coefficients(ratio)
    def residual(u):
        current=amplitude*level_scale*(33000/47000)/20000*phases*10**(-u*vca/20)
        demand=np.minimum(14,np.maximum(0,np.where(current<c[4],c[0]*current+c[1],c[2]*current+c[3])))
        return np.mean(np.maximum(0,demand-u))/ra-u*(1/rr+1/3300000)
    return brentq(residual,0,14)*vca

if __name__=='__main__':
    curves=[]
    for pid in ('p000','p009','p018'):
        m=next(r for r in meta if r['permutation_id']==pid)
        sr,cv=wavfile.read(data/f'calibration_signals/cv/{pid}/ramp_1000Hz_{pid}.wav')
        baseline=float(np.mean(cv[:sr*3]));db=np.arange(-36,0,.75)
        measured=np.array([baseline-np.mean(cv[int((d+48)/1.6*sr):int(((d+48)/1.6+.1)*sr)]) for d in db])
        curves.append((m,db,measured))
    def residual(p):
        scale=10**(p[0]/20)
        return np.concatenate([np.array([steady(10**(d/20),m['ratio'],level_scale=scale) for d in db])-y for m,db,y in curves])
    fit=least_squares(residual,[8.],max_nfev=50)
    print('Common input calibration dB',fit.x,'RMSE',np.sqrt(np.mean(fit.fun**2)))
    fig,axes=plt.subplots(1,3,figsize=(14,4),layout='constrained');results=[]
    for ax,(m,db,y) in zip(axes,curves):
        model=np.array([steady(10**(d/20),m['ratio'],level_scale=10**(fit.x[0]/20)) for d in db])
        ax.plot(db,y,label='Measured G384');ax.plot(db,model,'--',label='82E26/27 reference')
        ax.set(title=f"{m['ratio']:.0f}:1 · 0.1 ms / 0.1 s",xlabel='Input (dBFS)',ylabel='Reduction (dB)');ax.grid(alpha=.25);ax.legend()
        results.append(dict(permutation=m['permutation_id'],rmse_db=float(np.sqrt(np.mean((model-y)**2))),max_db_error=float(np.max(abs(model-y)))))
    fig.suptitle('Hardware comparison: one common input calibration, no per-ratio fitting')
    fig.savefig(root/'hardware-static-first-comparison.png',dpi=150)
    (root/'hardware-static-first-comparison.json').write_text(json.dumps(dict(input_calibration_db=float(fit.x[0]),results=results),indent=2))
    print(results)
