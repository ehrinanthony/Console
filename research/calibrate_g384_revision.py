"""Recalibrate only shared level constants using verified G384 VCA circuitry.

Retains previously selected training set. No music or held-out bursts fitted.
"""
from compare_hardware_dynamics import *
from compressor_stereo import simulate_stereo
from scipy.optimize import least_squares
frozen=json.loads((root/'hardware-calibration.json').read_text())
vca=750/(15000+750)/.0061
tau=1/(1/15000+1/750)*680e-12
curves=[]
for pid in ('p000','p009','p018'):
    m=next(r for r in meta if r['permutation_id']==pid)
    sr,x=read_signal(data/'calibration_signals/audio_in/ramp_1000Hz.wav')
    _,cv=read_signal(data/f'calibration_signals/cv/{pid}/ramp_1000Hz_{pid}.wav')
    measured=np.median(cv[:round(sr*.1)])-cv
    cf=frozen['release_capacitors'][0]['effective_capacitance_f']
    pred,res=simulate_stereo(np.column_stack((x,x)),sr,m['R_attack_ohms'],m['R_fast_ohms'],cf,1,0,source_table(m['ratio']),10**(frozen['input_calibration_db']/20),vca,control_tau=tau)
    db=-48+1.6*np.arange(len(pred))/sr
    curves.append((db[::441],pred[::441],measured[::441]));print(pid,'simulated',flush=True)
def residual(v):
    return np.concatenate([(np.interp(db+v[0],db,p)*v[1]-y)[(db>-40)&(db<-1)] for db,p,y in curves])
fit=least_squares(residual,[0,1],bounds=([-3,.9],[3,1.1]),xtol=1e-12,ftol=1e-12,gtol=1e-12)
result=dict(frozen)
result.update(input_calibration_db=frozen['input_calibration_db']+float(fit.x[0]),audio_vca_scale=float(fit.x[1]),sidechain_db_per_v=vca,control_filter_tau_s=tau,stereo_detector='Two Shockley diode branches with 6.8uF / 10k sidechain coupling',training_static_rmse_db=float(np.sqrt(np.mean(fit.fun**2))),revision='G384 T82345.71/.73; DBX2151 6.1mV/dB and 15k/750R divider, 680pF coupling')
(root/'hardware-revision-calibration.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
