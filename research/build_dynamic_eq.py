"""Build isolated full-control efficient EQ for native validation."""
from pathlib import Path
from efficient_eq import wrap
root=Path(__file__).resolve().parent.parent
source=wrap((root/'research/checkpoints/v5.6-console_eq.jsfx').read_text())
source=source.replace('desc:Ehrin Console EQ / Sub Master','desc:Ehrin Research - Dynamic Efficient EQ')
target=root/'tests/runtime/Effects/Ehrin/console_dynamic.jsfx';target.write_text(source)
# Diagnostic state is exported only in this isolated probe variant.
probe=source.replace('in_pin:Left','options:gmem=EhrinDynamicEQProbe\nin_pin:Left')
probe=probe.replace('slider23=gr;', 'gmem[0]=fast_mode;gmem[1]=active[394];gmem[2]=active[393];gmem[3]=corr_taps;gmem[4]=dsp_rate;i=0;loop(corr_taps,gmem[10+i]=active[400+i];i+=1;);i=0;loop(40,gmem[120+i]=active[300+i];i+=1;);slider23=gr;')
(root/'tests/runtime/Effects/Ehrin/console_dynamic_probe.jsfx').write_text(probe)
print('Prepared dynamic matched-pole EQ; production files unchanged.')
