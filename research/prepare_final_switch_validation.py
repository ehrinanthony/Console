"""Exercise model, shape and bypass changes alongside rapid knob moves."""
from pathlib import Path
import ast
root=Path(__file__).parent;tests=root.parent/'tests'
module=ast.parse((root/'generate_automation_stress.py').read_text())
driver=next(ast.literal_eval(n.value) for n in module.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='driver' for t in n.targets))
driver='!test_model_saved?(test_base_model=slider13;test_model_saved=1;);\n'+driver
driver=driver.replace('dirty=1;', 'slider16=floor(testclock/.291)%2;\n test_base_model<2?slider13=(test_base_model+floor(testclock/.473))%2;\n dirty=1;')
for name,path in (('baseline',root/'checkpoints/v5.0-console_eq.jsfx'),('corrected',root.parent/'Package/Effects/Ehrin/console_eq.jsfx')):
 source=path.read_text().replace('@block\n','@block\n'+driver).replace('@sample\n','@sample\ntestclock+=1/srate;\n')
 (tests/f'runtime/Effects/Ehrin/final_switch_{name}.jsfx').write_text(source)
fixture=(tests/'render_correction_automation.lua').read_text().replace('correction_automation_','final_switch_').replace('correction-automation-files.tsv','final-switch-files.tsv').replace('Correction Automation.rpp','Final Switch Automation.rpp')
(tests/'render_final_switch.lua').write_text(fixture)
validator=(root/'validate_correction_automation.py').read_text().replace('correction-automation-files.tsv','final-switch-files.tsv').replace('correction-automation-validation.json','final-switch-validation.json')
(root/'validate_final_switch.py').write_text(validator)
print('Prepared six model/bypass/shape/knob automation cases')
