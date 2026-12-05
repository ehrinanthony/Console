"""Download only the public calibration subset, never the full music dataset."""
from pathlib import Path
import urllib.request,json,hashlib,sys
from concurrent.futures import ThreadPoolExecutor

REPO='bthomp23/SSL_bus_compressor_control_voltage_dataset'
BASE='https://huggingface.co/datasets/'+REPO+'/resolve/main/'
root=Path(__file__).parent/'hardware-data'
root.mkdir(exist_ok=True)

def download(path):
    target=root/path
    if target.exists():return path,target.stat().st_size
    target.parent.mkdir(parents=True,exist_ok=True)
    data=urllib.request.urlopen(BASE+path,timeout=90).read()
    target.write_bytes(data)
    return path,len(data)

if __name__=='__main__':
    paths=sys.argv[1:]
    if not paths:
        paths=['README.md']+['metadata/'+n+'.parquet' for n in ('metadata_cal','metadata_cal_inputs','metadata_comp_vals','metadata_permutation')]
    with ThreadPoolExecutor(max_workers=4) as pool:
        for name,size in pool.map(download,paths):print(name,size)
    manifest=[]
    for f in root.rglob('*'):
        if f.is_file() and f.name!='manifest.json':manifest.append(dict(path=f.relative_to(root).as_posix(),bytes=f.stat().st_size,sha256=hashlib.sha256(f.read_bytes()).hexdigest()))
    (root/'manifest.json').write_text(json.dumps(dict(source=BASE,license='CC-BY-4.0; see README and original paper',files=manifest),indent=2))
