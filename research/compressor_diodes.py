"""Reduced nonlinear detector equations, derived from original resistor KCL.

Shockley diode parameters are explicit assumptions, checked against SPICE.
"""
from compressor_dynamics import njit,np

@njit(cache=True)
def diode_current(voltage,resistance,nvt=.045263,isat=2.52e-9):
    # Solve R*i + nVt*log(1+i/Is) = V without exponent overflow.
    logz=(voltage+resistance*isat)/nvt+np.log(resistance*isat/nvt)
    if logz < -35:return -isat+np.exp(logz)*nvt/resistance
    w=logz-np.log(logz) if logz>2 else np.exp(logz)/(1+np.exp(logz))
    for it in range(8):
        change=(w+np.log(w)-logz)/(1+1/w)
        w=max(w*.1,w-change)
        if abs(change)<1e-12:break
    return w*nvt/resistance-isat

@njit(cache=True)
def detector_source(current,ratio,nvt=.045263,isat=2.52e-9,r43=1800000.):
    rb=1/(1/270000+1/3900000);rd=1/(1/68000+1/620000)
    if ratio==2:
        g=1/1e6+1/270000
        x0=(12/3900000-current)/g
        d0=(x0/68000+12/620000)*rd
        knee=diode_current(-d0,(1/(g*68000)+1)*rd,nvt,isat)
        x=x0+knee/g;b=0.;d=(x/68000+12/620000+knee)*rd
        a=(x/510000-12/r43)/(1/510000+1/r43)
    else:
        x=(12/(r43 if ratio==4 else 1200000)-current)/(1/1e6+(1/510000 if ratio==4 else 0))
        a=0. if ratio==4 else (x/510000-12/r43)/(1/510000+1/r43)
        b0=(x/270000-12/3900000)*rb;d0=(x/68000+12/620000)*rd
        knee=diode_current(b0-d0,rb+rd,nvt,isat)
        b=b0-rb*knee;d=d0+rd*knee
    j4=-x/1e6+(a-x)/510000+(b-x)/270000+(d-x)/68000
    if j4<=0:return -100.
    return -x+nvt*np.log1p(j4/isat)

if __name__=='__main__':
    from compressor_reference import ratio_network
    for ratio in (2,4,10):
        for current in (0,1e-6,1e-5,1e-4):
            print(ratio,current,detector_source(current,ratio),-ratio_network(current,ratio)[0])

def source_table(ratio,nvt=.045263,isat=2.52e-9,size=4096,r43=1800000.):
    logs=np.linspace(-28,-4,size)
    return np.array([detector_source(np.exp(x),ratio,nvt,isat,r43) for x in logs])

@njit(cache=True)
def lookup_source(logcurrent,table):
    index=(logcurrent+28)*(len(table)-1)/24
    index=min(len(table)-1.000001,max(0.,index));lo=int(index);frac=index-lo
    return table[lo]+frac*(table[lo+1]-table[lo]),(table[lo+1]-table[lo])*(len(table)-1)/24

@njit(cache=True)
def simulate_diodes(x,sr,ra,rf,cf,rs,cs,table,level_scale=1.,vca=7.835,oversample=4,leak_r=3300000.,control_tau=.0000094,nvt=.045263,isat=2.52e-9):
    dt=1/(sr*oversample)
    a1=(2*rf*cf-dt)/(2*rf*cf+dt);b1=2*dt*rf/(2*rf*cf+dt)
    a2=(2*rs*cs-dt)/(2*rs*cs+dt) if cs>0 else 0.
    b2=2*dt*rs/(2*rs*cs+dt) if cs>0 else 0.
    b=b1+b2;bleak=1+b/(2*leak_r);bj=b/bleak
    decay=np.exp(-dt/control_tau) if control_tau>0 else 0.;half=np.sqrt(decay)
    vcaln=vca*np.log(10)/20;logscale=np.log(level_scale*33000/47000/20000)
    c1=c2=cv=oldx=previous_j=0.;result=np.zeros(len(x));max_residual=0.
    for n in range(len(x)):
        for os in range(oversample):
            sample=oldx+(x[n]-oldx)*(os+.5)/oversample
            logamp=np.log(max(abs(sample),1e-30))+logscale
            p1=a1*c1;p2=a2*c2;p=p1+p2;old=c1+c2
            u0=(p-b*old/(2*leak_r))/bleak
            mid0=(old+u0)*.5;cvm0=cv*half+mid0*(1-half)
            source,_=lookup_source(logamp-vcaln*cvm0,table)
            f0=min(14.,source)-mid0
            j=0.
            if f0>0:
                lower=0.;upper=f0/(ra+bj*.5)
                j=min(upper,max(upper*.05,previous_j))
                for iteration in range(24):
                    mid=mid0+bj*j*.5;cvm=cv*half+mid*(1-half)
                    source,derivative=lookup_source(logamp-vcaln*cvm,table)
                    if source>14:source=14.;derivative=0.
                    f=source-mid-ra*j-nvt*np.log1p(j/isat)
                    if abs(f)<1e-9:break
                    if f>0:lower=j
                    else:upper=j
                    df=-derivative*vcaln*(1-half)*bj*.5-bj*.5-ra-nvt/(j+isat)
                    candidate=j-f/df
                    j=candidate if lower<candidate<upper else (lower+upper)*.5
                max_residual=max(max_residual,abs(f))
            u=u0+bj*j;injection=j-(old+u)*.5/leak_r
            c1=p1+b1*injection;c2=p2+b2*injection
            cv=cv*decay+(old+u)*.5*(1-decay)
            previous_j=j
        result[n]=cv*vca;oldx=x[n]
    return result,max_residual
