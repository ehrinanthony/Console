"""Prepare native playback and automation fixtures; no production edits."""
from pathlib import Path
import ast
root=Path(__file__).resolve().parent.parent
runtime=root/'tests/runtime'
tree=ast.parse((root/'research/generate_automation_stress.py').read_text())
driver=next(ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='driver' for t in n.targets))
driver='!test_model_saved?(test_base_model=slider13;test_model_saved=1;);\n'+driver
driver=driver.replace('dirty=1;', 'slider16=floor(testclock/.291)%2;\n slider13=(test_base_model+floor(testclock/.473))%2;\n dirty=1;')
for label,file in [('reference','reaeq_reference'),('efficient','console_dynamic')]:
    source=(runtime/f'Effects/Ehrin/{file}.jsfx').read_text()
    source=source.replace('@block\n','@block\n'+driver).replace('@sample\n','@sample\ntestclock+=1/srate;\n')
    (runtime/f'Effects/Ehrin/dynamic_automation_{label}.jsfx').write_text(source)
lua=(root/'tests/render_correction_automation.lua').read_text()
lua=lua.replace("{'baseline','corrected'}","{'reference','efficient'}").replace('for model=0,2','for model=0,1')
lua=lua.replace('correction_automation_','dynamic_automation_').replace('fx,23,3','fx,23,0').replace('correction-automation-files.tsv','dynamic-automation-files.tsv')
(root/'tests/dynamic_eq_automation.lua').write_text(lua)
cpu=(root/'tests/reaeq_phase_cpu.lua').read_text()
cpu=cpu.replace("{'Reference','ReaEQ','Phase','Phase','Reference','ReaEQ','ReaEQ','Phase','Reference'}","{'Reference','Efficient','Efficient','Reference','Reference','Efficient'}")
cpu=cpu.replace("'ReaEQ (Cockos)'","'JS: Ehrin/console_dynamic.jsfx'")
cpu=cpu.replace("   local phasefx=R.TrackFX_AddByName(tr,'JS: Ehrin/black_warmth_phase.jsfx',false,-1)\n",'')
cpu=cpu.replace(' and phasefx==2','').replace("assert(R.TrackFX_SetNamedConfigParm(tr,eq,'vst_chunk',data.corrected))","for p,v in ipairs(data.settings)do R.TrackFX_SetParam(tr,eq,p-1,v)end")
cpu=cpu.replace('for i=0,2','for i=0,1').replace(";R.TrackFX_SetEnabled(tr,2,kind=='Phase')",'')
cpu=cpu.replace('reaeq-phase-state.txt','dynamic-eq-state.txt').replace('Three-engine','Matched EQ')
(root/'tests/dynamic_eq_cpu.lua').write_text(cpu)
ps=(root/'research/measure_phase_cpu.ps1').read_text()
ps=ps.replace('reaeq-phase-state.txt','dynamic-eq-state.txt').replace('ReaEQ Phase Audition\\Realtime CPU.csv','research\\dynamic-eq\\realtime-cpu.csv')
ps=ps.replace("@('Reference','ReaEQ','Phase')","@('Reference','Efficient')").replace('nine real-time','six real-time')
(root/'research/measure_dynamic_cpu.ps1').write_text(ps)
print('Prepared automation and eight-track native playback fixtures.')
