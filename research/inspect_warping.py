"""Compare bilinear rates and per-band prewarping against continuous circuits."""
from circuit_reference import *
from e_series_reference import e_pair
from copy import deepcopy
import json

root=Path(__file__).parent;cal=json.loads((root/'e-calibration.json').read_text());pc=json.loads((root/'pink-calibration.json').read_text())
def trim(b,h,o):return next(v['trim_ohms'] for v in cal if v['black']==b and v['high']==h and v['outer']==o)
def pot(f,lo,hi,total):return np.clip(total*(hi/f-1)/(hi/lo-1),0,total)
f=np.geomspace(20,20000,400);rng=np.random.default_rng(8250);rows=[]
for case in range(120):
 model=case%3;shape=bool(case//3%2);high=bool(case//6%2)
 lo,hi=(1500,16000) if high else (30,450)
 mflo,mfhi=(600,7000) if high else (200,2500)
 ef=np.exp(rng.uniform(np.log(lo),np.log(hi)));mf=np.exp(rng.uniform(np.log(mflo),np.log(mfhi)))
 eg,mg=rng.uniform(-1,1,2);q=rng.uniform()
 if case<36:ef=hi if case//12%2 else lo;eg=(-1,1)[case//6%2];mg=-eg;q=1
 total=47000 if model==2 else 50000;er=pot(ef,lo,hi,total);mr=pot(mf,mflo,mfhi,total)
 if model<2:
  c=e_pair(bool(model),high,eg,mg,er,mr,q,shape,trim(bool(model),high,True),trim(bool(model),high,False));circuits=[c]
 else:
  circuits=[pink_hf(-eg,er) if high else pink_lf(-eg,er),pink_mid(mg,mr,q,high,shape,trim=pc['HMF' if high else 'LMF'])]
 ref=np.prod([c.solve(f,'out') for c in circuits],axis=0)
 for rate in (88200,176400,352800):
  wf=rate/np.pi*np.tan(np.pi*f/rate)
  for prewarp in (False,True):
   converted=[]
   for index,c in enumerate(circuits):
    d=deepcopy(c)
    if prewarp:
     parts=[]
     for name,a,b,g,cap in d.parts:
      anchor=(ef if name.startswith('e') else mf if name.startswith('m') else 0) if model<2 else ef if index==0 else mf*(3 if high and shape else 1/3 if shape else 1)
      factor=(np.pi*anchor/rate)/np.tan(np.pi*anchor/rate) if anchor else 1
      parts.append((name,a,b,g,cap*factor))
     d.parts=parts
    converted.append(d.solve(wf,'out'))
   h=np.prod(converted,axis=0);error=20*np.log10(abs(h/ref))
   row=dict(case=case,model=model,high=high,shape=shape,rate=rate,prewarp=prewarp,max_db_error=float(abs(error).max()),rms_db_error=float(np.sqrt(np.mean(error**2))))
   rows.append(row)
(root/'warping-inspection.json').write_text(json.dumps(rows,indent=2))
for rate in (88200,176400,352800):
 for pre in (False,True):
  e=np.array([r['max_db_error'] for r in rows if r['rate']==rate and r['prewarp']==pre]);print(rate,pre,'max',e.max(),'median',np.median(e),'p95',np.percentile(e,95))
