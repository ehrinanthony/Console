"""Fit a magnetizing-current approximation to the two LL1538 catalog THD points.

Conditions: parallel primaries, 200-ohm source, 50 Hz. Digital alignment is
+4 dBu for a -18 dBFS peak sine. This is a component fit, not a channel fit.
"""
import json
from neve_b211 import np, HERE
from scipy.optimize import least_squares
from numba import njit


@njit
def cycle(amplitude, linear_abs, cubic, sr):
    step=np.pi*50/(.5*sr)
    damping=.02
    x=0.; previous=0.
    wave=np.empty(sr)
    for i in range(2*sr):
        v=amplitude*np.sin(2*np.pi*50*i/sr)
        rhs=x+step*(v+previous-damping*x*(1+linear_abs*abs(x)+cubic*x*x))
        z=x
        for _ in range(4):
            z-=(z+step*damping*z*(1+linear_abs*abs(z)+cubic*z*z)-rhs)/(
                1+step*damping*(1+2*linear_abs*abs(z)+3*cubic*z*z))
        x=z; previous=v
        if i>=sr: wave[i-sr]=v-damping*z*(1+linear_abs*abs(z)+cubic*z*z)
    return wave


def thd(coefficients,level):
    x=cycle(10**((level-22)/20),*coefficients,48000)
    bins=abs(np.fft.rfft(x))
    return np.linalg.norm(bins[100:1550:50])/bins[50]


if __name__=="__main__":
    ref=np.array([.002,.01])
    def residual(c): return np.log([thd(c,v) for v in (0,10)])-np.log(ref)
    sol=least_squares(residual,[1,4],bounds=(0,500),xtol=1e-11)
    assert max(abs(residual(sol.x)))<.002
    result=dict(linear_abs=float(sol.x[0]),cubic=float(sol.x[1]),
                fitted_levels_dbu=[0,10],target_percent=[.2,1.],
                fitted_percent=[100*thd(sol.x,v) for v in (0,10)])
    (HERE/"isa-transformer-fit.json").write_text(json.dumps(result,indent=2)+"\n")
    print(result)
