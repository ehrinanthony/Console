"""Shared JSFX optimizations. Applied after specialization, before packaging."""
import re


def retain_panel(src):
    # Watch the actual widgets, including meter outputs and both model pages.
    # Leave the host framebuffer intact between paints. Periodic repaint covers
    # reopening an editor at identical dimensions and graphics context changes.
    head, body = src.split('cp_scale=max(', 1)
    body = 'cp_scale=max(' + body
    indices = sorted(set(map(int, re.findall(r'cp_hit\((\d+),',body))))
    indices = sorted(set(indices) | set(map(int,re.findall(r'\bslider(\d+)\b',body))))
    watch = [f'slider{i}' for i in indices]
    if 'cp_fader(' in body:
        watch += ['slider4','slider5','slider6']
    if 'lookup_ready' in body:
        watch.append('lookup_ready')
    watch = list(dict.fromkeys(watch))
    tests = ' ||\n '.join(f'cp_old_{v}!=={v}' for v in watch)
    save = '\n'.join(f' cp_old_{v}={v};' for v in watch)
    return head + f"""// Retain the panel when input, automation, and visible meters are idle.
gfx_clear=-1;
ce_begin();
cp_clock=time_precise();
ce_was || !cp_painted || cp_clock-cp_painted>=.5 || gfx_w!=cp_w || gfx_h!=cp_h ||
 mouse_x!=cp_px || mouse_y!=cp_py || mouse_cap || mouse_wheel || cp_down || cp_active ||
 {tests} ? (
 cp_w=gfx_w; cp_h=gfx_h; cp_painted=cp_clock;
{save}
""" + body.rstrip() + '\n);\n'


def neutral_paths(key, src):
    """Omit inaudible work without bypassing host latency or automated ramps."""
    if key in ('custom_gain_80','custom_gain_2448','custom_gain_610','custom_gain_A-Range'):
        # Keep the histories running after the first drive move.
        src=src.replace('@sample\n','''// At unity the final match_drive mix is exactly zero.
gain_started || gain_target>1 || gain>1 ? gain_started=1;
@sample
gain_started ? (
''',1).replace('match_drive(dry_l,dry_r,spl0,spl1,5*(gain-1));',
                     'match_drive(dry_l,dry_r,spl0,spl1,5*(gain-1));\n);')
    if key=='custom_gain_Jensen':
        src=src.replace('@sample\n','''// Keep the 32-frame dry delay and FIR input warm at zero drive.
drive_target>1 || drive>1 ? driven=1;
@sample
''',1).replace('calibration=0.6156043819113183;', '''!driven ? (
 spl0=dry_left;spl1=dry_right;
 color+=(color_target-color)*color_smooth;
) : (
calibration=0.6156043819113183;''').replace(' input_energy<=',' );\n input_energy<=')
    if key=='custom_filters_Gate_Exp':
        # The detector operates at session rate. Do not send unfiltered
        # audio through a 4x up/down round trip just to get its delay.
        src=src.replace('abs(spl0)+abs(spl1)>0 ? seen_audio=1;', '''// Explicit quality modes keep the original resampler.
flat_auto=!slider4 && fade>=1 && !active[391] && !active[392];
flat_auto && filter_mix<=0 ? (
 spl0=dry_l;spl1=dry_r;
 filter_idle=1;
) : (
 filter_idle ? (filter_idle=0;prime_left=2*os_latency;);
 abs(spl0)+abs(spl1)>0 ? seen_audio=1;''')
        src=src.replace('// The stereo-linked 4000E detector', ''' // Warm both FIR halves before leaving delayed bypass.
 prime_left>0 ? prime_left-=1 :
  filter_mix=min(1,max(0,filter_mix+(flat_auto ? -route_step : route_step)));
 filter_mix<1 ? (
  spl0=dry_l+filter_mix*(spl0-dry_l);
  spl1=dry_r+filter_mix*(spl1-dry_r);
 );
);
// The stereo-linked 4000E detector''')
        src=src.replace('dry_pos=0; memset(81000,0,256);',
            'dry_pos=0; memset(81000,0,256);\nfilter_mix=slider4 || active[391] || active[392];')
        src=src.replace('close_threshold=slider6-(2+0.15*(10-slider6));','''close_threshold=slider6-(2+0.15*(10-slider6));
open_amp=10^((slider6-18)/20);close_amp=10^((close_threshold-18)/20);''')
        src=src.replace('gate_level=18+', 'slider7>0 || gate_gr>0 ? (\ngate_level=18+')
        src=src.replace('gate_gain=exp(-gate_gr*log(10)/20);','gate_gain=exp(-gate_gr*log(10)/20);\n) : (gate_gain=1;gate_peak>=open_amp ? gate_open=1 : gate_peak<close_amp ? gate_open=0;);')
    return src


