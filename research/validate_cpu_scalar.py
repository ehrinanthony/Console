from circuit_reference import np
from scipy.io import wavfile
from pathlib import Path
import csv,json,statistics
root=Path(__file__).resolve().parent.parent
rows=list(csv.DictReader((root/'tests/cpu-v56-scalar.tsv').open(),delimiter='\t'))
assert len(rows)==24,len(rows)
report=[]
for case in ('Brown','Black','Sub','Filters'):
    selected=[r for r in rows if r['case']==case]
    baseline=next(r for r in selected if r['variant']=='baseline')
    sr,reference=wavfile.read(baseline['file'])
    base_time=statistics.median(float(r['seconds']) for r in selected if r['variant']=='baseline')
    for variant in ('baseline','scalar','scalar_stream'):
        times=[];error=0.
        for r in selected:
            if r['variant']!=variant:continue
            rate,audio=wavfile.read(r['file'])
            assert rate==sr and audio.shape==reference.shape
            assert np.isfinite(audio).all()
            error=max(error,float(np.max(np.abs(audio.astype(float)-reference.astype(float)))))
            times.append(float(r['seconds']))
        assert error<=1e-7,(case,variant,error)
        median=statistics.median(times)
        report.append(dict(case=case,variant=variant,seconds=median,reduction_percent=100*(1-median/base_time),max_sample_difference=error,times=times))
(root/'research/cpu-v56-scalar-screening.json').write_text(json.dumps(report,indent=2))
for r in report:print(f"{r['case']:8} {r['variant']:10} {r['seconds']:.3f}s {r['reduction_percent']:+.1f}% diff={r['max_sample_difference']:.3g}")
