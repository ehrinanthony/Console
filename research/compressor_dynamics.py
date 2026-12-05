"""Accelerated numerical experiment for the original feedback control circuit."""
from compressor_reference import np,ratio_network,VCA_DB_PER_V
from numba import njit

def detector_coefficients(ratio,diode_drop=.6):
    # The ratio network is piecewise affine in full-wave rectifier current.
    y0=-ratio_network(0,ratio,diode_drop)[0]
    slope0=(-ratio_network(1e-6,ratio,diode_drop)[0]-y0)/1e-6
    y1=-ratio_network(.001,ratio,diode_drop)[0]
    slope1=(-ratio_network(.002,ratio,diode_drop)[0]-y1)/.001
    intercept1=y1-.001*slope1
    boundary=(intercept1-y0)/(slope0-slope1) if abs(slope0-slope1)>1 else 1e6
    return np.array([slope0,y0,slope1,intercept1,boundary])

@njit(cache=True)
def simulate(x,sr,ra,rf,cf,rs,cs,coeff,level_scale=1.,vca=VCA_DB_PER_V,oversample=4,leak_r=3300000.,control_tau=.0000094):
    # Trapezoidal passive RC branches. Shared charging current; scalar Newton
    # solve closes the tracking-VCA feedback within each integration step.
    dt=1/(sr*oversample)
    a1=(2*rf*cf-dt)/(2*rf*cf+dt);b1=2*dt*rf/(2*rf*cf+dt)
    a2=(2*rs*cs-dt)/(2*rs*cs+dt) if cs>0 else 0.
    b2=2*dt*rs/(2*rs*cs+dt) if cs>0 else 0.
    b=b1+b2
    decay_cv=np.exp(-dt/control_tau) if control_tau>0 else 0.
    # Control filtering is evaluated at midpoint for the Newton solve.
    cv_mid=np.sqrt(decay_cv);vcaln=vca*np.log(10)/20
    c1=c2=cv=oldx=0.;result=np.zeros(len(x))
    for n in range(len(x)):
        for os in range(oversample):
            sample=oldx+(x[n]-oldx)*(os+.5)/oversample
            amp=abs(sample)*level_scale*(33000/47000)/20000
            p1=a1*c1;p2=a2*c2;p=p1+p2
            old=c1+c2;u=max(p,old)
            for iteration in range(8):
                mid=(u+old)*.5
                cvm=cv*cv_mid+mid*(1-cv_mid)
                current=amp*np.exp(-vcaln*cvm)
                slope=coeff[0] if current<coeff[4] else coeff[2]
                offset=coeff[1] if current<coeff[4] else coeff[3]
                raw=slope*current+offset
                demand=min(14.,max(0.,raw))
                dd=-slope*current*vcaln*(1-cv_mid)*.5 if 0<raw<14 else 0.
                attack=max(0.,demand-mid)/ra
                deriv=(dd-.5)/ra if demand>mid else 0.
                injection=attack-mid/leak_r
                f=u-p-b*injection
                step=f/(1-b*(deriv-.5/leak_r))
                u=max(0.,u-step)
                if abs(step)<1e-10:break
            injection=(u-p)/b
            c1=p1+b1*injection;c2=p2+b2*injection
            cv=cv*decay_cv+(old+u)*.5*(1-decay_cv)
        result[n]=cv*vca
        oldx=x[n]
    return result
