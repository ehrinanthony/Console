from compressor_spice import netlist,Spice,ct,np
from compressor_diodes import detector_source,diode_current
from compressor_reference import VCA_DB_PER_V
from scipy.optimize import brentq
from pathlib import Path
import json

s=Spice();rows=[]
for ratio in (2,4,10):
    net=netlist(ratio=ratio).replace('Vin input 0 SIN(0 1 1000)','Vin input 0 0')
    net='\n'.join(line for line in net.splitlines() if not line.startswith(('.tran','.save','.end')))
    net+='\n.dc Vin 0 4 .02\n.save v(cv) v(input)\n.end'
    lines=net.splitlines();strings=(ct.c_char_p*(len(lines)+1))(*[line.encode() for line in lines],None)
    s.dll.ngSpice_Command(b'destroy all');s.dll.ngSpice_Circ(strings);s.dll.ngSpice_Command(b'run')
    inputs=s.vector('input');actual=-s.vector('cv');pred=[]
    rr=1/(1/180000+1/3300000)
    for amp in inputs:
        def residual(u):
            current=amp*(33000/47000)/20000*10**(-u*VCA_DB_PER_V/20)
            source=detector_source(current,ratio,r43=1600000.)
            return u-max(0,diode_current(source,820+rr))*rr
        pred.append(brentq(residual,0,100))
    error=float(np.max(abs(np.asarray(pred)-actual))*VCA_DB_PER_V)
    worst=int(np.argmax(abs(np.asarray(pred)-actual)))
    print(ratio,error,'at input',inputs[worst],'V; prediction',pred[worst],'reference',actual[worst])
    # The reduced model intentionally clamps negative GR: SPICE has ~0.0034
    # dB idle gain from reverse diode leakage. Compare active reduction too.
    active=actual*VCA_DB_PER_V>.1
    active_error=float(np.max(abs(np.asarray(pred)[active]-actual[active]))*VCA_DB_PER_V)
    assert error<.004 and active_error<.003,(ratio,error,active_error)
    rows.append(dict(ratio=ratio,cases=len(inputs),max_gr_error_db=error,active_error_db=active_error,idle_gr_db=float(actual[0]*VCA_DB_PER_V)))
Path(__file__).with_name('compressor-diodes-validation.json').write_text(json.dumps(rows,indent=2))
