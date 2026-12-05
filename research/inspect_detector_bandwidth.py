"""SPICE sensitivity to LF351 detector gain/bandwidth/slew limits.

Datasheet-envelope model, not a manufacturer transistor/macromodel. Adds the
20k/10k summing-node conductance omitted by the ideal virtual-ground reduction.
No production parameters are fitted to this experiment.
"""
from validate_stereo_detector_spice import *
root=Path(__file__).parent
cal=json.loads((root/'hardware-revision-calibration.json').read_text())
def experiment(ratio,gbw):
 net=stereo_net(ratio,0,0,1000,1,0)
 net=net.replace(str(VCA_DB_PER_V*np.log(10)/20),str(cal['sidechain_db_per_v']*np.log(10)/20))
 net=net.replace(str(33000/47000/20000),str(10**(cal['input_calibration_db']/20)*33000/47000/20000))
 net=net.replace('1.6meg','1.8meg').replace('Rcv cvsource cv 93.97','Rcv cvsource cv '+str(cal['control_filter_tau_s']/1e-7))
 net=net.replace('Ctiming timing 0 .47u','Ctiming timing 0 '+str(cal['release_capacitors'][0]['effective_capacitance_f']))
 net=net.replace('.tran 0.00001 0.15 0 0.000002','.tran 0.000001 0.15 0 0.0000002')
 if gbw:
  for ch in ('l','r'):
   gm=2*np.pi*gbw*1e-9
   replacement=f'''Rsumming{ch} n{ch} 0 {1/(1/20000+1/10000)}
Bamp{ch} core{ch} 0 I=max(-.013,min(.013,(V(core{ch})>16.5?max(0,{gm}*V(n{ch})):(V(core{ch})<(-16.5)?min(0,{gm}*V(n{ch})):{gm}*V(n{ch})))))
Camp{ch} core{ch} 0 1n
Ramp{ch} core{ch} 0 {100000/gm}
Eamp{ch} out{ch} 0 core{ch} 0 1'''
   net=net.replace(f'Eamp{ch} out{ch} 0 0 n{ch} 1e7',replacement)
 return net
if __name__=='__main__':
 s=Spice();rows=[];sr=352800;tt=np.arange(round(.15*sr))/sr;carrier=np.sin(2*np.pi*1000*(tt-.002));ix=(tt>.1)&(tt<.14)
 basis=np.column_stack([fun(2*np.pi*h*1000*tt[ix]) for h in range(1,16) for fun in (np.sin,np.cos)])
 for ratio in (2,4,10):
  baseline=None
  for gbw in (0,4e6,2.5e6):
   net=experiment(ratio,gbw);t,cv=run(s,net);gr=-np.interp(tt,t,cv)*cal['sidechain_db_per_v']*cal['audio_vca_scale']
   if baseline is None:baseline=gr
   signal=carrier*10**(-gr/20);coef=np.linalg.lstsq(basis,signal[ix],rcond=None)[0];amps=np.hypot(coef[::2],coef[1::2])
   row=dict(ratio=ratio,gbw_hz=gbw,steady_reduction_db=float(gr[ix].mean()),steady_ripple_peak_to_peak_db=float(np.ptp(gr[ix])),thd_percent=float(100*np.linalg.norm(amps[1:])/amps[0]),gain_change_rmse_db=float(np.sqrt(np.mean((gr[ix]-baseline[ix])**2))),gain_change_max_db=float(abs(gr-baseline).max()))
   rows.append(row);print(row,flush=True)
   (root/'detector-bandwidth-sensitivity.json').write_text(json.dumps(rows,indent=2))
