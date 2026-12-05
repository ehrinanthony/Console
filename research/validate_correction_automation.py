"""Check finite response, leakage and peak behavior under abrupt automation.

The corrected and baseline signals intentionally differ; this is not a null test.
"""
from circuit_reference import *
from scipy.io import wavfile
import json
root=Path(__file__).parent
lines=(root.parent/'tests/correction-automation-files.tsv').read_text().splitlines();assert len(lines)==6
data={k:wavfile.read(p)[1] for k,p in (line.split('\t') for line in lines)}
rows=[]
for model in range(3):
 a=data[f'baseline,{model}'].astype(float);b=data[f'corrected,{model}'].astype(float)
 assert a.shape==b.shape and np.isfinite(b).all()
 row=dict(model=model,baseline_peak=float(abs(a).max()),corrected_peak=float(abs(b).max()),
          relative_rms_difference=float(np.sqrt(np.mean((a-b)**2)/np.mean(a**2))),
          peak_difference=float(abs(a-b).max()),right_channel_leakage=float(abs(b[:,1]).max()),
          peak_ratio=float(abs(b).max()/abs(a).max()))
 assert row['right_channel_leakage']==0 and row['peak_ratio']<1.25,row
 rows.append(row);print(row)
(root/'correction-automation-validation.json').write_text(json.dumps(rows,indent=2))
