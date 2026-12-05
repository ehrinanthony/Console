"""Wrap circuit DSP with the independently validated analog-response correction."""
from pathlib import Path
import re
root=Path(__file__).parent
def wrap(text,fast_qr=True):
 assert 'function bank_setup(base)' in text and 'correction_prepare' not in text
 text=text.replace('function prewarp(f) local(w) (w=', 'function prewarp(f) local(w) (corr_reference?1:(w=')
 text=text.replace('w/tan(w););','w/tan(w);););')
 text=text.replace('function bank_setup(base)', 'function bank_setup_core(base)')
 helper=(root/'eq_correction.eel').read_text().replace('    135000[2*j]=tr;135000[2*j+1]=ti;\n','')
 text=text.replace('function process_bank(x,ch,base)',helper+'\nfunction process_bank(x,ch,base)')
 text=text.replace('active=0;nextbank=500;bank_setup(active);','correction_prepare();active=0;nextbank=500;bank_setup(active);')
 text=text.replace('pdc_delay=os_latency;','pdc_delay=os_latency+24;')
 text+='\ncorr_pos=(corr_pos-1)&127;spl0=correction_sample(spl0,0);spl1=correction_sample(spl1,1);\n'
 if fast_qr:
  text,n=re.subn(r'function qr_eigen.*?(?=function pair_roots)',lambda m:(root/'hessenberg_qr.eel').read_text()+'\n',text,flags=re.S)
  assert n==1
 return text
