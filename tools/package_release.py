"""Package checked-in binaries/assets; does not rebuild or modify installed apps."""
from pathlib import Path
import hashlib,json,re,subprocess,sys,zipfile,shutil
ROOT=Path(__file__).resolve().parents[1];PKG=ROOT/'Package';VERSION='7.0'
manifest=PKG/'Release Manifest.json'
from editions import refresh_manifest, windows_zip
refresh_manifest()
subprocess.run([sys.executable,'-X','utf8',str(ROOT/'tools/check.py')],check=True,cwd=ROOT)
out=ROOT/'dist';out.mkdir(exist_ok=True)
binary=out/f'Console-{VERSION}-Windows-x64.zip'
windows_zip(binary)
(ROOT.parent/'output').mkdir(exist_ok=True)
shutil.copy2(binary,ROOT.parent/'output'/binary.name)
source=out/f'Console-{VERSION}-Source.zip'
skip={'a.out','.git','.cache','dist','__pycache__','python-deps','.venv','zig-cache'}
with zipfile.ZipFile(source,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
    for p in sorted(ROOT.rglob('*')):
        rel=p.relative_to(ROOT)
        if p.is_file() and p.suffix.lower() not in {'.lib','.pdb','.obj','.exp'} and not any(part in skip for part in rel.parts):z.write(p,'Console-'+VERSION+'/'+rel.as_posix())
subprocess.run([sys.executable,str(ROOT/'tools/update_configzip.py')],check=True,cwd=ROOT)
config=out/f'Console-{VERSION}-Cross-Platform.ReaperConfigZip'
shutil.copy2(ROOT.parent/'output'/config.name,config)
for p in [binary,source,config]:
    with zipfile.ZipFile(p) as z:assert z.testzip() is None
(out/'SHA256SUMS.txt').write_text(''.join(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+p.name+'\n' for p in [binary,source,config]),encoding='utf-8')
print('Created Windows package, source archive and SHA256SUMS.txt in dist/')
