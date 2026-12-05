"""Estimate CV/audio alignment from hardware recordings alone, without our DSP.

Fit the fixed 1 kHz audio gain/phase on the settled burst, then compare the
measured onset against that carrier multiplied by the measured CV trajectory.
This cannot distinguish a constant delay from frequency-dependent CV filtering.
"""
from compare_hardware_dynamics import *
from scipy.optimize import minimize_scalar

rows=[]
for pid in ('p000','p009','p018','p021','p082'):
    sr,y=read_signal(data/f'calibration_signals/audio_out/{pid}/burst_1000Hz_1sec_{pid}.wav')
    _,cv=read_signal(data/f'calibration_signals/cv/{pid}/burst_1000Hz_1sec_{pid}.wav')
    t=np.arange(len(y))/sr
    carrier=np.column_stack((np.sin(2*np.pi*1000*t),np.cos(2*np.pi*1000*t)))
    steady=(t>.8)&(t<1.1)
    coeff=np.linalg.lstsq(carrier[steady]*10**(cv[steady,None]/20),y[steady],rcond=None)[0]
    carrier=carrier@coeff
    ix=np.flatnonzero((t>.20015)&(t<.23))
    def objective(delay):
        shifted=np.interp(ix+delay,np.arange(len(cv)),cv)
        prediction=carrier[ix]*10**(shifted/20)
        return float(np.mean((prediction-y[ix])**2))
    fit=minimize_scalar(objective,bounds=(-20,20),method='bounded')
    row=dict(permutation=pid,cv_lag_samples=float(fit.x),cv_lag_ms=float(fit.x/sr*1000),audio_onset_rmse=float(np.sqrt(fit.fun)),unaligned_audio_onset_rmse=float(np.sqrt(objective(0))),fitted_carrier_amplitude=float(np.linalg.norm(coeff)),fitted_carrier_phase_rad=float(np.arctan2(coeff[1],coeff[0])))
    rows.append(row);print(row)
(root/'hardware-capture-alignment.json').write_text(json.dumps(rows,indent=2))
