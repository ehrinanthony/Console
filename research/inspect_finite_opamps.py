"""Sensitivity only: ideal amplifier error using a typical NE5534 envelope.

TI SLOS070D, 22 pF compensation: DC gain 100000, 10 kHz gain 2200,
unity bandwidth 10 MHz. Two poles (220 Hz, 5.103 MHz) interpolate those
typical numbers. This is NOT a validated macro-model of an SSL amplifier.
"""
from circuit_reference import *
from e_series_reference import e_pair
import json,random
root=Path(__file__).parent
cal=json.loads((root/'e-calibration.json').read_text());pc=json.loads((root/'pink-calibration.json').read_text())
def trim(b,h,o):return next(v['trim_ohms'] for v in cal if v['black']==b and v['high']==h and v['outer']==o)
def finite(circuit,f):
 nodes=circuit.nodes;n=len(nodes);m=n+len(circuit.sources);g=np.zeros((m,m));cap=np.zeros_like(g);rhs=np.zeros(m)
 for _,a,b,conductance,capacitance in circuit.parts:
  for matrix,value in ((g,conductance),(cap,capacitance)):
   for u,v,sign in ((a,a,1),(b,b,1),(a,b,-1),(b,a,-1)):
    if u!='0' and v!='0':matrix[nodes[u],nodes[v]]+=sign*value
 for j,(_,plus,minus,out,value,opamp) in enumerate(circuit.sources,n):
  g[nodes[out],j]=1
  if plus!='0':g[j,nodes[plus]]=1
  if minus!='0':g[j,nodes[minus]]=-1
  rhs[j]=value
 matrix=g[None,:,:]+2j*np.pi*f[:,None,None]*cap[None,:,:]
 inverse_gain=(1+1j*f/220)*(1+1j*f/5103000)/100000
 for j,(_,plus,minus,out,value,opamp) in enumerate(circuit.sources,n):
  if opamp:matrix[:,j,nodes[out]]-=inverse_gain
 return np.linalg.solve(matrix,np.broadcast_to(rhs,(len(f),m))[...,None])[:,nodes['out'],0]

if __name__=='__main__':
 f=np.geomspace(20,20000,400);rng=random.Random(2026);rows=[]
 for model in range(3):
  for case in range(80):
   high=bool(case%2);shape=bool(case//2%2);gain=(-1,0,1)[case//4%3] if case<12 else rng.uniform(-1,1)
   midgain=gain if case<12 else rng.uniform(-1,1);r=rng.uniform(0,47000);mr=rng.uniform(0,47000);q=rng.random()
   if model==2:
    band=('LF','LMF','HMF','HF')[case%4]
    c=pink_lf(gain,r) if band=='LF' else pink_hf(gain,r) if band=='HF' else pink_mid(gain,r,q,band=='HMF',shape,trim=pc[band])
   else:c=e_pair(bool(model),high,gain,midgain,r,mr,q,shape,trim(bool(model),high,True),trim(bool(model),high,False));band='high' if high else 'low'
   actual=finite(c,f);ideal=c.solve(f,'out');err=20*np.log10(abs(actual/ideal));phase=np.angle(actual/ideal)*180/np.pi
   rows.append(dict(model=model,band=band,max_db=float(abs(err).max()),max_phase_deg=float(abs(phase).max()),gain_position=gain,midgain_position=midgain,r=r,mr=mr,q=q,shape=shape))
 for model in range(3):
  subset=[r for r in rows if r['model']==model];print(model,'maximum magnitude',max(r['max_db'] for r in subset),'maximum phase',max(r['max_phase_deg'] for r in subset))
 (root/'finite-opamp-sensitivity.json').write_text(json.dumps(dict(source='https://www.ti.com/lit/ds/symlink/ne5534.pdf',status='Typical-datasheet sensitivity estimate, not a validated SSL hardware model',rows=rows),indent=2))
