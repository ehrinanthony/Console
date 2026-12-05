"""Predeclare further validation; production constants remain frozen."""
from download_hardware_calibration import download,root
from concurrent.futures import ThreadPoolExecutor
import json,hashlib
meta=json.loads((root/'metadata/metadata_permutation.json').read_text())
ids=[m['permutation_id'] for m in meta if m['attack_time_nom_sec']==.03]
assert len(ids)==15
paths=[f'calibration_signals/cv/{pid}/burst_1000Hz_{duration:g}sec_{pid}.wav' for pid in ids for duration in (.01,.1,1)]
paths+=['calibration_signals/audio_in/MLS_30sec.wav']+[f'calibration_signals/cv/{pid}/MLS_30sec_{pid}.wav' for pid in ('p000','p012','p082')]
manifest=dict(selection='All 15 thirty-millisecond attack permutations, all three burst lengths; MLS at the same three preselected music settings. No calibration or tuning on these examples.',permutations=ids,paths=paths)
(root/'extended-validation-selection.json').write_text(json.dumps(manifest,indent=2))
with ThreadPoolExecutor(max_workers=4) as pool:
 for path,size in pool.map(download,paths):print(path,size,flush=True)
manifest['files']=[dict(path=p,bytes=(root/p).stat().st_size,sha256=hashlib.sha256((root/p).read_bytes()).hexdigest()) for p in paths]
(root/'extended-validation-selection.json').write_text(json.dumps(manifest,indent=2))
