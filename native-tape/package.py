from pathlib import Path
import zipfile
root=Path(__file__).resolve().parents[1]
dest=root.parent/'output/Console-Tape-Native-1.0.0-Windows-x64.zip'
dest.parent.mkdir(exist_ok=True)
paths=[root/'dist/ConsoleTape.clap',root/'LICENSE',root/'native-tape/README.md',root/'native-tape/CLAP-LICENSE.txt']
with zipfile.ZipFile(dest,'w',compression=zipfile.ZIP_DEFLATED) as z:
    for p in paths:z.write(p,p.name)
with zipfile.ZipFile(dest) as z:
    assert z.testzip() is None
    for p in paths:assert z.read(p.name)==p.read_bytes()
print('Verified',dest)
