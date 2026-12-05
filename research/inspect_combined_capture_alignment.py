"""Report timing sensitivity using independent hardware MLS and CV/audio pairs.

No model-error optimization. Keep original fixed-delay scores as the primary
conservative comparison; frequency-dependent capture phase remains unresolved.
"""
from compare_hardware_dynamics import *
from compressor_fir_reference import simulate_stereo
frozen=json.loads((root/'hardware-fir-calibration.json').read_text())
cvrows=json.loads((root/'hardware-permutation-capture-alignment.json').read_text())
mlsrows=json.loads((root/'hardware-mls-alignment.json').read_text())
fixed=json.loads((root/'hardware-fir-heldout-validation.json').read_text())['fixed_capture_delay_samples']
auto=next(r for r in json.loads((root/'hardware-auto-decay-inspection.json').read_text()) if r['permutation']=='p011')
sr,x=read_signal(data/'calibration_signals/audio_in/burst_1000Hz_1sec.wav');x=np.column_stack((x[:round(sr*.3)],x[:round(sr*.3)]))
rows=[]
for timing in mlsrows:
 pid=timing['permutation'];m=next(r for r in meta if r['permutation_id']==pid)
 _,cv=read_signal(data/f'calibration_signals/cv/{pid}/burst_1000Hz_1sec_{pid}.wav')
 measured=float(np.median(cv[:round(sr*.1)]))-cv[:len(x)]
 isauto=m['release_mode']!='single'
 cf=auto['effective_fast_uf']*1e-6 if isauto else next(r['effective_capacitance_f'] for r in frozen['release_capacitors'] if r['nominal_release']==m['release_time_nom_sec'])
 cs=auto['effective_slow_uf']*1e-6 if isauto else 0.
 rf=560000. if pid=='p059' else m['R_fast_ohms']
 pred,res=simulate_stereo(x,sr,m['R_attack_ohms'],rf,cf,m['R_slow_ohms'] or 1.,cs,source_table(m['ratio']),10**(frozen['input_calibration_db']/20),frozen['sidechain_db_per_v'],control_tau=frozen['control_filter_tau_s'])
 pred*=frozen['audio_vca_scale'];cvlag=next(r['cv_lag_samples'] for r in cvrows if r['permutation']==pid)
 mask=(np.arange(len(x))/sr>=.2)&(np.arange(len(x))/sr<.22)
 row=dict(permutation=pid)
 for name,delay in (('shared_cv',fixed),('individual_cv',cvlag),('individual_cv_plus_mls',cvlag+timing['delay_500_5000_samples'])):
  aligned=np.interp(np.arange(len(pred))-delay,np.arange(len(pred)),pred,left=0);e=(aligned-measured)[mask]
  row[name]=dict(delay_samples=delay,max_db=float(abs(e).max()),rmse_db=float(np.sqrt(np.mean(e**2))),samples_above_1db=int(np.sum(abs(e)>1)),duration_above_1db_ms=float(np.sum(abs(e)>1)/sr*1000))
 rows.append(row);print(row,flush=True)
 np.savez_compressed(data/f'combined-alignment-{pid}.npz',time=np.arange(len(pred))[mask]/sr-.2,measured=measured[mask],predicted=aligned[mask])
(root/'hardware-combined-alignment-inspection.json').write_text(json.dumps(rows,indent=2))
