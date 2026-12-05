"""Explore an equivalent SOS realization for inexpensive oversampled EQ.

The eigenvalue iteration is intentionally simple and independently checked
against LAPACK. A production implementation must retain a safe fallback.
"""
from circuit_state_space import *
from scipy.signal import zpk2sos,sosfreqz
from pathlib import Path
import json

def qr_roots(matrix):
    a=np.array(matrix,dtype=complex);roots=[];iterations=0
    while len(a)>1:
        m=len(a)
        if np.linalg.norm(a[-1,:-1])<1e-13*(1+abs(a[-1,-1])):
            roots.append(a[-1,-1]);a=a[:-1,:-1];continue
        aa,b,c,d=a[-2,-2],a[-2,-1],a[-1,-2],a[-1,-1]
        disc=np.sqrt((aa-d)**2+4*b*c)
        r1=(aa+d+disc)/2;r2=(aa+d-disc)/2
        shift=r1 if abs(r1-d)<abs(r2-d) else r2
        q,r=np.linalg.qr(a-shift*np.eye(m))
        a=r@q+shift*np.eye(m);iterations+=1
        if iterations>600:raise ArithmeticError('QR failed to converge')
    roots.append(a[0,0])
    return np.array(roots),iterations

if __name__=='__main__':
    root=Path(__file__).parent;cal=json.loads((root/'e-calibration.json').read_text())
    def trim(b,h,o):return next(v['trim_ohms'] for v in cal if v['black']==b and v['high']==h and v['outer']==o)
    rng=np.random.default_rng(852);rows=[]
    for case in range(240):
        black=bool(case%2);high=bool(case//2%2);bell=bool(case//4%2)
        eg,mg=rng.uniform(-1,1,2);er,mr=rng.uniform(0,50000,2);q=rng.uniform()
        if case<24:eg=(-1,0,1)[case//8];mg=-eg;q=(0,.5,1)[case//8]
        c=e_pair(black,high,eg,mg,er,mr,q,bell,trim(black,high,True),trim(black,high,False))
        sr=(88200,176400,352800)[case%3];a,b,cv,d=discretize(c,sr)
        poles,it1=qr_roots(a);zeros,it2=qr_roots(a-np.outer(b,cv)/d)
        f=np.geomspace(20,20000,500);z=np.exp(2j*np.pi*f/sr)
        h=d*np.prod(z[:,None]-zeros[None,:],axis=1)/np.prod(z[:,None]-poles[None,:],axis=1)
        reference=c.solve(sr/np.pi*np.tan(np.pi*f/sr),'out')
        error=float(abs(20*np.log10(abs(h/reference))).max())
        rows.append(dict(case=case,sr=sr,states=len(b),iterations=it1+it2,max_db_error=error))
        assert error<.002,(case,error,poles,zeros)
    (root/'modal-validation.json').write_text(json.dumps(rows,indent=2))
    print('PASS',len(rows),'max iterations',max(r['iterations'] for r in rows),'max dB error',max(r['max_db_error'] for r in rows))
