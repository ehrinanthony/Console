"""Validate actual REAPER coefficient captures against independent AC circuits."""
from inspect_matched_poles import circuits, root, np, json
from circuit_state_space import discretize, digital_response
from scipy.signal import sosfreqz, freqz
import sys
folder=root/'dynamic-eq'
settings=json.loads((folder/'stress-settings.json').read_text())
rows=[]
f=np.unique(np.r_[np.geomspace(20,20000,1200),np.linspace(20,20000,1200)])
targets={}
for line in (folder/'stress-coefficients.tsv').read_text().splitlines():
    values=list(map(float,line.split('\t')));ci,sr=map(int,values[:2]);v=values[2:]
    assert v[0]==1 and v[1]==1 and v[3]==97 and v[4]==sr,(ci,sr,v[:5])
    sos=np.array(v[120:120+int(v[2])*5]).reshape(-1,5)
    sos=np.column_stack((sos[:,:3],np.ones(len(sos)),sos[:,3:]))
    radius=max(abs(p) for section in sos for p in np.roots(section[3:]))
    assert radius<1,(ci,sr,radius)
    h=freqz(v[10:107],worN=f,fs=sr)[1]*np.exp(2j*np.pi*f/sr*48)*sosfreqz(sos,worN=f,fs=sr)[1]
    if ci not in targets:
        # Direct AC solve, independent of JSFX QR / root mapping / FIR fit.
        targets[ci]=np.prod([net.solve(f,'out') for net in circuits(settings[ci-1])],axis=0)
    error=h/targets[ci]
    assert np.isfinite(error).all()
    row=dict(case=ci,model=settings[ci-1][12],sr=sr,max_db=float(abs(20*np.log10(abs(error))).max()),max_phase_degrees=float(abs(np.angle(error)).max()*180/np.pi),pole_radius=radius,l1=sum(abs(x) for x in v[10:107]))
    rows.append(row)
(folder/'stress-analysis.json').write_text(json.dumps(rows,indent=2))
if '--complete' in sys.argv:
    assert len(rows)==960 and len({(r['case'],r['sr']) for r in rows})==960
    assert max(r['max_db'] for r in rows)<.01
    assert max(r['max_phase_degrees'] for r in rows)<.1
    assert max(r['l1'] for r in rows)<8
print('Completed:',len(rows))
for sr in sorted(set(r['sr'] for r in rows)):
    group=[r for r in rows if r['sr']==sr]
    print(sr,'dB',max(group,key=lambda r:r['max_db']),'phase',max(group,key=lambda r:r['max_phase_degrees']),flush=True)
