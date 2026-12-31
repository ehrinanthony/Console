"""Build fixed-function slots without running the other sections of a strip.

Keep the original slider declarations, stateful signal path, oversampling and
host delay. Missing section markers must stop generation on upstream changes.
"""


def section(s, start, end):
    i = s.index(start)
    return s[i:s.index(end, i + len(start))]


def splice(s, start, end, replacement=''):
    return s.replace(section(s, start, end), replacement, 1)


def abbey(s, slot):
    head = s[:s.index('@init')] + '@init\nsmooth=1-exp(-1/(0.005*srate));\n'
    if slot == 'filters':
        return (head.replace('slider1:0<0,1,1{Stereo,Mono}>Input','slider1:1<0,1,1{Out,In}>Filters') +
                section(s,'k=tan($pi*24','width=1;') +
                '@slider\n@sample\nslider1 ? (l=spl0;r=spl1;\n'+
                section(s,'// Two high-pass','// Ganged diode')+'spl0=l;spl1=r;);\n')
    if slot == 'gain':
        return (head + 'width=1;trim=1;decay=exp(-1/(0.22*srate));\n' +
                section(s,'@slider','bassTarget=') + section(s,'@block','lowG+=') +
                section(s,'delta=(spl0','// Two high-pass') +
                'spl0=l/trim; spl1=r/trim;\n);\n')
    if slot == 'comp':
        return (head + section(s, 'gainDB=0;', 'bassK=') + '@slider\n' +
                section(s, '// Voltage reference', '@block') +
                'enabled=1;\nfeedback=slider4<0.5 ? 1 : 6;\n' +
                '@sample\nslider10<0.5 ? (\nl=spl0; r=spl1;\n' +
                section(s, '// Ganged diode', '// Mk I EQ')
                .replace('enabled=slider4>0.5;\n', '')
                .replace('feedback=slider4<1.5 ? 1 : 6;\n', '') +
                'spl0=l; spl1=r;\n);\n')
    return (head + section(s, 'bassK=', '@slider') + '@slider\n' +
            section(s, 'bassTarget=', '// Voltage reference') +
            '@sample\n' + section(s, 'lowG+=', 'delta=(spl0') +
            'slider10<0.5 ? (\nl=spl0; r=spl1;\n' + s[s.index('// Mk I EQ'):])


def ssl_eq(s):
    # Compressor and gate are locked out. Retain the EQ mix, bank transitions
    # and latency correction, including the pre-input smoothing path.
    s = splice(s, '// Immutable detector lookup', 'qr_ar=60000;')
    s = splice(s, 'function process_core()', 'process_stereo(spl0,spl1,active);',
               'function process_core() (\n')
    s = splice(s, 'cd_db_to_log =', '@slider')
    s = splice(s, 'cd_slope =', '@block')
    s = splice(s, 'slider35 =', 'abs(spl0)+abs(spl1)>0', '@sample\n')
    s = splice(s, ' logscale=logscale_target+', ' eqmix=slider16+')
    s = splice(s, 'eqmix=slider16;compmix=', ' fade_step=', 'eqmix=slider16;\n')
    s = s.replace('comp_setup();', '').replace('bank_setup(active);',
        'bank_setup(active);smooth=exp(-1/(dsp_rate*.005));')
    s = s.replace('lookup_ready ? (\n', '').replace('\n);\n\n) : (\n// Preserve', '\n) : (\n// Preserve')
    s = s[:s.index('slider37>=.5')]
    s = s.replace('gr!=slider23 ? (slider23=gr;sliderchange(slider23););\n', '')
    assert all(word not in s for word in ('lookup_ready', 'channel_dynamics()', 'comp_setup()', 'compmix'))
    return s


def g_bus(s):
    # The dry EQ path is a 24-sample delay after the resampler. Its unused
    # correction FIR, filter banks and circuit solver need no initialization.
    s = splice(s, 'w_e=w_m=w_p=1;', '// Immutable detector lookup')
    s = splice(s, 'qr_ar=60000;', '// Polyphase linear-phase', '''function correction_sample(x,ch) local(history) (
 history=110000+256*ch;history[corr_pos]=x;history[corr_pos+128]=x;
 history[corr_pos+24];
);
function initialize() (
 comp_setup();compmix=(slider13==2 && slider22);makeup=makeup_target;logscale=logscale_target;
);
''')
    s = splice(s, 'process_stereo(spl0,spl1,active);', 'function stage_2()', ');\n')
    s = splice(s, 'i=0;loop(15,', 'comp_setup();')
    s = splice(s, 'dirty && fade>=1', 'gr!=slider23')
    return splice(s, ' eqmix=slider16+', '\n);\n);', '')


