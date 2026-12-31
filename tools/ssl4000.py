"""Extra 4000 strip routing. Append hidden controls, preserving catalog indices."""
import re

def apply(key,s):
    if key not in ('custom_comp_4000','custom_eq_Brown','custom_eq_Black','custom_filters_Brown','custom_filters_Black'):
        return s
    comp=key=='custom_comp_4000'
    eq=key.startswith('custom_eq')
    n=14 if comp else 38 if eq else 7
    header=f'slider{n}:0<0,126,2>-Console monitor pair offset\n'
    if comp:
        header+='''options:gmem=Console4000StereoLink
slider15:0<0,1999967,1>-Console link endpoint
slider16:0<0,1,1>-Console gate follows key
'''
    if comp or eq:
        meter=17 if comp else 39
        header+=f'slider{meter}:0<0,1,1>-Console overload\n'
        s=s.replace('@block\n',f'@block\nslider{meter}=ssl_hold>0;\n',1)
    s=re.sub(r'^(?:in|out)_pin:.*\n','',s,flags=re.M)
    s=s.replace('@init',header+'@init',1)
    if comp:
        s=s.replace('  // Keep the gate detector full-band.\n  sc_active ? (','  // Custom retains its full-band gate. The 4000 keys both detectors.\n  sc_active && !slider16 ? (')
        s=s.replace('@block\n','''@block
// Read only fresh peer blocks. Never feed the combined envelope back.
ssl_peer=0;
slider15>=2 ? (
 ssl_tx=slider15*4;
 ssl_rx=ssl_tx+((slider15%2)==0 ? 4 : -4);
 gmem[ssl_tx]=ssl_block_peak;
 gmem[ssl_tx+1]+=1;
 ssl_seq=gmem[ssl_rx+1];
 ssl_seq!=ssl_last ? (ssl_peer=gmem[ssl_rx];ssl_last=ssl_seq;);
);
ssl_block_peak=0;
''',1)
        s=s.replace('wet = min(1,max(0,wet+', '''slider15>=2 ? ssl_block_peak=max(ssl_block_peak,max(abs(sc_l),abs(sc_r)));
wet = min(1,max(0,wet+''',1)
        s=s.replace('  level = 18+log','  peak=max(peak,ssl_peer);\n  level = 18+log',1)
    s=s.replace('@sample\n',f'''@sample
ssl_pair=slider{n};
ssl_mon=ssl_pair>=2 && ssl_pair+1<num_ch;
ssl_mon ? (
 ssl_l=spl0;ssl_r=spl1;
 spl0=spl(ssl_pair);spl1=spl(ssl_pair+1);
);
''' + ('ssl_in=max(abs(spl0),abs(spl1));\n' if comp or eq else ''),1)
    if comp or eq:
        s+='''
ssl_hold=max(ssl_in,max(abs(spl0),abs(spl1)))>=0.630957 ? srate*.6 : max(0,ssl_hold-1);
'''
    if eq or not comp:
        s=s.replace('pdc_bot_ch=0;pdc_top_ch=2;',f'pdc_bot_ch=slider{n};pdc_top_ch=slider{n}+2;')
    return s+'''
ssl_mon ? (
 spl(ssl_pair)=spl0;spl(ssl_pair+1)=spl1;
 spl0=ssl_l;spl1=ssl_r;
);
'''
