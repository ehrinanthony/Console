"""Check native SOS and matrix fallback against independent continuous netlists."""
from circuit_reference import *
from e_series_reference import e_pair
from scipy.signal import sosfreqz
from copy import deepcopy
import json
root=Path(__file__).parent
cal=json.loads((root/'e-calibration.json').read_text());pc=json.loads((root/'pink-calibration.json').read_text())
cases=json.loads((root/'final-stress-settings.json').read_text())
lines=(root.parent/'tests/final-stress-coefficients.tsv').read_text().splitlines()
assert len(lines)==len(cases)==240,'Incomplete render'
def trim(b,h,o):return next(v['trim_ohms'] for v in cal if v['black']==b and v['high']==h and v['outer']==o)
def pot(f,lo,hi,total):return np.clip(total*(hi/f-1)/(hi/lo-1),0,total)
def qpot(p):return (1-10**(-1.3*p))/(1-10**(-1.3))
rows=[]
for line in lines:
 values=np.array(list(map(float,line.split('\t'))));ci,sr,active,stages=values[:4];ci=int(ci)-1
 s=[round(v,2 if p in (0,3,6,9) else 3) for p,v in enumerate(cases[ci]['settings'])]
 model=s[12];total=47000 if model==2 else 50000
 assert sr==cases[ci]['sr'] and len(values)==244
 f=np.geomspace(20,20000,400);warped=sr/np.pi*np.tan(np.pi*f/sr)
 memory=values[44:];z=np.exp(2j*np.pi*f/sr)
 matrix=np.ones(len(f),complex);radii=[]
 for bank in range(4 if model==2 else 2):
  pad=4 if model==2 else 8;offset=bank*(30 if model==2 else 100)
  m=memory[offset:];rank=int(m[25 if model==2 else 81])
  a=m[:pad*pad].reshape(pad,pad)[:rank,:rank]
  b=m[pad*pad:pad*pad+rank];c=m[pad*pad+pad:pad*pad+pad+rank];d=m[pad*pad+2*pad]
  matrix*=d+np.einsum('i,fi->f',c,np.linalg.solve(z[:,None,None]*np.eye(rank)-a,np.broadcast_to(b,(len(f),rank))[...,None])[...,0])
  radii.extend(abs(np.linalg.eigvals(a)))
 if active:
  coeff=values[4:4+int(stages)*5].reshape(-1,5)
  sos=np.column_stack((coeff[:,:3],np.ones(int(stages)),coeff[:,3:]))
  _,h=sosfreqz(sos,worN=f,fs=sr)
  radii.extend(abs(np.roots(section[3:])).max() for section in sos)
 else:h=matrix
 lr,mr,hr,fr=[pot(s[p],lo,hi,total) for p,lo,hi in ((0,30,450),(3,200,2500),(6,600,7000),(9,1500,16000))]
 qm,qh=qpot(s[5]),qpot(s[8])
 if model==2:
  circuits=[pink_lf(-s[1],lr),pink_mid(s[4],mr,qm,False,bool(s[13]),trim=pc['LMF']),pink_mid(s[7],hr,qh,True,bool(s[14]),trim=pc['HMF']),pink_hf(-s[10],fr)]
 else:
  circuits=[e_pair(bool(model),False,s[1],s[4],lr,mr,qm,bool(s[13]),trim(bool(model),False,True),trim(bool(model),False,False)),e_pair(bool(model),True,s[10],s[7],fr,hr,qh,bool(s[14]),trim(bool(model),True,True),trim(bool(model),True,False))]
 analog=np.prod([c.solve(f,'out') for c in circuits],axis=0);converted=[]
 for index,circuit in enumerate(circuits):
  c=deepcopy(circuit);parts=[]
  for name,a,b,g,cap in c.parts:
   if model<2:anchor=((s[0] if index==0 else s[9]) if name.startswith('e') else (s[3] if index==0 else s[6]) if name.startswith('m') else 0)
   else:anchor=(s[0],s[3]/(3 if s[13] else 1),s[6]*(3 if s[14] else 1),s[9])[index]
   w=np.pi*min(anchor,sr*.45)/sr;factor=w/np.tan(w) if anchor else 1
   parts.append((name,a,b,g,cap*factor))
  c.parts=parts;converted.append(c.solve(warped,'out'))
 ref=np.prod(converted,axis=0)
 err=float(abs(20*np.log10(abs(h/ref))).max());phase=float(abs(np.angle(h/ref)*180/np.pi).max())
 row=dict(case=ci,sr=sr,model=model,fallback=not bool(active),max_error_db=err,max_phase_degrees=phase,max_pole_radius=float(max(radii)),matrix_error_db=float(abs(20*np.log10(abs(matrix/ref))).max()),analog_error_db=float(abs(20*np.log10(abs(h/analog))).max()),analog_phase_max_degrees=float(abs(np.angle(h/analog)*180/np.pi).max()))
 rows.append(row)
 assert np.isfinite(h).all() and err<.002 and phase<.02 and row['max_pole_radius']<1,row
(root/'final-stress-validation.json').write_text(json.dumps(rows,indent=2))
print('PASS',len(rows),'cases; fallback',sum(r['fallback'] for r in rows),'maximum implementation error',max(r['max_error_db'] for r in rows))
