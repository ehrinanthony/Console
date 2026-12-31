"""Bundle the Windows plug-in with its licenses and verify the archive."""
from pathlib import Path
import hashlib,zipfile
root=Path(__file__).resolve().parents[1]
dest=root.parent/'output/Console-FX-Native-1.1.0-Windows-x64.zip'
dest.parent.mkdir(exist_ok=True,parents=True)
paths=[root/'dist/ConsoleFX.clap',root/'LICENSE',root/'native-fx/WDL-NOTICES.txt',root/'native-fx/README.md',
       root/'native-tape/CLAP-LICENSE.txt',*sorted((root/'Package/Effects/Ehrin').glob('*-LICENSE.txt'))]
paths.extend(root/'Package/Native Notices'/name for name in ['Lato-OFL.txt','STB-LICENSE.txt'])
assert len(paths)==10
with zipfile.ZipFile(dest,'w',compression=zipfile.ZIP_DEFLATED) as z:
    for p in paths:z.write(p,p.name)
with zipfile.ZipFile(dest) as z:
    assert z.testzip() is None
    for p in paths:assert z.read(p.name)==p.read_bytes()
print('Verified',dest,len(paths),'files')
print('CLAP SHA256',hashlib.sha256(paths[0].read_bytes()).hexdigest())
