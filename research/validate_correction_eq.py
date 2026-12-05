"""Compare isolated native FIR correction against independent analog equations."""
from inspect_weighted_fir_correction import transfer,circuits,root,np
from scipy.signal import freqz
from scipy.io import wavfile
import json
fs=44100.;grid=np.linspace(0,fs/2,513);cutoff=min(20000.,fs*.45)
evaluated=np.maximum(.0001,np.minimum(grid,cutoff));weights=np.where(grid<=cutoff,1.,.03)
taps=49;delay=24;a=np.exp(-2j*np.pi*grid[:,None]/fs*np.arange(taps))
inv=np.linalg.pinv(np.vstack((a.real*weights[:,None],a.imag*weights[:,None],np.eye(taps)*.002)))
verify=np.geomspace(20,20000,500);rows=[]
lines=(root.parent/'tests/correction-eq-files.tsv').read_text().splitlines()
assert len(lines)==21,'Native render incomplete'
for line in lines:
 setting,file=line.split('\t');model,shape,shift=map(int,setting.split(','))
 if model<0:continue
 s=[200,.7,.5,1000,-.5,.68,3000,-.5,.68,8000,.7,.5,model,shape,shape,1,0,0,4,4,1,0]
 nets=circuits(s);rate=fs*2**shift
 av,dv=transfer(nets,s,verify,rate);ag,dg=transfer(nets,s,evaluated,rate)
 ratio=ag/dg-1;ratio[0]=0
 blend=np.clip((fs/2-grid)/(fs/2-cutoff),0,1);blend=blend*blend*(3-2*blend)
 target=ratio*blend*np.exp(-2j*np.pi*grid/fs*delay)
 h=inv@np.r_[target.real*weights,target.imag*weights,np.zeros(taps)];h[delay]+=1
 _,correction=freqz(h,worN=verify,fs=fs);correction*=np.exp(2j*np.pi*verify/fs*delay)
 sr,y=wavfile.read(file);assert sr==fs and np.isfinite(y).all()
 _,native=freqz(y[:,0]/.25,worN=verify,fs=fs)
 native*=np.exp(2j*np.pi*verify*.1) # Input fixture impulse occurs at 100 ms.
 expected=dv*correction
 row=dict(setting=setting,implementation_db=float(abs(20*np.log10(abs(native/expected))).max()),
          implementation_phase_degrees=float(abs(np.angle(native/expected)*180/np.pi).max()),
          analog_db=float(abs(20*np.log10(abs(native/av))).max()),
          analog_phase_degrees=float(abs(np.angle(native/av)*180/np.pi).max()),
          baseline_db=float(abs(20*np.log10(abs(dv/av))).max()),coefficient_l1=float(abs(h).sum()))
 rows.append(row);print(row,flush=True)
assert len(rows)==18
(root/'correction-eq-validation.json').write_text(json.dumps(rows,indent=2))
assert max(r['implementation_db'] for r in rows)<.0001
assert max(r['implementation_phase_degrees'] for r in rows)<.001
