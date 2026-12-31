"""Fit compact parametric EQ sections for the live JSFX from lab magnitudes."""
import numpy as np,json
from scipy.optimize import least_squares
import tape as T
import mechanics as M
f=np.geomspace(20,20000,256)
def fit(key):
    target=T.response(key,f)
    # analog prototypes, digital implementation prewarps each center
    def err(x):
        a,b=x[:2]
        y=-10*np.log10((1+(a/f)**4)*(1+(f/b)**6))
        for c,q,g in x[2:].reshape(-1,3):
            v=((f/c-c/f)*q)**2
            y+=10*np.log10((v+10**(g/20))/(v+10**(-g/20)))
        return np.r_[y-target,x[4::3]*.022]
    lo,hi=(T.models[key]['low'],T.models[key]['high'])
    start=[lo*.74,hi*1.12]+sum(([c,2,.2] for c in [34,57,85,140,260,12000]),[])
    r=least_squares(err,start,bounds=([4,8000]+[18,.45,-9]*6,[90,40000]+[19500,6,9]*6),max_nfev=95)
    return [round(x,6) for x in r.x],round(float(np.sqrt(np.mean(err(r.x)[:256]**2))),4)
if __name__=='__main__':
    out=[]
    for i,(key,p) in enumerate(T.models.items()):
        a,loss=fit(key)
        out.append(dict(key=key,curve=a,rms=loss))
        print(key,loss,flush=True)
    (T.ROOT/'live_fit.json').write_text(json.dumps(out,indent=1))
