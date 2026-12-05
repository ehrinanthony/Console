"""Reduced analytic Pink mid-band transfer, independently compared to MNA."""
from circuit_reference import np,pink_mid,pink_hf,pink_lf
from numpy.polynomial.polynomial import polymul as mul,polyadd as add

def pot_thevenin(position,total=22000):
    r1=max(.001,total*(1-abs(position))/2)
    r2=max(.001,total*abs(position)/2)
    r3=total/2
    rct=1/(1/4700+1/r3)
    g=1/r1+1/(r2+rct)
    a=(1/r1)/g;b=4700/(4700+r3)/(r2+rct)/g
    return (a,b,1/g) if position>=0 else (b,a,1/g)

def q_feedback(q):
    # Nodal solve of the three resistive nodes: qa, q-wiper, qb. Output = 1.
    gl=1/max(.001,10000*q);gr=1/max(.001,10000*(1-q))
    g=np.array([[1/1500+1/1000+gl,-gl,-1/1000],
                [-gl,gl+gr+1/100000,-gr],[-1/1000,-gr,1/1000+gr+1/1450]])
    return np.linalg.solve(g,np.array([0,0,1/1450]))[1]

def mid_coeff(position,resistance,q,high=True,multiplier=False,compensation=True):
    alpha,beta,z=pot_thevenin(position)
    k=q_feedback(q);r=5100+resistance
    c=(1.72e-9+(0 if multiplier else 3.3e-9)) if high else (15e-9+(47e-9 if multiplier else 0))
    t=r*c;rb=max(.001,10000*(1-q));tb=rb*(100e-12 if compensation else 0)
    d=np.array([k-1,(3*k-2)*t,(k-1)*t*t])
    y=np.array([0,(k-1)*c,(k-1)*r*c*c])
    common=mul(add(d,y*z),[1,tb])
    forward=mul([0,t],np.array([1+rb/2200,tb])*(2*5110/(5110+1100)))
    num=add(common,-alpha*forward);den=add(common,-beta*forward)
    return num/den[0],den/den[0]

def response(coeff,freq):
    n,d=coeff;s=2j*np.pi*np.asarray(freq)
    return np.polynomial.polynomial.polyval(s,n)/np.polynomial.polynomial.polyval(s,d)

def hf_coeff(position,resistance):
    alpha,beta,z=pot_thevenin(position)
    c=26.7e-9;r1=2400+resistance/2;r2=5100+resistance
    d=np.array([1,2*r1*c,r1*r2*c*c]);y=np.array([0,c,r1*c*c])
    forward=np.array([0,0,r1*r2*c*c])*(2*5110/(5110+6190))
    common=add(d,y*z)
    num=add(common,-alpha*forward);den=add(common,-beta*forward)
    return num/den[0],den/den[0]

def lf_coeff(position,resistance):
    # Symbolically reduced resistor network, independently transcribed in MNA.
    r1=max(.001,11000*(1-abs(position)));r2=max(.001,11000*abs(position))
    t0=167*r2;t1=r1*t0+17264000*r1;t2=1/(16867000*r2+t1+73664000000)
    t3=100000*t2*(t0+564000);t4=r1+1000;t5=r1*r2
    a0=t3;b0=4700000*t2*t4;z0=t3*t4
    du=4000*t2*(8370250*r1+8139250*r2+81*t5+28729250000)
    wu=-100000000*t2*(47*r1-t0-517000)
    ua=t2*(16700000*r2+t1+51700000000)
    ub=-t2*(16217000*r1+15857000*r2+157*t5+63217000000)
    cap=33e-9
    an=np.array([a0,cap*(a0*du-wu*ua)]);bn=np.array([b0,cap*(b0*du-wu*ub)])
    zn=np.array([z0,cap*(z0*du-wu*wu)]);dn=np.array([1,cap*du])
    if position<0:an,bn=bn,an
    r=2200+resistance;tau1=r*15e-9;tau2=r*470e-9
    total=1/5110+1/5620+1/137000
    kp=2/5620/total;kd=2/137000/total
    common=add(mul(dn,mul([1,tau1],[1,tau2])),mul(zn,mul([0,15e-9],[1,tau2])))
    forward=np.array([kp,(kp+kd)*tau2])
    num=add(common,-mul(an,forward));den=add(common,-mul(bn,forward))
    return num/den[0],den/den[0]

if __name__=='__main__':
    from pathlib import Path
    import json
    f=np.geomspace(10,100000,601);rows=[]
    for high in (True,False):
      for switch in (False,True):
       for r in (0,12000,47000):
        for q in (0,.3,.7,1):
         for p in (-1,-.5,0,.5,1):
            # Main opamp's 33p LMF compensation is excluded from this reduction.
            c=pink_mid(p,r,q,high,switch,True)
            c.parts=[part for part in c.parts if part[0]!='42']
            h=-c.solve(f,'out');a=response(mid_coeff(p,r,q,high,switch),f)
            error=float(np.max(abs(a-h)))
            assert error<1e-4,(high,switch,r,q,p,error)
            rows.append(dict(high=high,switch=switch,resistance=r,q=q,position=p,max_complex_error=error))
    (Path(__file__).parent/'pink-mid-analytic-validation.json').write_text(json.dumps(rows,indent=2))
    print('PASS:',len(rows),'mid-band settings; max complex error',max(r['max_complex_error'] for r in rows))
