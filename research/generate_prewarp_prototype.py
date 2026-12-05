"""Optional band-local prewarping; no changes to continuous circuit targets."""
from pathlib import Path
import subprocess,sys
root=Path(__file__).parent
subprocess.run([sys.executable,str(root/'generate_sos_prototype.py')],check=True)
text=(root/'prototypes/console_sos.jsfx').read_text()
text=text.replace('// Frequency values','function prewarp(f) local(w) (w=$pi*min(f,srate*.45)/srate;w/tan(w););\n// Frequency values')
text=text.replace('  pink_LF_0(base,','  w_p=prewarp(slider1);pink_LF_0(base,')
text=text.replace('slider14?pink_LMF_1','w_p=prewarp(slider4*(slider14?1/3:1));slider14?pink_LMF_1')
text=text.replace('slider15?pink_HMF_1','w_p=prewarp(slider7*(slider15?3:1));slider15?pink_HMF_1')
text=text.replace('pink_HF_0(base+90,','w_p=prewarp(slider10);pink_HF_0(base+90,')
text=text.replace('slider14?net_','w_e=prewarp(slider1);w_m=prewarp(slider4);slider14?net_')
text=text.replace('slider15?net_','w_e=prewarp(slider10);w_m=prewarp(slider7);slider15?net_')
text=text.replace('desc:Ehrin Research - SOS SSL Circuits','desc:Ehrin Research - Prewarped SSL Circuits')
(root/'prototypes/console_prewarp.jsfx').write_text(text)
print('Prewarped prototype',len(text),'bytes')
