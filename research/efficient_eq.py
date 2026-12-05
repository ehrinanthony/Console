"""Host-rate Brown/Black circuit mapping and complex response correction."""
from pathlib import Path
import re
root=Path(__file__).resolve().parent.parent

def wrap(source):
    assert 'fast_process_0' in source
    source=source.replace('function prewarp(f) local(w) (corr_reference?1:', 'function prewarp(f) local(w) ((corr_reference || fast_mode)?1:')
    assert 'corr_reference || fast_mode' in source
    old='os_stages=slider24 ? max(0,min(3,floor(slider24)-1)) : max(0,min(3,ceil(log(176400/srate)/log(2)-.000000001)));'
    assert old in source
    source=source.replace(old,'fast_mode=slider24==0 && slider13<1.5 && srate>=44100;\n '+old.replace(': max(0,min(3,ceil',': fast_mode ? 0 : max(0,min(3,ceil'))
    source=source.replace('os_last_quality!=slider24?', 'os_last_quality!=slider24 || fast_mode!=(slider24==0 && slider13<1.5 && srate>=44100)?')
    # Matched-pole/zero map only for the efficient base-rate bank. The target bank
    # stays trapezoidal, evaluated at inverse-warped frequencies for analog response.
    old='sections=pair_roots(count,qr_pr,qr_pi,qr_pp);'
    mapping='''
     fast_mode && !corr_reference && ok ? (
      mp_log=0;mp_pass=0;
      loop(2,
       mp_r=mp_pass?qr_zr:qr_pr;mp_i=mp_pass?qr_zi:qr_pi;mp_sign=mp_pass?1:-1;
       i=0;loop(count,
        mp_x=mp_r[i];mp_y=mp_i[i];
        mp_old=max(.000000000000000000000001,(1-mp_x)^2+mp_y^2);
        mp_den=(mp_x+1)^2+mp_y^2;
        mp_pass && mp_den<.0000000000000001 ? (mp_nr=0;mp_ni=0;) : (
         mp_den=max(.000000000000000000000001,mp_den);
         mp_real=2*(mp_x*mp_x+mp_y*mp_y-1)/mp_den;
         mp_imag=4*mp_y/mp_den;
         mp_real>0.000001?ok=0;
         mp_mag=exp(max(-700,min(0,mp_real)));
         mp_nr=mp_mag*cos(mp_imag);mp_ni=mp_mag*sin(mp_imag);
        );
        mp_new=max(.000000000000000000000001,(1-mp_nr)^2+mp_ni^2);
        mp_log+=mp_sign*.5*log(mp_old/mp_new);
        mp_r[i]=mp_nr;mp_i[i]=mp_ni;i+=1;
       );mp_pass+=1;
      );
      dd*=exp(mp_log);
     );
    '''
    mapping=mapping.replace('\n    ','\n')
    source=source.replace(old,mapping+old)
    start=source.index('// Short FIR correcting');end=source.index('// Scalar SOS banks',start)
    helper=(root/'research/eq_correction.eel').read_text().split('function bank_setup(base)')[0]
    helper=helper.replace('corr_taps=49;corr_delay=24;corr_cut=min(20000,os_last_rate*.45);','corr_taps=fast_mode?97:49;corr_delay=(corr_taps-1)*.5;corr_stride=2*corr_taps;corr_cut=min(20000,os_last_rate*(fast_mode?.475:.45));')
    helper=helper.replace('corr_rate!=os_last_rate ?', 'corr_rate!=os_last_rate || corr_last_fast!=fast_mode ?').replace('corr_rate=os_last_rate;n=', 'corr_rate=os_last_rate;corr_last_fast=fast_mode;n=')
    helper=helper.replace('.0009*sumall+.9991*sumband','(fast_mode?.000009:.0009)*sumall+(fast_mode?.999991:.9991)*sumband')
    helper=helper.replace('i==j?.000004:0','i==j?(fast_mode?.0000000004:.000004):0')
    helper=re.sub(r'\b49\b','corr_taps',helper).replace('corr_taps=fast_mode?97:corr_taps','corr_taps=fast_mode?97:49')
    helper=re.sub(r'\b98\b','corr_stride',helper)
    helper=helper.replace('120000','200000').replace('119000','199000')
    helper=helper.replace('base[424]','base[400+corr_delay]').replace('i==24','i==corr_delay').replace('corr_pos+24','corr_pos+corr_delay')
    helper=helper.replace('dsp_rate>=88200','(fast_mode || dsp_rate>=88200)')
    helper=helper.replace('corr_cached_host!=os_last_rate ?', 'corr_cached_host!=os_last_rate || corr_cached_fast!=fast_mode ?').replace('corr_cached_host=os_last_rate;', 'corr_cached_host=os_last_rate;corr_cached_fast=fast_mode;')
    helper=helper.replace('(f<=corr_cut?1:.0009)','(f<=corr_cut?1:(fast_mode?.000009:.0009))')
    helper=helper.replace('l1<2','l1<(fast_mode?8:2)')
    source=source[:start]+helper+'\n'+source[end:]
    sample_start=source.index('function correction_sample(');sample_end=source.index('\n);',sample_start)+4
    sample=source[sample_start:sample_end].replace('corr_pos+24','corr_pos+corr_delay').replace(',49)',',corr_taps)')
    source=source[:sample_start]+sample+source[sample_end:]
    source=source.replace('pdc_delay=os_latency+24;','pdc_delay=os_latency+(fast_mode?48:24);')
    # Keep the corrected sample tail, which is after the scalar core functions.
    assert source.count('function correction_sample')==1
    return source
