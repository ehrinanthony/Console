"""Jensen JE-115K-E approximation: fit published curves, not hardware captures.

The state q is primary flux linkage in millivolt-seconds. Parallel stop
operators supply passive, rate-independent hysteresis; positive polynomial
reluctance supplies saturation. The source/load network is reduced to its
Thevenin equivalent. Unknown material parameters are fitted, never asserted
to be Jensen's actual alloy, geometry, or winding data.
"""
from pathlib import Path
import sys, ctypes as ct, subprocess, json
HERE=Path(__file__).resolve().parent
RESEARCH=HERE.parent
sys.path[:0]=[str(RESEARCH/'libs'),str(RESEARCH)]
import numpy as np
from scipy import signal, optimize
from llvmlite import binding as llvm

THRESHOLDS=np.array([.004,.012,.036,.108,.324,.972,2.916,8.748,26.244])
CPP=r'''
extern "C" {double fabs(double),fmin(double,double),fmax(double,double),sqrt(double),sin(double),pow(double,double);}
static double clip(double x,double a){return fmax(-a,fmin(a,x));}
extern "C" __declspec(dllexport) void core(double* x,double* y,int n,double sr,double* p){
 double q=0,previous_e=0,st[9]={},t[9]={.004,.012,.036,.108,.324,.972,2.916,8.748,26.244};
 double dt=.5/sr, a=1500./1695.;
 for(int i=0;i<n;i++){
  double next=q, e=0;
  for(int it=0;it<8;it++){
   double q2=next*next;
   double loss=p[0]*next+p[1]*next*q2+p[2]*next*q2*q2;
   double deriv=p[0]+3*p[1]*q2+5*p[2]*q2*q2;
   for(int j=0;j<9;j++){
    double z=st[j]+next-q;
    loss+=p[3+j]*clip(z,t[j]);
    if(fabs(z)<t[j])deriv+=p[3+j];
   }
   e=1000*a*x[i]-loss;
   double delta=(next-q-dt*(previous_e+e))/(1+dt*deriv);
   next-=delta;
   if(fabs(delta)<1e-12)break;
  }
  double q2=next*next;
  double loss=p[0]*next+p[1]*next*q2+p[2]*next*q2*q2;
  for(int j=0;j<9;j++){st[j]=clip(st[j]+next-q,t[j]);loss+=p[3+j]*st[j];}
  e=1000*a*x[i]-loss;q=next;previous_e=e;double v=e/(1000*a);y[i]=v/sqrt(1+p[12]*v*v);
 }
}
'''

def load_core():
    # An offline numeric test kernel, not a Console/REAPER executable rebuild.
    path=HERE/'tests/core.cpp';path.write_text(CPP)
    ir=path.with_suffix('.ll')
    zig=RESEARCH.parent/'tools/zig/ziglang/zig.exe'
    subprocess.run([str(zig),'-cc1','-emit-llvm','-O3','-triple','x86_64-pc-windows-msvc','-std=c++17','-fdeclspec',str(path),'-o',str(ir)],check=True)
    llvm.initialize_native_target();llvm.initialize_native_asmprinter()
    crt=ct.CDLL('ucrtbase.dll')
    for name in ['sqrt','fabs','fmin','fmax','sin','pow','memset','memcpy']:
        llvm.add_symbol(name,ct.cast(getattr(crt,name),ct.c_void_p).value)
    module=llvm.parse_assembly(ir.read_text());module.verify()
    target=llvm.Target.from_default_triple().create_target_machine()
    module.data_layout=str(target.target_data);module.triple=llvm.get_default_triple()
    engine=llvm.create_mcjit_compiler(module,target);engine.finalize_object()
    fn=ct.CFUNCTYPE(None,ct.c_void_p,ct.c_void_p,ct.c_int,ct.c_double,ct.c_void_p)(engine.get_function_address('core'))
    def render(x,sr,p):
        x=np.ascontiguousarray(x,dtype='float64');p=np.ascontiguousarray(p,dtype='float64');y=np.empty_like(x)
        fn(x.ctypes.data,y.ctypes.data,len(x),sr,p.ctypes.data);return y
    render.engine=engine
    return render

# Approximate manual readings from vintage Jensen catalogue p17. The threshold
# points are stated numerically on p20. Curve readings carry ~20% uncertainty.
DATA=[
 (20,-45,.31),(20,-35,.24),(20,-25,.18),(20,-20,.165),(20,-15,.20),(20,-10,.40),(20,-7,1.0),(20,-1,4.),
 (30,-45,.15),(30,-35,.16),(30,-25,.125),(30,-20,.105),(30,-10,.15),(30,-1.5,1.0),(30,4.5,4.),
 (50,-45,.065),(50,-35,.079),(50,-25,.076),(50,-15,.069),(50,-5,.15),(50,5,1.0),(50,11,4.),
 (1000,-20,.005),(1000,-10,.0085),(1000,0,.010),(1000,10,.014),(1000,20,.060)
]

def measure(render,p,f,db,sr=48000):
    n=int(sr*1.0);t=np.arange(n)/sr
    amp=.775*10**(db/20)*np.sqrt(2)
    y=render(amp*np.sin(2*np.pi*f*t),sr,p)
    # Half a second preroll, coherent half-second FFT for integer even Hz.
    spec=np.abs(np.fft.rfft(y[n//2:]))*2/(n//2)
    k=int(f*.5);fund=spec[k]
    thd=100*np.linalg.norm(spec[k*2:k*min(20,int(sr*.49/f))+1:k])/fund
    return float(thd),float(20*np.log10(fund/amp))

def fit():
    render=load_core()
    initial=np.array(json.loads((HERE/'results/core-fit.json').read_text())['parameters']) if (HERE/'results/core-fit.json').exists() else np.array([35,.42,.00007,*([2.]*9),.00002])
    calls=0
    def residual(logp):
        nonlocal calls
        p=np.exp(logp);res=[]
        for f,db,target in DATA:
            actual,gain=measure(render,p,f,db)
            weight=3 if target==1 else 1
            res.append(weight*np.log(max(actual,1e-8)/target))
        _,gain=measure(render,p,20,-10)
        res.append((gain+.5)/.10)
        res.extend(.04*np.diff(logp[3:12]))
        calls+=1
        if calls%100==0:print('fit',calls,'error',float(np.linalg.norm(res)),flush=True)
        return res
    result=optimize.least_squares(residual,np.log(initial),bounds=(np.log([1,.00001,1e-10,*([.000001]*9),1e-10]),np.log([100,100,10,*([500]*9),.01])),max_nfev=50,diff_step=.002)
    p=np.exp(result.x)
    rows=[dict(frequency=f,input_dbu=db,target_thd_percent=target,thd_percent=measure(render,p,f,db,48000)[0]) for f,db,target in DATA]
    out={'parameters':p.tolist(),'stop_thresholds_mVs':THRESHOLDS.tolist(),'fit_success':bool(result.success),'fit_message':result.message,'data':rows,'source':'Jensen 1977 catalogue pages 17 and 20; transformer only, Rs=150 ohm and Rl=150k','method':'monotonic flux reluctance and nine passive stop operators and a fitted broadband loss residual; trapezoidal integration','limitations':'Curve fit, not independent hardware validation. Aggregate series resistance 195 ohm is inferred, not measured vintage winding resistance.'}
    (HERE/'results/core-fit.json').write_text(json.dumps(out,indent=2))
    print(json.dumps(out,indent=2))

if __name__=='__main__':fit()
