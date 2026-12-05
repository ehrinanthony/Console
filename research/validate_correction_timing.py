"""Summarize measured update costs; not a real-time dropout guarantee."""
from circuit_reference import *
import json
root=Path(__file__).parent;rows=[]
lines=(root.parent/'tests/correction-update-timing.tsv').read_text().splitlines();assert len(lines)==3
for line in lines:
 v=np.array(list(map(float,line.split('\t'))));model,count=v[:2];a=v[2:].reshape(-1,2)*1000
 assert len(a)==count and count>300 and np.isfinite(a).all()
 steady=a[2:]
 row=dict(model=int(model),updates=int(count),core_median_ms=float(np.median(steady[:,0])),
          correction_median_ms=float(np.median(steady[:,1])),total_median_ms=float(np.median(steady.sum(axis=1))),
          total_p95_ms=float(np.percentile(steady.sum(axis=1),95)),total_max_ms=float(steady.sum(axis=1).max()),
          initialization_update_ms=float(a[0].sum()))
 rows.append(row);print(row)
(root/'correction-update-timing.json').write_text(json.dumps(rows,indent=2))
