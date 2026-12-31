"""Stereo Console EQ designs. See docs/EQ-Expansion.md for calibration limits."""
from pathlib import Path

models = {
    'BAX': ('4 - 5 / 3 - 2 / 1 - 6', [
        '0<0,7,1{Out,12,18,24,30,36,43,54}>Low Cut (Hz)',
        '3<0,7,1{74,84,98,116,131,166,230,361}>Low Shelf (Hz)',
        '0<-5,5,0.5>Low Level (dB)', '0<-5,5,0.5>High Level (dB)',
        '2<0,7,1{18k,7.1k,4.8k,3.4k,2.5k,2.1k,1.8k,1.6k}>High Shelf (Hz)',
        '0<0,7,1{Out,70k,28k,18k,12.6k,11.1k,9k,7.5k}>High Cut (Hz)']),
    '560': (' / '.join(map(str,range(1,11))), [
        f'0<-12,12,0.1>{hz} Hz (dB)' for hz in (16000,8000,4000,2000,1000,500,250,125,63,31)]),
    'UV': ('1 - 2 / 3 4 5 6 / 7 8 9 10 / 11 - 12 / 13 - 14', [
        '0<-9,9,0.1>HF Gain (dB)','1<0,3,1{8k,12k,16k,20k}>HF Shelf (Hz)',
        '0<-9,9,0.1>HMF Gain (dB)','1<0.5,2.5,0.01>HMF Q',
        '2000<600,9000,1>HMF Frequency (Hz)','0<0,1,1{Off,On}>HMF Focus',
        '0<-9,9,0.1>LMF Gain (dB)','1<0.5,2.5,0.01>LMF Q',
        '350<100,1100,1>LMF Frequency (Hz)','0<0,1,1{Off,On}>LMF Focus',
        '0<-9,9,0.1>LF Gain (dB)','1<0,3,1{30,50,70,90}>LF Shelf (Hz)',
        '0<0,3,1{Off,30,40,50}>High Pass (Hz)','0<-12,12,0.1>Trim (dB)']),
    'nvelope': ('1 - 2 / 3 - 4 / 5 - 6', [
        '0<-15,15,0.1>Attack (dB)','200<20,8000,1>Freq A (Hz)',
        '0<-15,15,0.1>Sustain (dB)','420<50,15000,1>Freq S (Hz)',
        '0<0,2,1{Full Range,Dual Band,EQ}>Mode','0<0,1,1{Off,On}>Auto Gain'])
}
common = """
@init
db=log(10)/20;
ramp=max(1,floor(srate*0.005));
// Each section holds coefficients, per-sample increments and L/R delay lines.
function setup(b,c0,c1,c2,d1,d2) (
 b[5]=(c0-b[0])/steps; b[6]=(c1-b[1])/steps; b[7]=(c2-b[2])/steps;
 b[8]=(d1-b[3])/steps; b[9]=(d2-b[4])/steps;
);
function stepcoef(b) (
 b[0]+=b[5]; b[1]+=b[6]; b[2]+=b[7]; b[3]+=b[8]; b[4]+=b[9];
);
function filter(b,i,x) local(y) (
 y=x*b[0]+i[0]*b[1]+i[1]*b[2]-i[2]*b[3]-i[3]*b[4];
 i[1]=i[0]; i[0]=x; i[3]=i[2]; i[2]=y;
 y;
);
"""
bell = """
function bell(b,f,q,g) local(w,a,k,h) (
 w=2*$pi*min(f/srate,0.475);
 a=exp(db*g/2);
 k=w/(2*q);
 h=1/(1+k/a);
 setup(b,(1+k*a)*h,-2*cos(w)*h,(1-k*a)*h,-2*cos(w)*h,(1-k/a)*h);
);
"""
shelf = """
// Match analog shelf magnitude at DC and Nyquist, preserving low-frequency slope.
// Factor the resulting power polynomials into minimum-phase numerator/denominator.
function shelf(b,f,g,high) local(a,p,z,t,m,u,v) (
 a=exp(db*g/2);
 t=high ? 1 : a*a;
 p=2*$pi*f/srate*(high ? a : 1/a);
 z=2*$pi*f/srate*(high ? 1/a : a);
 m=sqrt((1+($pi/z)^2)/(1+($pi/p)^2));
 u=sqrt(max(0,4/($pi*$pi)+4/(p*p)));
 v=m*u;
 setup(b,t*(1+v)/(1+u),t*(1-v)/(1+u),0,(1-u)/(1+u),0);
);
"""
cut = """
function cut(b,f,hp) local(k,h,c,w,r,d,e,a,m,u,v,j) (
 f<=0 ? setup(b,1,0,0,0,0) : hp ? (
 k=tan($pi*min(0.47,f/srate));
 h=1/(1+sqrt(2)*k+k*k);
 setup(b,h,-2*h,h,2*(k*k-1)*h,(1-sqrt(2)*k+k*k)*h);
 ) : (
 // Pole matching avoids collapsing the 28 and 70 kHz stops at 44.1 kHz.
 // Factor a numerator matching analog power at DC, Fs/4 and Nyquist.
 w=2*$pi*f/srate;
 r=exp(-w/sqrt(2));
 d=-2*r*cos(w/sqrt(2)); e=r*r;
 a=1+d+e;
 c=(1-d+e)/sqrt(1+($pi/w)^4);
 m=((1-e)^2+d*d)/(1+(0.5*$pi/w)^4);
 u=(a+c)/2; v=(a-c)/2; j=sqrt(max(0,m-v*v));
 setup(b,(u+j)/2,v,(u-j)/2,d,e);
 );
);
"""
def select(n, values):
    return ''.join(f'slider{n}<{i+1} ? {v} : ' for i,v in enumerate(values[:-1]))+str(values[-1])

