"""Refresh the existing cross-platform REAPER import archive and verify it."""
from pathlib import Path
import hashlib
import re
import zipfile

ROOT = Path(__file__).resolve().parents[1]
PKG = ROOT / 'Package'
ARCHIVE = ROOT.parent / 'output/Console-6.46-Cross-Platform.ReaperConfigZip'

ARCHIVE.parent.mkdir(parents=True, exist_ok=True)
flags = b'FLAGS ctheme jseffect reascript'
payload = {
    path.relative_to(PKG).as_posix(): path.read_bytes()
    for folder in ('Scripts', 'Effects', 'ColorThemes')
    for path in (PKG / folder).rglob('*') if path.is_file()
}
for name in ('LICENSE', 'THIRD_PARTY_NOTICES.md'):
    payload['Scripts/Ehrin Stage Mixer/' + name] = (ROOT / name).read_bytes()
metadata = flags + b'\0' + b''.join(
    f'SHA {hashlib.sha1(data).hexdigest()} "{name}"\0'.encode('utf-8')
    for name, data in sorted(payload.items())
)
temporary = ARCHIVE.with_suffix('.ReaperConfigZip.tmp')
with zipfile.ZipFile(temporary, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
    for name, data in sorted(payload.items()):
        archive.writestr(name, data)
    archive.writestr('reaper-configzip-info', metadata)
with zipfile.ZipFile(temporary) as archive:
    assert archive.testzip() is None
    assert set(archive.namelist()) == set(payload) | {'reaper-configzip-info'}
    for name, data in payload.items():
        assert archive.read(name) == data, name
    for record in archive.read('reaper-configzip-info').split(b'\0')[1:]:
        if record:
            match = re.fullmatch(rb'SHA ([0-9a-f]{40}) "(.+)"', record)
            assert match
            assert hashlib.sha1(archive.read(match[2].decode('utf-8'))).hexdigest().encode() == match[1]
temporary.replace(ARCHIVE)
print(f'Updated {ARCHIVE}: verified {len(payload)} payload files and all SHA metadata.')
