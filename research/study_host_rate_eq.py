from inspect_matched_poles import circuits,root,np
from circuit_state_space import discretize,digital_response
from copy import deepcopy
from scipy.signal import freqz
import json
cases=json.loads((root.parent/'ReaEQ Prototype/cases.json').read_text())
rows=[]
for sr in (44100,48000):
 grid=np.linspace(0,sr/2,513);cut=min(20000,sr*.45);ev=np.maximum(.001,np.minimum(grid,cut));verify=np.geomspace(20,min(20000,sr*.49),1000)
 weight=np.where(grid<=cut,1.,.03);blend=np.clip((sr/2-grid)/(sr/2-cut),0,1);blend=blend*blend*(3-2*blend)
 inverses={}
 for taps in (25,49,97):
  E=np.exp(-2j*np.pi*grid[:,None]/sr*np.arange(taps));inverses[taps]=np.linalg.pinv(np.vstack((E.real*weight[:,None],E.imag*weight[:,None],np.eye(taps)*.002)))
 for case in cases:
  s=case['settings'];nets=circuits(s);a=np.ones(len(ev),complex);d=a.copy();av=np.ones(len(verify),complex);dv=av.copy()
  for k,net in enumerate(nets):
   st=discretize(net,sr);a*=digital_response(st,sr/np.pi*np.arctan(np.pi*ev/sr),sr);av*=digital_response(st,sr/np.pi*np.arctan(np.pi*verify/sr),sr)
   warped=deepcopy(net);parts=[]
   for name,u,v,g,c in net.parts:
    anchor=((s[0] if k==0 else s[9]) if name.startswith('e') else (s[3] if k==0 else s[6]) if name.startswith('m') else 0)
    w=np.pi*min(anchor,sr*.45)/sr;parts.append((name,u,v,g,c*(w/np.tan(w) if anchor else 1)))
   warped.parts=parts;st=discretize(warped,sr)
   d*=digital_response(st,ev,sr);dv*=digital_response(st,verify,sr)
  ratio=a/d-1;ratio[0]=0
  for taps,inv in inverses.items():
   delay=(taps-1)//2;target=ratio*blend*np.exp(-2j*np.pi*grid/sr*delay)
   h=inv@np.r_[target.real*weight,target.imag*weight,np.zeros(taps)];h[delay]+=1
   H=freqz(h,worN=verify,fs=sr)[1]*np.exp(2j*np.pi*verify/sr*delay);error=H*dv/av
   rows.append(dict(id=case['id'],name=case['name'],sr=sr,taps=taps,max_db=float(abs(20*np.log10(abs(error))).max()),max_phase=float(abs(np.angle(error)).max()*180/np.pi),l1=float(abs(h).sum())))
  print(sr,case['name'],[(r['taps'],round(r['max_db'],3),round(r['max_phase'],2),round(r['l1'],2)) for r in rows[-3:]],flush=True)
(root/'host-rate-study.json').write_text(json.dumps(rows,indent=2))
