"""Compare actual REAPER JSFX gain traces with the independent numerical model.

Host oversampling filters differ from scipy's polyphase filter; report the
full trace and settled portions separately, without fitting model parameters.
"""
from compressor_diodes import *
from compressor_reference import VCA_DB_PER_V
from scipy.io import wavfile
from scipy.signal import resample_poly
from pathlib import Path
import json

root=Path(__file__).parent
cal=json.loads((root/'hardware-calibration.json').read_text())
def read(path):
    sr,x=wavfile.read(path)
    return sr,x.astype(float)/(2**(x.dtype.itemsize*8-1)) if x.dtype.kind=='i' else x.astype(float)

sr,x=read(root/'hardware-data/calibration_signals/audio_in/burst_1000Hz_1sec.wav')
rows=[]
for line in (root.parent/'tests/bus-circuit-files.tsv').read_text().splitlines():
    setting,path,elapsed=line.split('\t')
    ratio_idx,attack_idx,release_idx=map(int,setting.split(','))
    actual_sr,y=read(path);assert actual_sr==sr
    signal=np.zeros(len(y));signal[:min(len(signal),8*sr)]=x[:min(len(signal),8*sr)]
    up=resample_poly(signal,2,1)
    ra=[820,2700,8200,27000,82000,270000][attack_idx]
    rf=[180000,270000,560000,1200000,91000][release_idx]
    cf=[5.75560288891459e-7,5.440466935095099e-7,5.647226774334377e-7,5.706143771751772e-7,.47e-6][release_idx]
    pred,res=simulate_diodes(up,sr*2,ra,rf,cf,750000,6.8e-6 if release_idx==4 else 0.,source_table([2,4,10][ratio_idx]),10**(8.094073626170475/20),VCA_DB_PER_V,oversample=1)
    pred=resample_poly(pred*1.0034805782298999,1,2)[:len(y)]
    native=y[:,1]*40
    error=native-pred
    t=np.arange(len(y))/sr
    settled=((t>.25)&(t<1.19))|((t>1.25)&(t<7.9))
    metrics=dict(setting=setting,full_rmse_db=float(np.sqrt(np.mean(error**2))),full_max_error_db=float(abs(error).max()),settled_rmse_db=float(np.sqrt(np.mean(error[settled]**2))),settled_max_error_db=float(abs(error[settled]).max()),solver_residual_volts=res,render_seconds=float(elapsed))
    rows.append(metrics);print(metrics,flush=True)
    assert np.isfinite(y).all() and metrics['settled_max_error_db']<.04
(root/'native-compressor-validation.json').write_text(json.dumps(rows,indent=2))
