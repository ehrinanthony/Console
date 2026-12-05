"""Check 8x integration against increasingly fine time grids, no refitting."""
from compare_hardware_dynamics import *
from compressor_stereo import simulate_stereo
from fir_resampling import kernels
from scipy.signal import resample_poly
frozen=json.loads((root/'hardware-fir-calibration.json').read_text());rows=[]
sr,x=read_signal(data/'calibration_signals/audio_in/burst_1000Hz_1sec.wav');x=np.column_stack((x[:round(sr*.23)],x[:round(sr*.23)]))
for pid in ('p018','p071','p078'):
 m=next(r for r in meta if r['permutation_id']==pid)
 cf=next(r['effective_capacitance_f'] for r in frozen['release_capacitors'] if r['nominal_release']==m['release_time_nom_sec'])
 for revision,vca,tau in (('G384',frozen['sidechain_db_per_v'],frozen['control_filter_tau_s']),('Console',20*832/(909+832+400),100e-9/(1/100+4/1741))):
  up=x;results={}
  for stage in range(7):
   up=resample_poly(up,2,1,axis=0,window=kernels()[min(stage,2)],padtype='constant');factor=2**(stage+1)
   if factor<8:continue
   p,res=simulate_stereo(up,sr*factor,m['R_attack_ohms'],m['R_fast_ohms'],cf,1.,0.,source_table(m['ratio']),10**(frozen['input_calibration_db']/20),vca,oversample=1,control_tau=tau)
   results[factor]=p[::factor][:len(x)]*frozen['audio_vca_scale']
  # Ignore end padding; compare the first 20 ms of compression.
  mask=(np.arange(len(x))/sr>=.2)&(np.arange(len(x))/sr<.22)
  for factor,p in results.items():
   e=(p-results[128])[mask];row=dict(permutation=pid,revision=revision,oversample=factor,max_gain_error_vs_128x_db=float(abs(e).max()),rms_gain_error_vs_128x_db=float(np.sqrt(np.mean(e**2))))
   rows.append(row);print(row,flush=True)
(root/'compressor-convergence-inspection.json').write_text(json.dumps(rows,indent=2))
