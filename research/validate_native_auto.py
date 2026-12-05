from pathlib import Path
import sys,json,math
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root/'libs'))
import numpy as np
from scipy.io import wavfile
from scipy.linalg import expm
sr,x=wavfile.read(root.parent/'tests/renders/compressor_bypass.wav')
sr2,y=wavfile.read(root.parent/'tests/renders/compressor_auto.wav')
assert sr==sr2
if np.issubdtype(x.dtype,np.integer):x=x.astype(float)/2**(np.iinfo(x.dtype).bits-1)
if np.issubdtype(y.dtype,np.integer):y=y.astype(float)/2**(np.iinfo(y.dtype).bits-1)
C1,C2,R1,R2=.47e-6,6.8e-6,91000.,750000.;ra=.01/C1
B=np.array([[1/(ra*C1)+1/(R1*C1),1/(ra*C1)],[1/(ra*C2),1/(ra*C2)+1/(R2*C2)]])
F=expm(-B/sr);decay=np.exp(-1/(sr*np.array([R1*C1,R2*C2])))
ss=np.array([R1,R2])/(ra+R1+R2)
v=np.zeros(2);pred=np.zeros(len(x))
for i,det in enumerate(np.max(np.abs(x),axis=1)):
 over=20*math.log10(max(det,1e-12))+18
 target=0 if over<=-1.5 else over*.75 if over>=1.5 else .75*(over+1.5)**2/6
 if target>float(np.sum(v*decay)):
  v=ss*target+F@(v-ss*target)
 else:v*=decay
 pred[i]=max(0,float(v.sum()))
mask=(np.abs(x[:,0])>.01)&(np.abs(y[:,0])>1e-5)
measured=-20*np.log10(np.abs(y[mask,0]/x[mask,0]))
err=np.abs(measured-pred[mask])
result={'reference':'Independent scipy.linalg.expm RC solver driven by provisional detector, compared with rendered REAPER audio','sample_rate':sr,'mean_error_db':float(err.mean()),'max_error_db':float(err.max())}
assert err.max()<.01,result
(root/'native-auto-validation.json').write_text(json.dumps(result,indent=2))
print('PASS:',result)
