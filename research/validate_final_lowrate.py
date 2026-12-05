"""At 48 kHz/1x, the new correction deliberately remains a compensated delay."""
from circuit_reference import *
from scipy.io import wavfile
import json
root=Path(__file__).parent
lines=(root.parent/'tests/final-lowrate-files.tsv').read_text().splitlines();assert len(lines)==6
data={k:wavfile.read(p)[1] for k,p in (line.split('\t') for line in lines)};rows=[]
for model in range(3):
 a=data[f'baseline,{model}'].astype(float);b=data[f'corrected,{model}'].astype(float)
 assert a.shape==b.shape and np.isfinite(b).all()
 row=dict(model=model,max_sample_error=float(abs(a-b).max()),relative_rms_error=float(np.sqrt(np.mean((a-b)**2)/np.mean(a**2))))
 assert row['max_sample_error']<1e-6 and row['relative_rms_error']<1e-6,row
 rows.append(row);print(row)
(root/'final-lowrate-validation.json').write_text(json.dumps(rows,indent=2))
