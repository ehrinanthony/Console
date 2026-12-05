"""Check REAPER-generated SOS coefficients against independent circuit AC solves."""
from circuit_reference import *
from e_series_reference import e_pair
from scipy.signal import sosfreqz
import json
root=Path(__file__).parent
cal=json.loads((root/'e-calibration.json').read_text());pc=json.loads((root/'pink-calibration.json').read_text())
cases=json.loads((root/'sos-stress-settings.json').read_text())
def trim(b,h,o):return next(v['trim_ohms'] for v in cal if v['black']==b and v['high']==h and v['outer']==o)
def pot(f,lo,hi,total):return np.clip(total*(hi/f-1)/(hi/lo-1),0,total)
def qpot(p):return (1-10**(-1.3*p))/(1-10**(-1.3))
rows=[]
for line in (root.parent/'tests/sos-stress-coefficients.tsv').read_text().splitlines():
    values=list(map(float,line.split('\t')));ci,sr,active,stages=values[:4];ci=int(ci)-1
    # REAPER snaps JSFX controls to their declared slider increments.
    s=[round(v,2 if p in (0,3,6,9) else 3) for p,v in enumerate(cases[ci]['settings'])]
    model=s[12];total=47000 if model==2 else 50000
    assert sr==cases[ci]['sr']
    if not active:
        rows.append(dict(case=ci,sr=sr,fallback=True));continue
    coeff=np.array(values[4:4+int(stages)*5]).reshape(-1,5)
    sos=np.column_stack((coeff[:,:3],np.ones(int(stages)),coeff[:,3:]))
    f=np.geomspace(20,min(20000,sr*.45),400);warped=sr/np.pi*np.tan(np.pi*f/sr)
    _,h=sosfreqz(sos,worN=f,fs=sr)
    lr,mr,hr,fr=[pot(s[p],lo,hi,total) for p,lo,hi in ((0,30,450),(3,200,2500),(6,600,7000),(9,1500,16000))]
    qm,qh=qpot(s[5]),qpot(s[8])
    if model==2:
        circuits=[pink_lf(-s[1],lr),pink_mid(s[4],mr,qm,False,bool(s[13]),trim=pc['LMF']),pink_mid(s[7],hr,qh,True,bool(s[14]),trim=pc['HMF']),pink_hf(-s[10],fr)]
    else:
        circuits=[e_pair(bool(model),False,s[1],s[4],lr,mr,qm,bool(s[13]),trim(bool(model),False,True),trim(bool(model),False,False)),e_pair(bool(model),True,s[10],s[7],fr,hr,qh,bool(s[14]),trim(bool(model),True,True),trim(bool(model),True,False))]
    ref=np.prod([c.solve(warped,'out') for c in circuits],axis=0)
    error=float(np.max(abs(20*np.log10(abs(h/ref)))));phase=float(np.max(abs(np.angle(h/ref))*180/np.pi))
    radius=max(abs(np.roots(section[3:] )).max() for section in sos)
    row=dict(case=ci,sr=sr,stages=stages,fallback=False,max_error_db=error,max_phase_degrees=phase,max_pole_radius=float(radius))
    rows.append(row)
    assert error<.002 and phase<.02 and radius<1,row
(root/'sos-stress-validation.json').write_text(json.dumps(rows,indent=2))
active=[r for r in rows if not r['fallback']]
print('PASS cases',len(rows),'SOS',len(active),'fallback',len(rows)-len(active),'max error',max((r['max_error_db'] for r in active),default=None))
