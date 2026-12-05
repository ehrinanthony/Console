"""Independently verify installed payload, rollback copies, archive and evidence."""
from pathlib import Path
import hashlib, json, zipfile
from datetime import datetime, timezone

root = Path(__file__).resolve().parent.parent
def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

installed = json.loads((root/'overnight-installation-result.json').read_text(encoding='utf-8-sig'))
release = json.loads((root/'release-build-result.json').read_text())
assert installed['Version'] == release['version'] == '5.6'
assert len(installed['Files']) == 12
for item in installed['Files']:
    assert sha(item['Target']) == sha(item['Source']) == item['After'], item['Path']
    if item['Before']:
        assert sha(Path(installed['Backup'])/item['Path']) == item['Before'], item['Path']
assert sha(release['archive']) == release['sha256']
manifest = json.loads((root/'Package/Release Manifest.json').read_text())
with zipfile.ZipFile(release['archive']) as archive:
    assert archive.testzip() is None
    for item in manifest['files']:
        assert sha(root/'Package'/item['path']) == item['sha256']
        assert hashlib.sha256(archive.read(item['path'])).hexdigest() == item['sha256']
build = json.loads((root/'research/v56-dsp-build-check.json').read_text())
assert build['idempotent']
for path, expected in build['files'].items():
    assert sha(path) == expected
    assert sha(root/'tests/runtime/Effects/Ehrin'/(Path(path).stem+'_final.jsfx')) == expected

names = ['correction-eq-validation.json', 'correction-stress-validation.json',
 'correction-sample-rate-validation.json', 'correction-rate-coefficient-validation.json',
 'correction-end-to-end-compressor-validation.json', 'correction-automation-validation.json',
 'final-switch-validation.json', 'final-lowrate-validation.json', 'final-filter-validation.json',
 'hardware-complete-bursts-validation.json', 'hardware-fir-heldout-validation.json',
 'hardware-fir-music-validation.json', 'hardware-fast-music-validation.json',
 'hardware-fir-calibration.json', 'e-calibration.json', 'pink-calibration.json',
 'e-reference-validation.json', 'pink-reference-validation.json', 'cpu-v56-compatibility.json',
 'filter-circuit-validation.json', 'correction-update-timing.json', 'v41-v51-eq-comparison.json', 'deferred-init-audio-validation.json', 'deferred-init-lifecycle-validation.json', 'cpu-v56-audio-validation.json', 'cpu-v56-final-performance.json', 'cpu-v56-realtime-performance.json']
paths = [root/'research'/name for name in names]
paths += [root/'tests'/name for name in ['final-release-results.txt', 'final-meter-results.txt', 'ui-v52-results.txt', 'ui-v54-results.txt', 'bulk-v55-progress.txt', 'bulk-v55-controls-results.txt', 'bulk-v55-resource-check.json']]
assert (root/'tests/bulk-v55-controls-results.txt').read_text().startswith('PASS:'), 'Bulk recovery tests failed'
assert (root/'tests/bulk-v55-progress.txt').read_text().startswith('PASS'), '160-track load failed'
audio=json.loads((root/'research/cpu-v56-audio-validation.json').read_text())
assert len(audio)==42 and all(r['max_sample_difference']==0 for r in audio)
assert json.loads((root/'research/cpu-v56-realtime-performance.json').read_text())['reduction_percent']>0
paths += sorted((root/'research/figures').glob('*.png'))
paths += sorted((root/'research/hardware-data').glob('*selection.json'))
result = dict(version='5.6', verified_at=datetime.now(timezone.utc).isoformat(),
 installed_files=12, backup=installed['Backup'], archive=release,
 native_test_dsp_matches_installed=True,
 evidence=[dict(path=p.relative_to(root).as_posix(), sha256=sha(p)) for p in paths])
(root/'research/ui-release-verification.json').write_text(json.dumps(result, indent=2))
print(f"PASS: 12 installed files, rollback copies, {release['files']}-file archive, native DSP hashes, {len(paths)} evidence files")
