from circuit_reference import *
from scipy.io import wavfile
import json
root=Path(__file__).resolve().parent.parent
rows=[]
for new,old,count,israte in [('deferred-init-rate-files.tsv','correction-rate-files.tsv',12,True),('deferred-init-quality-files.tsv','correction-eq-files.tsv',3,False)]:
 previous={}
 for line in (root/'tests'/old).read_text().splitlines():
  k,v=line.split('\t');previous[','.join(k.split(',')[:2]) if israte else k]=v
 current=dict(line.split('\t') for line in (root/'tests'/new).read_text().splitlines());assert len(current)==count
 for key,path in current.items():
  sr,a=wavfile.read(path);sr0,b=wavfile.read(previous[key]);assert sr==sr0 and a.shape==b.shape,(key,a.shape,b.shape)
  assert np.isfinite(a).all()
  error=float(np.max(np.abs(a.astype(float)-b.astype(float))))
  assert error<1e-7,(key,error)
  rows.append(dict(test=new,setting=key,max_sample_difference=error))
(root/'research/deferred-init-lifecycle-validation.json').write_text(json.dumps(rows,indent=2))
print('PASS',len(rows),'rate/quality renders; maximum sample difference',max(r['max_sample_difference'] for r in rows))
