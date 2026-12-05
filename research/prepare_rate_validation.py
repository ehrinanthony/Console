"""Instrument final DSP only to export sample rate, oversampling, and PDC."""
from pathlib import Path
root=Path(__file__).parent;tests=root.parent/'tests'
for name in ('console_eq','sub_master','console_filters'):
 text=(root.parent/f'Package/Effects/Ehrin/{name}.jsfx').read_text()
 text=text.replace('in_pin:Left','options:gmem=EhrinRateValidation\nin_pin:Left')
 text=text.replace('@sample\n','@sample\ngmem[0]=os_factor;gmem[1]=dsp_rate;gmem[2]=pdc_delay;\n')
 (tests/f'runtime/Effects/Ehrin/rate_{name}.jsfx').write_text(text)
print('Prepared final DSP sample-rate probes')
