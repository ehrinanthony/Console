from circuit_reference import *
from scipy.io import wavfile
import json
root=Path(__file__).parent
lines=(root.parent/'tests/df2t-automation-files.tsv').read_text().splitlines();assert len(lines)==6
data={k:wavfile.read(p)[1] for k,p in (line.split('\t') for line in lines)}
rows=[]
for model in range(3):
 a=data[f'df1,{model}'];b=data[f'df2t,{model}'];assert a.shape==b.shape and np.isfinite(b).all()
 difference=b.astype(float)-a
 row=dict(model=model,peak=float(abs(b).max()),absolute_sample_error=float(abs(difference).max()),relative_rms_error=float(np.sqrt(np.mean(difference**2)/np.mean(a.astype(float)**2))),right_channel_leakage=float(abs(b[:,1]).max()))
 assert row['relative_rms_error']<1e-6 and row['right_channel_leakage']==0,row
 rows.append(row);print(row)
(root/'df2t-automation-validation.json').write_text(json.dumps(rows,indent=2))
