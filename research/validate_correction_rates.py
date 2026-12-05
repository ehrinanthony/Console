from circuit_reference import *
from scipy.io import wavfile
import json
root=Path(__file__).parent
lines=(root.parent/'tests/correction-rate-files.tsv').read_text().splitlines();assert len(lines)==27
rows=[]
for line in lines:
 setting,path=line.split('\t');sr,name,factor,dsr,pdc=setting.split(',');sr=int(sr);factor=float(factor);dsr=float(dsr);pdc=float(pdc)
 target=352800 if name=='sub_master' else 176400
 expected=2**max(0,min(3,int(np.ceil(np.log2(target/sr)-1e-9))))
 assert factor==expected and dsr==sr*expected and pdc==24+{1:0,2:64,4:80,8:84}[expected],setting
 rate,y=wavfile.read(path);assert sr==rate and np.isfinite(y).all()
 bins=np.unique(np.rint(np.geomspace(20,min(20000,sr*.45),500)*len(y)/sr).astype(int));f=bins*sr/len(y)
 h=np.fft.rfft(y[:,0])[bins]/.25*np.exp(2j*np.pi*f*.1)
 error=float(abs(20*np.log10(abs(h))).max());phase=float(abs(np.angle(h)*180/np.pi).max())
 # No processing is enabled: native PDC must put the impulse at its original sample.
 assert abs(int(np.argmax(abs(y[:,0])))-round(sr*.1))==0
 assert error<.003 and phase<.001,(setting,error,phase)
 row=dict(sample_rate=sr,processor=name,internal_factor=int(factor),dsp_rate=int(dsr),latency_samples=int(pdc),passband_error_db=error,phase_error_degrees=phase)
 rows.append(row);print(row,flush=True)
(root/'correction-sample-rate-validation.json').write_text(json.dumps(rows,indent=2))
