"""Separate measured CV modulation from residual audio-path distortion.

Steady 1 kHz bursts only; not a broadband or level-dependent VCA calibration.
No distortion parameters from this inspection are fitted into production DSP.
"""
from compare_hardware_dynamics import *
from compressor_stereo import simulate_stereo
frozen=json.loads((root/'hardware-revision-calibration.json').read_text())
auto=next(r for r in json.loads((root/'hardware-auto-decay-inspection.json').read_text()) if r['permutation']=='p011')
align=json.loads((root/'hardware-capture-alignment.json').read_text())
delay=float(np.mean([r['cv_lag_samples'] for r in align if r['permutation'] in ('p000','p009','p018')]))
rows=[]
for pid in ('p000','p009','p018','p021','p082'):
 m=next(r for r in meta if r['permutation_id']==pid)
 sr,y=read_signal(data/f'calibration_signals/audio_out/{pid}/burst_1000Hz_1sec_{pid}.wav')
 _,cv=read_signal(data/f'calibration_signals/cv/{pid}/burst_1000Hz_1sec_{pid}.wav')
 _,x=read_signal(data/'calibration_signals/audio_in/burst_1000Hz_1sec.wav')
 t=np.arange(len(y))/sr;ix=np.flatnonzero((t>=.8)&(t<1.1));tt=t[ix]
 basis=np.column_stack([np.ones(len(tt))]+[fun(2*np.pi*h*1000*tt) for h in range(1,21) for fun in (np.sin,np.cos)])
 def spectrum(signal):
  coef=np.linalg.lstsq(basis,signal,rcond=None)[0];amplitudes=np.hypot(coef[1::2],coef[2::2])
  residual=signal-basis@coef
  return dict(thd_percent=float(100*np.linalg.norm(amplitudes[1:])/amplitudes[0]),residual_noise_db_relative=float(20*np.log10(np.std(residual)/(amplitudes[0]/np.sqrt(2)))),harmonics_dbc=(20*np.log10(np.maximum(amplitudes,1e-30)/amplitudes[0])).tolist(),fundamental_peak=float(amplitudes[0]))
 shifted=np.interp(np.arange(len(y))+delay,np.arange(len(cv)),cv)
 carrier=np.column_stack((np.sin(2*np.pi*1000*t),np.cos(2*np.pi*1000*t)))
 coef=np.linalg.lstsq(carrier[ix]*10**(shifted[ix,None]/20),y[ix],rcond=None)[0]
 measured_cv_audio=(carrier@coef)*10**(shifted/20)
 isauto=m['release_mode']!='single'
 cf=auto['effective_fast_uf']*1e-6 if isauto else next(r['effective_capacitance_f'] for r in frozen['release_capacitors'] if r['nominal_release']==m['release_time_nom_sec'])
 cs=auto['effective_slow_uf']*1e-6 if isauto else 0
 count=round(sr*1.11)
 pred,res=simulate_stereo(np.column_stack((x[:count],x[:count])),sr,m['R_attack_ohms'],m['R_fast_ohms'],cf,m['R_slow_ohms'] or 1.,cs,source_table(m['ratio']),10**(frozen['input_calibration_db']/20),frozen['sidechain_db_per_v'],control_tau=frozen['control_filter_tau_s'])
 modeled_audio=x[:count]*10**(-pred*frozen['audio_vca_scale']/20)
 row=dict(permutation=pid,ratio=m['ratio'],input=spectrum(x[ix]),hardware=spectrum(y[ix]),measured_cv_reconstruction=spectrum(measured_cv_audio[ix]),circuit_model=spectrum(modeled_audio[ix]))
 rows.append(row);print(pid,{k:round(row[k]['thd_percent'],6) for k in ('input','hardware','measured_cv_reconstruction','circuit_model')},flush=True)
(root/'hardware-audio-distortion-inspection.json').write_text(json.dumps(dict(method='Harmonic least squares, 1 kHz steady burst 0.8–1.1 s, harmonics 2–20. Measured CV is independently captured; residual includes conversion and audio-path effects. No model fitting.',rows=rows),indent=2))
