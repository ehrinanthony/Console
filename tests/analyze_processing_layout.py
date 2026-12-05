from pathlib import Path
import sys,json,warnings
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'research/libs'))
from scipy.io import wavfile
import numpy as np
out=root/'tests/processing-layout/native';audio={};results=[]
assert (out/'result.txt').read_text().startswith('PASS:')
for row in (out/'renders.tsv').read_text().splitlines():
 model,pre,combined,path=row.split('\t')
 with warnings.catch_warnings():
  warnings.simplefilter('ignore');rate,data=wavfile.read(path)
 assert rate==48000 and np.isfinite(data).all()
 if data.dtype.kind=='i':data=data.astype(float)/(2**(data.dtype.itemsize*8-1))
 audio[(model,pre,combined)]=data[:96000]
for model in ('0','1'):
 for pre in ('0','1'):
  old=audio[(model,pre,'false')];new=audio[(model,pre,'true')]
  error=float(np.max(abs(old-new)))
  assert error==0,(model,pre,error)
  results.append(dict(model=model,eq_pre=pre,max_sample_error=error))
 assert np.linalg.norm(audio[(model,'0','true')]-audio[(model,'1','true')])>.01
(out/'audio-results.json').write_text(json.dumps(results,indent=2))
print('PASS: Brown and Black combined DSP matches separate processors sample-for-sample in both orders; EQ Pre changes the audio.')
