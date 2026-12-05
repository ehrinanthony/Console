"""Experimental multirate magnetic core; keep the full-rate reference intact."""
from model import HERE
import re

def main():
    src=(HERE/'Effects/4000-Jensen-Input.jsfx').read_text()
    src=src.replace('(Optimized Prototype)','(Multirate Candidate)')
    src=src.replace('function setup() local(k,w,d,p,j)', 'function setup() local(k,w,d,p,j,q)')
    extra='''
 core_step=max(1,floor(srate/24000));core_rate=srate/core_step;dt=.5/core_rate;
 core_age=core_step;
 k=tan($pi*(core_rate*.2)/srate);
 cb0=k*k/(1+k/0.541196100146197+k*k);cb1=2*cb0;cb2=cb0;
 ca1=2*(k*k-1)/(1+k/0.541196100146197+k*k);ca2=(1-k/0.541196100146197+k*k)/(1+k/0.541196100146197+k*k);
 db0=k*k/(1+k/1.306562964876377+k*k);db1=2*db0;db2=db0;
 da1=2*(k*k-1)/(1+k/1.306562964876377+k*k);da2=(1-k/1.306562964876377+k*k)/(1+k/1.306562964876377+k*k);
 core_advance=(1/0.541196100146197+1/1.306562964876377)/(2*k);
 cL1=cL2=cR1=cR2=dL1=dL2=dR1=dR2=0;
 lossL=lossR=deltaL=deltaR=0;
 linLx=linLy=linRx=linRy=hiLx=hiLy=hiRx=hiRy=0;
 lin_b=39.23665225021927/(2*core_rate+39.23665225021927);
 lin_a=(39.23665225021927-2*core_rate)/(39.23665225021927+2*core_rate);
 hi_b=39.23665225021927/(2*irate+39.23665225021927);
 hi_a=(39.23665225021927-2*irate)/(39.23665225021927+2*irate);
'''
    src=src.replace('drive_smooth=1-exp',extra+'\n drive_smooth=1-exp')
    for ch in ['L','R']:
        start=src.index(f'function process{ch}(vin)')
        end=src.index('\n);',start)+4
        proc=src[start:end]
        cut=proc.index('v=e/(1000*coupling);')+len('v=e/(1000*coupling);')
        core=proc[:cut]+ f'\n linear=lin_b*(vin+lin{ch}x)-lin_a*lin{ch}y;lin{ch}x=vin;lin{ch}y=linear;\n vin-v-linear;\n);'
        core=core.replace(f'function process{ch}',f'function core{ch}')
        signature=proc[:proc.index(' (\n')+3]
        high=signature+f'linear=hi_b*(vin+hi{ch}x)-hi_a*hi{ch}y;hi{ch}x=vin;hi{ch}y=linear;v=vin-linear-(loss{ch}+delta{ch}*(core_age+core_advance)/core_step);\n'+proc[cut:]
        src=src[:start]+core+'\n'+high+src[end:]
    # This path takes the input aligned with the upsampler's 16-sample
    # group delay; only the small nonlinear magnetic loss is rate-reduced.
    # The full-band audio, amplifier, slew limit and HF response stay at
    # the original oversampled rate. Extrapolation compensates LP delay.
    extra='''
 core_inL=inL[input_pos+16]*calibration*drive;
 core_inR=inR[input_pos+16]*calibration*drive;
 cl=cb0*core_inL+cL1;cL1=cb1*core_inL-ca1*cl+cL2;cL2=cb2*core_inL-ca2*cl;
 cr=cb0*core_inR+cR1;cR1=cb1*core_inR-ca1*cr+cR2;cR2=cb2*core_inR-ca2*cr;
 dl=db0*cl+dL1;dL1=db1*cl-da1*dl+dL2;dL2=db2*cl-da2*dl;
 dr=db0*cr+dR1;dR1=db1*cr-da1*dr+dR2;dR2=db2*cr-da2*dr;
 core_age>=core_step ? (
  newL=coreL(dl);newR=coreR(dr);
  deltaL=newL-lossL;deltaR=newR-lossR;lossL=newL;lossR=newR;core_age=0;
 );
'''
    start=src.index('@sample')
    pos=src.index('\nfactor==2',start)
    src=src[:pos]+extra+src[pos:]
    src=src.replace('fade=min(1,fade+fade_step)', 'core_age+=1;\nfade=min(1,fade+fade_step)')
    target=HERE/'tests/fast-effects';target.mkdir(exist_ok=True)
    (target/'4000-Jensen-Input.jsfx').write_text(src)
    (HERE/'native/Effects/Jensen/Fast.jsfx').write_text(src)
    print('Wrote experimental multirate candidate')

if __name__=='__main__':main()
