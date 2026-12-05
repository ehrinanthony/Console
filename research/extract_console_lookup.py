"""Move identical immutable compressor table data out of compiled EEL source.

No changes to circuit equations, samples, slider mappings or table values.
"""
from pathlib import Path
import re
root=Path(__file__).resolve().parent.parent
fx=root/'Package/Effects/Ehrin'
pattern=r'mem_set_values\((4\d{4}|5[01]\d{3}),([^;]+)\);'
reference=None
for name in ('console_eq.jsfx','sub_master.jsfx'):
 p=fx/name;s=p.read_text(encoding='utf-8-sig');matches=list(re.finditer(pattern,s))
 values=[]
 for m in matches:
  assert int(m[1])==40000+len(values)
  values.extend(m[2].split(','))
 assert len(values)==12000
 if reference is None:reference=values
 else:assert values==reference,'Compressor tables differ'
 first=matches[0].start();last=matches[-1].end()
 loader='''// Immutable detector lookup: read exact original decimal values as data.
// Keeping 12,000 literals out of the compiler prevents multi-minute project loads.
lookup_handle=file_open("console_detector_table.txt");
lookup_ready=lookup_handle>=0 ? file_mem(lookup_handle,40000,12000)==12000 : 0;
lookup_handle>=0 ? file_close(lookup_handle);
'''
 s=s[:first]+loader+s[last:]
 # Missing/corrupt package data must never produce invalid detector values.
 s=s.replace('@sample\n','@sample\nlookup_ready ? (\n')+'\n);\n@gfx 420 54\n!lookup_ready ? (gfx_set(1,.3,.2);gfx_x=8;gfx_y=18;gfx_drawstr("Missing Console Detector Table. Reinstall Console."););\n'
 p.write_text(s,encoding='utf-8')
(fx/'console_detector_table.txt').write_text('\n'.join(reference)+'\n',encoding='ascii')
print('Extracted 12000 identical values from both effects; audio equations unchanged.')
