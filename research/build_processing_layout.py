"""Split input/filter stages and combine 4000 channel EQ/dynamics.

Uses a frozen pre-change package, preserving standalone/legacy parameter ABIs.
"""
from pathlib import Path
import re
ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'research/processing-layout-baseline'
OUT=ROOT/'Package'
def read(rel):return (BASE/rel).read_text(encoding='utf-8-sig')
def write(rel,text):(OUT/rel).write_text(text,encoding='utf-8')
def parts(s):
 b=re.split(r'^@(\w+)[^\n]*\n',s,flags=re.M)
 return b[0],dict(zip(b[1::2],b[2::2]))

# Keep all 24 original EQ controls at the same indexes. Dynamics occupies 25–36.
eq=read('Effects/Ehrin/console_eq.jsfx');header,b=parts(eq)
dh,db=parts(read('Effects/Ehrin/channel_dynamics.jsfx'))
dheaders=re.findall(r'^slider\d+:.*$',dh,re.M)
for line in dheaders:
 header+=re.sub(r'^slider(\d+)',lambda m:'slider'+str(int(m[1])+24),line)+'\n'
header+='slider37:0<0,1,1{Post,Pre}>EQ Pre\n'
header=header.replace('desc:Ehrin Console EQ / Sub Master','desc:Ehrin 4000 Channel EQ And Dynamics')
allowed={'min','max','abs','log','exp','spl0','spl1','srate'}
def dyn(code):
 code=re.sub(r'//[^\n]*','',code)
 return re.sub(r'\b[A-Za-z_]\w*\b',lambda m:('slider'+str(int(m[0][6:])+24)) if re.fullmatch(r'slider\d+',m[0]) else m[0] if m[0] in allowed else 'cd_'+m[0],code)
b['init']+='\n'+dyn(db['init'])+'\nfunction channel_dynamics() (\n'+dyn(db['sample'])+'\n);\n'
b['slider']+='\n'+dyn(db['slider'])
b['block']+='\n'+dyn(db['block'])
b['sample']='slider37<.5 ? channel_dynamics();\n'+b['sample']+'\nslider37>=.5 ? channel_dynamics();\n'
write('Effects/Ehrin/console_eq.jsfx',header+''.join('@'+k+(' 420 54' if k=='gfx' else '')+'\n'+v for k,v in b.items()))

# Independent filter implementation uses the exact existing section and cut laws.
raw=read('Effects/Ehrin Classics/A-Range-EQ.jsfx');_,core=parts(raw)
functions=core['init'].split('function configure()')[0]
def filters(name,sliders,configure,init=''):
 h='desc:Console '+name+' Filters\noptions:maxmem=8192\n'+sliders+'\nin_pin:Left\nin_pin:Right\nout_pin:Left\nout_pin:Right\n'
 code=h+'@init\n'+functions+'function configure() (memset(write_bank,0,256);\n'+configure+'\n);\n'+init+'''
active_bank=0;write_bank=0;configure();load_hot(active_bank);
fade_length=max(16,ceil(.008*srate));fade=0;pending=0;pdc_delay=0;
@slider
pending=1;
@block
pending && fade==0 ? (save_hot(active_bank);write_bank=256-active_bank;configure();fade=fade_length;pending=0;);
@sample
fade>0 ? process_stereo(active_bank,spl0,spl1) : process_hot(spl0,spl1);
left=result_l;right=result_r;
fade>0 ? (
 mix=(fade_length-fade+1)/fade_length;process_stereo(write_bank,spl0,spl1);
 left+=mix*(result_l-left);right+=mix*(result_r-right);
 fade-=1;fade==0 ? (active_bank=write_bank;load_hot(active_bank););
);
spl0=left;spl1=right;
'''
 write('Effects/Ehrin Classics/'+name+'-Filters.jsfx',code)
filters('80','slider1:0<0,4,1{Off,50 Hz,80 Hz,160 Hz,300 Hz}>High Pass\nslider2:1<0,1,1{Out,In}>Filters In',
        'slider2 ? cut(1000[min(4,max(0,floor(slider1+.5)))],1,3);','1000[0]=0;1000[1]=50;1000[2]=80;1000[3]=160;1000[4]=300;\n')
filters('2448','slider1:0<0,1,1{Out,In}>Band Pass\nslider2:0<0,1,1{550A,550B}>Module\nslider3:1<0,1,1{Out,In}>Filters In',
        'slider1 && slider2<.5 && slider3 ? (cut(50,1,1);cut(15000,0,1););')
