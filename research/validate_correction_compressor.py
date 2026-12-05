from fir_resampling import *
from compressor_stereo import simulate_stereo
from compressor_diodes import source_table
from scipy.signal import upfirdn
from scipy.io import wavfile
cal=json.loads((root/'hardware-fir-calibration.json').read_text())
auto=next(v for v in json.loads((root/'hardware-auto-decay-inspection.json').read_text()) if v['permutation']=='p011')
threshold=next(v['threshold_dB'] for v in json.loads((root/'hardware-data/metadata/metadata_permutation.json').read_text()) if v['permutation_id']=='p009')
calzero=cal['input_calibration_db']-(-18-threshold)
lines=(root.parent/'tests/correction-end-to-end-compressor-files.tsv').read_text().splitlines();assert len(lines)==6
rows=[];hs=kernels()
for line in lines:
 setting,path=line.split('\t');ratio,attack,release,name=setting.split(',');ratio,attack,release=map(int,(ratio,attack,release))
 sr,y=wavfile.read(path);insr,x=wavfile.read(root.parent/f'tests/runtime/stereo-{name}-48000.wav');assert sr==insr==48000
 signal=np.zeros((len(y),2));signal[:len(x)]=x
 for h in hs:signal=upfirdn(2*h,signal,up=2,axis=0)
 cf=auto['effective_fast_uf']*1e-6 if release==4 else cal['release_capacitors'][release]['effective_capacitance_f'];cs=auto['effective_slow_uf']*1e-6 if release==4 else 0
 pred,res=simulate_stereo(signal,sr*8,[820,2700,8200,27000,82000,270000][attack],[180000,270000,560000,1200000,91000][release],cf,750000,cs,source_table([2,4,10][ratio]),10**((calzero+5.9)/20),20*832/(909+832+400),oversample=1,control_tau=100e-9/(1/100+4/(909+832)))
 expected=signal*10**(-pred[:,None]*cal['audio_vca_scale']/20)
 for h in hs[::-1]:expected=upfirdn(h,expected,down=2,axis=0)
 expected=expected[84:84+len(y)]
 error=y-expected;mask=abs(expected[:,0])>.001
 gain_error=20*np.log10(abs(y[mask,0]/expected[mask,0]))
 row=dict(setting=setting,max_audio_error=float(abs(error).max()),max_gain_error_db=float(abs(gain_error).max()),gain_rmse_db=float(np.sqrt(np.mean(gain_error**2))),solver_residual=res)
 rows.append(row);print(row,flush=True)
 assert np.isfinite(y).all() and row['max_audio_error']<1e-6 and row['max_gain_error_db']<.001,row
(root/'correction-end-to-end-compressor-validation.json').write_text(json.dumps(rows,indent=2))
