"""Equivalent DF2T SOS candidates, measured before any production adoption."""
from pathlib import Path
import re
root=Path(__file__).parent
source=(root.parent/'Package/Effects/Ehrin/console_eq.jsfx').read_text()
pattern=r'function process_sos\(x,ch,base\).*?\n\);'
loop='''function process_sos(x,ch,base) local(co,st,y) (
 co=base+300;st=base+200+ch*40;
 loop(base[393],
  y=co[0]*x+st[0];st[0]=co[1]*x-co[3]*y+st[1];st[1]=co[2]*x-co[4]*y;
  x=y;co+=5;st+=2;
 );x;
);'''
unrolled='function process_sos(x,ch,base) local(co,st,y,n) (\n co=base+300;st=base+200+ch*40;n=base[393];\n'
for k in range(8):
 c=k*5;s=k*2
 unrolled+=f' n>{k}?(y=co[{c}]*x+st[{s}];st[{s}]=co[{c+1}]*x-co[{c+3}]*y+st[{s+1}];st[{s+1}]=co[{c+2}]*x-co[{c+4}]*y;x=y;);\n'
unrolled+='x;\n);'
for name,func in (('df2t',loop),('df2t_unrolled',unrolled)):
 text,n=re.subn(pattern,func,source,flags=re.S);assert n==1
 (root.parent/f'tests/runtime/Effects/Ehrin/console_{name}.jsfx').write_text(text)
 script=(root.parent/'tests/benchmark_internal.lua').read_text().replace('console_eq_internal.jsfx',f'console_{name}.jsfx').replace('internal-benchmark.tsv',f'{name}-benchmark.tsv')
 (root.parent/f'tests/benchmark_{name}.lua').write_text(script)
 (root/f'{name}_sos.eel').write_text(func+'\n')
print('Generated two equivalent SOS performance candidates')
