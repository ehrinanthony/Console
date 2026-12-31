"""Build separate Windows CLAP and portable JSFX payloads from Console's shared sources."""
from pathlib import Path
import hashlib
import json
import re
import zipfile

ROOT = Path(__file__).resolve().parents[1]
PKG = ROOT / 'Package'
MANIFEST = PKG / 'Release Manifest.json'
UI = 'Scripts/Ehrin Stage Mixer/'

def runtime_files():
    # Ignore local linker outputs that are absent in a clean Git checkout.
    return (p for p in PKG.rglob('*') if p.is_file() and p!=MANIFEST
            and p.suffix.lower() not in {'.lib','.pdb','.obj','.exp'})

def refresh_manifest():
    files = []
    legacy = []
    for path in sorted(runtime_files()):
        data = path.read_bytes()
        files.append(dict(path=path.relative_to(PKG).as_posix(), bytes=len(data),
                          sha256=hashlib.sha256(data).hexdigest()))
        if path.parent == PKG/'Effects/Ehrin' and path.suffix == '.jsfx':
            legacy.append(dict(name=path.name, description=data.splitlines()[0].decode('utf-8-sig')))
    assert len(legacy) == 89
    MANIFEST.write_bytes((json.dumps(dict(version='7.0',files=files,legacyJSFX=legacy),indent=2)+'\n').encode())

def windows_zip(target):
    manifest = json.loads(MANIFEST.read_bytes())
    files = [e for e in manifest['files'] if not e['path'].startswith('Effects/')
             and e['path'] != 'Install Ehrin Stage Mixer.lua']
    manifest['files'] = files
    manifest['edition'] = 'Windows x64'
    with zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for e in files:
            z.write(PKG/e['path'],e['path'])
        z.writestr(MANIFEST.name,json.dumps(manifest,indent=2))
    with zipfile.ZipFile(target) as z:
        assert json.loads(z.read(MANIFEST.name)) == manifest
        assert not any(n.endswith('.jsfx') for n in z.namelist())
        assert set(n for n in z.namelist() if n.endswith('.clap')) == {'CLAP/ConsoleFX.clap','CLAP/ConsoleTape.clap'}
        for e in files:
            assert hashlib.sha256(z.read(e['path'])).hexdigest() == e['sha256'], e['path']

# Tape.jsfx is the independent Silky saturation processor. Keep it and Vintage Exciter.
WINDOWS_ONLY = {'Effects/Ehrin/Console_Tape.jsfx'} | {UI+n for n in (
    'native_fx.lua','tape_engine.lua','tape_ui.lua','vintage_tape.lua',
    'classic/Console-Tape-244.png','classic/Console-Tape-500.png','classic/Tape-UI.png',
    'classic/tape610.png','classic/tapeISA.png','classic/Vintage-Tape.png')}

def cross_platform(payload):
    result = {}
    for name,data in payload.items():
        if name in WINDOWS_ONLY:
            continue
        if name.startswith(UI) and name.endswith('.lua'):
            # Windows code remains ordinary Lua in the source checkout.
            text = data.decode('utf8')
            if '--@windows' in text:
                text = re.sub(r'(?ms)^ *--@windows\r?\n.*?^ *--@endwindows\r?\n','',text)
                text = re.sub(r'(?m)^ *--@portable ', '', text)
                assert '--@'+'windows' not in text and '--@endwindows' not in text, name
                data = text.encode('utf8')
            for token in ('tape_engine.lua','tape_ui.lua','native_fx.lua','globalTapeView','E.toggleTape','tapeUI.','Console_Tape.jsfx','ConsoleTape.clap'):
                assert token not in text, (name,token)
        if name == UI+'Read Me.txt':
            text = data.decode('utf8').replace('\r\n','\n')
            text = text[:text.index('## Mixing Larger Sessions')]+text[text.index('## Roominator'):]
            text = 'Console 7.0 - Cross-Platform JSFX Edition\n\n'+text[text.index('## Custom controls'):]
            text = text[:text.index('\nOPEN THE MIXER\n')]+"""
INSTALL
Import the cross-platform ReaperConfigZip in REAPER Preferences with Scripts,
Effects and the optional theme. In the Action List, load and run
Scripts/Ehrin Stage Mixer/Ehrin Stage Mixer.lua. Assign a shortcut if desired.
This edition uses 88 JSFX processors and has no shared Tape deck. Silky and
Vintage Exciter are available in Custom. No CLAP installation is required.
Use one edition per REAPER resource folder.

"""+text[text.index('CONTROLS\nDrag a knob'):]
            text = text.replace('the Windows x64 dependency and its MIT license are included under UserPlugins.',
                                'install the optional extension for your platform separately.')
            text = text.replace('Reinstalling backs up changed versions\ninside Scripts/Ehrin Stage Mixer/Backups before replacing them.', 'Back up your existing settings before importing.')
            data = text.encode()
        result[name] = data
    assert not WINDOWS_ONLY.intersection(result)
    assert not any(n.endswith('.clap') for n in result)
    assert sum(n.startswith('Effects/Ehrin/') and n.endswith('.jsfx') for n in result)==88
    return result
