"""Package only the native output for the selected platform."""
from pathlib import Path
import sys,platform,hashlib,zipfile,shutil
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tools'))
from editions import PKG,UI,refresh_manifest,windows_zip
target='linux' if '--cross-linux' in sys.argv else {'Darwin':'macos','Linux':'linux','Windows':'windows'}[platform.system()]
name={'windows':'Windows-x64','linux':'Linux-x64','macos':'macOS-Universal'}[target]
dest=root/'dist'/f'Console-7.0-Native-{name}.zip'
binary=root/'dist'/target
plugins=['ConsoleFX','ConsoleTape']
for plugin in plugins:
    path=binary/(plugin+'.clap')
    if target=='macos':path=path/'Contents/MacOS'/plugin
    magic={'windows':b'MZ','linux':b'\x7fELF','macos':b'\xca\xfe\xba\xbe'}[target]
    with path.open('rb') as stream:assert stream.read(len(magic))==magic
if target=='windows':
    for plugin in plugins:shutil.copy2(binary/(plugin+'.clap'),PKG/'CLAP')
    refresh_manifest()
    windows_zip(dest)
else:
    notes=f"""Console 7.0 Native for {name}

Close REAPER. In Terminal, enter the extracted folder and run
    bash "Install Console.sh"
The installer verifies the archive contents and saves replaced files under
Console Archives in your REAPER resource folder. For custom paths set
REAPER_RESOURCE_PATH and CONSOLE_CLAP_PATH before running it.
Load Scripts/Ehrin Stage Mixer/Ehrin Stage Mixer.lua in the Action List.
Confirm Console Tape Native and Console Native FX appear in your FX browser.
Use a fresh project and keep Tape instances in the same REAPER process.
Install js_ReaScriptAPI separately for window maximization. Use the portable
Console menus. The optional Windows menu extension is Windows-only.
"""
    notes+=('macOS 11 or later. Local ad hoc signature only. macOS may block downloaded plugins.\n' if target=='macos' else 'Requires x86-64 Linux with X11 or XWayland and libX11.\n')
    hashes={}
    def put(name,data,executable=False):
        item=zipfile.ZipInfo(name)
        item.create_system=3
        item.external_attr=(0o100755 if executable else 0o100644)<<16
        z.writestr(item,data,compress_type=zipfile.ZIP_DEFLATED)
        hashes[name]=hashlib.sha256(data).hexdigest()
    with zipfile.ZipFile(dest,'w') as z:
        put('Platform.txt',b'Darwin\n' if target=='macos' else b'Linux\n')
        put('Install Console.sh',(root/'native-platform/install.sh').read_text(encoding='utf-8-sig').encode(),True)
        put('Read Me.txt',notes.encode())
        for name in ['LICENSE','THIRD_PARTY_NOTICES.md','Processing Notes.md','Ctrl+M Ehrin Mixer.ReaperKeyMap']:
            put(name,(PKG/name).read_bytes())
        for folder in ['Scripts','ColorThemes','Native Notices']:
            for p in sorted((PKG/folder).rglob('*')):
                if not p.is_file():continue
                name=p.relative_to(PKG).as_posix()
                data=p.read_bytes()
                if name==UI+'Read Me.txt':
                    body=p.read_text(encoding='utf-8-sig')
                    body=body[body.index('## Custom controls'):]
                    body=body.replace('The included Windows x64 js_ReaScriptAPI extension','The optional js_ReaScriptAPI extension').replace('the Windows x64 dependency and its MIT license are included under UserPlugins.','install the extension separately for your platform.')
                    data=(notes+'\n'+body).encode()
                put(name,data)
        for plugin in plugins:
            path=binary/(plugin+'.clap')
            for p in sorted(path.rglob('*')) if path.is_dir() else [path]:
                if p.is_file():put('CLAP/'+p.relative_to(binary).as_posix(),p.read_bytes(),target=='linux' or p.parent.name=='MacOS')
        z.writestr('SHA256SUMS.txt',''.join(f'{digest}  {key}\n' for key,digest in hashes.items()))
    with zipfile.ZipFile(dest) as z:
        assert not any(n.lower().endswith(('.jsfx','.dll','.exe','.pdb','.lib')) for n in z.namelist())
        for n in ['native_fx.lua','tape_engine.lua','tape_ui.lua','vintage_tape.lua']:assert UI+n in hashes
        for n,digest in hashes.items():assert hashlib.sha256(z.read(n)).hexdigest()==digest
print('Verified',dest)
