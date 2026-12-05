"""Equivalent streaming resampling and stereo SOS loop; no quality reduction."""
from pathlib import Path
import re

def baseline_source(name):
    root=Path(__file__).resolve().parent.parent
    return (root/f'before-cpu-v56-20261203-095254/Package/Effects/Ehrin/{name}.jsfx').read_text()

def streaming(source):
    init, sample = source.split('@sample\n')
    # The correction FIR, where present, stays at host rate after resampling.
    tail = sample[sample.index('corr_pos='):] if 'corr_pos=' in sample else ''
    funcs = '\n// Fixed streaming paths: identical half-band filters and chronological core samples.\n'
    for stages in (1,2,3):
        for stage in reversed(range(stages)):
            left=71000+1024*stage;right=left+4096
            n=64//2**stage;coeff=70000+100*stage
            child='process_core' if stage+1==stages else f'os_stream_{stages}_{stage+1}'
            funcs+=f'''function os_stream_{stages}_{stage}() local(e0,e1) (
 os_up(spl0,{left},{coeff},{n},{n//2});
 os_up(spl1,{right},{coeff},{n},{n//2});
 spl0={left+770}[0];spl1={right+770}[0];{child}();e0=spl0;e1=spl1;
 spl0={left+771}[0];spl1={right+771}[0];{child}();
 spl0=os_down(e0,spl0,{left},{coeff},{n},{n//2});
 spl1=os_down(e1,spl1,{right},{coeff},{n},{n//2});
);
'''
    # Functions must precede @slider; process_core is already defined here.
    init=init.replace('@slider\n', funcs+'@slider\n')
    return init+'@sample\nos_stages==0 ? process_core() : os_stages==1 ? os_stream_1_0() : os_stages==2 ? os_stream_2_0() : os_stream_3_0();\n'+tail

def stereo(source):
    if 'function process_sos(' not in source:return source
    func='''
// Share coefficient/address traversal, retaining independent stereo states.
function process_stereo(x0,x1,base) local(co,st0,st1,y0,y1) (
 base[394] ? (
  co=base+300;st0=base+200;st1=base+240;
  loop(base[393],
   y0=co[0]*x0+st0[0];st0[0]=co[1]*x0-co[3]*y0+st0[1];st0[1]=co[2]*x0-co[4]*y0;x0=y0;
   y1=co[0]*x1+st1[0];st1[0]=co[1]*x1-co[3]*y1+st1[1];st1[1]=co[2]*x1-co[4]*y1;x1=y1;
   co+=5;st0+=2;st1+=2;
  );bank0=x0;bank1=x1;
 ) : (bank0=process_bank(x0,0,base);bank1=process_bank(x1,1,base););
);
'''
    source=source.replace('function initialize()',func+'\nfunction initialize()')
    source=source.replace('wet0=process_bank(spl0,0,active);wet1=process_bank(spl1,1,active);','process_stereo(spl0,spl1,active);wet0=bank0;wet1=bank1;')
    source=source.replace('new0=process_bank(spl0,0,nextbank);new1=process_bank(spl1,1,nextbank);','process_stereo(spl0,spl1,nextbank);new0=bank0;new1=bank1;')
    return source

def wrap(source):return stereo(streaming(source))

def scalar_sos(source):
    """Keep SOS arithmetic but give the JIT fixed scalar coefficients/states."""
    if 'function process_sos(' not in source:return source
    funcs='\n// Scalar SOS banks retain DF2T operation order and independent stereo state.\n'
    for b in (0,500):
        prefix=f'fast{b}_'
        funcs+=f'function fast_clear_{b}() (\n'
        funcs+=''.join(f'{prefix}{ch}{i}=0;' for ch in ('l','r') for i in range(16))+'\n);\n'
        funcs+=f'function fast_load_{b}() (\n{prefix}n={b+393}[0];\n'
        funcs+=''.join(f'{prefix}c{i}={b+300+i}[0];' for i in range(40))+'\n);\n'
        funcs+=f'function fast_process_{b}(x0,x1) local(y0,y1) (\n'
        for k in range(8):
            c=[f'{prefix}c{k*5+j}' for j in range(5)]
            funcs+=f'{prefix}n>{k}?(\n'
            for ch,x,y in (('l','x0','y0'),('r','x1','y1')):
                a=f'{prefix}{ch}{2*k}';z=f'{prefix}{ch}{2*k+1}'
                funcs+=f'{y}={c[0]}*{x}+{a};{a}={c[1]}*{x}-{c[3]}*{y}+{z};{z}={c[2]}*{x}-{c[4]}*{y};{x}={y};\n'
            funcs+=');\n'
        funcs+='bank0=x0;bank1=x1;\n);\n'
    funcs+='function fast_load(base)(base==0?fast_load_0():fast_load_500(););\n'
    funcs+='function fast_clear(base)(base==0?fast_clear_0():fast_clear_500(););\n'
    source=source.replace('function bank_setup(base)',funcs+'\nfunction bank_setup(base)')
    source=source.replace('bank_setup_core(base);correction_build(base);','bank_setup_core(base);correction_build(base);fast_load(base);')
    source=source.replace('memset(200,0,80);memset(700,0,80);','memset(200,0,80);memset(700,0,80);fast_clear_0();fast_clear_500();')
    source=source.replace('fade=0;dirty=0;comp_setup();','nextbank[394]?fast_clear(nextbank);fade=0;dirty=0;comp_setup();')
    source=stereo(source)
    start=source.index('  co=base+300;st0=base+200;st1=base+240;')
    end=source.index(' ) : (bank0=process_bank',start)
    source=source[:start]+'  base==0?fast_process_0(x0,x1):fast_process_500(x0,x1);\n'+source[end:]
    return source

