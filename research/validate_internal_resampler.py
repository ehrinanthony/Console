from fir_resampling import *
from scipy.io import wavfile
lines=(root.parent/'tests/internal-resampler-files.tsv').read_text().splitlines();assert len(lines)==8
rows=[]
for line in lines:
 setting,path=line.split('\t');sr,quality,pdc=map(int,setting.split(','));rate,y=wavfile.read(path);assert rate==sr
 bins=np.unique(np.rint(np.geomspace(20,20000,1000)*len(y)/sr).astype(int));f=bins*sr/len(y)
 h=np.fft.rfft(y[:,0])[bins]/.25*np.exp(2j*np.pi*f*.1)
 err=float(abs(20*np.log10(abs(h))).max());phase=float(abs(np.angle(h)*180/np.pi).max());delay=int(np.argmax(abs(y[:,0])))-round(sr*.1)
 row=dict(sample_rate=sr,quality=quality,pdc_samples=pdc,peak_delay_samples=delay,max_passband_db=err,max_phase_degrees=phase,stereo_error=float(abs(y[:,1]-.5*y[:,0]).max()))
 rows.append(row);print(row,flush=True)
 assert np.isfinite(y).all() and err<.005 and phase<.001 and delay==0 and row['stereo_error']<1e-8,row
(root/'internal-resampler-validation.json').write_text(json.dumps(rows,indent=2))
