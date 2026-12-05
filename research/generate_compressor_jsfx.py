"""Generate an isolated native JSFX probe of the validated feedback solver."""
from compressor_diodes import source_table
from compressor_reference import VCA_DB_PER_V
from pathlib import Path
import json,re
from decimal import Decimal

root=Path(__file__).parent
cal=json.loads((root/'hardware-calibration.json').read_text())
text='''desc:Ehrin Research - Original Bus Compressor Circuit
slider1:8.094073626<-30,30,.0001>Input Calibration (dB)
slider2:0<0,5,1{0.1 ms,0.3 ms,1 ms,3 ms,10 ms,30 ms}>Attack
slider3:0<0,4,1{0.1 s,0.3 s,0.6 s,1.2 s,Auto}>Release
slider4:1<0,2,1{2:1,4:1,10:1}>Ratio
slider5:1<0,1,1{Nominal,Measured G384}>Timing Calibration
slider6:0<0,1,1{Audio,Gain Trace}>Research Output
in_pin:Left
in_pin:Right
out_pin:Left
out_pin:Right
@init
ext_nodenorm=1;
'''
for ix,ratio in enumerate((2,4,10)):
    table=source_table(ratio)
    for offset in range(0,len(table),32):
        text+=f'mem_set_values({10000+ix*4096+offset},'+','.join(format(v,'.16g') for v in table[offset:offset+32])+');\n'
text+='''function lookup(logcurrent) local(index,lo,frac) (
 index=min(4094.999999,max(0,(logcurrent+28)*4095/24));lo=floor(index);frac=index-lo;
 source=table[lo]+frac*(table[lo+1]-table[lo]);derivative=(table[lo+1]-table[lo])*4095/24;
);
function setup() local(dt,rf,cf,rs,cs) (
 ra=slider2==0?820:slider2==1?2700:slider2==2?8200:slider2==3?27000:slider2==4?82000:270000;
 rf=slider3==0?180000:slider3==1?270000:slider3==2?560000:slider3==3?1200000:91000;
 cf=.00000047;
'''
for i,c in enumerate(cal['release_capacitors']):
    text+=f'slider5 && slider3=={i} ? cf={c["effective_capacitance_f"]:.16g};\n'
text+=f'vca={VCA_DB_PER_V:.16g};audio_scale={cal["audio_vca_scale"]:.16g};\n'
text+='''
 rs=750000;cs=slider3==4?.0000068:0;
 dt=1/srate;
 a1=(2*rf*cf-dt)/(2*rf*cf+dt);b1=2*dt*rf/(2*rf*cf+dt);
 a2=cs>0?(2*rs*cs-dt)/(2*rs*cs+dt):0;b2=cs>0?2*dt*rs/(2*rs*cs+dt):0;
 b=b1+b2;bleak=1+b/(2*3300000);bj=b/bleak;
 decay=exp(-dt/.0000094);half=sqrt(decay);vcaln=vca*log(10)/20;
 logscale=slider1*log(10)/20+log(33000/47000/20000);table=10000+4096*slider4;
 nvt=.045263;isat=.00000000252;lastsr=srate;
);
setup();
@slider
setup();
@block
lastsr!=srate?setup();
@sample
sample=max(abs((spl0+oldl)*.5),abs((spl1+oldr)*.5));
oldl=spl0;oldr=spl1;
logamp=log(max(sample,.000000000000000000000000000001))+logscale;
p1=a1*c1;p2=a2*c2;p=p1+p2;old=c1+c2;
u0=(p-b*old/(2*3300000))/bleak;
mid0=(old+u0)*.5;cvm0=cv*half+mid0*(1-half);
lookup(logamp-vcaln*cvm0);f0=min(14,source)-mid0;j=0;
f0>0 ? (
 lower=0;upper=f0/(ra+bj*.5);j=min(upper,max(upper*.05,previous_j));iteration=0;
 loop(24,
  mid=mid0+bj*j*.5;cvm=cv*half+mid*(1-half);
  lookup(logamp-vcaln*cvm);
  source>14?(source=14;derivative=0;);
  f=source-mid-ra*j-nvt*log(1+j/isat);
  abs(f)<.000000001 ? iteration=24 : (
   f>0?lower=j:upper=j;
   df=-derivative*vcaln*(1-half)*bj*.5-bj*.5-ra-nvt/(j+isat);
   candidate=j-f/df;j=candidate>lower && candidate<upper?candidate:(lower+upper)*.5;
  );
  iteration+=1;
  iteration>=24 ? (break;);
 );
);
u=u0+bj*j;injection=j-(old+u)*.5/3300000;
c1=p1+b1*injection;c2=p2+b2*injection;
cv=cv*decay+(old+u)*.5*(1-decay);previous_j=j;
gr=max(0,cv*vca*audio_scale);gain=exp(-gr*log(10)/20);
spl0*=gain;spl1=slider6?gr/40:spl1*gain;
'''
# EEL2 has no C-style break statement. Its while(condition) form is explicit.
text=text.replace('loop(24,','while(\n').replace('  iteration>=24 ? (break;);','  iteration<24;')
text=re.sub(r'\b\d+(?:\.\d*)?[eE][+-]?\d+',lambda m:format(Decimal(m.group()),'f'),text)
(root/'prototypes/bus_circuit_probe.jsfx').write_text(text)
print('Generated',len(text),'bytes')