def scalar_filters(source):
    if 'function process_filter(' not in source:return source
    funcs='\n// Fixed scalar state-space filters, retaining original network matrices.\n'
    state_names={}
    for b in (0,500):
        state_names[b]=[]
        for f in (0,100):
            base=b+f;p=f'ff{base}_'
            funcs+=f'function ff_load_{base}()(\n{p}n={base+81}[0];{p}d={base+80}[0];\n'
            for i in range(5):
                funcs+=f'{p}o{i}={base+72+i}[0];{p}v{i}={base+64+i}[0];\n'
                for j in range(5):funcs+=f'{p}a{i}_{j}={base+8*i+j}[0];'
            funcs+='\n);\n'
            funcs+=f'function ff_process_{base}(x0,x1) local(y0,y1,'+','.join(f't{ch}{i}' for ch in 'lr' for i in range(5))+') (\n'
            for ch,x,y in (('l','x0','y0'),('r','x1','y1')):
                states=[f'{p}{ch}{i}' for i in range(5)]
                state_names[b]+=states
                def dot(coeff):
                    # Explicit accumulator order; tiny rounding changes are validated.
                    expr=f'{coeff(0)}*{states[0]}+{coeff(1)}*{states[1]}'
                    for j in range(2,5):expr+=f'+({p}n>{j}?{coeff(j)}*{states[j]}:0)'
                    return '('+expr+')'
                funcs+=f'{y}={p}d*{x}+'+dot(lambda j:f'{p}o{j}')+';\n'
                for i in range(5):
                    funcs+=f't{ch}{i}={p}v{i}*{x}+'+dot(lambda j:f'{p}a{i}_{j}')+';\n'
                funcs+=''.join(f'{states[i]}=t{ch}{i};' for i in range(5))+'\n'
            funcs+='bank0=y0;bank1=y1;\n);\n'
    for b in (0,500):
        funcs+=f'function ff_clear_{b}()('+''.join(n+'=0;' for n in state_names[b])+');\n'
        funcs+=f'function ff_copy_{b}()('+''.join(f'{a}={z};' for a,z in zip(state_names[b],state_names[500-b]))+');\n'
    funcs+='function ff_load(base)(base==0?(ff_load_0();ff_load_100();):(ff_load_500();ff_load_600();););\n'
    funcs+='''function ff_bank(x0,x1,base) local(h0,h1)(
 base==0?ff_process_0(x0,x1):ff_process_500(x0,x1);
 h0=base[391]?bank0:x0;h1=base[391]?bank1:x1;
 base==0?ff_process_100(h0,h1):ff_process_600(h0,h1);
 !base[392]?(bank0=h0;bank1=h1;);
);
'''
    source=source.replace('function setup(base)',funcs+'\nfunction setup(base)')
    source=source.replace('base[392]=slider2<19999;','base[392]=slider2<19999;ff_load(base);')
    source=source.replace('memset(200,0,80);memset(700,0,80);','memset(200,0,80);memset(700,0,80);ff_clear_0();ff_clear_500();')
    old='active[390]==nextbank[390]?memcpy(nextbank+200,active+200,80):memset(nextbank+200,0,80);'
    assert old in source
    source=source.replace(old,old+'\n active[390]==nextbank[390]?(nextbank==0?ff_copy_0():ff_copy_500();):(nextbank==0?ff_clear_0():ff_clear_500(););')
    source=source.replace('left=process_bank(spl0,0,active);right=process_bank(spl1,1,active);','ff_bank(spl0,spl1,active);left=bank0;right=bank1;')
    source=source.replace('newleft=process_bank(spl0,0,nextbank);newright=process_bank(spl1,1,nextbank);','ff_bank(spl0,spl1,nextbank);newleft=bank0;newright=bank1;')
    return source

def unroll_filter(source):
    old='i=0;loop(rank,st[8+i]=base[64+i]*x+mem_multiply_sum(base+8*i,st,rank);i+=1;);'
    assert old in source
    replacement='\n'.join((f'rank>{i}?(' if i>=2 else '')+f'st[{8+i}]=base[{64+i}]*x+mem_multiply_sum(base+{8*i},st,rank);'+(');' if i>=2 else '') for i in range(5))
    return source.replace(old,replacement)

def production(source):
    assert 'function fast_process_0' not in source and 'function ff_bank' not in source
    if 'function process_filter(' in source:
        # Filter shortcuts failed the rapid-automation comparison. Preserve
        # the shipped filter byte-for-byte; only retain validated EQ paths.
        return source
    if source.startswith('desc:Ehrin Sub Master'):
        return scalar_sos(source)
    return scalar_sos(streaming(source))

if __name__=='__main__':
    root=Path(__file__).resolve().parent.parent
    for name in ('console_eq','sub_master','console_filters'):
        original=baseline_source(name)
        for kind,fn in (('baseline',lambda s:s),('stream',streaming),('optimized',wrap)):
            (root/f'tests/runtime/Effects/Ehrin/{name}_{kind}.jsfx').write_text(fn(original))
    print('Prepared baseline, streaming and stereo-loop candidates; production unchanged.')
