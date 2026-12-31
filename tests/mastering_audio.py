"""Render actual generated EEL signal paths at three sample rates using Console's numeric host."""
import ctypes as c, math, os, re, sys, tempfile, subprocess
from pathlib import Path
import numpy as np

root=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(root/'research/classic-consoles'),str(root/'tools')]
from offline_host import compile_host
from mastering import models
from panels import panel


zig=os.environ.get('CONSOLE_ZIG',str(root/'.cache/zigtest/ziglang/zig.exe') if (root/'.cache/zigtest/ziglang/zig.exe').exists() else 'zig')
with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as temp:
 p=Path(temp)
 for name,(src,_,meter) in models()[0].items():
    fn='custom_comp_'+name.replace(' ','_').replace('/','_')+'.jsfx'
    s=(root/'Package/Effects/Ehrin'/fn).read_text()
    assert panel(Path(fn).stem,src,meter)==s
    (p/fn).write_text(src)
 _,files=compile_host(p,zig,p)
 subprocess.run([zig,'cc','-shared','-O2','-Wno-unused-value',str(p/'numeric.cpp'),'-o',str(p/'test.dll')],check=True)
 dll=c.CDLL(str(p/'test.dll'))
 D,P,I=c.c_double,c.c_void_p,c.c_int
 dll.create.argtypes=[I,D];dll.create.restype=P
 dll.param.argtypes=[I,P,I,D];dll.destroy.argtypes=[I,P]
 dll.render.argtypes=[I,P,P,P,I];dll.render.restype=None
 for m,path in enumerate(files):
    specs={int(n):tuple(map(float,(v,lo,hi))) for n,v,lo,hi in re.findall(r'^slider(\d+):([^<]+)<([^,]+),([^,]+),[^>]+>[^-]',path.read_text(),re.M)}
    for sr in (44100,48000,96000):
        def run(a,b,changes={}):
            h=dll.create(m,sr)
            for k,v in changes.items():dll.param(m,h,k,v)
            l,r=a.copy(),b.copy()
            dll.render(m,h,l.ctypes.data,r.ctypes.data,len(l));dll.destroy(m,h)
            assert np.isfinite(l).all() and np.isfinite(r).all(),path
            return l,r
        t=np.arange(sr)/sr
        tone=.55*np.sin(2*np.pi*997*t)
        silent=tone*0
        l,r=run(tone,tone)
        assert np.allclose(l,r) and .001<np.std(l[sr//2:])<.38,(path,np.std(l))
        x,y=run(tone,silent)
        assert np.max(abs(y))<1e-8 and np.allclose(x,l),path
        x,y=run(silent,tone)
        assert np.max(abs(x))<1e-8 and np.allclose(y,l),path
        burst=tone.copy();burst[sr//2:]=0
        a,b=run(burst,tone*.002)
        _,ref=run(silent,tone*.002)
        s=slice(sr//3,sr//2)
        linked=np.std(b[s])/np.std(ref[s])
        assert linked<.995,(path,linked)
        assert np.std(b[-sr//10:])>np.std(b[s]),path
        for j in (1,2):
            a,b=run(burst*3,-burst,{n:v[j] for n,v in specs.items()})
            assert max(abs(a[-sr//10:]))<.001,path
        if sr==48000:
            print(path.stem,round(20*math.log10(linked),2),'dB linked probe')
            if os.environ.get('CONSOLE_NATIVE_RENDERS'):
                import wave
                base=Path(os.environ['CONSOLE_NATIVE_RENDERS'])
                with wave.open(str(base/'tone.wav'),'rb') as w:
                    assert w.getframerate()==sr and w.getsampwidth()==2
                    stereo=np.frombuffer(w.readframes(sr),dtype='<i2').reshape(-1,2)/32768.
                with wave.open(str(base/(path.stem+'.wav')),'rb') as w:
                    assert w.getframerate()==sr and w.getsampwidth()==3
                    samples=np.frombuffer(w.readframes(sr),dtype='u1').reshape(-1,3)
                    raw=samples.astype('int32')@np.array([1,256,65536])
                    native=(((raw+8388608)%16777216-8388608)/8388608.).reshape(-1,2)
                offline=np.column_stack(run(stereo[:,0],stereo[:,1]))
                error=np.max(np.abs(native-offline))
                print('  REAPER max sample delta',error)
                assert error<0.00001,(path,error)
            unit=path.stem.removeprefix('custom_comp_')
            def sine(db,hz=1000):
                return np.sin(2*np.pi*hz*t)*10**((db-22)/20)
            def measure(db,params,hz=1000):
                src=sine(db,hz)
                result,_=run(src,src,params)
                return db+20*np.log10(np.std(result[-12000:])/np.std(src[-12000:]))
            def response(settings,frequencies,targets,tolerance,db=-12):
                observed=np.array([measure(db,settings,h)-db for h in frequencies])
                assert np.max(np.abs(observed-targets))<tolerance,(unit,observed,targets)
            if unit=='33609___C':
                response({9:0},[30,50,10000],[.2,.1,.1],.06)
                lev=[measure(db,{9:0,10:1,6:8}) for db in [10,20]]
                assert abs(lev[1]-8)<.5 and abs(lev[1]-lev[0])<.22,lev
                print('  +8 dBu limit, +10/+20 input:',np.round(lev,3))
                for v,ratio in enumerate([1.5,2,3,4,6]):
                    slope=measure(12,{2:v})-measure(2,{2:v})
                    assert abs(slope-10/ratio)<.1,(ratio,slope)
            if unit=='CL_1B':
                response({3:20},[3200,6400,10000,14000,18000],[-.04,-.2,-.57,-1.2,-2.05],.04)
                loss=-6-measure(-6,{6:0})
                assert abs(loss-1)<.15,loss
                print('  threshold attenuation',round(loss,3))
            if unit=='TG12413':
                response({1:0,2:0,8:1},[3200,6400,10000],[.1,.3,.4],.10,-24)
                for db in [0,4.5]:
                    src=sine(db)
                    result,_=run(src,src,{1:20,2:-20,8:1})
                    spec=np.abs(np.fft.rfft(result[-24000:]))
                    thd=np.linalg.norm(spec[1000:10000:500])/spec[500]*100
                    print('  THD',db,'dBu',round(thd,3),'%')
                    assert abs(thd-(2 if db==0 else 5))<.75,thd
            if unit=='Shadow':
                for j in range(3):
                    vals=[measure(-10,{8:0,9:0,11:j},hz)+10 for hz in [50,800,10000]]
                    target=[.27,-.02,-.51] if j==1 else [-.02,.01,-.10]
                    assert np.max(np.abs(np.subtract(vals,target)))<.11,vals
            if unit=='1973':
                response({2:6000,7:20,12:20,17:20,6:1},[1600,3200,6400,10000,14000],[-.44,-.85,1.2,3.6,4.7],.2)
                both={11:2,16:2,21:2}
                for hz in (40,120,1300,3000,12000):
                    assert abs(measure(-10,both,hz)+10)<.01
                a,_=run(tone,silent,{5:0})
                assert np.array_equal(a,tone)
            if unit=='SMC_2BM':
                for hz in (40,120,1300,3000,12000):
                    expected=-10-10*math.log10(1+(5/hz)**2)
                    assert abs(measure(-10,{6:30,13:30,20:30},hz)-expected)<.01
            if unit=='670':
                response({1:0,2:0},[30,50,80,10000,14000],[-.47,-.17,-.106,-.066,-.11],.06)
                for db,expected in [(2,1.9),(5,3.3),(10,4.55),(15,5.35),(20,5.95)]:
                    value=measure(db,{1:0,2:4})
                    assert abs(value-expected)<.17,(db,value,expected)
            if unit=='Variable_Mu':
                assert abs(measure(-10,{2:16},30)+10.8)<.12
            if unit=='Alpha':
                for reduction,ratio in [(6,2.5),(17,4.5)]:
                    v=5.5*math.log(1+reduction/2.25)+reduction-16
                    opts={2:2.5,1:-16,4:1}
                    slope=.2/(measure(v+.1,opts)-measure(v-.1,opts))
                    assert abs(slope-ratio)<.05,(reduction,slope)
                assert measure(14,{2:2.5,10:1}) < measure(6,{2:2.5,10:1})
            for n,v in specs.items():
                run(burst,tone,{n:v[2] if v[0]!=v[2] else v[1]})
 print('PASS linked dynamics, recovery, isolation, parameter limits and finite audio')

