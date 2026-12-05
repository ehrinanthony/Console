"""Reproduce production JSFX from the independently validated circuit generators.

This writes the local Package only. Installation into REAPER is a separate step.
"""
from pathlib import Path
import subprocess,sys,re
from generate_internal_prototypes import wrap
from eq_correction import wrap as correct_eq
from deferred_initialization import wrap as defer_init
from optimize_runtime import production as optimize
from efficient_eq import wrap as efficient_eq
root=Path(__file__).parent
package=root.parent/'Package/Effects/Ehrin'
check=subprocess.run(['powershell','-NoProfile','-Command',"@(Get-Process -Name reaper -ErrorAction SilentlyContinue).Count"],capture_output=True,text=True,check=True)
assert check.stdout.strip()=='0','Close REAPER before rebuilding production DSP.'
for script in ('generate_prewarp_prototype.py','generate_filter_circuit.py'):
    subprocess.run([sys.executable,str(root/script)],check=True)
text=(root/'prototypes/console_prewarp.jsfx').read_text()
text=text.replace('desc:Ehrin Research - Prewarped SSL Circuits','desc:Ehrin Console EQ / Sub Master')
# The legacy generator inherits header comments from the installed Package.
# Normalize them so a new channel-EQ version cannot relabel the Sub-Master.
text=re.sub(r'^// Circuit-derived implementation,[^\n]*\n|^// Original 82E02/82E242/82E292[^\n]*\n','',text,flags=re.M)
text=text.replace('// Original implementation, 2026. See research/processing-notes.md for model limits.\n','')
text=text.replace('desc:Ehrin Console EQ / Sub Master\n',
 'desc:Ehrin Console EQ / Sub Master\n'
 '// Circuit-derived implementation, version 5.0 (2026). See Processing Notes.md.\n'
 '// Original 82E02/82E242/82E292 networks; internal FIR oversampling preserves the audible band.\n')
text=text.replace('// Original implementation, 2026. See research/processing-notes.md for model limits.',
    '// Circuit-derived implementation, version 5.0 (2026). See Processing Notes.md.\n'
    '// Original 82E02/82E242/82E292 networks; oversampling is configured by the mixer.\n'
    '// Knob values are nominal panel positions, not exact measured frequency/gain.')
text=text.replace('oversampling is configured by the mixer.','internal FIR oversampling preserves the audible band.')
assert text.startswith('desc:Ehrin Console EQ / Sub Master')
assert text.count('@init')==text.count('@slider')==text.count('@sample')==1
(package/'console_eq.jsfx').write_text(text)
sub=text.replace('desc:Ehrin Console EQ / Sub Master','desc:Ehrin Sub Master (Pink EQ + Bus Compressor)')
sub=sub.replace('slider13:0<0,2,1{Brown,Black,Pink}>EQ Model','slider13:2<0,2,1{Brown,Black,Pink}>-EQ Model')
assert 'slider13:2<' in sub
sub=sub.replace('@init\n','@init\nslider13=2; // Sub-Master always uses the Pink circuit.\n')
sub=sub.replace('@slider\n','@slider\nslider13=2;\n')
(package/'sub_master.jsfx').write_text(sub)
filters=(root/'prototypes/filters_circuit.jsfx').read_text().replace('desc:Ehrin Research - Circuit Filters','desc:Ehrin Console Filters')
filters=re.sub(r'^// Original filter networks, version [^\n]*\n','',filters,flags=re.M)
filters=filters.replace('@init\n','// Original filter networks, version 5.0. See Processing Notes.md.\n@init\n')
assert filters.startswith('desc:Ehrin Console Filters')
(package/'console_filters.jsfx').write_text(filters)
for name,core,quality,target,locked in (
 ('console_eq',text,24,176400,False),('sub_master',sub,24,352800,True),('console_filters',filters,4,176400,False)):
 result=wrap(core,quality,target,locked)
 if name!='console_filters':result=defer_init(correct_eq(result))
 result=result.replace('version 5.0','version 5.1')
 result=optimize(result)
 if name=='console_eq':
  result=efficient_eq(result)
  result=result.replace('version 5.1','version 5.7')
  result=result.replace('internal FIR oversampling preserves the audible band.','Auto Brown/Black uses matched poles/zeros and complex FIR correction.')
 (package/f'{name}.jsfx').write_text(result)
print('Built matching EQ, Sub-Master and filter JSFX in Package; no installation performed.')
