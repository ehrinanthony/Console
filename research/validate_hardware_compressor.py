"""Held-out hardware validation; all calibration constants frozen beforehand.

Training comprises fast ramps, manual 4:1 release decays and the 4:1 fast
Auto 1 s decay. No held-out attack curve is fitted. Hardware CV capture delay
is reported using a hardware-only estimated alignment alongside unaligned errors.
"""
from compare_hardware_dynamics import *

frozen=json.loads((root/'hardware-calibration.json').read_text())
auto=json.loads((root/'hardware-auto-decay-inspection.json').read_text())
auto=next(r for r in auto if r['permutation']=='p011')
alignment=json.loads((root/'hardware-capture-alignment.json').read_text())
capture_delay=float(np.mean([r['cv_lag_samples'] for r in alignment if r['permutation'] in ('p000','p009','p018')]))
ids=('p003','p012','p021','p029','p050','p071','p036','p057','p078','p041','p062','p083','p005','p014','p023','p040','p061','p082')
rows=[]
for pid in ids:
 m=next(r for r in meta if r['permutation_id']==pid)
 isauto=m['release_mode']!='single'
 cf=auto['effective_fast_uf']*1e-6 if isauto else next(r['effective_capacitance_f'] for r in frozen['release_capacitors'] if r['nominal_release']==m['release_time_nom_sec'])
 cs=auto['effective_slow_uf']*1e-6 if isauto else 0.
 for duration in (.01,.1,1):
    name=f'burst_1000Hz_{duration:g}sec'
    sr,x=read_signal(data/f'calibration_signals/audio_in/{name}.wav')
    _,cv=read_signal(data/f'calibration_signals/cv/{pid}/{name}_{pid}.wav')
    count=round(sr*(16 if isauto else 3));x=x[:count];cv=cv[:count]
    measured=float(np.median(cv[:round(sr*.1)]))-cv
    pred,res=simulate_diodes(x,sr,m['R_attack_ohms'],m['R_fast_ohms'],cf,m['R_slow_ohms'] or 1.,cs,source_table(m['ratio']),10**(frozen['input_calibration_db']/20),VCA_DB_PER_V)
    pred*=frozen['audio_vca_scale']
    delayed=np.interp(np.arange(count)-capture_delay,np.arange(count),pred,left=0)
    t=np.arange(count)/sr
    masks={'active':(t>=.2)&(t<.2+duration+.5),'attack':(t>=.2)&(t<.2+duration),'release':(t>.2+duration+.002)&(measured>.1)}
    row=dict(permutation=pid,ratio=m['ratio'],attack_ms=m['attack_time_nom_sec']*1000,release=m['release_mode'],duration=duration,peak_hardware_db=float(measured.max()),peak_model_db=float(pred.max()),max_solver_residual_volts=res)
    for label,mask in masks.items():
        for suffix,p in (('unaligned',pred),('fixed_delay',delayed)):
            error=(p-measured)[mask]
            row[label+'_'+suffix+'_rmse_db']=float(np.sqrt(np.mean(error**2)))
            row[label+'_'+suffix+'_max_db']=float(abs(error).max())
    rows.append(row)
    print(pid,duration,'peak',round(row['peak_model_db']-row['peak_hardware_db'],3),'active RMSE',round(row['active_fixed_delay_rmse_db'],3),'attack max',round(row['attack_fixed_delay_max_db'],3),flush=True)
    if duration==.1:
        np.savez_compressed(root/f'hardware-data/validation-{pid}.npz',time=t[::10],measured=measured[::10],predicted=delayed[::10])
    (root/'hardware-heldout-validation.json').write_text(json.dumps(dict(training='Frozen shared ramp calibration and physical release fits; see module docstring',fixed_capture_delay_samples=capture_delay,rows=rows),indent=2))
