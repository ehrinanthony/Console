from circuit_reference import np
from scipy.io import wavfile
from pathlib import Path
import csv,json
root=Path(__file__).resolve().parent.parent
rows=list(csv.DictReader((root/'tests/cpu-v56-validation.tsv').open(),delimiter='\t'))
assert len(rows)==108,len(rows)
assert (root/'tests/runtime/Effects/Ehrin/console_filters_final.jsfx').read_bytes()==(root/'Package/Effects/Ehrin/console_filters.jsfx').read_bytes(), 'Filters must remain unchanged'
rows=[r for r in rows if ':Filters:' not in r['case']]
assert len(rows)==84
report=[]
for key in dict.fromkeys(r['case'] for r in rows):
    pair={r['variant']:r for r in rows if r['case']==key}
    assert set(pair)=={'baseline','final'}
    sr,a=wavfile.read(pair['baseline']['file']);sr1,b=wavfile.read(pair['final']['file'])
    assert sr==sr1 and a.shape==b.shape,(key,sr,sr1,a.shape,b.shape)
    assert np.isfinite(a).all() and np.isfinite(b).all(),key
    a=a.astype(float);b=b.astype(float);diff=a-b
    peak=float(np.max(np.abs(diff)));rms=float(np.sqrt(np.mean(diff**2)))
    signal=float(np.sqrt(np.mean(a**2)));relative=rms/max(signal,1e-30)
    assert signal>1e-7,(key,'Silent test output')
    # -120 dBFS peak and relative RMS must both pass; report exact values.
    assert peak<1e-6 and relative<1e-6,(key,peak,relative)
    report.append(dict(case=key,rate=sr,frames=len(a),max_sample_difference=peak,rms_difference=rms,relative_rms=relative,baseline_rms=signal))
(root/'research/cpu-v56-audio-validation.json').write_text(json.dumps(report,indent=2))
print('PASS',len(report),'paired native cases; peak difference',max(r['max_sample_difference'] for r in report),'relative RMS',max(r['relative_rms'] for r in report))
