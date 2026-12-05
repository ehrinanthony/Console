"""Native research probe with separately documented console and rack revisions."""
from pathlib import Path
import json,re,subprocess,sys
from decimal import Decimal
root=Path(__file__).parent
subprocess.run([sys.executable,str(root/'generate_compressor_jsfx.py')],check=True)
text=(root/'prototypes/bus_circuit_probe.jsfx').read_text()
cal=json.loads((root/'hardware-fir-calibration.json').read_text())
auto=next(x for x in json.loads((root/'hardware-auto-decay-inspection.json').read_text()) if x['permutation']=='p011')
text=text.replace('desc:Ehrin Research - Original Bus Compressor Circuit','desc:Ehrin Research - Stereo Bus Circuit')
text=text.replace('in_pin:Left','slider7:0<0,1,1{G384 Rack,4000G Quad}>Circuit Revision\nin_pin:Left')
text=re.sub(r'vca=[^;]+;audio_scale=[^;]+;',f'vca=slider7?{20*832/(909+832+400):.16g}:{cal["sidechain_db_per_v"]:.16g};audio_scale={cal["audio_vca_scale"]:.16g};',text)
text=text.replace('dt=1/srate;',f'slider5 && slider3==4 ? (cf={auto["effective_fast_uf"]*1e-6:.16g};cs={auto["effective_slow_uf"]*1e-6:.16g};);\n dt=1/srate;')
text=text.replace('decay=exp(-dt/.0000094);',f'control_tau=slider7?{100e-9/(1/100+4/(909+832)):.16g}:{cal["control_filter_tau_s"]:.16g};decay=exp(-dt/control_tau);')
text=text.replace('nvt=.045263;isat=.00000000252;', '''tau=.068;ha=(2*tau-dt)/(2*tau+dt);hb=2*tau/(2*tau+dt);
 ah=(2*tau-dt*.5)/(2*tau+dt*.5);bh=2*tau/(2*tau+dt*.5);
 nvt=.045263;isat=.00000000504;''')
functions,sample=(root/'stereo_compressor_sample.eel').read_text().split('// SAMPLE\n')
text=text.replace('function setup()',functions+'\nfunction setup()')
text=text.split('@sample\n')[0]+'@sample\n'+sample+'\nspl0*=gain;spl1=slider6?gr/40:spl1*gain;\n'
text=re.sub(r'\b\d+(?:\.\d*)?[eE][+-]?\d+',lambda m:format(Decimal(m.group()),'f'),text)
(root/'prototypes/bus_stereo_probe.jsfx').write_text(text)
(root.parent/'tests/runtime/Effects/Ehrin/bus_stereo_probe.jsfx').write_text(text)
print('Stereo probe',len(text),'bytes')
