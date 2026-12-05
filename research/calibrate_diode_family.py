"""Physically bounded shared-diode sensitivity using training ramps only.

Fairchild 1978 1S44 p3-85 refers to D4 family p4-6 (PDF158/165).
Approximate visually digitized forward voltages: 10uA .36V, 100uA .46V,
1mA .565V, 10mA .685V. Coarse scan and device spread preclude exact fitting
to these points. Reject candidates differing by >40mV over 10uA..10mA.
No ratio-specific corrections, music data, or held-out bursts are used here.
"""
from compare_hardware_dynamics import *
from compressor_stereo import simulate_stereo
from scipy.optimize import least_squares
import time
cal=json.loads((root/'hardware-revision-calibration.json').read_text())
training=[]
for pid in ('p000','p009','p018'):
 m=next(r for r in meta if r['permutation_id']==pid)
 sr,x=read_signal(data/'calibration_signals/audio_in/ramp_1000Hz.wav')
 _,cv=read_signal(data/f'calibration_signals/cv/{pid}/ramp_1000Hz_{pid}.wav')
 measured=np.median(cv[:round(sr*.1)])-cv
 training.append((m,np.column_stack((x,x)),measured))
candidates=[(.045263,2.52e-9,'baseline')]
for nvt in (.040,.043,.046,.049,.052):
 for vf in (.550,.565,.580,.595):
  isat=.001/np.expm1(vf/nvt)
  errors=nvt*np.log1p(np.array([1e-5,1e-4,1e-3,1e-2])/isat)-np.array([.36,.46,.565,.685])
  if abs(errors).max()<=.04:candidates.append((nvt,isat,'D4 envelope'))
rows=[]
for nvt,isat,label in candidates:
 start=time.perf_counter();curves=[]
 for m,x,measured in training:
  pred,res=simulate_stereo(x,sr,m['R_attack_ohms'],m['R_fast_ohms'],cal['release_capacitors'][0]['effective_capacitance_f'],1,0,source_table(m['ratio'],nvt,isat),10**(cal['input_calibration_db']/20),cal['sidechain_db_per_v'],control_tau=cal['control_filter_tau_s'],nvt=nvt,isat=isat)
  db=-48+1.6*np.arange(len(pred))/sr
  curves.append((db[::441],pred[::441],measured[::441]))
 def residual(v):
  return np.concatenate([(np.interp(db+v[0],db,p)*v[1]-y)[(db>-40)&(db<-1)] for db,p,y in curves])
 fit=least_squares(residual,[0,1],bounds=([-3,.9],[3,1.1]),xtol=1e-11,ftol=1e-11,gtol=1e-11)
 row=dict(nvt=nvt,isat=isat,label=label,input_calibration_db=cal['input_calibration_db']+float(fit.x[0]),audio_vca_scale=float(fit.x[1]),training_static_rmse_db=float(np.sqrt(np.mean(fit.fun**2))),seconds=time.perf_counter()-start)
 rows.append(row);print(row,flush=True)
 (root/'diode-family-calibration-grid.json').write_text(json.dumps(dict(training_ids=['p000','p009','p018'],source='Fairchild 1978 Diode Data Book, 1S44/D4; approximate scan envelope',rows=rows),indent=2))
print('Best:',min(rows,key=lambda r:r['training_static_rmse_db']))
