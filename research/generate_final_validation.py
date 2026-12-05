"""Native final-package fixtures, including an instrumented coefficient sweep."""
from pathlib import Path
import json,random
root=Path(__file__).parent;tests=root.parent/'tests'
for before,after,oldfx,newfx in (
 ('candidate1_eq','final_eq','console_candidate1.jsfx','console_eq.jsfx'),
 ('candidate1_compressor','final_compressor','console_candidate1.jsfx','sub_master.jsfx'),
 ('filter_circuits','final_filters','filters_circuit.jsfx','console_filters.jsfx')):
 text=(tests/f'render_{before}.lua').read_text().replace(oldfx,newfx)
 text=text.replace('candidate1-eq-files.tsv','final-eq-files.tsv').replace('candidate1-compressor-files.tsv','final-compressor-files.tsv').replace('filter-circuit-files.tsv','final-filter-files.tsv')
 if after=='final_eq':
  text=text.replace("or 'JS: Ehrin/console_eq.jsfx'","or (model==2 and 'JS: Ehrin/sub_master.jsfx' or 'JS: Ehrin/console_eq.jsfx')")
 text=text.replace('Candidate1','Final').replace('Filter Circuit','Final Filter')
 (tests/f'render_{after}.lua').write_text(text)
for before,after,oldtsv,newtsv,oldjson,newjson in (
 ('validate_prewarp_circuit','validate_final_eq','prewarp-circuit','final-eq','prewarp-circuit-validation','final-eq-validation'),
 ('validate_candidate1_compressor','validate_final_compressor','candidate1-compressor','final-compressor','candidate1-compressor-validation','final-compressor-validation'),
 ('validate_native_filters','validate_final_filters','filter-circuit','final-filter','native-filter-validation','final-filter-validation')):
 text=(root/f'{before}.py').read_text().replace(oldtsv+'-files.tsv',newtsv+'-files.tsv').replace(oldjson+'.json',newjson+'.json')
 (root/f'{after}.py').write_text(text)

source=(root.parent/'Package/Effects/Ehrin/console_eq.jsfx').read_text()
source=source.replace('in_pin:Left','options:gmem=EhrinSSLFinalResearch\nin_pin:Left')
source=source.replace('slider23=gr;',
 'gmem[0]=active[394];gmem[1]=active[393];i=0;loop(40,gmem[10+i]=active[300+i];i+=1;);'
 'i=0;loop(200,gmem[100+i]=active[i];i+=1;);slider23=gr;')
(tests/'runtime/Effects/Ehrin/final_coefficient_probe.jsfx').write_text(source)
rng=random.Random(4000292);cases=[]
for i in range(240):
 model=i%3;shape=i//3%4
 s=[200,0,.5,1000,0,.68,3000,0,.68,8000,0,.5,model,shape&1,shape>>1,1,0,0,4,4,1,0]
 for p,lo,hi in ((0,30,450),(3,200,2500),(6,600,7000),(9,1500,16000)):
  s[p]=rng.uniform(lo,hi) if i>=72 else (lo,hi)[i//12%2]
 for p in (1,4,7,10):s[p]=rng.uniform(-1,1) if i>=72 else (-1,0,1)[i//24]
 for p in (5,8):s[p]=rng.random() if i>=72 else (0,1)[i//12%2]
 cases.append(dict(sr=(88200,176400,352800)[i//12%3],settings=s))
(root/'final-stress-settings.json').write_text(json.dumps(cases,indent=2))
lua='local cases={\n'+',\n'.join('{sr='+str(c['sr'])+',settings={'+','.join(map(str,c['settings']))+'}}' for c in cases)+'\n}\n'
template=(tests/'render_sos_stress.lua').read_text()
template=template[template.index('local R=reaper;'):]
template=template.replace('SOS Stress','Final Stress').replace('EhrinSSLResearch','EhrinSSLFinalResearch').replace('console_sos_stress.jsfx','final_coefficient_probe.jsfx').replace('sos-stress-coefficients.tsv','final-stress-coefficients.tsv')
template=template.replace("rows[#rows+1]=table.concat(row,'\\t')","for i=100,299 do row[#row+1]=string.format('%.17g',R.gmem_read(i)) end\n rows[#rows+1]=table.concat(row,'\\t')")
(tests/'render_final_stress.lua').write_text(lua+template)
print('Prepared final EQ/compressor/filter renders and 240 native circuit-coefficient cases.')
