"""Package checked-in binaries/assets; does not rebuild or modify installed apps."""
from pathlib import Path
import hashlib,json,re,subprocess,sys,zipfile,shutil
ROOT=Path(__file__).resolve().parents[1];PKG=ROOT/'Package';VERSION='6.46'
manifest=PKG/'Release Manifest.json'
payload=sorted(p.relative_to(PKG).as_posix() for folder in ['Scripts','Effects','ColorThemes','UserPlugins'] for p in (PKG/folder).rglob('*') if p.is_file())
installer=PKG/'Install Ehrin Stage Mixer.lua'
s=installer.read_text(encoding='utf-8')
s=re.sub(r'local files=\{.*?\}\nlocal pending',lambda _:"local files={\n"+''.join(" '"+name+"',\n" for name in payload)+"}\nlocal pending",s,flags=re.S)
installer.write_text(s,encoding='utf-8')
entries=[]
for p in sorted(PKG.rglob('*')):
    if p.is_file() and p!=manifest:
        entries.append({'path':p.relative_to(PKG).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
manifest.write_text(json.dumps({'version':VERSION,'files':entries},indent=2)+'\n',encoding='utf-8')
subprocess.run([sys.executable,'-X','utf8',str(ROOT/'tools/check.py')],check=True,cwd=ROOT)
out=ROOT/'dist';out.mkdir(exist_ok=True)
binary=out/f'Console-{VERSION}-Windows-x64.zip'
with zipfile.ZipFile(binary,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
    for p in sorted(PKG.rglob('*')):
        if p.is_file():z.write(p,p.relative_to(PKG).as_posix())
source=out/f'Console-{VERSION}-Source.zip'
skip={'.git','.cache','dist','__pycache__','python-deps','.venv','zig-cache'}
with zipfile.ZipFile(source,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
    for p in sorted(ROOT.rglob('*')):
        rel=p.relative_to(ROOT)
        if p.is_file() and not any(part in skip for part in rel.parts):z.write(p,'Console-'+VERSION+'/'+rel.as_posix())
subprocess.run([sys.executable,str(ROOT/'tools/update_configzip.py')],check=True,cwd=ROOT)
config=out/f'Console-{VERSION}-Cross-Platform.ReaperConfigZip'
shutil.copy2(ROOT.parent/'output'/config.name,config)
for p in [binary,source,config]:
    with zipfile.ZipFile(p) as z:assert z.testzip() is None
(out/'SHA256SUMS.txt').write_text(''.join(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+p.name+'\n' for p in [binary,source,config]),encoding='utf-8')
print('Created Windows package, source archive and SHA256SUMS.txt in dist/')
