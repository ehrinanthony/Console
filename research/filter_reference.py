"""Original 82E02/242/292 filter networks, ideal amplifiers.

Black HP corner trim is assumed to set nominal third-order Butterworth shape
(RV6=1k9); original service instructions say factory-set, without a target.
Input trim is then set for unity passband. Bias supplies are AC ground.
The separate modules neglect the ten-ohm output/loading interaction with the
following module. Supply-bias resistors and bulk coupling are retained where
they influence the filter feedback or frequency response.
"""
from circuit_reference import Circuit,np

def highpass(model,res=10000,corner_trim=1900):
 c=Circuit();c.voltage('input','in')
 if model==0:
  c.resistor('input','in','div',300);c.resistor('divider','div','0',510)
  c.capacitor('22','div','mid',220e-9);c.capacitor('23','mid','plus',330e-9)
  c.resistor('potA','mid','out',1500+res);c.resistor('potB','plus','0',1800+res)
  c.resistor('57','minus','0',5100);c.resistor('56','minus','out',3000)
  c.opamp('11','plus','minus','out')
 else:
  gain=2 if model==2 else 1+7500/(5600+corner_trim)
  bottom=301 if model==2 else 300
  # With first buffer unloaded at HF, this is the factory unity-gain trim.
  c.resistor('input','in','div',bottom*(gain-1));c.resistor('divider','div','0',bottom)
  c.capacitor('first','div','firstplus',220e-9)
  c.resistor('potC','firstplus','0',1800+res);c.resistor('leak','firstplus','0',1e6)
  c.opamp('first','firstplus','buf','buf')
  c.capacitor('middle','buf','mid',220e-9);c.capacitor('last','mid','plus',220e-9)
  c.resistor('potA','mid','out',1800+res);c.resistor('potB','plus','0',1800+res)
  c.resistor('ground','minus','0',5110 if model==2 else 5600+corner_trim)
  c.resistor('feedback','minus','amp',5110 if model==2 else 7500)
  c.opamp('second','plus','minus','amp')
  if model==2:
   c.capacitor('coupling','amp','out',100e-6)
  else:
   c.capacitor('coupling1','amp','bias',220e-6);c.capacitor('coupling2','bias','out',220e-6)
   c.resistor('biasfeedback','amp','bias',100000);c.resistor('biasground','bias','0',1e6)
  c.resistor('outputload','out','0',10000)
 return c

def lowpass(model,res=1000):
 c=Circuit();c.voltage('input','in');series=680 if model==1 else 470
 c.resistor('potA','in','mid',series+res);c.resistor('potB','mid','plus',series+res)
 c.capacitor('feedback','mid','amp',6.8e-9);c.capacitor('ground','plus','0',3.3e-9)
 c.opamp('buffer','plus','amp','amp')
 if model==1:
  c.capacitor('coupling1','amp','bias',220e-6);c.capacitor('coupling2','bias','out',220e-6)
  c.resistor('biasfeedback','amp','bias',100000);c.resistor('biasground','bias','0',1e6)
 else:c.capacitor('coupling','amp','out',100e-6)
 c.resistor('outputload','out','0',100000 if model==0 else 10000)
 return c

def nominal_resistance(model,hp,freq):
 # Preserve the existing displayed frequency as a nominal natural frequency,
 # while retaining the component ratios and the actual gain/Q interactions.
 if hp:
  if model==0:
   target=1/((2*np.pi*freq)**2*220e-9*330e-9)
   return float(np.clip((-3300+np.sqrt(300**2+4*target))/2,0,50000))
  return float(np.clip(1/(2*np.pi*freq*220e-9)-1800,0,47000))
 return float(np.clip(1/(2*np.pi*freq*np.sqrt(6.8e-9*3.3e-9))-(680 if model==1 else 470),0,10000))

if __name__=='__main__':
 from spice_reference import Spice
 from circuit_state_space import discretize,digital_response
 from pathlib import Path
 import json
 rows=[];spice=Spice()
 for model in range(3):
  for hp in (False,True):
   for r in ((0,1000,10000,47000) if hp else (0,1000,10000)):
    c=(highpass if hp else lowpass)(model,r);f,h=spice.ac(c,'out');ref=c.solve(f,'out')
    err=float(abs(20*np.log10(abs(h/ref))).max())
    state=discretize(c,176400);radius=float(abs(np.linalg.eigvals(state[0])).max())
    assert err<.001 and radius<1
    db=20*np.log10(abs(c.solve(np.array([20,100,1000,10000,20000]),'out')))
    row=dict(model=model,highpass=hp,resistance=r,spice_max_error_db=err,pole_radius=radius,states=len(state[1]),gain_at_20_100_1k_10k_20k=db.tolist());rows.append(row)
    print(model,hp,r,'states',len(state[1]),'SPICE error',err,flush=True)
 Path(__file__).with_name('filter-circuit-validation.json').write_text(json.dumps(rows,indent=2))
