"""Broadband validation at settings selected before examining the results."""
from compare_hardware_dynamics import *
from compressor_fir_reference import simulate_stereo
frozen=json.loads((root/'hardware-fir-calibration.json').read_text())
auto=next(r for r in json.loads((root/'hardware-auto-decay-inspection.json').read_text()) if r['permutation']=='p011')
delay=json.loads((root/'hardware-fir-music-validation.json').read_text())['fixed_delay_samples']
sr,x=read_signal(data/'calibration_signals/audio_in/MLS_30sec.wav')
if x.ndim==1:x=np.column_stack((x,x))
rows=[]
for pid in ('p000','p012','p082'):
 m=next(r for r in meta if r['permutation_id']==pid)
 _,cv=read_signal(data/f'calibration_signals/cv/{pid}/MLS_30sec_{pid}.wav')
 _,idle=read_signal(data/f'calibration_signals/cv/{pid}/burst_1000Hz_1sec_{pid}.wav')
 measured=float(np.median(idle[:round(sr*.1)]))-cv
 isauto=m['release_mode']!='single'
 cf=auto['effective_fast_uf']*1e-6 if isauto else next(r['effective_capacitance_f'] for r in frozen['release_capacitors'] if r['nominal_release']==m['release_time_nom_sec'])
 cs=auto['effective_slow_uf']*1e-6 if isauto else 0.
 pred,res=simulate_stereo(x,sr,m['R_attack_ohms'],m['R_fast_ohms'],cf,m['R_slow_ohms'] or 1.,cs,source_table(m['ratio']),10**(frozen['input_calibration_db']/20),frozen['sidechain_db_per_v'],control_tau=frozen['control_filter_tau_s'])
 pred*=frozen['audio_vca_scale'];aligned=np.interp(np.arange(len(pred))-delay,np.arange(len(pred)),pred,left=0)
 e=aligned-measured
 row=dict(permutation=pid,rmse_db=float(np.sqrt(np.mean(e**2))),max_db=float(abs(e).max()),p95_db=float(np.percentile(abs(e),95)),mean_error_db=float(e.mean()),max_solver_residual_volts=res)
 rows.append(row);print(row,flush=True)
 np.savez_compressed(data/f'fir-mls-{pid}.npz',time=np.arange(len(pred))[::44]/sr,measured=measured[::44],predicted=aligned[::44])
(root/'hardware-mls-validation.json').write_text(json.dumps(dict(calibration='Frozen; three predeclared broadband MLS validation cases',rows=rows),indent=2))
