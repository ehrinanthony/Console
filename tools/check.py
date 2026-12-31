"""Validate the shareable runtime, Lua modules and installer payload."""
from pathlib import Path
import hashlib,json,re,subprocess,sys,os
ROOT=Path(__file__).resolve().parents[1]
PKG=ROOT/'Package'
sys.path.insert(0,str(ROOT/'tests/python-deps'))
from lupa.lua54 import LuaRuntime
lua=LuaRuntime()
for path in PKG.rglob('*.lua'):
    lua.execute('assert(load(...))',path.read_text(encoding='utf-8-sig'))
manifest=json.loads((PKG/'Release Manifest.json').read_text(encoding='utf-8'))
assert manifest['version']=='7.0'
for entry in manifest['files']:
    p=PKG/entry['path']
    assert p.is_file(),entry['path']
    assert p.stat().st_size==entry['bytes'],entry['path']
    assert hashlib.sha256(p.read_bytes()).hexdigest()==entry['sha256'],entry['path']
listed={entry['path'] for entry in manifest['files']}
from editions import runtime_files
expected={p.relative_to(PKG).as_posix() for p in runtime_files()}
assert listed==expected,{'missing':sorted(expected-listed),'extra':sorted(listed-expected)}
assert {f['name'] for f in manifest['legacyJSFX']}=={p.name for p in (PKG/'Effects/Ehrin').glob('*.jsfx')}
assert {'CLAP/ConsoleFX.clap','CLAP/ConsoleTape.clap'}<=listed
for name in ['monitor_controls.lua','monitor_icon.lua']:
    assert 'Scripts/Ehrin Stage Mixer/'+name in listed
checks=['editions_check.py','monitor_controls_check.py','tape_view_check.py','panel_check.py','atb_check.py','abbey_check.py','channel_modes_check.py','selection_changes_check.py','drag_render_check.py','mixer_load_check.py','ehrin_load_check.py','knob_drag_axis_check.py','fader_double_click_check.py','track_selection_order.py','input4000_integration.py','drums_check.py','mode_bypass_check.py','mixed_mode_layout_check.py','narrow_check.py','narrow_effect_frame.py','send_view_check.py','narrow_master_check.py','classic_console_controls.py','mode_artwork_cache_check.py','eq_pre_layout_check.py','gain_dyn_layout_check.py']
if sys.platform=='win32':checks.append('native_menu_bridge_test.py')
env=dict(os.environ,PYTHONUTF8='1')
for name in checks:subprocess.run([sys.executable,'-X','utf8',str(ROOT/'tests'/name)],check=True,cwd=ROOT,env=env)
if sys.platform=='win32':subprocess.run(['powershell','-NoProfile','-ExecutionPolicy','Bypass','-File',str(ROOT/'tests/installer_check.ps1')],check=True,cwd=ROOT)
print(f'PASS: {len(expected)} installer payload files, manifest hashes, all Lua syntax, and {len(checks)} regression suites.')
