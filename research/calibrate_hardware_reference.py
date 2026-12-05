"""Fit only shared input/audio calibration and physical release capacitors.

Training: three fast-attack ramps and four 4:1 manual-release bursts. Other
attack/ratio/burst settings are held out for validation. No per-ratio fudge.
"""
from compare_hardware_dynamics import *
from scipy.optimize import least_squares

if __name__=='__main__':
    curves=[]
    for pid in ('p000','p009','p018'):
        sr,p,y,m=compare(pid,'ramp_1000Hz')
        db=-48+1.6*np.arange(len(p))/sr
        curves.append((db[::441],p[::441],y[::441]))
    def residual(v):
        return np.concatenate([(np.interp(db+v[0],db,p)*v[1]-y)[(db>-40)&(db<-1)] for db,p,y in curves])
    fit=least_squares(residual,[0,1],bounds=([-3,.9],[3,1.1]),xtol=1e-12,ftol=1e-12,gtol=1e-12)
    output=dict(source='Thompson & Heilemann 2026; 1991 SSL Logic FX G384; CC-BY-4.0',ratio_resistor_r43_ohms=1800000,input_calibration_db=cal['input_calibration_db']+float(fit.x[0]),audio_vca_scale=float(fit.x[1]),training_static_rmse_db=float(np.sqrt(np.mean(fit.fun**2))),release_capacitors=[])
    for pid in ('p009','p048','p010','p049'):
        m=next(r for r in meta if r['permutation_id']==pid)
        sr,cv=read_signal(data/f'calibration_signals/cv/{pid}/burst_1000Hz_1sec_{pid}.wav')
        baseline=float(np.median(cv[:int(sr*.1)]));y=baseline-cv;t=np.arange(len(y))/sr
        # Avoid release onset and the low-level noise floor.
        mask=(t>1.22)&(y>1)&(y<10)
        slope,intercept=np.polyfit(t[mask]-1.2,np.log(y[mask]),1)
        tau=-1/slope;rr=1/(1/m['R_fast_ohms']+1/3300000)
        residual_log=np.log(y[mask])-(intercept+slope*(t[mask]-1.2))
        output['release_capacitors'].append(dict(permutation=pid,nominal_release=m['release_time_nom_sec'],resistance_ohms=m['R_fast_ohms'],measured_tau_s=float(tau),effective_capacitance_f=float(tau/rr),nominal_capacitance_f=m['C_fast_F'],log_fit_rmse=float(np.sqrt(np.mean(residual_log**2)))))
    (root/'hardware-calibration.json').write_text(json.dumps(output,indent=2));print(json.dumps(output,indent=2))