def optimize(key,src):
    src=neutral_paths(key,src)
    if key in ('custom_eq_560','custom_eq_BAX','custom_eq_UV','custom_eq_nvelope'):
        if key=='custom_eq_nvelope':
            src=src.replace('(stepcoef(0);','( stepcoef(0);')
            start=src.index('el=filter(20,')
            end=src.index('spl0=(1-eqmix)',start)
            src=src[:start]+('dry_l=spl0;dry_r=spl1;\nspl0=filter(0,10,spl0); spl1=filter(0,14,spl1);\n'
                'spl0=filter(20,30,spl0); spl1=filter(20,34,spl1);\nel=spl0;er=spl1;spl0=dry_l;spl1=dry_r;\n')+src[end:]
        # Coefficients change only during a ramp. Keep the same multiply/add
        # order and both channels' complete delay histories, even at zero gain.
        def stereo(m):
            base=int(m[1])
            n=base//20
            prefix=f'section{n}_'
            code=[]
            for ch in range(2):
                x=f'spl{ch}'
                a=prefix+('l' if ch==0 else 'r')
                b=prefix
                code.append(f'y={x}*{b}c0+{a}1*{b}c1+{a}2*{b}c2-{a}3*{b}c3-{a}4*{b}c4;')
                code.append(f'{a}2={a}1; {a}1={x}; {a}4={a}3; {a}3=y; {x}=y;')
            return '\n'.join(code)
        def load(m):
            base=int(m[1])
            return m[0]+' '+' '.join(f'section{base//20}_c{i}={base}[{i}];' for i in range(5))
        src=re.sub(r' stepcoef\((\d+)\);',load,src)
        src=re.sub(r'spl0=filter\((\d+),\d+,spl0\); spl1=filter\(\d+,\d+,spl1\);',stereo,src)
        src=re.sub(r'function filter\(b,i,x\).*?\n\);\n','',src,flags=re.S)
    if key=='custom_comp_1973':
        # The two crossovers have identical inputs until the first external
        # key. Clone the pre-sample state once; never discard a diverged tail.
        src=src.replace('l0=lp(82,spl0,lk);','''key_on && !separate_key ? (memcpy(182,82,4); separate_key=1;);
l0=lp(82,spl0,lk);''')
        src=src.replace('key_l0=lp(182','separate_key ? (\nkey_l0=lp(182').replace(
            'key_l1=key_l-key_l0-key_l2;key_r1=key_r-key_r0-key_r2;',
            '''key_l1=key_l-key_l0-key_l2;key_r1=key_r-key_r0-key_r2;
) : (
 key_l0=l0;key_r0=r0;key_l1=l1;key_r1=r1;key_l2=l2;key_r2=r2;
);''')
    if key=='custom_comp_G-Bus':
        src=src.replace('log(352800/srate)', 'log(88200/srate)')
        src=src.replace('function os_setup() local(stage) (', 'function os_setup() local(stage) (\n // Auto targets at least 88.2 kHz. Explicit 1x to 8x remain available.')
        # The initial rectifier probe only tests the residual, never its
        # derivative. Keep the full derivative on every Newton iteration.
        start=src.index('function linked_source(')
        end=src.index('\n);',start)+3
        probe=src[start:end].replace('linked_source','probe_source')
        probe=re.sub(r'^ d[lr]=.*\n','',probe,flags=re.M)
        probe=re.sub(r'\b(?:ld|rd|derivative)=[^;]*;','',probe)
        probe=probe.replace('lookup(', 'probe_lookup(')
        src=src[:start]+'''function probe_lookup(logcurrent) local(index,lo,frac) (
 index=min(4094.999999,max(0,(logcurrent+28)*4095/24));lo=floor(index);frac=index-lo;
 source=table[lo]+frac*(table[lo+1]-table[lo]);
);
'''+probe+'\n'+src[start:]
        src=src.replace('linked_source(cvm0,sl,sr);','probe_source(cvm0,sl,sr);')
        src=src.replace('nvt=.045263;', 'one_minus_half=1-half;one_minus_decay=1-decay;probe_div=ra+bj*.5;\n nvt=.045263;')
        src=src.replace('*(1-half)','*one_minus_half').replace('*(1-decay)','*one_minus_decay').replace('f0/(ra+bj*.5)','f0/probe_div')
    if 'Generated by tools/mastering.py' in src:
        # All six shared helpers have statically assigned state slots. Use
        # JSFX namespaces for those slots, leaving optical delay RAM untouched.
        if key=='custom_comp_Shadow':
            src=src.replace('function xfmr(b,x)', 'function xfmr(x) instance(bassLP,midLP,highLP)')
            src=src.replace('lp(b,x,bass)','bassLP.lp(x,bass)').replace('lp(b+1,x,body)','midLP.lp(x,body)').replace('lp(b+2,x,treble)','highLP.lp(x,treble)')
            src=src.replace('xfmr(60,','left.xfmr(').replace('xfmr(64,','right.xfmr(')
        helpers = r'lp|glide|detect|envelope|color|vu'
        src = re.sub(r'function ('+helpers+r')\(b,([^)]*)\)',
                     r'function \1(\2) instance(state0,state1)',src)
        src = re.sub(r'\bb\[([01])\]',r'state\1',src)
        src = re.sub(r'\b('+helpers+r')\((\d+),',r'slot\2.\1(',src)
        src = src.replace('memcpy(182,82,4);',
            ' '.join(f'slot{i+100}.state0=slot{i}.state0;' for i in range(82,86)))
    return retain_panel(src)

