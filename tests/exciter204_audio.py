"""Exercise the 204 JSFX in Console's numeric host. Optional locally supplied reference MP3s."""
import ctypes as c
import os, subprocess, sys, tempfile
from pathlib import Path
import numpy as np

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root/'research/classic-consoles'))
from offline_host import compile_host

zig = os.environ.get('CONSOLE_ZIG', str(root/'.cache/zigtest/ziglang/zig.exe'))
with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as temp:
    p = Path(temp)
    source = root/'Package/Effects/Ehrin/custom_eq_Exciter.jsfx'
    (p/source.name).write_bytes(source.read_bytes())
    compile_host(p,zig,p)
    subprocess.run([zig,'cc','-shared','-O2','-Wno-unused-value',str(p/'numeric.cpp'),'-o',str(p/'test.dll')],check=True)
    dll=c.CDLL(str(p/'test.dll'))
    D,P,I=c.c_double,c.c_void_p,c.c_int
    dll.create.argtypes=[I,D];dll.create.restype=P
    dll.param.argtypes=[I,P,I,D];dll.destroy.argtypes=[I,P]
    dll.render.argtypes=[I,P,P,P,I];dll.render.restype=None

    def run(sr,a,b,settings):
        h=dll.create(0,sr)
        for k,v in settings.items(): dll.param(0,h,k,v)
        def render(x,y):
            l,r=np.array(x,dtype='d'),np.array(y,dtype='d')
            dll.render(0,h,l.ctypes.data,r.ctypes.data,len(l))
            assert np.isfinite(l).all() and np.isfinite(r).all()
            return l,r
        z=np.zeros(sr//3)
        render(z,z)
        pair=render(a,b)
        dll.destroy(0,h)
        return pair

    for sr in (32000,44100,48000,88200,96000,192000):
        t=np.arange(sr)/sr
        x=.1*np.sin(2*np.pi*70*t)+.03*np.sin(2*np.pi*4000*t)
        z=np.zeros(sr)
        for cfg in [{3:0,6:0},{7:0,8:0}]:
            a,b=run(sr,x,-x,cfg)
            assert np.array_equal(a,x) and np.array_equal(b,-x)
        for switch,mix in [(7,3),(8,6)]:
            solo=run(sr,x,-x,{switch:0})
            reference=run(sr,x,-x,{mix:0})
            assert all(np.array_equal(u,v) for u,v in zip(solo,reference))
            assert np.std(solo[0]-x)>1e-6
        a,b=run(sr,x,z,{})
        assert np.array_equal(b,z) and np.std(a)>np.std(x)
        c1,c2=run(sr,x,x,{})
        assert np.array_equal(a,c1) and np.array_equal(c1,c2)
        for tune,high in [(50,800),(190,6000)]:
            a,b=run(sr,x*8,z,{1:100,2:tune,3:100,4:high,5:100,6:100})
            assert np.max(abs(a))<10 and not np.any(b)
        a=run(sr,x,z,{3:0,5:100,6:100})[0]
        b=run(sr,x,z,{3:0,5:0,6:100})[0]
        assert abs(np.fft.rfft(a-b)[8000])>0.001
    print('PASS: six rates, settled bypass, zero mixes, channel isolation, stereo symmetry, extremes, harmonics')
    if len(sys.argv)>1 and sys.argv[1]=='--native':
        import soundfile as sf
        folder=Path(sys.argv[2])
        a,s=sf.read(folder/'dry.wav')
        b,t=sf.read(folder/'wet.wav')
        assert s==t
        result=np.column_stack(run(s,*a.T,{1:50,2:75,3:55,4:4300,5:45,6:65}))
        diff=(b[:len(a)]-result)[s//2:]
        print('Native residual RMS after settling',np.std(diff))
        assert np.std(diff)<0.00001
    elif len(sys.argv)>1:
        import soundfile as sf
        from scipy import signal
        files=sorted(Path(sys.argv[1]).glob('*.mp3'))
        assert len(files)==6
        edges=[25,55,90,140,250,500,1500,3000,6000,10000,15000]
        for dry,wet in zip(files[::2],files[1::2]):
            x,s=sf.read(dry,always_2d=True);y,t=sf.read(wet,always_2d=True)
            assert s==t
            x=x.mean(1);y=y.mean(1)
            d=np.argmax(abs(signal.correlate(y,x)))-len(x)+1
            x=x[max(0,-d):];y=y[max(0,d):];n=min(len(x),len(y));x=x[:n];y=y[:n]
            def bands(z):
                f,power=signal.welch(z,s,nperseg=8192)
                return np.array([power[(f>i)&(f<=j)].sum() for i,j in zip(edges,edges[1:])])
            base=bands(x)
            def delta(z):
                q=10*np.log10(bands(z)/base)
                return q-q[5]
            print(dry.name,delta(y).round(2))
            settings={1:85,2:57,3:100} if dry.name.startswith("5") else {1:50,2:75,3:75}
            settings.update({4:4300,6:65})
            print('model',delta(run(s,x,x,settings)[0]).round(2))
