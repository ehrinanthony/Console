"""Optimize the retained reference without changing its calibrated model."""
from model import HERE,np,signal
import re

def num(x):
    return np.format_float_positional(float(x),precision=17,trim='-')

def main():
    reference=HERE/'reference/4000-Jensen-Input.jsfx'
    reference.parent.mkdir(exist_ok=True)
    if not reference.exists():
        reference.write_bytes((HERE/'Effects/4000-Jensen-Input.jsfx').read_bytes())
    src=reference.read_text()
    src=src.replace('desc:Console 4000 Jensen Input (Prototype)',
                    'desc:Console 4000 Jensen Input (Optimized Prototype)')
    # Two Newton iterations normally suffice. Preserve all six when needed,
    # without paying for six loop/branch passes at every oversampled sample.
    start=src.index(' loop(6,')
    end=src.index('\n q2=next*next;',start)
    original=src[start:end]
    src=src[:start]+original.replace('loop(6,','loop(2,')+ '\n active ? ('+original.replace('loop(6,','loop(4,')+'\n );'+src[end:]
    # Replace generic FIR loops with constants, exploit decimator symmetry,
    # and mirror input/output history to avoid per-tap modulo operations.
    src=src.replace('downL=1024;downR=1536;', 'downL=1024;downR=1600;')
    src=src.replace('stateL=2048;stateR=2112;dryL=2200;dryR=2300;',
                    'stateL=2304;stateR=2368;dryL=2450;dryR=2500;')
    src=src.replace('memset(512,0,1664)', 'memset(512,0,1920)')
    src=src.replace('memset(2200,0,133)', 'memset(2450,0,83)')
    init_end=src.index('setup();drive=')
    functions=[];sample_variants=[]
    for factor in [2,4,8]:
        h=signal.firwin(32*factor+1,1/factor,window=('kaiser',8.6))
        # Match the literal zero mask used by the reference generator.
        h[abs(h)<1e-16]=0
        for phase in range(factor):
            terms=[f'{num(h[k]*factor)}*b[{j}]' for j,k in enumerate(range(phase,len(h),factor)) if h[k]!=0]
            functions.append(f'function up{factor}_{phase}(b) (\n '+ '+'.join(terms)+';\n);')
        terms=[]
        for k in range(len(h)//2):
            if h[k]!=0:terms.append(f'{num(h[k])}*(b[{k}]+b[{len(h)-1-k}])')
        terms.append(f'{num(h[len(h)//2])}*b[{len(h)//2}]')
        functions.append(f'function down{factor}(b) (\n '+ '+'.join(terms)+';\n);')
        phases=[]
        for phase in range(factor):
            phases.append(f'''
 drive+=(drive_target-drive)*drive_smooth;
 output_pos-=1;output_pos<0?output_pos=257-1;
 vL=process(up{factor}_{phase}(inL+input_pos)*calibration*drive,stateL)/(calibration*drive);
 vR=process(up{factor}_{phase}(inR+input_pos)*calibration*drive,stateR)/(calibration*drive);
 downL[output_pos]=downL[output_pos+257]=vL;
 downR[output_pos]=downR[output_pos+257]=vR;
''')
            if phase==0:
                phases.append(f'wet_left=down{factor}(downL+output_pos);wet_right=down{factor}(downR+output_pos);')
        sample_variants.append(f'factor=={factor} ? (\n'+''.join(phases)+'\n);')
    src=src[:init_end]+'\n'.join(functions)+'\n'+src[init_end:]
    # Dedicated scalar state for each channel avoids indexed loads/stores in
    # the hottest path. It is the same state machine, with no shared L/R state.
    states=['flux','previous_e']+[f'z{i}' for i in range(9)]+['h1','h2','ax','ay','lastamp','dcx','dcy']
    begin=src.index('function process(vin,base)')
    end=src.index('\nmemset(2450',begin)
    proc=src[begin:end]
    proc=re.sub(r'\b(?:'+ '|'.join(states)+r')=base\[\d+\];','',proc)
    proc=re.sub(r'base\[\d+\]=\w+;','',proc)
    proc=proc.replace('local('+','.join(states)+',','local(')
    functions=[]
    for channel in ['L','R']:
        body=proc.replace('function process(vin,base)',f'function process{channel}(vin)')
        for state in states:body=re.sub(r'\b'+state+r'\b',channel+'_'+state,body)
        functions.append(body)
    src=src[:begin]+'\n'.join(functions)+src[end:]
    reset=''.join(f'{ch}_{state}=0;' for ch in ['L','R'] for state in states)
    src=src.replace('memset(512,0,1920);', 'memset(512,0,1920);'+reset)
    sample=src.index('@sample')
    fade=src.index('fade=min(1,fade+fade_step)',sample)
    src=src[:sample]+'''@sample
input_pos-=1;input_pos<0?input_pos=32;
inL[input_pos]=inL[input_pos+33]=spl0;inR[input_pos]=inR[input_pos+33]=spl1;
dryL[dry_pos]=spl0;dryR[dry_pos]=spl1;
dryread=dry_pos+1;dryread>=33?dryread=0;
dry_left=dryL[dryread];dry_right=dryR[dryread];dry_pos=dryread;
calibration='''+num(.775*.1/(10**(-18/20)))+';\n'+'\n'.join(sample_variants)+'\n'+src[fade:]
    src=re.sub(r'process\((up\d+_\d+\(inL\+input_pos\)\*calibration\*drive),stateL\)',r'processL(\1)',src)
    src=re.sub(r'process\((up\d+_\d+\(inR\+input_pos\)\*calibration\*drive),stateR\)',r'processR(\1)',src)
    # REAPER's native dot-product primitive executes the FIR in compiled
    # vectorized code rather than hundreds of individual EEL operations.
    src=src.replace('function setup() local(k,w,d)', 'function setup() local(k,w,d,p,j)')
    src=src.replace('irate=srate*factor;', '''memset(3000,0,264);p=0;
 loop(factor,j=0;loop(33,k=p+j*factor;k<ntaps?3000[p*33+j]=coeff[k]*factor;j+=1;);p+=1;);
 irate=srate*factor;''')
    def dot(match):
        name=match.group(1)
        if name.startswith('up'):
            phase=int(name.split('_')[1]);expr=f'mem_multiply_sum(b,{3000+33*phase},33)'
        else:expr='mem_multiply_sum(b,coeff,ntaps)'
        return f'function {name}(b) (\n {expr};\n);'
    src=re.sub(r'function (up\d+_\d+|down\d+)\(b\) \(\n .*?;\n\);',dot,src)
    # Empty template strips must not run the magnetic solver. Retain the
    # settled core memory, and wake immediately on any nonzero input.
    # Never treat Saturation 0 as a bypass: its baseline coloration remains.
    src=src.replace('color_smooth=1-exp', 'idle_drive_smooth=1-exp(-1/(.005*srate));color_smooth=1-exp')
    src=src.replace('color=slider2;', 'color=slider2;sleeping=1;quiet_count=0;')
    src=src.replace('@init\n', '@init\next_nodenorm=1;\n')
    sample=src.index('@sample')
    src=src[:sample]+'''@sample
input_energy=abs(spl0)+abs(spl1);
input_energy>.000000000000001 ? (sleeping=0;quiet_count=0;);
sleeping ? (
 drive+=(drive_target-drive)*idle_drive_smooth;
 color+=(color_target-color)*color_smooth;fade=min(1,fade+fade_step);
 spl0=0;spl1=0;
) : (
'''+src[sample+len('@sample'):]+'''
 input_energy<=.000000000000001 && abs(spl0)+abs(spl1)<.000000001 ? quiet_count+=1 : quiet_count=0;
 quiet_count>.25*srate ? sleeping=1;
);
'''
    (HERE/'Effects/4000-Jensen-Input.jsfx').write_text(src)
    print('Optimized source:',len(src),'bytes; immutable reference:',reference)

if __name__=='__main__':main()
