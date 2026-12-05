from e_series_reference import e_pair,np
from scipy.optimize import minimize_scalar, least_squares
from pathlib import Path
import json

def peak_gain(black,high,outer,trim):
    c=e_pair(black=black,high=high,outer_gain=int(outer),mid_gain=int(not outer),q=1,bell=True,outer_trim=trim if outer else 3000,mid_trim=250 if outer else trim)
    bounds=(np.log(20 if not high else 500),np.log(1000 if not high and outer else 10000))
    def gain(lf):return float(20*np.log10(abs(c.solve([np.exp(lf)],'out')[0])))
    fit=minimize_scalar(lambda f:-gain(f),bounds=bounds,method='bounded')
    return -fit.fun,float(np.exp(fit.x))

if __name__=='__main__':
    rows=[]
    for black in (False,True):
     for high in (False,True):
      for outer in (False,True):
       target=18 if black else 15
       frequency=(10000 if outer else 3000) if high else (100 if outer else 1000)
       if not black and outer:
        measured,f=peak_gain(black,high,outer,0)
        rows.append(dict(black=black,high=high,outer=outer,trim_ohms=0,peak_db=measured,frequency=f,calibration='Fixed Set Q Link; no factory outer-band adjustment'))
        continue
       def objective(v):
        resistance,trim_value=v
        c=e_pair(black=black,high=high,outer_gain=int(outer),mid_gain=int(not outer),q=1,bell=True,outer_r=resistance if outer else 10000,mid_r=10000 if outer else resistance,outer_trim=trim_value if outer else 0,mid_trim=250 if outer else trim_value)
        h=c.solve(frequency*np.exp(np.array([-.001,0,.001])),'out')
        db=20*np.log10(abs(h))
        return [db[1]-target,(db[2]-db[0])/.002]
       initial_trim=1000 if outer else 250
       _,initial_peak=peak_gain(black,high,outer,initial_trim)
       initial_resistance=np.clip(15000*initial_peak/frequency-5000,1,49999)
       fit=least_squares(objective,[initial_resistance,initial_trim],bounds=([0,0],[50000,10000 if outer else 500]),xtol=1e-11,ftol=1e-11,gtol=1e-11,diff_step=1e-4)
       assert np.max(abs(fit.fun))<.001,fit
       rows.append(dict(black=black,high=high,outer=outer,trim_ohms=float(fit.x[1]),peak_db=target,frequency=frequency,frequency_pot_ohms=float(fit.x[0]),calibration='SSL 611 factory gain and center-frequency procedure'))
    print(json.dumps(rows,indent=2))
    (Path(__file__).parent/'e-calibration.json').write_text(json.dumps(rows,indent=2))
