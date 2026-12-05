from circuit_reference import np,Path
import csv,json
from scipy.io import wavfile
folder=Path(__file__).parent/'dynamic-eq'
rows=list(csv.DictReader((folder/'compatibility.tsv').open(),delimiter='\t'));out=[]
assert len(rows)==20
for b in rows:
 if b['kind']!='Efficient':continue
 a=next(x for x in rows if x['kind']=='Reference' and x['id']==b['id']);sr,x=wavfile.read(a['file']);_,y=wavfile.read(b['file'])
 assert x.shape==y.shape
 delta=float(abs(x.astype(float)-y).max());assert delta==0,(b['id'],delta)
 out.append(dict(id=int(b['id']),sample_rate=sr,max_sample_difference=delta))
assert len(out)==10
(folder/'compatibility-analysis.json').write_text(json.dumps(out,indent=2))
print('PASS: ten legacy-path pairs matched bit-for-bit.')
