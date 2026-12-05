"""Select first/middle/last clips, three settings, before viewing model errors."""
from download_hardware_calibration import download,root,BASE
import sys,json,hashlib
sys.path.insert(0,str(root.parent/'libs'))
import pyarrow.parquet as pq
from concurrent.futures import ThreadPoolExecutor
clips=pq.read_table(root/'metadata/metadata_clips.parquet').to_pylist()
clips=sorted(clips,key=lambda r:r['id'])
chosen=[clips[i]['id'] for i in (0,len(clips)//2,len(clips)-1)]
rows=[r for r in pq.read_table(root/'metadata/metadata_main.parquet').to_pylist() if r['clip_id'] in chosen and r['permutation_id'] in ('p000','p012','p082')]
paths=sorted({r[k] for r in rows for k in ('audio_in_path','cv_path')})
with ThreadPoolExecutor(max_workers=4) as pool:
    for name,size in pool.map(download,paths):print(name,size,flush=True)
manifest=[dict(path=p,bytes=(root/p).stat().st_size,sha256=hashlib.sha256((root/p).read_bytes()).hexdigest()) for p in paths]
(root/'music-validation-selection.json').write_text(json.dumps(dict(selection='First, middle, last sorted clip IDs; p000, p012, p082 chosen before inspecting errors',source=BASE,license='Dataset CC-BY-4.0; research use, do not redistribute music files',rows=rows,files=manifest),indent=2))
