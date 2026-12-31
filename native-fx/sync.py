"""Refresh model descriptors used by the Console project switch."""
import json
from pathlib import Path
base=Path(__file__).resolve().parent
ui=base.parent/'Package/Scripts/Ehrin Stage Mixer'
data=json.loads((base.parent/'.cache/fxgen/models.json').read_text())
lines=[]
for m in data:
 meters=','.join('[%d]=%r'%(i,p[0]) for i,p in enumerate(m['params']) if p[-1])
 lines.append("  ['%s']={n=%d,det=%s,mon=%s,meters={%s}},"%(m['stem'],len(m['params'])-1,m['det'] or 'nil',m['mon'] or 'nil',meters))
(ui/'native_fx.lua').write_bytes((base/'integration.lua').read_text().replace('-- GENERATED MODELS','\n'.join(lines)).encode())

