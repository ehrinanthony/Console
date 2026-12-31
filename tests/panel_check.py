"""Check packaged panel assets and reachable controls without REAPER or a browser."""
from pathlib import Path
import re,json,struct

root=Path(__file__).resolve().parents[1]
fx=root/'Package/Effects/Ehrin'
layouts=json.loads((root/'tools/panels/layout.json').read_text())
# 901 II draws its own live editor without a bitmap plate.
dynamic='custom_eq_901_II'
import sys
sys.path.insert(0,str(root/'tools'))
from shadow_modules import entries
catalog=(root/'Package/Scripts/Ehrin Stage Mixer/custom_catalog.lua').read_text(encoding='utf8')
native=dict(entries(fx))
for key,entry in native.items():
    assert entry in catalog and '@sample' in (fx/(key+'.jsfx')).read_text()
assert set(layouts)|set(native)|{dynamic}=={p.stem for p in fx.glob('custom_*.jsfx')}
header,editor=(fx/(dynamic+'.jsfx')).read_text(encoding='utf8').split('@gfx')
assert editor.startswith(' 1000 568') and 'slider_automate(slider(n))' in editor
assert list(map(int,re.findall(r'^slider(\d+):.*?>-',header,re.M)))==list(range(1,42))
for i,band in enumerate(('lf','lm','hm','hf')):
    assert f'slider{36+i}={band}.change' in header
for i,(lo,hi) in enumerate([(40,320),(150,1600),(800,9000),(1600,18000)]):
    assert f'node({i},{lo},{hi})' in editor and f'strip({i},' in editor
    assert re.search(rf'^slider{8*i+1}:\d+<{lo},{hi},1>',header,re.M)
    for j in range(1,8):
        assert f',k+{j},' in editor
assert all(s in editor for s in ['"EQ In",33', 'update(34,', '"Spectrum",35', '"Listen"'])
print('PASS: 901 II live editor, all four ranges, controls and routing to sliders')
editors=[p for p in fx.glob('*.jsfx') if '@gfx' in p.read_text(encoding='utf8')]
for path in editors:
    s=path.read_text(encoding='utf8')
    assert 'import console_entry.jsfx-inc' in s,path
    if 'import console_studio' in s:
        assert s.index('import console_entry')<s.index('import console_studio') and 'ui_end()' in s,path
    else:
        assert 'ce_begin();' in s and 'ce_end();' in s,path
total=0
for key,layout in layouts.items():
    source=(fx/(key+'.jsfx')).read_text(encoding='utf8')
    header,graphics=source.split('@gfx')
    assert f'filename:0,{key}.png\n' in header and 'slider_show(' not in header,key
    assert not re.search(r'^slider\d+:.*?>[^-]',header,re.M),key
    image=(fx/(key+'.png')).read_bytes()
    assert image.startswith(b'\x89PNG\r\n\x1a\n'),key
    w,h=struct.unpack('>II',image[16:24])
    ids=set()
    for plate in layout['plates']:
        assert plate['w']<=w and plate['top']+plate['h']<=h
        for i,p in enumerate(plate['parts']):
            n=p['n']
            ids.add(n)
            assert f'ce_field({n},{n},' in graphics,key
            assert f'cp_hit({n},' in graphics and f'cp_control({n},' in graphics
            assert f'\nslider{n}:' in header
            assert 0<p['x']<plate['w'] and 0<p['y']<plate['h'],(key,n)
            if 'sx' in p:
                assert p['sx']+(p['sw']+4)*p['count']-4<=w and p['sy']+p['sh']<=h,(key,n)
            total+=1
    assert ids==set(layout['indices']),key
    if key=='custom_eq_550':
        assert [{p['n'] for p in plate['parts']} for plate in layout['plates']]==[set(range(1,11)),{1,*range(11,21)}]
print(f'PASS: {len(layouts)} JSFX panels, PNG bounds, {total} controls and both 550 models')