filters('A-Range','\n'.join(f'slider{i}:0<0,1,1{{Out,In}}>{label}' for i,label in enumerate(['High Pass 25 Hz','High Pass 50 Hz','High Pass 100 Hz','Low Pass 9000 Hz','Low Pass 12000 Hz','Low Pass 15000 Hz'],1))+'\nslider7:1<0,1,1{Out,In}>Filters In',
        'slider7 ? ('+'\n'.join(f'slider{i} ? cut({freq},{hp},{poles});' for i,freq,hp,poles in [(1,25,1,3),(2,50,1,3),(3,100,1,3),(4,9000,0,2),(5,12000,0,2),(6,15000,0,2)])+');')
filters('ISA','slider1:0<0,5,1{Off,36,60,105,185,330}>High Pass\nslider2:0<0,5,1{Off,3900,5600,8200,12000,16000}>Low Pass',
        'cut(1000[min(5,max(0,floor(slider1+.5)))],1,3);cut(1010[min(5,max(0,floor(slider2+.5)))],0,3);',
        ''.join(f'{base}[{i}]={v};' for base,values in [(1000,[0,36,60,105,185,330]),(1010,[0,3900,5600,8200,12000,16000])] for i,v in enumerate(values))+'\n')

# A standalone input keeps the existing gain and transformer equations exactly.
for name,rel,drive,color,quality in [('80','Effects/Ehrin/console80_channel.jsfx',1,10,None),('2448','Effects/Ehrin Classics/2448-EQ.jsfx',23,22,25),('A-Range','Effects/Ehrin Classics/A-Range-EQ.jsfx',17,16,19),('ISA','Effects/Ehrin Classics/ISA110-EQ.jsfx',17,16,19)]:
 raw=read(rel)
 func=re.search(r'function magnetize\(v\).*?\n\);',raw,re.S)[0]
 setup=re.search(r'step=\$pi\*50/.*?slew=1-exp\(-1/\(\.005\*srate\)\);',raw,re.S)[0]
 code=f'''desc:Console {name} Saturation And Gain
slider1:0<-24,24,.1>Input Gain (dB)
slider2:1<0,1,1{{Out,In}}>Color
slider3:0<0,1,1{{Reference,Economy}}>Transformer Solver
in_pin:Left
in_pin:Right
out_pin:Left
out_pin:Right
@init
{func}
{setup}
gain=10^(slider1/20);wet=slider2;economy=slider3;
@slider
gain_target=10^(slider1/20);wet_target=slider2;economy=slider3;
@block
@sample
gain+=(gain_target-gain)*slew;wet+=(wet_target-wet)*slew;
spl0*=gain;spl1*=gain;
spl0+=wet*(magL.magnetize(spl0)-spl0);spl1+=wet*(magR.magnetize(spl1)-spl1);
'''
 write('Effects/Ehrin Classics/'+name+'-Gain.jsfx',code)
 targets=[rel] if name!='80' else ['Effects/Ehrin/console80_channel.jsfx','Effects/Ehrin/console80_sub.jsfx']
 for target in targets:
  raw=read(target)
  if 'slider64:' not in raw:
   raw=raw.replace('in_pin:Left','slider64:0<0,1,1{Internal,External}>-Input Stage Location\nin_pin:Left',1)
   raw=raw.replace('0<.5 ? (','slider64<.5 ? (')
  raw=raw.replace('in_pin:Left','slider63:0<0,1,1{Internal,External}>-Filter Stage Location\nin_pin:Left',1)
  # Each filter expression is on its own line in the established generators.
  lines=raw.splitlines()
  for i,line in enumerate(lines):
   if 'cut(' in line and not line.strip().startswith('function '):lines[i]='slider63<.5 ? ('+line+');'
  raw='\n'.join(lines)+'\n'
  raw=raw.replace('@slider\n','@slider\nlast_filter_location!=slider63 ? (pending=1;last_filter_location=slider63;);\n',1)
  if target.endswith('console80_sub.jsfx'):
   # Bus compressor precedes EQ; the external gain/filter stages feed it.
   start=raw.index('c_wet+=c_smooth',raw.index('@sample'))
   comp=raw[start:];raw=raw[:start]
   comp=comp.replace('c_gain=(1+c_wet*(c_last*c_makeup-1))*c_trim;','c_gain=1+c_wet*(c_last*c_makeup-1);')
   raw=raw.replace('fade>0 ? process_stereo(active_bank,spl0,spl1)',comp+'\nfade>0 ? process_stereo(active_bank,spl0,spl1)',1)
   raw+='spl0*=c_trim;spl1*=c_trim;\n'
  write(target,raw)
print('Built combined 4000 channel DSP and four standalone input/filter pairs.')
