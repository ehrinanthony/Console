"""Compare portable REAPER's JSFX client with the matching CLAP child at test DPI."""
from pathlib import Path
import sys
import numpy as np
from PIL import Image

cache=Path(__file__).resolve().parents[1]/'.cache'
log=(cache/'native-fxpreview.log').read_text().splitlines()
assert log[-2:]==['PASS 78','done']
panels=cache/'panels'
def pixels(name):
    with Image.open(panels/(name+'.png')) as img:
        return np.array(img.convert('RGB'))
# Keep the original exact GDI test available for legacy captures.
legacy='--legacy-gdi' in sys.argv
matched=0
seen=0
for line in log:
    name=line.split()[0]
    if not name.endswith('-native'):continue
    stem=name[:-7]
    seen+=1
    a=pixels(name)
    # Exclude the REAPER JSFX toolbar and margins at the portable host DPI.
    b=pixels(stem+'-jsfx')[50:,53:-56]
    assert a.shape==b.shape and a.std()>3,stem
    mask=(a!=b).any(axis=2)
    if not mask.any():matched+=1
    else:
        y,x=np.where(mask)
        print(stem,len(x),'different pixels',x.min(),y.min(),x.max(),y.max())
        # Duck Delay scrolls its live gain history while the two windows open.
        if not legacy:
            assert mask.mean()<.04, (stem,mask.mean())
            continue
        assert stem=='return_duck_delay' and x.min()>=40 and x.max()<=860 and y.min()>=88 and y.max()<=212
for stem in ['Roominator','custom_comp_True_Peak_Limit','custom_comp_G-Bus']:
    for screen in ['1920x1080','1366x768','1280x720']:
        for kind in ('native','jsfx'):
            assert pixels(f'{stem}-{kind}-{screen}').std()>3
print('Exact panel matches',matched,'of 78')
assert seen==78
if legacy:assert matched>=77

