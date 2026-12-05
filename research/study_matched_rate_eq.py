from study_host_rate_eq import circuits,root,np,discretize,digital_response,freqz,json
from inspect_matched_poles import mpz
cases=json.loads((root.parent/'ReaEQ Prototype/cases.json').read_text());rows=[]
for sr in (44100,48000,96000):
 grid=np.linspace(0,sr/2,513);cut=min(20000,sr*.475);ev=np.maximum(.001,np.minimum(grid,cut));verify=np.geomspace(20,min(20000,sr*.49),1000)
 weight=np.where(grid<=cut,1.,.003);blend=np.clip((sr/2-grid)/(sr/2-cut),0,1);blend=blend*blend*(3-2*blend)
 inverses={}
 for taps in (25,49,97):
  E=np.exp(-2j*np.pi*grid[:,None]/sr*np.arange(taps));inverses[taps]=np.linalg.pinv(np.vstack((E.real*weight[:,None],E.imag*weight[:,None],np.eye(taps)*.00002)))
 for case in cases:
  s=case['settings'];nets=circuits(s);a=np.ones(len(ev),complex);d=a.copy();av=np.ones(len(verify),complex);dv=av.copy()
  for net in nets:
   st=discretize(net,sr);a*=digital_response(st,sr/np.pi*np.arctan(np.pi*ev/sr),sr);av*=digital_response(st,sr/np.pi*np.arctan(np.pi*verify/sr),sr)
   d*=mpz(net,sr,ev);dv*=mpz(net,sr,verify)
  ratio=a/d-1
  for taps,inv in inverses.items():
   delay=(taps-1)//2;target=ratio*blend*np.exp(-2j*np.pi*grid/sr*delay)
   h=inv@np.r_[target.real*weight,target.imag*weight,np.zeros(taps)];h[delay]+=1
   H=freqz(h,worN=verify,fs=sr)[1]*np.exp(2j*np.pi*verify/sr*delay);error=H*dv/av
   rows.append(dict(id=case['id'],name=case['name'],sr=sr,taps=taps,max_db=float(abs(20*np.log10(abs(error))).max()),max_phase=float(abs(np.angle(error)).max()*180/np.pi),l1=float(abs(h).sum())))
  print('MPZ',sr,case['name'],[(r['taps'],round(r['max_db'],4),round(r['max_phase'],3),round(r['l1'],2)) for r in rows[-3:]],flush=True)
(root/'matched-rate-study.json').write_text(json.dumps(rows,indent=2))
