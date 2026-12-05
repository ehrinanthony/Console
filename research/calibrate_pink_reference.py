"""Original factory 22 dB narrow-Q gain trim at HMF 3 kHz / LMF 1 kHz."""
from circuit_reference import *
from scipy.optimize import least_squares
import json

rows={}
for high in (False,True):
    target=3000 if high else 1000
    def objective(v):
        r,trim=v;c=pink_mid(1,r,1,high,trim=trim)
        db=20*np.log10(abs(c.solve(target*np.exp(np.array([-.001,0,.001])),'out')))
        return [db[1]-22,(db[2]-db[0])/.002]
    fit=least_squares(objective,[5500,250],bounds=([0,0],[47000,500]),diff_step=1e-4,xtol=1e-11,ftol=1e-11,gtol=1e-11)
    assert np.max(abs(fit.fun))<.001,fit
    rows['HMF' if high else 'LMF']=float(fit.x[1])
    print('HMF' if high else 'LMF','frequency resistance',fit.x[0],'trim',fit.x[1],'residual',fit.fun)
Path(__file__).with_name('pink-calibration.json').write_text(json.dumps(rows,indent=2))