def specialize(s, source, slot):
    if source == '737_response':
        return tube(s,slot)
    if source == 'atb_channel' and slot == 'gain':
        return (s[:s.index('// Two stereo')] + section(s,'dt=$pi*20','fade_step=') +
                section(s,'wet=slider1;','slider5!=eqon')+'@sample\n'+
                section(s,'wet+=','process_stereo(active,spl0,spl1);'))
    if source == 'abbey_channel':
        return abbey(s, slot)
    if source == 'atb_channel':
        s = splice(s, '// -18 dBFS sine', 'function section(')
        s = splice(s, 'dt=$pi*20/srate;', 'fade_step=')
        s = splice(s, 'wet=slider1;', 'slider5!=eqon', '@slider\n')
        s = splice(s, '  wet=slider1;', ');\n@sample')
        return splice(s, 'wet+=', 'process_stereo(active,spl0,spl1);')
    if source in ('console_eq', 'sub_master'):
        s = splice(s, '// Original 82E02', 'slider1:')
        return ssl_eq(s) if slot == 'eq' else g_bus(s)
    return s


def tube(s,slot):
    # One measured response table. Only the detector and final FIR incur delay.
    base=s[:s.index('// Transform fitted')]
    configure=section(s,'// Transform fitted','// Rectify after')
    setup='@slider\nleft.configure();right.configure();\n'
    if slot=='gain':
        configure=splice(configure,' slider6 ?',' x;\n);\nfunction mids')
        return (base+configure+setup+section(s,'input_target=','output_target=')+
                """!started ? (trim=input_target;started=1;);
@sample
ready && slider32 ? (
 trim+=smooth*(input_target-trim);
 l=left.front(spl0*trim);r=right.front(spl1*trim);
 spl0=l;spl1=r;
);
""")
    if slot=='filters':
        configure=splice(configure,' dc+=hp*',' slider6 ?')
        return base+configure+setup+'@sample\nready && slider32 ? (spl0=left.front(spl0);spl1=right.front(spl1););\n'
    if slot=='eq':
        return base+configure+setup+'@sample\nready && slider32 ? (spl0=left.equalize(spl0);spl1=right.equalize(spl1););\n'
    if slot=='output':
        return (base+section(s,'function color','coef1=1-exp').replace('halfLen+16','halfLen')+
                """@slider
output_target=exp(db*interp(708,slider31));
!started ? (makeup=output_target;started=1;);
@sample
ready && slider32 ? (
 makeup+=smooth*(output_target-makeup);
 spl0=left.color(spl0)*makeup;spl1=right.color(spl1)*makeup;
);
"""+s[s.index('spl0=bandlimit'):])
    assert slot=='comp'
    s=splice(s,'function color','coef1=1-exp','pdc_bot_ch=0;pdc_top_ch=2;pdc_delay=16;detPos=0;tick=16+period-1;\n')
    s=splice(s,'input_target=','// Each attack')
    s=splice(s,'!started ?','@block')
    s=splice(s,' trim+=smooth',' slider16 ? (',' l=spl0;r=spl1;\n')
    s=splice(s,' !slider12 ?',') : (',' spl0=l;spl1=r;\n')
    return s[:s.index('spl0=bandlimit')]


def detector_route(s,slot):
    """Dynamic pins let the strip reserve a new pair beyond existing sends."""
    import re
    s=re.sub(r'^(?:in|out)_pin:.*\n','',s,flags=re.M)
    control=6 if slot=='filters' else 13
    s=s.replace('@init',f'slider{control}:0<0,126,1>-Console detector pair offset\n@init',1)
    if slot=='filters':
        s=s.replace('@sample\n',"""@sample
// Match the filter resampler latency on the full-band program path.
81000[sc_pos]=spl0;81128[sc_pos]=spl1;
sc_read=(sc_pos+128-os_latency)%128;
sc_pos=(sc_pos+1)%128;
""",1)
        return s+"""
slider6==1 || (slider6>=2 && slider6+1<num_ch) ? (
 slider6>=2 ? (spl(slider6)=spl0;spl(slider6+1)=spl1;);
 spl0=81000[sc_read];spl1=81128[sc_read];
);
"""
    s=s.replace('@sample\n',"""@sample
sc_active=slider13>=2 && slider13+1<num_ch;
sc_l=spl0;sc_r=spl1;
sc_active ? (
 sc_l=spl(slider13);sc_r=spl(slider13+1);
 spl(slider13)=0;spl(slider13+1)=0;
);
""",1)
    s=s.replace('crestL.crest38(spl0),crestR.crest38(spl1)','crestL.crest38(sc_l),crestR.crest38(sc_r)')
    assert 'crestL.crest38(sc_l)' in s
    s=s.replace('  level >= slider6', """  // Keep the gate detector full-band.
  sc_active ? (
    gate_peak=max(max(gateL.crest38(spl0),gateR.crest38(spl1)),gate_peak*det_decay);
    level=18+log(max(gate_peak,0.000000000001))/db_to_log;
  ) : gate_peak=peak;
  level >= slider6""")
    return s.replace('  peak = comp_gr =','  gate_peak = peak = comp_gr =')
