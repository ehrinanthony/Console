"""Benchmark equivalent unrolled state updates; preserve physical states."""
from pathlib import Path
import re
root=Path(__file__).parent;tests=root.parent/'tests'
source=(root.parent/'Package/Effects/Ehrin/console_filters.jsfx').read_text()
func='''function process_filter(x,base,st) local(y,rank) (
 rank=base[81];y=base[80]*x+mem_multiply_sum(base+72,st,rank);
'''
for i in range(8):func+=f' rank>{i}?st[{8+i}]=base[{64+i}]*x+mem_multiply_sum(base+{8*i},st,rank);\n'
func+=' memcpy(st,st+8,rank);y;\n);'
text,n=re.subn(r'function process_filter\(x,base,st\).*?\n\);',func,source,flags=re.S);assert n==1
(tests/'runtime/Effects/Ehrin/filters_unrolled.jsfx').write_text(text)
(root/'unrolled_filter.eel').write_text(func+'\n')
text=(tests/'benchmark_internal.lua').read_text()
text=text.replace('for model=0,2 do',"for _,variant in ipairs({'console_filters','filters_unrolled'}) do\nfor model=0,2 do")
text=text.replace('for shift=0,3 do','for shift=2,2 do')
text=text.replace("'JS: Ehrin/console_eq_internal.jsfx'","'JS: Ehrin/'..variant..'.jsfx'")
text=text.replace("{[1]=.5,[4]=-.5,[7]=.7,[10]=-.8,[12]=model,[21]=1}","{[0]=120,[1]=8000,[2]=model}")
text=text.replace('fx,23,shift+1','fx,3,shift+1')
text=text.replace("model..','..shift..'\\t'","variant..','..model..','..shift..'\\t'")
text=text.replace('internal-benchmark.tsv','filter-benchmark.tsv').replace('Integrated Benchmark','Filter Benchmark')
text=text.replace("return table.concat(result,'\\n')","end\nreturn table.concat(result,'\\n')")
(tests/'benchmark_filters.lua').write_text(text)
print('Prepared six filter benchmarks')
