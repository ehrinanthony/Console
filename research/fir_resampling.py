"""Own polyphase half-band resampler for transparent internal oversampling.

Linear-phase, exact half-band sparsity, integer round-trip latency at 2/4/8x.
No third-party runtime code; coefficients are reproducibly designed with SciPy.
"""
from circuit_reference import np
from scipy.signal import remez,freqz
from pathlib import Path
import json
root=Path(__file__).parent
def kernels():
 out=[]
 for length,edge in ((127,20000/88200),(63,.20),(31,.17)):
  h=remez(length,[0,edge,.5-edge,.5],[1,0],fs=1,maxiter=100)
  center=length//2;h[1::2]=0;h[center]=.5
  h[::2]*=.5/h[::2].sum()
  out.append(np.pad(h,(1,1)))
 return out
def functions(quality_slider=24,target=176400):
 hs=kernels();text='\n// Polyphase linear-phase half-band resampling.\n'
 for stage,h in enumerate(hs):
  coeff=h[1::2]
  text+=f'mem_set_values({70000+stage*100},'+','.join(f'{v:.17f}' for v in coeff)+');\n'
 text+='''
function os_up(x,base,coeff,n,delay) local(p) (
 p=(base[768]-1)&127;base[768]=p;
 base[p]=x;base[p+128]=x;
 base[770]=base[p+delay];base[771]=2*mem_multiply_sum(coeff,base+p,n);
);
function os_down(even,odd,base,coeff,n,delay) local(p) (
 p=(base[769]-1)&127;base[769]=p;
 base[256+p]=even;base[384+p]=even;
 base[512+p]=odd;base[640+p]=odd;
 .5*base[256+p+delay]+mem_multiply_sum(coeff,base+512+p+1,n);
);
function os_setup() local(stage) (
 os_stages=QUALITY ? max(0,min(3,floor(QUALITY)-1)) : max(0,min(3,ceil(log(TARGET/srate)/log(2)-.000000001)));
 os_factor=2^os_stages;dsp_rate=srate*os_factor;os_last_rate=srate;os_last_quality=QUALITY;
 os_latency=os_stages==0?0:os_stages==1?64:os_stages==2?80:84;
 memset(71000,0,8192);memset(80000,0,128);
);
'''.replace('QUALITY',f'slider{quality_slider}').replace('TARGET',str(target))
 return text
def sample():
 return '''
os_stages==0 ? process_core() : (
 os_src=80000;os_dst=80064;os_src[0]=spl0;os_src[16]=spl1;os_count=1;os_stage=0;
 loop(os_stages,
  os_i=0;os_n=64/(2^os_stage);os_delay=os_n*.5;os_coeff=70000+100*os_stage;
  os_left=71000+1024*os_stage;os_right=os_left+4096;
  loop(os_count,
   os_up(os_src[os_i],os_left,os_coeff,os_n,os_delay);
   os_up(os_src[16+os_i],os_right,os_coeff,os_n,os_delay);
   os_dst[2*os_i]=os_left[770];os_dst[2*os_i+1]=os_left[771];
   os_dst[16+2*os_i]=os_right[770];os_dst[17+2*os_i]=os_right[771];os_i+=1;
  );
  os_temp=os_src;os_src=os_dst;os_dst=os_temp;os_count*=2;os_stage+=1;
 );
 os_i=0;loop(os_count,
  spl0=os_src[os_i];spl1=os_src[16+os_i];process_core();os_src[os_i]=spl0;os_src[16+os_i]=spl1;os_i+=1;
 );
 os_stage=os_stages-1;
 loop(os_stages,
  os_count*=.5;os_i=0;os_n=64/(2^os_stage);os_delay=os_n*.5;os_coeff=70000+100*os_stage;
  os_left=71000+1024*os_stage;os_right=os_left+4096;
  loop(os_count,
   os_dst[os_i]=os_down(os_src[2*os_i],os_src[2*os_i+1],os_left,os_coeff,os_n,os_delay);
   os_dst[16+os_i]=os_down(os_src[16+2*os_i],os_src[17+2*os_i],os_right,os_coeff,os_n,os_delay);os_i+=1;
  );
  os_temp=os_src;os_src=os_dst;os_dst=os_temp;os_stage-=1;
 );
 spl0=os_src[0];spl1=os_src[16];
);
'''
def probe():
 text='''desc:Ehrin Research - Internal FIR Passthrough
slider24:0<0,4,1{Auto,1x,2x,4x,8x}>Processing Quality
in_pin:Left
in_pin:Right
out_pin:Left
out_pin:Right
@init
ext_nodenorm=1;
'''+functions(target=352800)+'''
function process_core() (0;);
os_setup();
@slider
os_last_quality!=slider24?os_setup();
pdc_delay=os_latency;pdc_bot_ch=0;pdc_top_ch=2;
@block
os_last_rate!=srate?os_setup();
pdc_delay=os_latency;pdc_bot_ch=0;pdc_top_ch=2;
@sample
'''+sample()
 (root.parent/'tests/runtime/Effects/Ehrin/fir_passthrough.jsfx').write_text(text)
if __name__=='__main__':
 probe();rows=[]
 for stage,h in enumerate(kernels()):
  f=np.linspace(0,(20000/88200,.20,.17)[stage],10000);_,v=freqz(h,worN=f*2*np.pi)
  rows.append(dict(stage=stage,taps=len(h),passband_max_db=float(abs(20*np.log10(abs(v))).max()),dc_gain=float(h.sum())))
 (root/'fir-kernel-design.json').write_text(json.dumps(rows,indent=2));print(rows)
