"""Refresh the existing cross-platform REAPER import archive and verify it."""
from pathlib import Path
import hashlib
import re
import zipfile
from editions import cross_platform, WINDOWS_ONLY

ROOT = Path(__file__).resolve().parents[1]
PKG = ROOT / 'Package'
ARCHIVE = ROOT.parent / 'output/Console-7.0-Cross-Platform.ReaperConfigZip'

ARCHIVE.parent.mkdir(parents=True, exist_ok=True)
flags = b'FLAGS ctheme jseffect reascript'
payload = {
    path.relative_to(PKG).as_posix(): path.read_bytes()
    for folder in ('Scripts', 'Effects', 'ColorThemes')
    for path in (PKG / folder).rglob('*') if path.is_file()
}
# REAPER imports Scripts. Console offers to copy the bridge into UserPlugins
# on Windows x64, leaving the portable menu available on every platform.
bridge = 'reaper_console_menu64.dll'
payload['Scripts/Ehrin Stage Mixer/Windows-x64/' + bridge] = (PKG / 'UserPlugins' / bridge).read_bytes()
for name in ('LICENSE', 'THIRD_PARTY_NOTICES.md'):
    payload['Scripts/Ehrin Stage Mixer/' + name] = (ROOT / name).read_bytes()

def write_archive(target, flags, payload):
    metadata = flags + b'\0' + b''.join(
        f'SHA {hashlib.sha1(data).hexdigest()} "{name}"\0'.encode('utf-8')
        for name, data in sorted(payload.items())
    )
    temporary = target.with_suffix('.ReaperConfigZip.tmp')
    with zipfile.ZipFile(temporary, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for name, data in sorted(payload.items()):
            archive.writestr(name, data)
        archive.writestr('reaper-configzip-info', metadata)
    with zipfile.ZipFile(temporary) as archive:
        assert archive.testzip() is None
        assert set(archive.namelist()) == set(payload) | {'reaper-configzip-info'}
        for name, data in payload.items():
            assert archive.read(name) == data, name
        assert archive.read('reaper-configzip-info') == metadata
        for record in metadata.split(b'\0')[1:]:
            if record:
                match = re.fullmatch(rb'SHA ([0-9a-f]{40}) "(.+)"', record)
                assert match
                assert hashlib.sha1(archive.read(match[2].decode('utf-8'))).hexdigest().encode() == match[1]
    temporary.replace(target)
    print(f'Updated {target}: verified {len(payload)} payload files and all SHA metadata.')


payload = cross_platform(payload)
write_archive(ARCHIVE, flags, payload)

# Keep the optional combined distribution synchronized with Console. Use
# Console's versions of the shared JSFX, which its current modules depend on.
helper = ARCHIVE.with_name('Shadow-Track-Helper-Cross-Platform.ReaperConfigZip')
combined = ARCHIVE.with_name(ARCHIVE.name.replace('-Cross-Platform', '-and-Shadow-Track-Helper-Cross-Platform'))
if helper.exists():
    with zipfile.ZipFile(helper) as source:
        records = source.read('reaper-configzip-info').split(b'\0')
        assert records[0].startswith(b'FLAGS ')
        helper_files = {}
        for record in filter(None, records[1:]):
            match = re.fullmatch(rb'SHA ([0-9a-f]{40}) "(.+)"', record)
            assert match, record
            name = match[2].decode('utf-8')
            data = source.read(name)
            assert hashlib.sha1(data).hexdigest().encode() == match[1], name
            if name not in WINDOWS_ONLY:
                helper_files[name] = data
        assert set(source.namelist()) - WINDOWS_ONLY == set(helper_files) | {'reaper-configzip-info'}
        assert 'Scripts/Shadow Track Helper/Shadow Track Helper.lua' in helper_files
    combined_flags = b' '.join(dict.fromkeys(flags.split() + records[0].split()[1:]))
    write_archive(combined, combined_flags, {**helper_files, **payload})
elif combined.exists():
    raise FileNotFoundError(f'Cannot refresh {combined.name} without {helper.name}')
