from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent/'libs'))
import numpy as np
import json
from scipy.io import wavfile
root=Path(__file__).resolve().parent.parent
lines=(root/'tests/dynamic-automation-files.tsv').read_text().splitlines();assert len(lines)==4
data={k:wavfile.read(p)[1].astype(float) for k,p in (line.split('\t') for line in lines)}
rows=[]
for model in (0,1):
    a=data[f'reference,{model}'];b=data[f'efficient,{model}']
    assert np.isfinite(b).all() and b.shape==a.shape
    row=dict(model=model,reference_peak=float(abs(a).max()),efficient_peak=float(abs(b).max()),peak_ratio=float(abs(b).max()/abs(a).max()),right_leakage=float(abs(b[:,1]).max()),rms_ratio=float(np.sqrt(np.mean(b*b)/np.mean(a*a))))
    assert row['right_leakage']==0 and row['peak_ratio']<1.25 and .8<row['rms_ratio']<1.25,row
    rows.append(row);print(row)
(root/'research/dynamic-eq/automation-analysis.json').write_text(json.dumps(rows,indent=2))