def source(name):
    controls=models[name][1]
    title='Envelope' if name=='nvelope' else name
    header=f'desc:Console EQ - {title}\ntags: EQ\noptions:maxmem=8192\n'
    header+=''.join(f'slider{i}:{s}\n' for i,s in enumerate(controls,1))
    header+='in_pin:Left\nin_pin:Right\nout_pin:Left\nout_pin:Right\n'
    code=header+common
    if name!='560': code+=shelf
    if name in ('UV','560'): code+=bell
    if name=='BAX': code+=cut
    if name=='nvelope': code+=(Path(__file__).parent/'nvelope.eel').read_text()
    else:
        code+='\n@slider\nsteps=ready ? ramp : 1; ready=1;\n'
        if name=='BAX':
            count=4
            code+=f"""
cut(0,{select(1,[0,12,18,24,30,36,43,54])},1);
shelf(20,{select(2,[163,186,216,255,290,365,506,794])},slider3*1.22,0);
shelf(40,{select(5,[18000,7100,4800,3400,2500,2100,1800,1600])},slider4*1.16,1);
cut(60,{select(6,[0,70000,28000,18000,12600,11100,9000,7500])},0);
"""
        elif name=='560':
            count=10
            for i,s in enumerate(controls):
                freq=s.split('>')[1].split()[0]
                code+=f'gb=slider{i+1}; bell({20*i},{freq},0.55+0.105*abs(gb),gb);\n'
        else:
            count=6
            code+="""
// Third-order Butterworth HPF: real pole followed by the Q=1 pair.
slider13 ? (
 k=tan($pi*(20+slider13*10)/srate);
 h=1/(1+k+k*k);
 setup(0,h,-2*h,h,2*(k*k-1)*h,(1-k+k*k)*h);
 setup(100,1/(1+k),-1/(1+k),0,(k-1)/(1+k),0);
) : (setup(0,1,0,0,0,0); setup(100,1,0,0,0,0););
shelf(20,30+20*slider12,slider11,0);
bell(40,slider9,slider8*(slider10 ? 4 : 1),slider7*(1+slider10));
bell(60,slider5,slider4*(slider6 ? 4 : 1),slider3*(1+slider6));
shelf(80,8000+4000*slider2,slider1,1);
trimstep=(exp(db*slider14)-trim)/steps;
"""
        code+='@sample\nsteps>0 ? (\n'
        for i in range(count): code+=f' stepcoef({20*i});\n'
        if name=='UV': code+=' trim+=trimstep;\n'
        code+=' steps-=1;\n);\n'
        for i in range(count):
            b=20*i
            code+=f'spl0=filter({b},{b+10},spl0); spl1=filter({b},{b+14},spl1);\n'
        if name=='UV': code+='spl0*=trim; spl1*=trim;\n'
    if name=='560':
        # 2448 uses the same pre-EQ VU output as the 550.
        code=code.replace('in_pin:Left','slider26:-120<-120,24,0.01>-Input meter (dB)\nin_pin:Left')
        code=code.replace('@init\n','@init\ninput_meter_peak=0; input_meter_decay=exp(-1/(.3*srate)); slider26=-120;\n')
        code=code.replace('@sample\n','@block\nslider26=max(-120,20*log10(max(.000001,input_meter_peak)));\n'
                          '@sample\ninput_meter_peak=max(max(abs(spl0),abs(spl1)),input_meter_peak*input_meter_decay);\n')
    return code
