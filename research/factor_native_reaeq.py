from fit_reaeq_prototype import *
from circuit_state_space import discretize,digital_response
from scipy.signal import zpk2sos
cal=json.loads((root/'research/e-calibration.json').read_text())
def trim(b,h,o):return next(v['trim_ohms'] for v in cal if v['black']==b and v['high']==h and v['outer']==o)
def pot(f,lo,hi):return np.clip(50000*(hi/f-1)/(hi/lo-1),0,50000)
def qp(v):return (1-10**(-1.3*v))/(1-10**-1.3)
def state(s,high,sr):
 from e_series_reference import e_pair
 b=bool(s[12]);o,m=(9,6) if high else (0,3)
 c=e_pair(b,high,s[o+1],s[m+1],pot(s[o],1500 if high else 30,16000 if high else 450),pot(s[m],600 if high else 200,7000 if high else 2500),qp(s[m+2]),bool(s[14 if high else 13]),trim(b,high,True),trim(b,high,False))
 return discretize(c,sr)
def sos_of(st):
 a,b,c,d=st;return zpk2sos(np.linalg.eigvals(a-np.outer(b,c)/d),np.linalg.eigvals(a),d)
def joined_sos(states):
 zeros=np.concatenate([np.linalg.eigvals(a-np.outer(b,c)/d) for a,b,c,d in states]);poles=np.concatenate([np.linalg.eigvals(v[0]) for v in states]);scale=states[0][3]*states[1][3]
 mask=abs(zeros+1)<1e-7;assert sum(mask)==2
 real=np.flatnonzero(abs(poles.imag)<1e-8);ix=sorted(real,key=lambda i:poles[i].real)[:2]
 pp=poles[ix];remaining=np.delete(poles,ix)
 return np.vstack((zpk2sos(zeros[~mask],remaining,scale),[1,2,1,1,float(-sum(pp).real),float(np.prod(pp).real)]))
def factors(sos,sr):
 bands=[];gain=1
 def bell(w,Qp,Qz):
  f=sr/np.pi*np.arctan(w);digital=2*np.pi*f/sr
  bw=np.arcsinh(1/(2*np.sqrt(Qp*Qz)))/(np.log(2)/2*min(digital/np.sin(digital),np.pi/2))
  return dict(type=8,frequency=float(f),gain_db=float(20*np.log10(Qp/Qz)),bandwidth=float(bw))
 for b0,b1,b2,a0,a1,a2 in sos:
  p=np.array([1-a1+a2,2*(1-a2),1+a1+a2]);z=np.array([b0-b1+b2,2*(b0-b2),b0+b1+b2])
  if z[0]<0:z=-z;gain=-gain
  wp=np.sqrt(p[2]/p[0]);Qp=np.sqrt(p[0]*p[2])/p[1]
  if abs(z[0])<1e-10 and abs(z[1])<1e-10:
   bands += [bell(wp,Qp,2**-.5),dict(type=3,frequency=float(sr/np.pi*np.arctan(wp)),gain_db=0.,bandwidth=1.)]
   gain*=z[2]/p[2];continue
  wz=np.sqrt(z[2]/z[0]);Qz=np.sqrt(z[0]*z[2])/z[1]
  if not (Qp>0 and Qz>0 and np.isfinite(wz)):raise ValueError(('Nonminimum phase',sos))
  gain*=z[0]/p[0]
  bands += [bell(wp,Qp,2**-.5),dict(type=0,frequency=float(sr/np.pi*np.arctan(np.sqrt(wp*wz))),gain_db=float(40*np.log10(wz/wp)),bandwidth=1.),bell(wz,2**-.5,Qz)]
 return bands,float(20*np.log10(abs(gain)))
if __name__=='__main__':
 cases=json.loads((out/'cases.json').read_text());grid=np.geomspace(20,20000,500);results=[]
 for c in cases:
  states=[state(c['settings'],h,48000) for h in (False,True)]
  bands,gain=factors(joined_sos(states),48000)
  h=digital_response(states[0],grid,48000)*digital_response(states[1],grid,48000)
  def response(b):
   if b['type']!=3:return band_db(b['type'],b['frequency'],b['gain_db'],b['bandwidth'],48000,grid)
   w=2*np.pi*b['frequency']/48000;co=np.cos(w);alpha=np.sin(w)/np.sqrt(2);z=np.exp(-2j*np.pi*grid/48000)
   return 20*np.log10(abs(((1-co)/2+(1-co)*z+(1-co)/2*z*z)/(1+alpha-2*co*z+(1-alpha)*z*z)))
  predicted=gain+sum(response(b) for b in bands)
  err=float(abs(predicted-20*np.log10(abs(h))).max())
  r=dict(name=c['name'],id=c['id'],bands=bands,gain=gain,max_db_error=err,chunk=encode(bands,gain));results.append(r)
  print(c['name'],len(bands),'err',err,'gain range',min(b['gain_db'] for b in bands),max(b['gain_db'] for b in bands),'BW max',max(b['bandwidth'] for b in bands),'global',gain,flush=True)
 (root/'research/live-reaeq/factors.json').write_text(json.dumps(results,indent=2))
