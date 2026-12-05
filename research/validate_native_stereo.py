"""Native solver vs independently implemented Python at identical sample rate."""
from compressor_stereo import simulate_stereo
from compressor_diodes import source_table,np
from pathlib import Path
from scipy.io import wavfile
import json
root=Path(__file__).parent
cal=json.loads((root/'hardware-revision-calibration.json').read_text())
auto=next(x for x in json.loads((root/'hardware-auto-decay-inspection.json').read_text()) if x['permutation']=='p011')
rows=[]
for line in (root.parent/'tests/stereo-circuit-files.tsv').read_text().splitlines():
 setting,path=line.split('\t');revision,ratio,attack,release,name=setting.split(',')
 revision,ratio,attack,release=map(int,(revision,ratio,attack,release))
 sr,y=wavfile.read(path);insr,x=wavfile.read(root.parent/f'tests/runtime/stereo-{name}.wav');assert insr==sr==176400
 signal=np.zeros((len(y),2));signal[:len(x)]=x
 cf=auto['effective_fast_uf']*1e-6 if release==4 else cal['release_capacitors'][release]['effective_capacitance_f']
 cs=auto['effective_slow_uf']*1e-6 if release==4 else 0.
 vca=20*832/(909+832+400) if revision else cal['sidechain_db_per_v']
 tau=100e-9/(1/100+4/(909+832)) if revision else cal['control_filter_tau_s']
 pred,res=simulate_stereo(signal,sr,[820,2700,8200,27000,82000,270000][attack],[180000,270000,560000,1200000,91000][release],cf,750000,cs,source_table([2,4,10][ratio]),10**(round(cal['input_calibration_db'],4)/20),vca,oversample=1,control_tau=tau)
 pred*=cal['audio_vca_scale'];err=y[:,1]*40-pred
 audio=signal[:,0]*10**(-pred/20)
 row=dict(setting=setting,rmse_db=float(np.sqrt(np.mean(err**2))),max_db=float(abs(err).max()),audio_max_error=float(abs(y[:,0]-audio).max()),solver_residual=res)
 print(row,flush=True);rows.append(row)
 assert np.isfinite(y).all() and row['max_db']<.0001 and row['audio_max_error']<.00001
(root/'native-stereo-validation.json').write_text(json.dumps(rows,indent=2))
