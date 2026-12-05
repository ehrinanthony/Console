"""Study a short base-rate correction for residual circuit discretization error.

Research only: no production edits. The correction is fitted to independent
analog equations, never physical validation recordings. It adds a fixed delay.
"""
from inspect_matched_poles import circuits,root,np
from copy import deepcopy
from scipy.signal import freqz
from fir_resampling import kernels
import json
fs=44100.;grid=np.linspace(0,fs/2,513);grid[0]=.0001
verify=np.geomspace(20,20000,1000)
fitters={}
weights=np.where(grid<=20000,1.,.03)
for taps in (17,33,49,65):
 delay=(taps-1)//2;a=np.exp(-2j*np.pi*grid[:,None]/fs*np.arange(taps))
 # Full-band projection with regularization; the desired correction fades to
 # unity outside the measured audible band to avoid unconstrained HF gain.
 fitters[taps]=np.linalg.pinv(np.vstack((a.real*weights[:,None],a.imag*weights[:,None],np.eye(taps)*.002)))
def transfer(nets,s,f,rate):
 analog=np.prod([c.solve(f,'out') for c in nets],axis=0);digital=np.ones(len(f),complex)
 for k,circuit in enumerate(nets):
  c=deepcopy(circuit);parts=[]
  for name,a,b,g,cap in c.parts:
   if s[12]<2:anchor=((s[0] if k==0 else s[9]) if name.startswith('e') else (s[3] if k==0 else s[6]) if name.startswith('m') else 0)
   else:anchor=(s[0],s[3]/(3 if s[13] else 1),s[6]*(3 if s[14] else 1),s[9])[k]
   w=np.pi*min(anchor,rate*.45)/rate;factor=w/np.tan(w) if anchor else 1
   parts.append((name,a,b,g,cap*factor))
  c.parts=parts;digital*=c.solve(rate/np.pi*np.tan(np.pi*f/rate),'out')
 for stage,h in enumerate(kernels()[:int(np.log2(rate/fs))]):
  _,v=freqz(h,worN=f,fs=fs*2**(stage+1));digital*=abs(v)**2
 return analog,digital
if __name__=='__main__':
 cases=json.loads((root/'final-stress-settings.json').read_text());rows=[]
 for ci,case in enumerate(cases):
  s=case['settings'];nets=circuits(s);rate=fs*(8 if s[12]==2 else 4)
  a,d=transfer(nets,s,grid,rate);ratio=a/d
  blend=np.clip((fs/2-grid)/(fs/2-20000),0,1);blend=blend*blend*(3-2*blend)
  ratio=1+(ratio-1)*blend
  av,dv=transfer(nets,s,verify,rate)
  for taps,inv in fitters.items():
   delay=(taps-1)//2;target=(ratio-1)*np.exp(-2j*np.pi*grid/fs*delay)
   correction=inv@np.r_[target.real*weights,target.imag*weights,np.zeros(taps)];correction[delay]+=1
   _,h=freqz(correction,worN=verify,fs=fs);h*=np.exp(2j*np.pi*verify/fs*delay)
   e=h*dv/av;row=dict(case=ci,model=s[12],taps=taps,delay_samples=delay,max_db=float(abs(20*np.log10(abs(e))).max()),max_phase_degrees=float(abs(np.angle(e)*180/np.pi).max()),coefficient_l1=float(abs(correction).sum()),dc_gain=float(correction.sum()))
   rows.append(row)
 (root/'weighted-fir-correction-inspection.json').write_text(json.dumps(rows,indent=2))
 for taps in fitters:
  r=[x for x in rows if x['taps']==taps];print(taps,'max dB',max(x['max_db'] for x in r),'max phase',max(x['max_phase_degrees'] for x in r),'max L1',max(x['coefficient_l1'] for x in r),flush=True)
