"""Instrument coefficient update cost during frequent EQ automation."""
from pathlib import Path
from eq_correction import wrap
import ast
root=Path(__file__).parent;tests=root.parent/'tests'
source=(root.parent/'Package/Effects/Ehrin/console_eq.jsfx').read_text()
if 'correction_prepare' not in source:source=wrap(source)
source=source.replace('in_pin:Left','options:gmem=EhrinCorrectionTiming\nin_pin:Left')
source=source.replace('function bank_setup(base) (\n bank_setup_core(base);correction_build(base);\n);', '''function bank_setup(base) local(timer,coretime,correctiontime) (
 timer=time_precise();bank_setup_core(base);coretime=time_precise()-timer;
 timer=time_precise();correction_build(base);correctiontime=time_precise()-timer;
 timing_count<1000?(gmem[100+timing_count*2]=coretime;gmem[101+timing_count*2]=correctiontime;timing_count+=1;);
 gmem[0]=timing_count;
);''')
assert 'coretime=time_precise' in source
module=ast.parse((root/'generate_automation_stress.py').read_text())
driver=next(ast.literal_eval(n.value) for n in module.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='driver' for t in n.targets))
source=source.replace('@block\n','@block\n'+driver).replace('@sample\n','@sample\ntestclock+=1/srate;\n')
(tests/'runtime/Effects/Ehrin/correction_timing.jsfx').write_text(source)
fixture=(tests/'render_correction_automation.lua').read_text().replace("{'baseline','corrected'}","{'corrected'}")
fixture=fixture.replace("'JS: Ehrin/correction_automation_'..variant..'.jsfx'","'JS: Ehrin/correction_timing.jsfx'")
fixture=fixture.replace('local rows={}',"local rows={};R.gmem_attach('EhrinCorrectionTiming')")
old="rows[#rows+1]=variant..','..model..'\\t'..R.GetMediaSourceFileName(R.GetMediaItemTake_Source(R.GetActiveTake(item)),'')"
new="local n=math.floor(R.gmem_read(0));local row={model,n};for i=100,99+n*2 do row[#row+1]=string.format('%.17g',R.gmem_read(i)) end;rows[#rows+1]=table.concat(row,'\\t')"
assert old in fixture
fixture=fixture.replace(old,new).replace('correction-automation-files.tsv','correction-update-timing.tsv').replace('Correction Automation.rpp','Correction Timing.rpp')
(tests/'render_correction_timing.lua').write_text(fixture)
print('Prepared three timed automation cases')
