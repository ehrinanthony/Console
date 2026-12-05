from model import HERE,np
import re,json

def main():
    src=(HERE/'tests/fast-effects/4000-Jensen-Input.jsfx').read_text()
    # Six-coefficient polyphase allpass halfband; response checked below.
    a=[.036681502163648017,.2746317593794541,.56109896978791948,.769741833862266,.8922608180038789,.962094548378084]
    omega=np.linspace(0,np.pi,20001);z=np.exp(-2j*omega)
    b0=np.prod([(v+z)/(1+v*z) for v in a[::2]],axis=0)
    b1=np.prod([(v+z)/(1+v*z) for v in a[1::2]],axis=0)
    h=.5*(b0+np.exp(-1j*omega)*b1)
    gd0=sum((1-v)/(1+v) for v in a[::2]);gd1=sum((1-v)/(1+v) for v in a[1::2])
    delay=gd0+gd1+.5;fraction=32-29-delay;fraction_a=(1-fraction)/(1+fraction)
    report=dict(coefficients=a,dc_roundtrip_delay=delay,additional_fractional_delay=fraction,passband_min_db=float(20*np.log10(min(abs(h[omega<.45*np.pi])))),stopband_max_db=float(20*np.log10(max(abs(h[omega>.55*np.pi])))))
    (HERE/'results/console-resampler.json').write_text(json.dumps(report,indent=2))
    functions=[];reset=[]
    for direction in ['u','d']:
        for channel in ['L','R']:
            for branch in range(2):
                name=f'ap_{direction}{channel}{branch}';lines=[]
                for k,v in enumerate(a[branch::2]):
                    state=f'{name}s{k}';reset.append(f'{state}=0;')
                    lines.append(f'y={v}*x+{state};{state}=x-{v}*y;x=y;')
                functions.append(f'function {name}(x) local(y) ('+''.join(lines)+'x;);')
    begin=src.index('function up2_0')
    src=src[:begin]+'\n'.join(functions)+'\n'+src[begin:]
    src=src.replace('core_age=core_step;', 'core_age=core_step;'+''.join(reset)+'oddL=oddR=fL=fR=0;wet_pos=0;memset(4000,0,130);')
    src=src.replace('core_advance=(1/', 'core_advance=(1/')
    needle='core_advance=(1/0.541196100146197+1/1.306562964876377)/(2*k);'
    src=src.replace(needle,needle+f'factor==2?core_advance-={(gd0+gd1+.5)/2};')
    src=src.replace('core_inL=inL[input_pos+16]', 'core_inL=inL[input_pos+(factor==2?0:16)]')
    src=src.replace('core_inR=inR[input_pos+16]', 'core_inR=inR[input_pos+(factor==2?0:16)]')
    begin=src.index('\nfactor==2',src.index('@sample'));end=src.index('\nfactor==4',begin)
    block='\nfactor==2 ? (\n'
    for phase in [0,1]:
        block+=f'''drive+=(drive_target-drive)*drive_smooth;
 vL{phase}=processL(ap_uL{phase}(spl0)*calibration*drive)/(calibration*drive);
 vR{phase}=processR(ap_uR{phase}(spl1)*calibration*drive)/(calibration*drive);
'''
    block+=f'''wet_left=.5*(ap_dL0(vL0)+ap_dL1(oddL));wet_right=.5*(ap_dR0(vR0)+ap_dR1(oddR));oddL=vL1;oddR=vR1;
 v={fraction_a}*wet_left+fL;fL=wet_left-{fraction_a}*v;
 w={fraction_a}*wet_right+fR;fR=wet_right-{fraction_a}*w;
 4000[wet_pos]=v;4100[wet_pos]=w;wet_pos+=1;wet_pos>=30?wet_pos=0;
 wet_left=4000[wet_pos];wet_right=4100[wet_pos];
);\n'''
    src=src[:begin]+block+src[end:]
    src=src.replace('slider3:1<','slider3:0<').replace('Economy 2x','Console 2x')
    src=src.replace('(Multirate Candidate)','(Console Candidate)')
    target=HERE/'tests/console-effects';target.mkdir(exist_ok=True)
    (target/'4000-Jensen-Input.jsfx').write_text(src)
    (HERE/'native/Effects/Jensen/Console.jsfx').write_text(src)
    print(json.dumps(report,indent=2))

if __name__=='__main__':main()
