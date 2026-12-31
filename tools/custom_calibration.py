"""Shared Custom sound refinements. Preserve the original control IDs and host delay."""
import re


def refine(key, s):
    slot, name = key[7:].split('_', 1)

    def change(old, new):
        nonlocal s
        if old not in s:
            raise ValueError((key, old))
        s = s.replace(old, new)

    if name in ('130', '2500'):
        # Link rectified control voltages, not alternating peaks of two waves.
        x,y = ('l','r') if name=='130' else ('dl','dr')
        change(f'power=max({x}*{x},{y}*{y}); rms_power+=power_coeff*(power-rms_power);',
               f'''// Independent RMS cells feeding a common gain element.
rms_l+=power_coeff*({x}*{x}-rms_l);
rms_r+=power_coeff*({y}*{y}-rms_r);
rms_power=max(rms_l,rms_r);''')
    if name in ('176','2254','9146'):
        # Linearize the feedback loop locally. Exact sampled pole for a
        # constant level above the knee, continuous approach to the open loop.
        change('attack=min(attack,limit_step);', '''// Integrate the high-ratio feedback pole without hard clipping the time constant.
closed_attack=(1-(1-attack)^ratio)/ratio;''')
        change('speed=target>reduction ? attack :', '''feedback_fraction=detected<=knee_start ? 0 : min(1,(10*log10(detected)-threshold)/knee+.5);
speed=target>reduction ? attack+(closed_attack-attack)*feedback_fraction :''')
    if name=='160':
        change('power+=release*charge*(q-power);','''// The detector current scales the continuous-time pole.
power+=(1-exp(-240*db*charge/srate))*(q-power);''')
    if name in ('4000','Gate_Exp'):
        # Estimate the crest between two samples. No lookahead or audio delay.
        change('@init','''@init
function crest38(x) instance(a,b) local(d,curv,p) (
  p=abs(x);
  abs(b)>abs(a) && abs(b)>p ? (
    curv=2*b-a-x; d=x-a;
    abs(curv)>0.000000000001 ? p=max(p,abs(b+d*d/(8*curv)));
  );
  a=b;b=x;p;
);''')
        prefix='peak = max(' if name=='4000' else 'gate_peak=max('
        change(prefix+'max(abs(spl0),abs(spl1))',prefix+'max(crestL.crest38(spl0),crestR.crest38(spl1))')
    if name=='1176':
        # Convert the backward Euler step of R54 || R55 || C27 to a
        # zero-order-held current source with exact exponential discharge.
        change('rb=1/(1/r54+1/(25000-r55)+srate*c27);','''bridgeR=1/(1/r54+1/(25000-r55));
bridgeScale=exp(-1/(srate*bridgeR*c27));
rb=bridgeR*(1-bridgeScale);''')
        change('loopDrive=1+(rb/(1-rb*srate*c27))/ra;', 'loopDrive=1+bridgeR/ra;')
        change('bridgeScale=rb*srate*c27;', '')
    if name=='LA-2A':
        change('slowCell-=slowCell*depth/(srate*(.145+1.15*history));',
               'slowCell*=exp(-depth/(srate*(.145+1.15*history)));')
        change('fastCell-=fastCell*photoFall*depth;', 'fastCell*=(1-photoFall)^depth;')
    if name=='Abbey' and slot=='comp':
        change('holdSamples=srate*0.001;', 'holdSamples=max(1,floor(srate*0.001+.5));')
        change('peakAge>holdSamples ? detector=rectified;', 'peakAge>=holdSamples ? detector=rectified;')
        change('vca=1+wet*(mult-1);','// Use the midpoint control voltage over this integration interval.\nvca=1+wet*(sqrt(mult*10^(gainDB/20))-1);')
    if name=='G-Bus':
        change('abs(f)<.000000001 ? iteration=32', 'abs(f)<.00000000001 ? iteration=40')
        change('iteration<32;', 'iteration<40;')
    if name=='Stressor':
        change('// Third-order magnitude-normalized Bessel high pass. This is audio only.',
               '// Bessel-derived audio HP. Fit the EL8-X manual points at 30 and 65 Hz.')
        change('q1=.9996292*k;q2=(.4998146*.4998146+.47684035*.47684035)*k*k;',
               'q1=1.04423573*k;q2=.41971686*k*k;')

    if slot=='gain' and name not in ('Abbey','ATB','737','737_Output') or slot=='filters' and name=='Abbey':
        if name=='Jensen':
            change('active ? ( loop(4,','active ? ( loop(8,')
            for ch in 'LR':
                change(f'result=clipped-{ch}_dcx+',f'result=.5*(1+dc_a)*(clipped-{ch}_dcx)+')
        elif name=='Abbey':
            # One more magnitude constraint on the matched analog poles.
            change('b1=norm-2*b0;', '''// Least squares on the upper midrange and high band.
weight=1-cos(omega);
omega=omega*2/3; ratio=ratio*2/3;
response=1/sqrt((1-ratio*ratio)^2+(ratio/.650093)^2);
mag=sqrt(((1+d2)*cos(omega)+d1)^2+((1-d2)*sin(omega))^2);
w2=1-cos(omega);
b0=(b0*weight^2+.5*w2*(norm-response*mag))/(weight^2+w2^2);
b1=norm-2*b0;''')
        else:
            # Simpson correction of the magnetizing current integral. The
            # midpoint flux follows a linear input over one sample period.
            change('instance(history,loss) local(rhs,z,y,delta)', 'instance(history,loss,prev_v,prev_z) local(rhs,z,y,delta,mid,midloss)')
            change('history=rhs+step*(y-loss);','history=z+step*y;')
            law='1+1.33937068204*abs(mid)+2.16439390048*mid*mid' if name=='ISA' else '1+mid*mid'
            change('  loss=damping*z*',f'''  // Correct trapezoidal loss error in the reference transformer solver.
  !economy && abs(z)<stiff_limit ? (
    mid=.5*(prev_z+z)+.25*step*(prev_v-v);
    midloss=damping*mid*({law});
    z+=step*(loss+damping*z*({law.replace("mid","z")})-2*midloss)*(2/3)/(1+scaled_loss);
  );
  prev_v=v; prev_z=z;
  loss=damping*z*''')


    if slot in ('eq','filters') and name in ('Black','Brown','Pink','Gate_Exp'):
        if slot=='filters':
            change('wh=prewarp(slider1);wl=prewarp(slider2);','''// Track the actual RC product at the resistance stops.
 wh=prewarp(model==0 ? 1/(2*$pi*sqrt((hpr+1500)*(hpr+1800)*.00000022*.00000033)) : 1/(2*$pi*(hpr+1800)*.00000022));
 wl=prewarp(1/(2*$pi*(lpr+(model==1?680:470))*sqrt(.0000000068*.0000000033)));''')
        else:
            # DC target of the correction is unity. Distribute the
            # residual over the taps to minimize added squared error.
            change('i=0;l1=0;loop(corr_taps,','i=0;l1=0;dc=0;loop(corr_taps,')
            change('base[400+i]=v;l1+=abs(v);i+=1;', 'base[400+i]=v;dc+=v;l1+=abs(v);i+=1;')
            change('// A failed numerical construction', '''abs(dc-1)<.01 ? (
    v=(1-dc)/corr_taps; i=0;loop(corr_taps,base[400+i]+=v;i+=1;);
   );
   // A failed numerical construction''')
        # Preserve the established circuit solutions, including the fast
        # magnitude correction. Stop control switches injecting a slope jump.
        for x in (['new0','new1','newy'] if slot=='eq' else ['newleft','newright']):
            change(f'fade*({x}-',f'(fade*fade*(3-2*fade))*({x}-')
    if slot=='filters' and name in ('80','ISA','A-Range'):
        change('mix=(fade_length-fade+1)/fade_length;', '''mix=(fade_length-fade+1)/fade_length;
 mix=mix*mix*(3-2*mix);''')
        # Avoid a second cold start on repeated identical slider events.
        control_count={'80':2, 'ISA':2, 'A-Range':7}[name]
        signature='+'.join(f'{8**(i-1)}*slider{i}' for i in range(1,control_count+1))
        change('@slider\npending=1;', f'''filter_code={signature};
@slider
requested_code={signature};
pending=requested_code!=filter_code;''')
        change('save_hot(active_bank);','filter_code=requested_code;save_hot(active_bank);')
        if name=='A-Range':
            # Separate real pole and damped pair for each HP switch.
            # The 50 Hz setting interpolates the two recorded positions.
            change('function configure() (', '''function trident_hp(real_hz,pair_hz,q) local(t,d) (
  t=tan($pi*real_hz/srate);
  section(1,-1,0,1+t,t-1,0);
  t=tan($pi*pair_hz/srate); d=t*t;
  section(1,-2,1,1+t/q+d,2*(d-1),1-t/q+d);
);
function configure() (''')
            change('cut(25,1,3)', 'trident_hp(25,22.5,.9)')
            change('cut(50,1,3)', 'trident_hp(67,28,1)')
            change('cut(100,1,3)', 'trident_hp(180,34,1.1)')
        if name!='80':
            # Match the analogue low-pass skirt instead of forcing a
            # digital zero at Nyquist. Retain the original HP pole count.
            change('function cut(hz,highpass,poles) local(t,q,d) (','''function cut(hz,highpass,poles) local(t,q,d,w,r,p1,p2,d0,dn,x,nn,b1,sum,c,sn,den,disc,u) (
  !highpass && hz>0 && hz<srate*.43 ? (
    w=2*$pi*hz/srate; x=$pi/w;
    poles%2 ? (
      nn=1/sqrt(1+x*x); t=sqrt(.5/(.5-nn*nn))/tan(w*.5);
      section(1+nn*t,1-nn*t,0,1+t,1-t,0);
    );
    q=poles==3 ? 1 : sqrt(.5);
    d=1/(2*q); r=exp(-d*w);
    p1=-2*r*cos(w*sqrt(1-d*d)); p2=r*r;
    d0=1+p1+p2; dn=1-p1+p2;
    nn=dn/sqrt((1-x*x)^2+(x/q)^2);
    sum=(d0+nn)*.5; b1=(d0-nn)*.5;
    c=cos(w); sn=sin(w);
    den=(p1+(1+p2)*c)^2+((1-p2)*sn)^2;
    disc=(q*q*den-(b1+sum*c)^2)/(sn*sn);
    disc>=0 ? (
      u=.5*(sum+sqrt(disc)); section(u,b1,sum-u,1,p1,p2);
    ) : (
      t=tan(.5*w);d=t*t;
      section(d,2*d,d,1+t/q+d,2*(d-1),1-t/q+d);
    );
  ) :''')
    if slot=='eq':
        if name=='ATB':
            change('oldl+fade*','oldl+(fade*fade*(3-2*fade))*')
            change('oldr+fade*','oldr+(fade*fade*(3-2*fade))*')
        if name=='550':
            # Transfer FIR input history, not coefficients or IIR state.
            change('configure(); fade=fade_length;', '''configure();
  write_bank[156]=active_bank[156]; memcpy(write_bank+177,active_bank+177,68);
  fade=fade_length;''')
            if name=='550':
                change('shelf(1600[min(6,max(0,floor(slider18+.5)))],',
                       'shelf(.293*1600[min(6,max(0,floor(slider18+.5)))],')
        if name=='A-Range':
            # Conservative shared edge factors, not per-example gain offsets.
            change('shelf(1056[','shelf(2.75*1056[')
            change('shelf(1248[','shelf(.4*1248[')
            change('],slider6,1);','],slider6,.65);')
        if name in ('1073','610-A','A-Range','ISA_110'):
            change('local(g,dc,hf,x,m,n,t)', 'local(g,dc,hf,x,m,n,t,f1,f2,a1,a2,m2)')
            change('    section(dc+n*t,dc-n*t,0,1+t,1-t,0);','''    // Match two audible frequencies instead of using Nyquist as an anchor.
    high && hz>1000 ? (
      f1=min(hz,.19*srate); f2=min(18000,.37*srate);
      x=f1/hz; m=(dc*dc+hf*hf*x*x*dc/hf)/(1+x*x*dc/hf);
      x=f2/hz; m2=(dc*dc+hf*hf*x*x*dc/hf)/(1+x*x*dc/hf);
      a1=(m-dc*dc)/tan($pi*f1/srate)^2;
      a2=(m2-dc*dc)/tan($pi*f2/srate)^2;
      f2>f1 && abs(m2-m)>0.0000000001 ? (
        t=sqrt((a1-a2)/(m2-m)); n=sqrt(m+a1/(t*t));
      );
    );
    section(dc+n*t,dc-n*t,0,1+t,1-t,0);''')
        if name=='Abbey':
            change('cutTarget=10^(min(0,slider7)/20);','''// Finite analog shelf gain at Nyquist, with midpoint at 10 kHz.
cutGain=10^(min(0,slider7)/20);
nyRatio=srate/20000;
cutTarget=sqrt((1+cutGain*nyRatio^2)/(1+nyRatio^2/cutGain));
trebleTarget=cutGain<1 && nyRatio>1.01 ? sqrt((cutGain-cutTarget^2)/(1-cutGain)) : 1;''')
            change('lowG=1; highG=1;', 'trebleScale=1; lowG=1; highG=1;')
            change('k=trebleK*sqrt(highG);','trebleScale+=smooth*(trebleTarget-trebleScale); k=trebleK*trebleScale;')
        if name=='EQP-1A':
            change('dc+=dcRate*(y-dc);\n  y-=dc;', '''// Midpoint AC coupling retains unity gain at the top of the band.
  y-=dc;
  dc+=dcRate*y;
  y*=1-.5*dcRate;''')
    return s
