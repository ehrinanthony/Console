"""Independent ngspice check and randomized stability for E-series models."""
from e_series_reference import e_pair,np
from spice_reference import Spice
from circuit_state_space import discretize
from pathlib import Path
import json

root=Path(__file__).parent
cal=json.loads((root/'e-calibration.json').read_text())
def trim(b,h,o):return next(v['trim_ohms'] for v in cal if v['black']==b and v['high']==h and v['outer']==o)

spice=Spice();rows=[];rng=np.random.default_rng(82242)
for i in range(120):
 b=bool(i%2);h=bool(i//2%2);bell=bool(i//4%2)
 eg,mg=rng.uniform(-1,1,2);er,mr=rng.uniform(0,50000,2);q=rng.uniform()
 if i<24:eg=(-1,0,1)[i//8];mg=-eg;q=(0,.5,1)[i//8]
 c=e_pair(b,h,eg,mg,er,mr,q,bell,trim(b,h,True),trim(b,h,False))
 f,sp=spice.ac(c,'out');ref=c.solve(f,'out')
 err=float(np.max(abs(20*np.log10(abs(sp/ref)))))
 assert err<.002,(i,err)
 radii=[]
 for sr in (44100,48000,96000,192000):
  state=discretize(c,sr);radius=float(np.max(abs(np.linalg.eigvals(state[0]))))
  assert radius<1,(i,sr,radius)
  radii.append(radius)
 rows.append(dict(black=b,high=h,bell=bell,outer_position=eg,mid_position=mg,outer_resistance=er,mid_resistance=mr,q=q,max_spice_db_error=err,pole_radii=radii))
(root/'e-reference-validation.json').write_text(json.dumps(rows,indent=2))
print('PASS',len(rows),'settings; ngspice maximum dB error',max(r['max_spice_db_error'] for r in rows))
