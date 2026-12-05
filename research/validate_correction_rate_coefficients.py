"""Cross-rate native correction/SOS transfer against independent MNA."""
from inspect_weighted_fir_correction import transfer,circuits,root,np
from scipy.signal import freqz,sosfreqz
from fir_resampling import kernels
import json
lines=(root.parent/'tests/correction-rate-coefficients.tsv').read_text().splitlines();assert len(lines)==27
rows=[]
for line in lines:
 v=np.array(list(map(float,line.split('\t'))));fs,model=v[:2];v=v[2:]
 assert len(v)==140
 transfer.__globals__['fs']=fs
 s=[200,.7,.5,1000,-.5,.68,3000,-.5,.68,8000,.7,.5,model,1,1,1]
 nets=circuits(s);rate=v[1];cutoff=min(20000.,fs*.45);grid=np.linspace(0,fs/2,513)
 evaluated=np.maximum(.0001,np.minimum(grid,cutoff));verify=np.geomspace(20,cutoff,500)
 ag,dg=transfer(nets,s,evaluated,rate);av,dv=transfer(nets,s,verify,rate)
 ratio=ag/dg-1;ratio[0]=0;blend=np.clip((fs/2-grid)/(fs/2-cutoff),0,1);blend=blend**2*(3-2*blend)
 target=ratio*blend*np.exp(-2j*np.pi*grid/fs*24);weights=np.where(grid<=cutoff,1.,.03)
 a=np.exp(-2j*np.pi*grid[:,None]/fs*np.arange(49))
 h=np.linalg.lstsq(np.vstack((a.real*weights[:,None],a.imag*weights[:,None],np.eye(49)*.002)),np.r_[target.real*weights,target.imag*weights,np.zeros(49)],rcond=None)[0];h[24]+=1
 native=v[10:59];identity=np.zeros(49);identity[24]=1;fallback=bool(np.max(abs(native-identity))<1e-14)
 ce=float(np.max(abs(native-h)))
 assert fallback or ce<1e-5,(fs,model,ce)
 _,correction=freqz(native,worN=verify,fs=fs);correction*=np.exp(2j*np.pi*verify/fs*24)
 native_core=dv;core_error=None
 if v[4]:
  n=int(v[3]);co=v[100:100+5*n].reshape(n,5);sos=np.column_stack((co[:,:3],np.ones(n),co[:,3:]))
  _,native_core=sosfreqz(sos,worN=verify,fs=rate)
  for stage,kernel in enumerate(kernels()[:int(np.log2(rate/fs))]):
   native_core*=abs(freqz(kernel,worN=verify,fs=fs*2**(stage+1))[1])**2
  core_error=float(abs(20*np.log10(abs(native_core/dv))).max())
  assert core_error<.0001,(fs,model,core_error)
 e=correction*native_core/av
 row=dict(sample_rate=fs,model=model,factor=v[0],identity_fallback=fallback,coefficient_error=ce,
          coefficient_l1=float(abs(native).sum()),baseline_db=float(abs(20*np.log10(abs(dv/av))).max()),
          analog_db=float(abs(20*np.log10(abs(e))).max()),phase_degrees=float(abs(np.angle(e)*180/np.pi).max()),core_implementation_db=core_error)
 assert np.isfinite(native).all() and abs(native).sum()<2.0000001,row
 rows.append(row);print(row,flush=True)
(root/'correction-rate-coefficient-validation.json').write_text(json.dumps(rows,indent=2))
