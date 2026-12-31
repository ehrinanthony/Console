from pathlib import Path
import ctypes as c, math, os, subprocess, sys, tempfile
root = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'research/classic-consoles'))
from offline_host import compile_host

zig=os.environ.get('CONSOLE_ZIG','zig')
with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
    p=Path(tmp)
    src=root/'Package/Effects/Ehrin/custom_eq_EQP-1A.jsfx'
    (p/src.name).write_bytes(src.read_bytes())
    compile_host(p,zig,p)
    subprocess.run([zig,'cc','-shared','-O2','-Wno-unused-value',str(p/'numeric.cpp'),'-o',str(p/'test.dll')],check=True)
    dll=c.CDLL(str(p/'test.dll'))
    D,P,I=c.c_double,c.c_void_p,c.c_int
    dll.create.argtypes=[I,D];dll.create.restype=P
    dll.render.argtypes=[I,P,P,P,I];dll.render.restype=None
    dll.param.argtypes=[I,P,I,D];dll.destroy.argtypes=[I,P]
    for sr in (44100,48000,96000):
        def response(params,*freqs):
            h=dll.create(0,sr)
            for k,v in params.items():dll.param(0,h,k,v)
            n=sr//2
            a,b=(D*n)(),(D*n)()
            dll.render(0,h,a,b,n)
            a[0]=.001
            dll.render(0,h,a,b,n)
            dll.destroy(0,h)
            assert not any(b) and all(map(math.isfinite,a))
            import cmath
            def db(f):
                z=cmath.exp(-2j*math.pi*f/sr)
                y=0
                for x in reversed(a):y=y*z+x
                return round(20*math.log10(abs(y)*1000),3)
            return list(map(db,freqs))
        assert max(map(abs,response({},20,1000,20000)))<.15
        assert 13<response({1:3,2:10},20)[0]<13.6
        assert -17.7<response({1:3,3:10},20)[0]<-17
        low,dip=response({2:5,3:5},60,1000)
        assert low>3 and dip<-1
        assert response({8:10,7:0},20000)[0]<-15.5
        for n,f in enumerate((3000,4000,5000,8000,10000,12000,16000)):
            shoulder,peak=response({4:n,5:10,6:0},f/2,f)
            wide,top=response({4:n,5:10,6:10},f/2,f)
            assert 17.9<peak<18.1 and peak-shoulder>top-wide>0
        for n in (1,7):
            values=[response({n:i,2:10,8:10},200 if n==1 else 8000)[0]
                    for i in range(4 if n==1 else 3)]
            assert all(a<b for a,b in zip(values,values[1:]))
        # Exercise automation, stereo independence and recovery from overload.
        h=dll.create(0,sr)
        for i in range(80):
            for k,limit in enumerate((3,10,10,6,10,10,2,10),1):
                dll.param(0,h,k,limit if (i*k+i//3)%5<2 else 0)
            a=(D*512)(*(4*math.sin(.3*j) for j in range(512)))
            b=(D*512)(*a)
            dll.render(0,h,a,b,512)
            assert all(x==y and abs(x)<5.2 for x,y in zip(a,b))
        a,b=(D*sr)(),(D*sr)()
        dll.render(0,h,a,b,sr)
        assert max(map(abs,a[-512:]))<.0001
        dll.destroy(0,h)
        print(f'PASS {sr} Hz, 60 Hz boost/atten at 5: {low:+} dB at 60 Hz, {dip:+} dB at 1 kHz')
