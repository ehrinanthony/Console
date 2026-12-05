"""Exploratory alternative discretization; never edits production DSP.

Map each continuous pole/zero with exp(s/fs), normalize at 1 Hz, then compare
against the complete original analog networks. This is a numerical study,
not a new circuit or a fit to hardware examples.
"""
from circuit_reference import *
from circuit_state_space import discretize
from e_series_reference import e_pair
from scipy.signal import freqz_zpk
import json
root=Path(__file__).parent
cal=json.loads((root/'e-calibration.json').read_text());pc=json.loads((root/'pink-calibration.json').read_text())
def trim(b,h,o):return next(v['trim_ohms'] for v in cal if v['black']==b and v['high']==h and v['outer']==o)
def pot(f,lo,hi,total):return np.clip(total*(hi/f-1)/(hi/lo-1),0,total)
def qpot(p):return (1-10**(-1.3*p))/(1-10**(-1.3))
def circuits(s):
 model=s[12];total=47000 if model==2 else 50000
 lr,mr,hr,fr=[pot(s[p],lo,hi,total) for p,lo,hi in ((0,30,450),(3,200,2500),(6,600,7000),(9,1500,16000))]
 qm,qh=qpot(s[5]),qpot(s[8])
 if model==2:return [pink_lf(-s[1],lr),pink_mid(s[4],mr,qm,False,bool(s[13]),trim=pc['LMF']),pink_mid(s[7],hr,qh,True,bool(s[14]),trim=pc['HMF']),pink_hf(-s[10],fr)]
 return [e_pair(bool(model),False,s[1],s[4],lr,mr,qm,bool(s[13]),trim(bool(model),False,True),trim(bool(model),False,False)),e_pair(bool(model),True,s[10],s[7],fr,hr,qh,bool(s[14]),trim(bool(model),True,True),trim(bool(model),True,False))]
def mpz(c,fs,f,infinite_zero=0.):
 a,b,cc,d=discretize(c,fs)
 p=np.linalg.eigvals(a);z=np.linalg.eigvals(a-np.outer(b,cc)/d)
 # Invert the trapezoidal map to recover continuous roots of this network.
 p=np.exp(2*(p-1)/(p+1))
 mapped=[]
 for zero in z:
  if abs(zero+1)<1e-8:mapped.append(infinite_zero)
  else:
   exponent=2*(zero-1)/(zero+1)
   mapped.append(np.exp(complex(np.clip(exponent.real,-700,50),exponent.imag)))
 z=np.asarray(mapped)
 _,h=freqz_zpk(z,p,1,worN=np.r_[.0001,f],fs=fs)
 ratio=c.solve(np.array([.0001]),'out')[0]/h[0]
 gain=abs(ratio)*(-1 if ratio.real<0 else 1)
 return h[1:]*gain
if __name__=='__main__':
 cases=json.loads((root/'final-stress-settings.json').read_text());f=np.geomspace(20,20000,400);rows=[]
 for ci,case in enumerate(cases):
  nets=circuits(case['settings']);analog=np.prod([c.solve(f,'out') for c in nets],axis=0)
  for fs in (88200,176400,352800):
   for infzero in (0.,-1.):
    h=np.prod([mpz(c,fs,f,infzero) for c in nets],axis=0)
    row=dict(case=ci,model=case['settings'][12],rate=fs,infinite_zero=infzero,max_magnitude_db=float(abs(20*np.log10(abs(h/analog))).max()),max_phase_degrees=float(abs(np.angle(h/analog)*180/np.pi).max()))
    assert np.isfinite(h).all(),row
    rows.append(row)
 (root/'matched-pole-inspection.json').write_text(json.dumps(rows,indent=2))
 for fs in (88200,176400,352800):
  for iz in (0.,-1.):
   r=[x for x in rows if x['rate']==fs and x['infinite_zero']==iz];print(fs,iz,'max dB',max(x['max_magnitude_db'] for x in r),'max phase',max(x['max_phase_degrees'] for x in r),flush=True)
