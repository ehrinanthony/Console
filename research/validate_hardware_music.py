"""Frozen-calibration stereo music validation; no music examples used to fit."""
from compare_hardware_dynamics import *
from compressor_stereo import simulate_stereo
frozen=json.loads((root/'hardware-calibration.json').read_text())
auto=next(r for r in json.loads((root/'hardware-auto-decay-inspection.json').read_text()) if r['permutation']=='p011')
alignment=json.loads((root/'hardware-capture-alignment.json').read_text())
delay=float(np.mean([r['cv_lag_samples'] for r in alignment if r['permutation'] in ('p000','p009','p018')]))
selected=json.loads((data/'music-validation-selection.json').read_text())['rows']
results=[]
for row in selected:
    pid=row['permutation_id'];m=next(r for r in meta if r['permutation_id']==pid)
    sr,x=read_signal(data/row['audio_in_path']);_,cv=read_signal(data/row['cv_path'])
    _,idle=read_signal(data/f'calibration_signals/cv/{pid}/burst_1000Hz_1sec_{pid}.wav')
    measured=float(np.median(idle[:round(sr*.1)]))-cv
    isauto=m['release_mode']!='single'
    cf=auto['effective_fast_uf']*1e-6 if isauto else next(r['effective_capacitance_f'] for r in frozen['release_capacitors'] if r['nominal_release']==m['release_time_nom_sec'])
    cs=auto['effective_slow_uf']*1e-6 if isauto else 0.
    args=(sr,m['R_attack_ohms'],m['R_fast_ohms'],cf,m['R_slow_ohms'] or 1.,cs,source_table(m['ratio']),10**(frozen['input_calibration_db']/20),VCA_DB_PER_V)
    for link,hp in ((False,False),(True,True)):
        start=time.perf_counter();pred,res=simulate_stereo(x,*args,stereo=link,hp=hp)
        pred*=frozen['audio_vca_scale']
        aligned=np.interp(np.arange(len(pred))-delay,np.arange(len(pred)),pred,left=0)
        e=aligned-measured
        result=dict(clip=row['clip_id'],permutation=pid,stereo_diodes=link,ac_coupling=hp,rmse_db=float(np.sqrt(np.mean(e**2))),mae_db=float(np.mean(abs(e))),max_db=float(abs(e).max()),p95_db=float(np.percentile(abs(e),95)),mean_error_db=float(e.mean()),max_solver_residual_volts=res,compute_seconds=time.perf_counter()-start)
        results.append(result);print(result,flush=True)
        (root/'hardware-music-validation.json').write_text(json.dumps(dict(fixed_delay_samples=delay,calibration='Frozen tone calibration; no music fit',rows=results),indent=2))
        np.savez_compressed(root/f'hardware-data/music-{row["clip_id"]}-{pid}-{int(link)}.npz',time=np.arange(len(pred))[::44]/sr,measured=measured[::44],predicted=aligned[::44])
