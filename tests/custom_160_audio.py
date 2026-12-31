from pathlib import Path
import ctypes as c, math, os, subprocess, sys, tempfile
root = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'research/classic-consoles'))
from offline_host import compile_host

zig=os.environ.get('CONSOLE_ZIG','zig')
with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
    p=Path(tmp)
    src=root/'Package/Effects/Ehrin/custom_comp_160.jsfx'
    # Probe the live readouts without changing the audio calculation.
    (p/src.name).write_text(src.read_text().split('@gfx')[0].replace('@init','slider10:0<0,8,1>Probe\n@init')+
        '\n' + '\n'.join(f'slider10=={i} ? spl1=slider{i};' for i in range(5,9)))
    compile_host(p,zig,p)
    subprocess.run([zig,'cc','-shared','-O2','-Wno-unused-value',str(p/'numeric.cpp'),'-o',str(p/'test.dll')],check=True)
    dll=c.CDLL(str(p/'test.dll'))
    D,P,I=c.c_double,c.c_void_p,c.c_int
    dll.create.argtypes=[I,D];dll.create.restype=P
    dll.render.argtypes=[I,P,P,P,I];dll.render.restype=None
    dll.param.argtypes=[I,P,I,D];dll.destroy.argtypes=[I,P]
    for sr in (44100,48000,96000):
        def render(samples,params,probe=0,right=None):
            h=dll.create(0,sr)
            for k,v in params.items(): dll.param(0,h,k,v)
            dll.param(0,h,10,probe)
            n=len(samples)
            a=(D*n)(*samples)
            b=(D*n)(*(samples if right is None else right))
            dll.render(0,h,a,b,n)
            dll.destroy(0,h)
            assert all(math.isfinite(v) for v in a) and all(math.isfinite(v) for v in b)
            return a,b

        # Step at threshold, constant power, read control voltage in dB.
        ref=.775*10**.2
        volts=ref*10**.9*math.sqrt(2)
        base=.1/volts
        times=[]
        for step,ms in [(10,15),(20,5),(30,3)]:
            signal=[base]*sr+[base*10**(step/20)]*sr+[0]*sr
            _,gr=render(signal,{1:100,2:120},5)
            target=step*119/120
            t=next(i for i,x in enumerate(gr[sr:]) if x>=target*.63)*1000/sr
            times.append(round(t,3))
            assert abs(t-ms)<.25,(t,ms)
            assert abs(gr[2*sr-1]-target)<.01
            assert abs(gr[2*sr-1]-gr[2*sr-1+sr//20]-6*119/120)<.01
        print(sr,'attack ms',times)
        for ratio in [1,2,4,10,120]:
            for over in [-6,0,12]:
                _,gr=render([base*10**(over/20)]*sr,{1:100,2:ratio,3:10},5)
                assert abs(gr[-1]-max(0,over)*(1-1/ratio))<.001
        def tone(hz,peak):
            return [peak*math.sin(math.tau*hz*i/sr) for i in range(sr)]
        sine=tone(1000,10**(-.9))
        for probe,expect in [(6,0),(7,-6),(8,20*math.log10(ref/.3))]:
            _,meter=render(sine,{2:1,3:-6},probe)
            assert abs(meter[-1]-expect)<.04,(probe,meter[-1])
        a,b=render(sine,{})
        assert list(a)==list(b)
        assert list(a)==list(render(sine,{4:0},right=[-x for x in sine])[0])
        a,b=render(tone(10000,4)+[0]*sr,{1:10,2:120,3:20},right=[0]*(2*sr))
        assert max(map(abs,a))<3.5 and max(map(abs,b))==0 and abs(a[-1])<.00001
        harmonics=[]
        for hz in [50,100,1000]:
            a,b=render(tone(hz,10**(-.9)*2),{1:ref*1000,2:120})
            def amp(n):
                w=math.tau*hz*n/sr
                return math.hypot(*(sum(x*f(w*i) for i,x in enumerate(a[sr//2:])) for f in (math.sin,math.cos)))
            harmonics.append([round(100*amp(k)/amp(1),5) for k in [2,3]])
        print(sr,'H2/H3 % at 50, 100, 1000 Hz',harmonics)
        assert 1.9<harmonics[0][1]/harmonics[1][1]<2.1
        assert abs(harmonics[-1][0]-.075)<.005
