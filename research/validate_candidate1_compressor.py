from compressor_stereo import simulate_stereo
from compressor_diodes import source_table,np
from pathlib import Path
from scipy.io import wavfile
import json
root=Path(__file__).parent
cal=json.loads((root/'hardware-revision-calibration.json').read_text())
auto=next(x for x in json.loads((root/'hardware-auto-decay-inspection.json').read_text()) if x['permutation']=='p011')
lines=(root.parent/'tests/candidate1-compressor-files.tsv').read_text().splitlines();assert len(lines)==6
rows=[]
for line in lines:
 setting,path=line.split('\t');ratio,attack,release,name=setting.split(',');ratio,attack,release=map(int,(ratio,attack,release))
 sr,y=wavfile.read(path);insr,x=wavfile.read(root.parent/f'tests/runtime/stereo-{name}.wav');assert insr==sr==176400
 signal=np.zeros((len(y),2));signal[:len(x)]=x
 cf=auto['effective_fast_uf']*1e-6 if release==4 else cal['release_capacitors'][release]['effective_capacitance_f']
 cs=auto['effective_slow_uf']*1e-6 if release==4 else 0.
 pred,res=simulate_stereo(signal,sr,[820,2700,8200,27000,82000,270000][attack],[180000,270000,560000,1200000,91000][release],cf,750000,cs,source_table([2,4,10][ratio]),10**((2.1481263990185937+5.9)/20),20*832/(909+832+400),oversample=1,control_tau=100e-9/(1/100+4/(909+832)))
 pred*=cal['audio_vca_scale'];expected=signal*10**(-pred[:,None]/20)
 error=y-expected;mask=abs(expected[:,0])>.001
 gain_error=20*np.log10(abs(y[mask,0]/expected[mask,0]))
 row=dict(setting=setting,max_audio_error=float(abs(error).max()),max_gain_error_db=float(abs(gain_error).max()),gain_rmse_db=float(np.sqrt(np.mean(gain_error**2))))
 print(row,flush=True);rows.append(row)
 assert np.isfinite(y).all() and row['max_audio_error']<.00001 and row['max_gain_error_db']<.001
(root/'candidate1-compressor-validation.json').write_text(json.dumps(rows,indent=2))
