"""Numerical JIT experiment only; does not build or install an audio plugin."""
from validate_prototype import HERE,RESEARCH,np,compile_host,Host,Effect
import subprocess,time,json,sys
from llvmlite import binding as llvm

def main():
    work=HERE/'tests/native-kernel';work.mkdir(exist_ok=True)
    zig=str(RESEARCH.parent/'tools/zig/ziglang/zig.exe')
    ir,files=compile_host(work,zig,HERE/'Effects')
    original=Host(ir,files)
    cpp=(work/'numeric.cpp').read_text()
    cpp=cpp.replace('double mem[8192]={};','''double mem[8192]={};
static double fmin(double a,double b){return a<b?a:b;}
static double fmax(double a,double b){return a>b?a:b;}
static double sqrt(double x){return __builtin_sqrt(x);}
''')
    cpp=cpp.replace('double s=0;for(int i=0;i<n;i++)s+=a[i]*b[i];return s;',
                    'double s0=0,s1=0,s2=0,s3=0;int i=0;for(;i+3<n;i+=4){s0+=a[i]*b[i];s1+=a[i+1]*b[i+1];s2+=a[i+2]*b[i+2];s3+=a[i+3]*b[i+3];}for(;i<n;i++)s0+=a[i]*b[i];return (s0+s1)+(s2+s3);')
    (work/'optimized.cpp').write_text(cpp)
    native=work/'optimized.ll'
    extra=['-ffast-math','-target-cpu',llvm.get_host_cpu_name()] if '--fast' in sys.argv else []
    subprocess.run([zig,'-cc1','-emit-llvm','-O3',*extra,'-triple','x86_64-pc-windows-msvc','-std=c++17','-Wno-unused-value','-fdeclspec','-o',str(native),str(work/'optimized.cpp')],check=True)
    optimized=Host(native,files);result=[]
    for q in [0,1,2]:
        a=Effect(original,'4000-Jensen-Input',48000);b=Effect(optimized,'4000-Jensen-Input',48000)
        for fx in [a,b]:fx.set('Processing Quality',q);fx.set('Saturation (dB)',24)
        rng=np.random.default_rng(4000);x=rng.normal(0,.15,48000)
        left=x.copy();right=x.copy();a.run(left,right)
        nl=x.copy();nr=x.copy();b.run(nl,nr)
        error=float(np.max(abs(nl-left)));assert error<1e-9,error
        times=[];tone=.2*np.sin(2*np.pi*100*np.arange(1024)/48000)
        for repeat in range(4):
            start=time.perf_counter()
            for i in range(162):b.run(tone.copy(),tone.copy())
            times.append(1000*(time.perf_counter()-start))
        result.append(dict(quality=q,max_error=error,ms_for_162=float(np.median(times[1:])),block_deadline_ms=1024/48))
        a.close();b.close()
    tag='native-kernel-fast' if extra else 'native-kernel'
    (HERE/f'results/{tag}.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))

if __name__=='__main__':main()
