from circuit_reference import *
from scipy.io import wavfile
import json
root=Path(__file__).resolve().parent.parent
rows=[]
for new,old,count in [('deferred-init-eq-files.tsv','correction-eq-files.tsv',6),('deferred-init-compressor-files.tsv','correction-end-to-end-compressor-files.tsv',6)]:
 previous=dict(line.split('\t') for line in (root/'tests'/old).read_text().splitlines())
 current=dict(line.split('\t') for line in (root/'tests'/new).read_text().splitlines());assert len(current)==count
 for key,path in current.items():
  sr,a=wavfile.read(path);sr0,b=wavfile.read(previous[key]);assert sr==sr0 and a.shape==b.shape
  assert np.isfinite(a).all()
  error=float(np.max(np.abs(a.astype(float)-b.astype(float))))
  assert error<1e-7,(key,error)
  rows.append(dict(test=new,setting=key,max_sample_difference=error))
(root/'research/deferred-init-audio-validation.json').write_text(json.dumps(rows,indent=2))
print('PASS',len(rows),'native renders; maximum sample difference',max(r['max_sample_difference'] for r in rows))
