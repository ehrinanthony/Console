from filter_reference import *
from pathlib import Path
from fir_resampling import kernels
from scipy.io import wavfile
from scipy.signal import freqz
import json
root=Path(__file__).parent
lines=(root.parent/'tests/internal-filter-files.tsv').read_text().splitlines();assert len(lines)==36
rows=[]
for line in lines:
 setting,path=line.split('\t');sr,model,hp,lp=map(int,setting.split(','));rate,y=wavfile.read(path);assert rate==sr
 factor=2**max(0,min(3,int(np.ceil(np.log2(176400/sr)-1e-9))));dsr=sr*factor
 bins=np.unique(np.rint(np.geomspace(20,20000,800)*len(y)/sr).astype(int));f=bins*sr/len(y)
 h=np.fft.rfft(y[:,0])[bins]/.25*np.exp(2j*np.pi*f*.1)
 target=np.ones(len(f),dtype=complex);analog=target.copy();fir=target.copy()
 for stage,kernel in enumerate(kernels()[:int(np.log2(factor))]):
  _,v=freqz(kernel,worN=f,fs=sr*2**(stage+1));fir*=abs(v)**2
 for enabled,high,freq in ((hp>20,True,hp),(lp<20000,False,lp)):
  if enabled:
   c=(highpass if high else lowpass)(model,nominal_resistance(model,high,freq));analog*=c.solve(f,'out')
   scale=(np.pi*freq/dsr)/np.tan(np.pi*freq/dsr)
   c.parts=[(n,a,b,g,cap*scale) for n,a,b,g,cap in c.parts]
   target*=c.solve(dsr/np.pi*np.tan(np.pi*f/dsr),'out')
 target*=fir
 error=20*np.log10(abs(h/target));phase=np.angle(h/target)*180/np.pi
 passband=abs(analog)>.707
 row=dict(setting=setting,internal_factor=factor,implementation_max_db=float(abs(error).max()),implementation_max_phase_degrees=float(abs(phase).max()),full_path_analog_max_db=float(abs(20*np.log10(abs(h/analog))).max()),analog_passband_max_db=float(abs(20*np.log10(abs(h[passband]/analog[passband]))).max()) if passband.any() else None)
 print(row,flush=True);rows.append(row)
 assert np.isfinite(y).all() and row['implementation_max_db']<.003 and row['implementation_max_phase_degrees']<.03,row
(root/'internal-filter-validation.json').write_text(json.dumps(rows,indent=2))
