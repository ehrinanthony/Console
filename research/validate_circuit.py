from pathlib import Path
import sys,json,math
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root/'libs'))
import numpy as np
from scipy.linalg import expm
from scipy.integrate import solve_ivp
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
C1,C2,R1,R2=.47e-6,6.8e-6,91000.,750000.
errors=[]
for sr in (44100,48000,96000):
 for ms in (.1,.3,1,3,10,30):
  ra=ms*.001/C1
  a=1/(ra*C1)+1/(R1*C1);b=1/(ra*C1);c=1/(ra*C2);d=1/(ra*C2)+1/(R2*C2)
  B=np.array([[a,b],[c,d]])
  disc=math.sqrt((a-d)**2+4*b*c);lo=(a+d-disc)/2;hi=(a+d+disc)/2
  es=math.exp(-lo/sr);ef=math.exp(-hi/sr);k=(es-ef)/disc
  closed=np.array([[es-k*(a-lo),-k*b],[-k*c,es-k*(d-lo)]])
  err=float(np.max(np.abs(closed-expm(-B/sr))));errors.append(err)
  assert err<1e-12
ra=.01/C1
B=np.array([[1/(ra*C1)+1/(R1*C1),1/(ra*C1)],[1/(ra*C2),1/(ra*C2)+1/(R2*C2)]])
steady=np.array([R1,R2])/(ra+R1+R2)*12
# Independent adaptive ODE solver verifies capacitor charging trajectories.
for duration in (.01,.1,1,10):
 ref=solve_ivp(lambda t,v: -B@(v-steady),(0,duration),[0,0],rtol=1e-10,atol=1e-12).y[:,-1]
 exact=steady-expm(-B*duration)@steady
 assert np.max(np.abs(ref-exact))<1e-8
fig,axes=plt.subplots(1,2,figsize=(12,4.6),layout='constrained')
f=np.geomspace(10,20000,1200)
def analog_bell(q,gain,fc):
 A=10**(gain/40);s=1j*f/fc
 return 20*np.log10(np.abs((s*s+s*A/q+1)/(s*s+s/(A*q)+1)))
axes[0].semilogx(f,analog_bell(1.7,18,100),label='Black LF Bell: Q 1.7')
axes[0].semilogx(f,analog_bell(1.3,18,100),'--',label='Previous shared Q 1.3')
axes[0].semilogx(f,analog_bell(1,18,100),label='Black HF Bell shape: Q 1.0')
axes[0].set(title='Original Black EQ Bell Width Targets',xlabel='Frequency (Hz; centers aligned at 100 Hz)',ylabel='Gain (dB)',xlim=(10,2000),ylim=(-.5,19))
axes[0].grid(True,which='both',alpha=.25);axes[0].legend(fontsize=9)
t=np.linspace(0,12,1200)
rows=[]
for duration in (.01,.1,1,10):
 v=steady-expm(-B*duration)@steady
 release=v[0]*np.exp(-t/(R1*C1))+v[1]*np.exp(-t/(R2*C2))
 axes[1].plot(t,release,label=f'{duration:g} s drive')
 rows.append({'drive_seconds':duration,'fast_state_at_release':float(v[0]),'slow_state_at_release':float(v[1]),'remaining_after_1s':float(v[0]*np.exp(-1/(R1*C1))+v[1]*np.exp(-1/(R2*C2)))})
axes[1].set(title='82E27 Auto RC Network: Short vs Sustained Drive',xlabel='Seconds after drive ends',ylabel='Normalized control voltage (dB scale)')
axes[1].grid(True,alpha=.25);axes[1].legend(fontsize=9)
fig.suptitle('Circuit-derived targets, not measured console audio',fontsize=14)
fig.savefig(root/'circuit-refinement.png',dpi=170)
(root/'circuit-validation.json').write_text(json.dumps({'scope':'Ideal documented RC subnetwork only; no physical-unit calibration','component_values':{'C1_F':C1,'C2_F':C2,'R1_ohm':R1,'R2_ohm':R2},'open_diode_time_constants_s':[R1*C1,R2*C2],'max_matrix_error':max(errors),'tested_sample_rates':[44100,48000,96000],'all_attack_settings_tested':True,'adaptive_ode_checks':'PASS','release_examples':rows},indent=2))
print('PASS: 18 coefficient comparisons against scipy.linalg.expm; four charge trajectories against adaptive ODE integration. Maximum matrix error:',max(errors))
