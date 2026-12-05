"""Direct gain-control comparison against Thompson/Heilemann G384 data."""
from compressor_diodes import *
from compressor_reference import VCA_DB_PER_V
from scipy.io import wavfile
from pathlib import Path
import json,time
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

root=Path(__file__).parent;data=root/'hardware-data'
meta=json.loads((data/'metadata/metadata_permutation.json').read_text())
cal=json.loads((root/'hardware-static-first-comparison.json').read_text())

def read_signal(path):
    sr,x=wavfile.read(path)
    return sr,x.astype(float)/(2**31) if x.dtype.kind=='i' else x.astype(float)

def compare(pid,name,seconds=30,scale_db=None):
    m=next(r for r in meta if r['permutation_id']==pid)
    sr,x=read_signal(data/f'calibration_signals/audio_in/{name}.wav')
    _,cv=read_signal(data/f'calibration_signals/cv/{pid}/{name}_{pid}.wav')
    baseline=float(np.median(cv[:int(sr*.1)]));measured=baseline-cv
    count=int(sr*seconds);x=x[:count];measured=measured[:count]
    db=cal['input_calibration_db'] if scale_db is None else scale_db
    pred,res=simulate_diodes(x,sr,m['R_attack_ohms'],m['R_fast_ohms'],m['C_fast_F'],m['R_slow_ohms'] or 1.,m['C_slow_F'] or 0.,source_table(m['ratio']),10**(db/20),VCA_DB_PER_V)
    error=pred-measured
    metrics=dict(permutation=pid,signal=name,input_calibration_db=db,rmse_db=float(np.sqrt(np.mean(error**2))),max_error_db=float(np.max(abs(error))),peak_hardware_gr_db=float(np.max(measured)),peak_model_gr_db=float(np.max(pred)),max_solver_residual_volts=res)
    return sr,pred,measured,metrics

if __name__=='__main__':
    rows=[];fig,axes=plt.subplots(3,3,figsize=(14,10),layout='constrained')
    for col,pid in enumerate(('p000','p009','p018')):
        sr,p,y,m=compare(pid,'ramp_1000Hz');rows.append(m);print(m,flush=True)
        t=np.arange(len(p))/sr;ax=axes[0,col]
        ax.plot(-48+1.6*t[::441],y[::441],label='Hardware');ax.plot(-48+1.6*t[::441],p[::441],label='Circuit',linestyle='--')
        ax.set(title=f"Ratio {(2,4,10)[col]}:1",xlabel='Ramp Input (dBFS)',ylabel='Reduction (dB)')
        for row,offset in ((1,0),(2,2)):
            selected=f'p{int(pid[1:])+offset:03}'
            sr,p,y,m=compare(selected,'burst_1000Hz_1sec',8);rows.append(m);print(m,flush=True)
            t=np.arange(len(p))/sr;ax=axes[row,col]
            ax.plot(t[::44],y[::44],label='Hardware');ax.plot(t[::44],p[::44],label='Circuit',linestyle='--')
            ax.set(xlabel='Time (s)',ylabel='Reduction (dB)',title='Auto Release' if offset else '0.1 s Release',xlim=(.15,7 if offset else 2))
    for ax in axes.flat:ax.legend();ax.grid(alpha=.25)
    fig.suptitle('Original circuit with explicit detector diodes vs measured 1991 G384\nOne shared input calibration; hardware revision differences remain')
    fig.savefig(root/'hardware-diodes-first-comparison.png',dpi=150)
    (root/'hardware-diodes-first-comparison.json').write_text(json.dumps(rows,indent=2))
