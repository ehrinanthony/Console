"""Compare old and candidate arithmetic under identical block-driven automation."""
from pathlib import Path
import ast,re
root=Path(__file__).parent;tests=root.parent/'tests';runtime=tests/'runtime'
module=ast.parse((root/'generate_automation_stress.py').read_text())
driver=next(ast.literal_eval(n.value) for n in module.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='driver' for t in n.targets))
source=(root.parent/'Package/Effects/Ehrin/console_eq.jsfx').read_text()
for name in ('df1','df2t'):
 text=source.replace('@block\n','@block\n'+driver).replace('@sample\n','@sample\ntestclock+=1/srate;\n')
 if name=='df2t':text,n=re.subn(r'function process_sos\(x,ch,base\).*?\n\);',(root/'df2t_sos.eel').read_text().strip(),text,flags=re.S);assert n==1
 (runtime/f'Effects/Ehrin/fir_automation_{name}.jsfx').write_text(text)
text=(tests/'render_automation_stress.lua').read_text()
text=text.replace("{'sos','matrix','clear'}","{'df1','df2t'}").replace("'JS: Ehrin/automation_'","'JS: Ehrin/fir_automation_'")
text=text.replace("R.TrackFX_SetNamedConfigParm(tr,fx,'instance_oversample_shift','2')","R.TrackFX_SetParam(tr,fx,23,3)")
text=text.replace('automation-stress-files.tsv','df2t-automation-files.tsv').replace('Automation Stress.rpp','DF2T Automation.rpp')
(tests/'render_df2t_automation.lua').write_text(text)
print('Prepared six native abrupt-automation renders')
