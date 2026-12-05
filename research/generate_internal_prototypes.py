"""Wrap validated circuit kernels in independently tested internal resampling."""
from fir_resampling import functions,sample,root
import re
def wrap(source,quality,target,sub=False):
 header,body=source.split('@init\n');init,body=body.split('@slider\n');slider,body=body.split('@block\n');block,core=body.split('@sample\n')
 header=re.sub(r'^slider'+str(quality)+r':[^\n]*\n','',header,flags=re.M)
 header=header.replace('in_pin:Left',f'slider{quality}:0<0,4,1{{Auto,1x,2x,4x,8x}}>Processing Quality\nin_pin:Left')
 init,slider,block,core=[re.sub(r'\bsrate\b','dsp_rate',s) for s in (init,slider,block,core)]
 before,after=init.rsplit('initialize();',1);assert not after.strip()
 init=before+functions(quality,target)+'\nfunction process_core() (\n'+core+'\n);\nos_setup();initialize();\n'
 change=f'os_last_quality!=slider{quality}?(os_setup();initialize(););\n'
 slider=('slider13=2;\n' if sub else '')+change+slider
 pdc='\npdc_delay=os_latency;pdc_bot_ch=0;pdc_top_ch=2;\n'
 block='os_last_rate!=srate?(os_setup();initialize(););\n'+block+pdc
 return header+'@init\n'+init+'@slider\n'+slider+pdc+'@block\n'+block+'@sample\n'+sample()
if __name__=='__main__':
 for filename,quality,target,sub in (('console_eq',24,176400,False),('sub_master',24,352800,True),('console_filters',4,176400,False)):
  source=(root.parent/f'Package/Effects/Ehrin/{filename}.jsfx').read_text()
  assert 'function os_setup' not in source,'Input already contains internal resampling'
  text=wrap(source,quality,target,sub)
  (root/f'prototypes/{filename}_internal.jsfx').write_text(text)
  (root.parent/f'tests/runtime/Effects/Ehrin/{filename}_internal.jsfx').write_text(text)
  print(filename,len(text))
