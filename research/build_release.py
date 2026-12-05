"""Build the distributable from Package only, including matching documentation.

Run with REAPER closed after native verification. Does not alter user projects,
preferences, or the installed resource directory.
"""
from pathlib import Path
import hashlib,json,zipfile,re,subprocess,shutil
root=Path(__file__).resolve().parent.parent
package=root/'Package'
check=subprocess.run(['powershell','-NoProfile','-Command',"@(Get-Process -Name reaper -ErrorAction SilentlyContinue).Count"],capture_output=True,text=True,check=True)
assert check.stdout.strip()=='0','Close REAPER before building the release archive.'
script=package/'Scripts/Ehrin Stage Mixer/Ehrin Stage Mixer.lua'
version=re.search(r'^-- @version ([0-9.]+)',script.read_text(encoding='utf-8-sig'),re.M).group(1)
installer=(package/'Install Ehrin Stage Mixer.lua').read_text(encoding='utf-8-sig')
assert f'Matching payload version {version},' in installer
for name in ('Processing Notes.md','Read Me.txt'):
 shutil.copyfile(package/name,package/'Scripts/Ehrin Stage Mixer'/name)
shutil.copyfile(package/'Processing Notes.md',root/'research/processing-notes.md')
payload=installer.split('local files={',1)[1].split('}',1)[0]
for name in re.findall(r"'([^']+)'",payload):assert (package/name).is_file(),name
manifest=[]
for p in sorted(package.rglob('*')):
 if p.is_file() and p.name!='Release Manifest.json':
  assert p.suffix.lower() not in ('.wav','.pdf','.pyc'),p
  manifest.append(dict(path=p.relative_to(package).as_posix(),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest()))
(package/'Release Manifest.json').write_text(json.dumps(dict(version=version,files=manifest),indent=2),encoding='utf-8')
archive=root/'Console.zip'
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
 for p in sorted(package.rglob('*')):
  if p.is_file():z.write(p,p.relative_to(package).as_posix())
with zipfile.ZipFile(archive) as z:
 assert z.testzip() is None
 for item in manifest:assert hashlib.sha256(z.read(item['path'])).hexdigest()==item['sha256']
result=dict(version=version,archive=str(archive),bytes=archive.stat().st_size,sha256=hashlib.sha256(archive.read_bytes()).hexdigest(),files=len(manifest)+1)
(root/'release-build-result.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
