"""Exploratory LF351 sensitivity against reserved onset data, without fitting."""
import inspect_detector_bandwidth as band
from compare_hardware_dynamics import *
band.cal=json.loads((root/'hardware-fir-calibration.json').read_text())
delay=3.42293145362904;s=band.Spice();rows=[]
for pid in ('p029','p050','p071'):
 m=next(v for v in meta if v['permutation_id']==pid)
 sr,cv=read_signal(data/f'calibration_signals/cv/{pid}/burst_1000Hz_1sec_{pid}.wav')
 times=np.arange(len(cv))/sr;ix=(times>=.2)&(times<.208)
 measured=np.median(cv[:round(sr*.1)])-cv[ix]
 cf=next(v['effective_capacitance_f'] for v in band.cal['release_capacitors'] if v['nominal_release']==m['release_time_nom_sec'])
 for gbw in (0,4e6,2.5e6):
  net=band.experiment(int(m['ratio']),gbw)
  net=net.replace('0.15 0 0.0000002','0.015 0 0.0000002')
  net=net.replace('time<.002?0:sin','time<.002?0:.5*sin').replace('time<.002?0:1*sin','time<.002?0:.5*sin')
  net=net.replace('Rattack link timing 820.0','Rattack link timing '+str(m['R_attack_ohms']))
  net=net.replace('Rrelease timing 0 180000.0','Rrelease timing 0 '+str(m['R_fast_ohms']))
  net=net.replace('Ctiming timing 0 '+str(band.cal['release_capacitors'][0]['effective_capacitance_f']),'Ctiming timing 0 '+str(cf))
  t,v=band.run(s,net);gr=-v*band.cal['sidechain_db_per_v']*band.cal['audio_vca_scale'];gr-=np.median(gr[t<.001])
  predicted=np.interp(times[ix]-.198-delay/sr,t,gr)
  error=predicted-measured
  row=dict(permutation=pid,gbw_hz=gbw,rmse_first_8ms_db=float(np.sqrt(np.mean(error**2))),max_first_8ms_db=float(abs(error).max()))
  rows.append(row);print(row,flush=True)
  (root/'detector-onset-sensitivity.json').write_text(json.dumps(rows,indent=2))
