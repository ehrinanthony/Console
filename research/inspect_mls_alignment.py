"""Measure residual audio-path delay using only sub-threshold hardware MLS.

This is independent of the compressor model and complements CV-to-audio timing.
Frequency-dependent analog phase prevents interpreting it as an exact pure delay.
"""
from compare_hardware_dynamics import *
from scipy.signal import csd,welch,coherence
from scipy.stats import linregress
sr,x=read_signal(data/'calibration_signals/audio_in/MLS_30sec.wav')
rows=[]
for file in sorted((data/'calibration_signals/audio_out').glob('*/MLS_30sec_*.wav')):
 pid=file.parent.name;rate,y=read_signal(file);assert rate==sr
 f,cross=csd(x,y,fs=sr,nperseg=8192,noverlap=4096)
 _,px=welch(x,fs=sr,nperseg=8192,noverlap=4096)
 _,coh=coherence(x,y,fs=sr,nperseg=8192,noverlap=4096)
 h=cross/px;phase=np.unwrap(np.angle(h))
 row=dict(permutation=pid)
 for lo,hi in ((500,5000),(1000,12000)):
  mask=(f>=lo)&(f<=hi)&(coh>.99)
  fit=linregress(f[mask],phase[mask]);delay=-fit.slope*sr/(2*np.pi)
  row[f'delay_{lo}_{hi}_samples']=float(delay)
  row[f'phase_fit_{lo}_{hi}_rms_degrees']=float(np.sqrt(np.mean((phase[mask]-fit.intercept-fit.slope*f[mask])**2))*180/np.pi)
 row['phase_at_1khz_rad']=float(np.interp(1000,f,phase));row['gain_1khz_db']=float(np.interp(1000,f,20*np.log10(abs(h))))
 rows.append(row);print(row,flush=True)
(root/'hardware-mls-alignment.json').write_text(json.dumps(rows,indent=2))
