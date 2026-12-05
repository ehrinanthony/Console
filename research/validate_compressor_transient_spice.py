"""Reproducible transient cross-check against the independent ngspice netlist."""
from compressor_spice import netlist,run,Spice,np,VCA_DB_PER_V,ATTACK_R,RELEASE_R
from compressor_diodes import simulate_diodes,source_table
from pathlib import Path
import json

s=Spice();rows=[];sr=192000;duration=.1
times=np.arange(round(duration*sr))/sr;x=np.sin(2*np.pi*1000*times)
for ratio,attack,release in ((2,0,0),(4,0,0),(10,0,0),(4,5,0),(4,0,4),(4,5,4)):
    t,cv=run(s,netlist(ratio=ratio,attack=attack,release=release,duration=duration))
    actual=-np.interp(times,t,cv)*VCA_DB_PER_V
    auto=release==4
    pred,res=simulate_diodes(x,sr,ATTACK_R[attack],91000 if auto else RELEASE_R[release],.47e-6,750000,6.8e-6 if auto else 0.,source_table(ratio,r43=1600000),vca=VCA_DB_PER_V,oversample=1,control_tau=93.97e-7)
    error=pred-actual
    row=dict(ratio=ratio,attack_index=attack,release_index=release,rmse_db=float(np.sqrt(np.mean(error**2))),max_error_db=float(abs(error).max()),max_solver_residual_volts=res)
    print(row,flush=True);rows.append(row)
    assert row['rmse_db']<.01 and row['max_error_db']<.04,row
Path(__file__).with_name('compressor-transient-spice-validation.json').write_text(json.dumps(rows,indent=2))
