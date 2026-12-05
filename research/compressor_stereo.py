"""Stereo diode-OR and post-sidechain-VCA AC coupling investigation.

The two D6 diodes share the attack resistor. A stable log-sum-exp combines
their Shockley currents. C18=6.8 uF sees R34||R37=10 kohm. This module is
experimental until checked against independent circuits and held-out data.
"""
from compressor_diodes import njit,np,lookup_source

@njit(cache=True)
def linked_source(cvm,sl,sr,table,vcaln,logscale,nvt,stereo,hp,ah,bh,hl,hr,vl,vr):
    gain=np.exp(-vcaln*cvm)
    left=sl*gain;right=sr*gain
    dl=-vcaln;dr=-vcaln
    if hp:
        left=ah*hl+bh*(left-vl);right=ah*hr+bh*(right-vr)
        dl=-vcaln*bh*sl*gain/left if abs(left)>1e-30 else 0.
        dr=-vcaln*bh*sr*gain/right if abs(right)>1e-30 else 0.
    ls,ld=lookup_source(np.log(max(abs(left),1e-30))+logscale,table)
    rs,rd=lookup_source(np.log(max(abs(right),1e-30))+logscale,table)
    ld*=dl;rd*=dr
    if ls>14:ls=14.;ld=0.
    if rs>14:rs=14.;rd=0.
    if not stereo:
        return (ls,ld) if ls>=rs else (rs,rd)
    # Is_eff=2*Is, so equivalent source is log-mean-exp, not log-sum-exp.
    if ls>=rs:
        e=np.exp((rs-ls)/nvt)
        return ls+nvt*np.log((1+e)*.5),(ld+e*rd)/(1+e)
    e=np.exp((ls-rs)/nvt)
    return rs+nvt*np.log((1+e)*.5),(rd+e*ld)/(1+e)

@njit(cache=True)
def simulate_stereo(x,sr,ra,rf,cf,rs,cs,table,level_scale=1.,vca=7.835,oversample=4,stereo=True,hp=True,control_tau=.0000094,nvt=.045263,isat=2.52e-9):
    dt=1/(sr*oversample);isat=isat*(2 if stereo else 1)
    a1=(2*rf*cf-dt)/(2*rf*cf+dt);b1=2*dt*rf/(2*rf*cf+dt)
    a2=(2*rs*cs-dt)/(2*rs*cs+dt) if cs>0 else 0.
    b2=2*dt*rs/(2*rs*cs+dt) if cs>0 else 0.
    b=b1+b2;bleak=1+b/(2*3300000.);bj=b/bleak
    decay=np.exp(-dt/control_tau);half=np.sqrt(decay)
    vcaln=vca*np.log(10)/20;logscale=np.log(level_scale*33000/47000/20000)
    tau=.068;ha=(2*tau-dt)/(2*tau+dt);hb=2*tau/(2*tau+dt)
    ah=(2*tau-dt*.5)/(2*tau+dt*.5);bh=2*tau/(2*tau+dt*.5)
    hl=hr=vl=vr=oldl=oldr=0.
    c1=c2=cv=previous_j=0.;result=np.zeros(len(x));max_residual=0.
    for n in range(len(x)):
        for os in range(oversample):
            sl=oldl+(x[n,0]-oldl)*(os+.5)/oversample
            sramp=oldr+(x[n,1]-oldr)*(os+.5)/oversample
            p1=a1*c1;p2=a2*c2;old=c1+c2
            u0=(p1+p2-b*old/(2*3300000.))/bleak
            mid0=(old+u0)*.5;cvm0=cv*half+mid0*(1-half)
            source,_=linked_source(cvm0,sl,sramp,table,vcaln,logscale,nvt,stereo,hp,ah,bh,hl,hr,vl,vr)
            f0=source-mid0;j=0.
            if f0>0:
                lower=0.;upper=f0/(ra+bj*.5)
                j=min(upper,max(upper*.05,previous_j))
                for iteration in range(32):
                    mid=mid0+bj*j*.5;cvm=cv*half+mid*(1-half)
                    source,derivative=linked_source(cvm,sl,sramp,table,vcaln,logscale,nvt,stereo,hp,ah,bh,hl,hr,vl,vr)
                    f=source-mid-ra*j-nvt*np.log1p(j/isat)
                    if abs(f)<1e-9:break
                    if f>0:lower=j
                    else:upper=j
                    df=derivative*(1-half)*bj*.5-bj*.5-ra-nvt/(j+isat)
                    candidate=j-f/df
                    j=candidate if lower<candidate<upper else (lower+upper)*.5
                max_residual=max(max_residual,abs(f))
            u=u0+bj*j;injection=j-(old+u)*.5/3300000.
            c1=p1+b1*injection;c2=p2+b2*injection
            cv=cv*decay+(old+u)*.5*(1-decay);previous_j=j
            if hp:
                gl=np.exp(-vcaln*cv)
                nl=(oldl+(x[n,0]-oldl)*(os+1)/oversample)*gl
                nr=(oldr+(x[n,1]-oldr)*(os+1)/oversample)*gl
                hl=ha*hl+hb*(nl-vl);hr=ha*hr+hb*(nr-vr);vl=nl;vr=nr
        result[n]=cv*vca;oldl=x[n,0];oldr=x[n,1]
    return result,max_residual

if __name__=='__main__':
    from compressor_diodes import simulate_diodes,source_table
    sr=44100;t=np.arange(sr)/sr;x=.5*np.sin(2*np.pi*1000*t)*(t>.1)*(t<.4)
    args=(sr,820.,180000.,.47e-6,750000.,0.,source_table(4))
    a,_=simulate_diodes(x,*args);b,_=simulate_stereo(np.column_stack((x,x)),*args,stereo=False,hp=False)
    assert np.max(abs(a-b))<1e-7
    for stereo,hp in ((False,False),(True,False),(False,True),(True,True)):
        y,res=simulate_stereo(np.column_stack((x,x)),*args,stereo=stereo,hp=hp)
        print(stereo,hp,'peak',y.max(),'difference',np.max(abs(a-y)),'residual',res)
