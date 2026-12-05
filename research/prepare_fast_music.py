"""Predeclare additional fast 10:1 music stress cases; no new calibration."""
from download_hardware_calibration import download,root
from concurrent.futures import ThreadPoolExecutor
import json,hashlib
meta=json.loads((root/'metadata/metadata_permutation.json').read_text());rows=[]
for pid in ('p018','p070','p071'):
 m=next(x for x in meta if x['permutation_id']==pid)
 assert m['ratio']==10 and m['attack_time_nom_sec']<=.0003
 for clip in ('clip_00000','clip_00109','clip_00218'):
  rows.append(dict(clip_id=clip,permutation_id=pid,audio_in_path=f'audio_in/{clip}.wav',cv_path=f'cv/{pid}/{clip}_{pid}.wav',ratio=m['ratio'],attack_time_nom_sec=m['attack_time_nom_sec'],release_time_nom_sec=m['release_time_nom_sec']))
manifest=dict(selection='Same first/middle/last clips at p018, p070, p071; selected to stress fast 10:1 behavior before inspecting these music errors. No new fit.',rows=rows)
(root/'fast-music-validation-selection.json').write_text(json.dumps(manifest,indent=2))
paths=sorted(set(p for r in rows for p in (r['audio_in_path'],r['cv_path'])))
with ThreadPoolExecutor(max_workers=4) as pool:
 for p,size in pool.map(download,paths):print(p,size,flush=True)
manifest['files']=[dict(path=p,bytes=(root/p).stat().st_size,sha256=hashlib.sha256((root/p).read_bytes()).hexdigest()) for p in paths]
(root/'fast-music-validation-selection.json').write_text(json.dumps(manifest,indent=2))
