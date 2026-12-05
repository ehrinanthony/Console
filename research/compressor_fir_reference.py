"""Independent high-quality interpolation wrapper for hardware comparisons.

The underlying nonlinear solver is unchanged. Symmetric interpolation removes
the input interpolation delay; gain is sampled at original-grid timestamps.
"""
from compressor_stereo import simulate_stereo as _simulate
from fir_resampling import kernels
from scipy.signal import resample_poly
from functools import lru_cache
@lru_cache(maxsize=1)
def coefficients():return kernels()
def simulate_stereo(x,sr,*args,oversample=8,**kwargs):
 assert oversample in (1,2,4,8)
 up=x;factor=1
 for h in coefficients():
  if factor>=oversample:break
  up=resample_poly(up,2,1,axis=0,window=h,padtype='constant');factor*=2
 predicted,residual=_simulate(up,sr*factor,*args,oversample=1,**kwargs)
 return predicted[::factor][:len(x)],residual
