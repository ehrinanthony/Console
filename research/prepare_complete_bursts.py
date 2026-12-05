"""Complete diagnostic grid, predeclared without any additional fitting."""
from download_hardware_calibration import download,root
from concurrent.futures import ThreadPoolExecutor
import json,hashlib
meta=json.loads((root/'metadata/metadata_permutation.json').read_text())
assert len(meta)==90
paths=[f'calibration_signals/cv/{m["permutation_id"]}/burst_1000Hz_{d:g}sec_{m["permutation_id"]}.wav' for m in meta for d in (.01,.1,1)]
manifest=dict(selection='All 90 hardware switch combinations and all three 1 kHz burst lengths. Diagnostic grid includes calibration examples. Constants remain frozen; p059 schematic correction is explicitly carried forward.',paths=paths)
(root/'complete-burst-selection.json').write_text(json.dumps(manifest,indent=2))
with ThreadPoolExecutor(max_workers=4) as pool:
 for path,size in pool.map(download,paths):print(path,size,flush=True)
manifest['files']=[dict(path=p,bytes=(root/p).stat().st_size,sha256=hashlib.sha256((root/p).read_bytes()).hexdigest()) for p in paths]
(root/'complete-burst-selection.json').write_text(json.dumps(manifest,indent=2))
