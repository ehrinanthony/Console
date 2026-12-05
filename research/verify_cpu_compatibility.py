from pathlib import Path
import json,re
root=Path(__file__).resolve().parent.parent
backup=root/'before-cpu-v56-20261203-095254/Package'
unchanged=[]
for p in (root/'Package/Scripts/Ehrin Stage Mixer').glob('*'):
    if not p.is_file() or p.name in ('Read Me.txt','Processing Notes.md'):continue
    old=(backup/'Scripts/Ehrin Stage Mixer'/p.name).read_bytes();new=p.read_bytes()
    if p.name=='Ehrin Stage Mixer.lua':
        assert old.decode().replace('5.5','5.6').replace('\r\n','\n')==new.decode().replace('\r\n','\n')
    else:assert old==new,p.name
    unchanged.append(p.name)
proof=[]
for name in ('console_eq','sub_master','console_filters'):
    original=(backup/f'Effects/Ehrin/{name}.jsfx').read_text()
    candidate=(root/f'tests/runtime/Effects/Ehrin/{name}_final.jsfx').read_text()
    assert original.split('@init')[0]==candidate.split('@init')[0]
    assert re.findall(r'pdc_delay=[^;]+;',original)==re.findall(r'pdc_delay=[^;]+;',candidate)
    assert re.findall(r'os_stages=(?!=)[^;]+;',original)==re.findall(r'os_stages=(?!=)[^;]+;',candidate)
    assert re.findall(r'mem_set_values\(70\d00,[^;]+;',original)==re.findall(r'mem_set_values\(70\d00,[^;]+;',candidate)
    if name=='console_filters':assert original==candidate
    proof.append(dict(plugin=name,parameter_layout_preserved=True,latency_preserved=True,quality_selection_preserved=True,resampling_coefficients_preserved=True))
(root/'research/cpu-v56-compatibility.json').write_text(json.dumps(dict(mixer_logic_unchanged=unchanged,filter_dsp_unchanged=True,plugins=proof),indent=2))
print('PASS: controls, parameter layouts, latency, quality selection, resampling coefficients and filter DSP preserved.')
