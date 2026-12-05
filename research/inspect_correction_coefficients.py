from inspect_weighted_fir_correction import *
from scipy.signal import sosfreqz
for line in (root.parent/'tests/correction-coefficients.tsv').read_text().splitlines():
 v=np.array(list(map(float,line.split('\t'))));shape=int(v[0]);v=v[1:]
 assert len(v)==4026
 def response(off,n,w):
  c=v[off:off+5*n].reshape(-1,5);ss=np.column_stack((c[:,:3],np.ones(n),c[:,3:]));return sosfreqz(ss,worN=w)[1]
 cutoff=44100*.45
 grid=np.linspace(0,22050,513);ef=np.minimum(np.maximum(grid,.0001),cutoff);w=2*np.pi*grid/44100
 ref=response(200,int(v[52]),2*np.arctan(np.pi*ef/88200));core=response(100,int(v[50]),2*np.pi*ef/88200)
 os=abs(freqz(kernels()[0],worN=ef,fs=88200)[1])**2
 r=ref/core/os-1;r[0]=0;blend=np.clip((22050-grid)/(22050-cutoff),0,1);blend=blend**2*(3-2*blend)
 wt=np.where(grid<=cutoff,1,.03);aa=np.exp(-1j*w[:,None]*np.arange(49));target=r*blend*np.exp(-1j*w*24)
 rhs=aa.real.T@(target.real*wt**2)+aa.imag.T@(target.imag*wt**2)
 gram=(aa.real*wt[:,None]).T@(aa.real*wt[:,None])+(aa.imag*wt[:,None]).T@(aa.imag*wt[:,None])+np.eye(49)*.000004
 inverse=np.linalg.inv(gram)
 hh=inverse@rhs;hh[24]+=1
 native_target=v[3000:4026:2]+1j*v[3001:4026:2]
 print('shape',shape,'target',np.max(abs(native_target-target*wt**2)),
       'RHS',np.max(abs(v[300:349]-rhs)),
       'inverse',np.max(abs(v[500:2901].reshape(49,49)-inverse)),
       'coeff',np.max(abs(hh-v[:49])))
 k=np.argmax(abs(native_target-target*wt**2));print('worst target',k,grid[k],native_target[k],target[k]*wt[k]**2)
