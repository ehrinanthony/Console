"""Estimate two-pole release time constants from the held charge decay."""
from compare_hardware_dynamics import *
from scipy.optimize import least_squares

rows=[]
for pid in ('p002','p011','p020','p008','p017','p026'):
    sr,cv=read_signal(data/f'calibration_signals/cv/{pid}/burst_1000Hz_1sec_{pid}.wav')
    y=float(np.median(cv[:int(sr*.1)]))-cv
    ix=np.arange(round(1.22*sr),round(20*sr),441)
    t=ix/sr-1.2;y=y[ix]
    def residual(v):
        a,b,cf,cs,offset=v
        cf*=1e-6;cs*=1e-6
        mat=np.array([[-(1/91000+1/3300000)/cf,-1/(3300000*cf)],[-1/(3300000*cs),-(1/750000+1/3300000)/cs]])
        rates=np.sort(np.linalg.eigvals(mat).real)
        return a*np.exp(rates[0]*t)+b*np.exp(rates[1]*t)+offset-y
    fit=least_squares(residual,[8,3,.47,6.8,0],bounds=([0,0,.2,3,-.05],[20,20,1,15,.05]),xtol=1e-11,ftol=1e-11,gtol=1e-11)
    row=dict(permutation=pid,fast_amplitude=fit.x[0],slow_amplitude=fit.x[1],effective_fast_uf=fit.x[2],effective_slow_uf=fit.x[3],offset_db=fit.x[4],rmse_db=float(np.sqrt(np.mean(fit.fun**2))))
    rows.append(row);print(row)
(root/'hardware-auto-decay-inspection.json').write_text(json.dumps(rows,indent=2))
