from pathlib import Path
import zipfile, hashlib, json, random, struct, zlib

ROOT=Path(__file__).parent
source=ROOT/'Original Ehrin.ReaperThemeZip'
output=ROOT/'Package/ColorThemes/Ehrin Stage Mixer.ReaperThemeZip'
output.parent.mkdir(parents=True,exist_ok=True)
append=(ROOT/'native-mixer.walter').read_bytes()
assert b'tcp.' not in append and b'trans.' not in append
with zipfile.ZipFile(source) as z:
    original={n:z.read(n) for n in z.namelist()}
rt=next(n for n in original if n.endswith('/rtconfig.txt'))
base=rt.rsplit('/',1)[0]
data=dict(original)
data[rt]=original[rt]+b'\r\n'+append
# Native MCP-only fallback assets. The main console draws its own controls.
rng=random.Random(1729)
def chunk(kind,payload):
    return struct.pack('>I',len(payload))+kind+payload+struct.pack('>I',zlib.crc32(kind+payload)&0xffffffff)
raw=bytearray()
for y in range(600):
    raw.append(0)
    for x in range(184):
        n=rng.randrange(-4,5);raw.extend((44+n,48+n,52+n,255))
png=b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',184,600,8,6,0,0,0))+chunk(b'IDAT',zlib.compress(raw))+chunk(b'IEND',b'')
for name in ['mcp_bg.png','mcp_bgsel.png']:
    data[base+'/StageMixer/'+name]=png
data[base+'/StageMixer/mcp_volthumb.png']=(ROOT/'Package/Scripts/Ehrin Stage Mixer/fader-handle.png').read_bytes()
with zipfile.ZipFile(output,'w',zipfile.ZIP_DEFLATED) as z:
    for name,content in data.items():z.writestr(name,content)
with zipfile.ZipFile(output) as z:
    unchanged=[n for n,b in original.items() if n!=rt and z.read(n)==b]
    assert len(unchanged)==len(original)-1
    assert z.read(rt)==original[rt]+b'\r\n'+append
report={
 'original_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),
 'theme_sha256':hashlib.sha256(output.read_bytes()).hexdigest(),
 'original_entries':len(original),'unchanged_entries':len(unchanged),
 'original_rtconfig_preserved_as_exact_prefix':True,
 'new_layout_only_touches_mcp':True,
 'tracking_assets_and_original_theme_colors':'byte-identical',
 'added_assets':[n for n in data if n not in original]
}
(ROOT/'tracking-preservation.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps(report,indent=2))
