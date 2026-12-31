"""Drive correction for shared preamps. ISA retains its original calibration."""
INIT = """
// Track stereo power after removing the actual smoothed drive.
// One bounded correction for both channels keeps the stereo image intact.
match_rate=1-exp(-1/(0.15*srate));
match_slew=1-exp(-1/(0.005*srate));
level_match=1;
function match_drive(x,y,l,r,mix) local(target) (
  ref_power+=match_rate*(x*x+y*y-ref_power);
  wet_power+=match_rate*(l*l+r*r-wet_power);
  target=wet_power>0.000000000001 ? min(4,sqrt(ref_power/wet_power)) : 1;
  level_match+=match_slew*(target-level_match);
  mix=min(1,max(0,mix));
  spl0=x+mix*(l*level_match-x);
  spl1=y+mix*(r*level_match-y);
);
"""

def apply(s,name):
    if name=='ISA':
        # Real input gain before the transformer and independent output trim.
        s=s.replace('@init','slider4:0<-24,24,.1>Output Trim (dB)\n@init\npost=10^(slider4/20);')
        s=s.replace('@slider','@slider\npost_target=10^(slider4/20);')
        return s+'\npost+=(post_target-post)*slew; spl0*=post;spl1*=post;\n'
    s=s.replace('@init\n','@init\n'+INIT,1)
    if name=='Abbey':
        s=s.replace('slider3:0<-12,12,0.1>Input Gain','slider3:0<0,12,0.1>Gain')
        return s.replace('spl0=l/trim; spl1=r/trim;',
            'match_drive(spl0+delta,spl1-delta,l/trim,r/trim,5*(trim-1));')
    if name=='ATB':
        s=s.replace('slider3:0<-10,10,0.1>Line Trim','slider3:0<0,10,0.1>Line Gain')
        return s.replace('  spl0+=wet*(vl-spl0);spl1+=wet*(vr-spl1);',"""
  // The mic transformer feeds two ganged gain stages with finite rails.
  drive=linegain*(1-mic)+secondary*gang*gang*mic;
  rms2+=match_slew*(0.5*(spl0*spl0+spl1*spl1)-rms2);
  trim=min(drive,ceiling/sqrt(max(rms2,0.000000000001)));
  match_drive(spl0,spl1,vl/trim,vr/trim,wet*min(1,5*(drive-1)));""")
    if name=='737':
        s=s.replace('slider2:5<','slider2:0<')
        # Start at unity on each measured preamp curve.
        return s[:s.index('input_target=')]+"""base=1411+41*(slider1+2*slider3);
anchor=slider1 ? 10 : 20;
drive_db=interp(base,anchor+(40-anchor)*slider2/10)-interp(base,anchor);
drive_db+=slider3*slider2*(slider1 ? 1.5 : 0.9);
input_target=exp(db*max(0,drive_db-20*slider1*slider5));
!started ? (trim=input_target;started=1;);
@sample
ready && slider32 ? (
 trim+=smooth*(input_target-trim);
 polarity=slider4 ? -1 : 1;
 x=spl0*polarity;y=spl1*polarity;
 l=left.front(x*trim);r=right.front(y*trim);
 match_drive(x,y,l/trim,r/trim,5*(trim-1));
);
"""
    if name=='737 Output':
        # Custom uses drive. Output level stays on its own control.
        s=s.replace('@init','slider34:0<0,12,0.1>Drive (dB)\n@init',1)
        s=s.replace('!started ? (makeup=output_target;', 'drive_target=exp(db*slider34);\n!started ? (drive=drive_target;makeup=output_target;')
        return s.replace(' spl0=left.color(spl0)*makeup;spl1=right.color(spl1)*makeup;',"""
 drive+=smooth*(drive_target-drive);
 l=left.color(spl0*drive);r=right.color(spl1*drive);
 match_drive(spl0,spl1,l/drive,r/drive,5*(drive-1));
 spl0*=makeup;spl1*=makeup;""")
    if name=='Jensen':
        return s.replace('min(4,sqrt(', 'min(32,sqrt(').replace('spl0=dry_left+blend*(wet_left-dry_left);spl1=dry_right+blend*(wet_right-dry_right);',
            'match_drive(dry_left,dry_right,wet_left,wet_right,blend*min(1,5*(drive-1)));')
    assert name in ('1073','2448','A-Range','610'),name
    s=s.replace('slider1:0<-24,24,.1>Input Gain','slider1:0<0,24,.1>Saturation')
    s=s.replace('@sample\n','@sample\ndry_l=spl0;dry_r=spl1;\n')
    return s+'\nmatch_drive(dry_l,dry_r,spl0,spl1,5*(gain-1));\n'
