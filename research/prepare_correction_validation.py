"""Native endpoint, automation and performance fixtures; no production edits."""
from pathlib import Path
import ast,re
from eq_correction import wrap
root=Path(__file__).parent;tests=root.parent/'tests';runtime=tests/'runtime'
checkpoint=root/'checkpoints/v5.0-console_eq.jsfx'
current=(root.parent/'Package/Effects/Ehrin/console_eq.jsfx').read_text()
original=checkpoint.read_text() if checkpoint.exists() else current
text=current if 'correction_prepare' in current else wrap(current)
(runtime/'Effects/Ehrin/console_correction.jsfx').write_text(text)
probe=text.replace('in_pin:Left','options:gmem=EhrinCorrectionStress\nin_pin:Left')
probe=probe.replace('slider23=gr;', 'gmem[0]=dsp_rate;gmem[1]=os_factor;gmem[2]=active[394];gmem[3]=active[393];i=0;loop(49,gmem[10+i]=active[400+i];i+=1;);i=0;loop(40,gmem[100+i]=active[300+i];i+=1;);slider23=gr;')
(runtime/'Effects/Ehrin/correction_stress.jsfx').write_text(probe)
fixture=(tests/'render_final_stress.lua').read_text().replace('EhrinSSLFinalResearch','EhrinCorrectionStress').replace('final_coefficient_probe.jsfx','correction_stress.jsfx')
fixture=fixture.replace("'PROJECT_SRATE',c.sr,true","'PROJECT_SRATE',44100,true")
fixture=fixture.replace('for p,v in ipairs(c.settings) do R.TrackFX_SetParam(t,fx,p-1,v) end', 'for p,v in ipairs(c.settings) do R.TrackFX_SetParam(t,fx,p-1,v) end\n R.TrackFX_SetParam(t,fx,23,math.floor(math.log(c.sr/44100)/math.log(2)+.5)+1)')
fixture=fixture.replace("for i=10,49 do", "for i=2,58 do").replace('for i=100,299 do','for i=100,139 do')
fixture=fixture.replace('final-stress-coefficients.tsv','correction-stress-coefficients.tsv').replace('Final Stress.rpp','Correction Stress.rpp')
(tests/'render_correction_stress.lua').write_text(fixture)
module=ast.parse((root/'generate_automation_stress.py').read_text())
driver=next(ast.literal_eval(n.value) for n in module.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='driver' for t in n.targets))
for name,source in (('baseline',original),('corrected',text)):
 automated=source.replace('@block\n','@block\n'+driver).replace('@sample\n','@sample\ntestclock+=1/srate;\n')
 (runtime/f'Effects/Ehrin/correction_automation_{name}.jsfx').write_text(automated)
fixture=(tests/'render_df2t_automation.lua').read_text().replace("{'df1','df2t'}","{'baseline','corrected'}").replace("'JS: Ehrin/fir_automation_'","'JS: Ehrin/correction_automation_'")
fixture=fixture.replace('df2t-automation-files.tsv','correction-automation-files.tsv').replace('DF2T Automation.rpp','Correction Automation.rpp')
(tests/'render_correction_automation.lua').write_text(fixture)
fixture=(tests/'benchmark_df2t.lua').read_text().replace('console_df2t.jsfx','console_correction.jsfx').replace('df2t-benchmark.tsv','correction-benchmark.tsv')
fixture=fixture.replace('for shift=0,3 do','for shift=2,3 do')
(tests/'benchmark_correction.lua').write_text(fixture)
print('Prepared clean prototype, 240 coefficient cases, six automation renders and six benchmarks')
