"""Independent full-path analysis of 240 native correction coefficient sets."""
from inspect_weighted_fir_correction import transfer,circuits,root,np
from scipy.signal import freqz,sosfreqz
from fir_resampling import kernels
import json
cases=json.loads((root/'final-stress-settings.json').read_text())
lines=(root.parent/'tests/correction-stress-coefficients.tsv').read_text().splitlines()
assert len(lines)==len(cases)==240,'Incomplete native sweep'
fs=44100.;grid=np.linspace(0,fs/2,513);cutoff=min(20000.,fs*.45)
evaluated=np.maximum(.0001,np.minimum(grid,cutoff));weights=np.where(grid<=cutoff,1.,.03)
a=np.exp(-2j*np.pi*grid[:,None]/fs*np.arange(49))
inv=np.linalg.pinv(np.vstack((a.real*weights[:,None],a.imag*weights[:,None],np.eye(49)*.002)))
verify=np.geomspace(20,20000,500);rows=[]
for line in lines:
 v=np.array(list(map(float,line.split('\t'))));ci=int(v[0])-1;rate=v[2];assert len(v)==101 and rate==v[1]
 s=[round(x,2 if p in (0,3,6,9) else 3) for p,x in enumerate(cases[ci]['settings'])]
 nets=circuits(s);ag,dg=transfer(nets,s,evaluated,rate);av,dv=transfer(nets,s,verify,rate)
 ratio=ag/dg-1;ratio[0]=0;blend=np.clip((fs/2-grid)/(fs/2-cutoff),0,1);blend=blend**2*(3-2*blend)
 target=ratio*blend*np.exp(-2j*np.pi*grid/fs*24)
 h=inv@np.r_[target.real*weights,target.imag*weights,np.zeros(49)];h[24]+=1
 native=v[12:61];identity=np.zeros(49);identity[24]=1
 fallback=bool(np.max(abs(native-identity))<1e-14)
 coefficient_error=float(np.max(abs(native-h)))
 _,correction=freqz(native,worN=verify,fs=fs);correction*=np.exp(2j*np.pi*verify/fs*24)
 native_core=dv;core_error=None;core_phase=None
 if v[4]:
  n=int(v[5]);co=v[61:61+5*n].reshape(n,5)
  sos=np.column_stack((co[:,:3],np.ones(n),co[:,3:]))
  _,native_core=sosfreqz(sos,worN=verify,fs=rate)
  for stage,kernel in enumerate(kernels()[:int(np.log2(rate/fs))]):
   native_core*=abs(freqz(kernel,worN=verify,fs=fs*2**(stage+1))[1])**2
  core_error=float(abs(20*np.log10(abs(native_core/dv))).max())
  core_phase=float(abs(np.angle(native_core/dv)*180/np.pi).max())
  assert core_error<.0001 and core_phase<.001,(ci,core_error,core_phase)
 e=correction*native_core/av
 row=dict(case=ci,model=s[12],rate=rate,identity_fallback=fallback,coefficient_error=coefficient_error,
          coefficient_l1=float(abs(native).sum()),baseline_db=float(abs(20*np.log10(abs(dv/av))).max()),
          analog_db=float(abs(20*np.log10(abs(e))).max()),phase_degrees=float(abs(np.angle(e)*180/np.pi).max()),
          core_implementation_db=core_error,core_implementation_phase_degrees=core_phase)
 assert np.isfinite(native).all() and abs(native).sum()<2.0000001,row
 assert fallback or coefficient_error<1e-5,row
 rows.append(row)
 if ci%30==29:print('Checked',ci+1,flush=True)
(root/'correction-stress-validation.json').write_text(json.dumps(rows,indent=2))
for rate in sorted(set(r['rate'] for r in rows)):
 r=[x for x in rows if x['rate']==rate]
 print(rate,'magnitude',max(x['analog_db'] for x in r),'phase',max(x['phase_degrees'] for x in r),'fallbacks',sum(x['identity_fallback'] for x in r))
