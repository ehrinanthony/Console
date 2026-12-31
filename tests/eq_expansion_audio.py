"""Measure shipped JSFX audio sections through Console's numeric test host."""
from pathlib import Path
import ctypes as c, os, subprocess, sys, tempfile
import numpy as np
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'research/classic-consoles'))
from offline_host import compile_host
zig=os.environ.get('CONSOLE_ZIG','zig')
with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
    p=Path(tmp)
    names=['560','BAX','UV','nvelope']
    for name in names:
        src=root/f'Package/Effects/Ehrin/custom_eq_{name}.jsfx'
        (p/src.name).write_bytes(src.read_bytes())
    _,files=compile_host(p,zig,p)
    subprocess.run([zig,'cc','-shared','-O2','-Wno-unused-value',str(p/'numeric.cpp'),'-o',str(p/'test.dll')],check=True)
    dll=c.CDLL(str(p/'test.dll'))
    D,P,I=c.c_double,c.c_void_p,c.c_int
    dll.create.argtypes=[I,D];dll.create.restype=P
    dll.render.argtypes=[I,P,P,P,I];dll.render.restype=None
    dll.param.argtypes=[I,P,I,D];dll.destroy.argtypes=[I,P]
    def audio(name,params,x=None):
        i=files.index(p/f'custom_eq_{name}.jsfx')
        h=dll.create(i,sr)
        for k,v in params.items():dll.param(i,h,k,v)
        a=np.zeros(sr); b=a.copy()
        dll.render(i,h,a.ctypes.data,b.ctypes.data,sr//4)
        if x is None:a[0]=1
        else:a[:]=x
        dll.render(i,h,a.ctypes.data,b.ctypes.data,sr)
        dll.destroy(i,h)
        assert not b.any() and np.isfinite(a).all()
        return a
    def curve(name,params):
        return 20*np.log10(np.maximum(1e-12,abs(np.fft.rfft(audio(name,params)))))
    for sr in [44100,48000,96000,192000]:
        for n in names:assert abs(curve(n,{})).max()<0.001
        for k,f in enumerate([16000,8000,4000,2000,1000,500,250,125,63,31],1):
            pos=curve('560',{k:12})
            assert abs(pos[f]-12)<0.01 and abs(pos+curve('560',{k:-12})).max()<0.01
            assert pos[f//2]/12<curve('560',{k:3})[f//2]/3
        bax=curve('BAX',{2:0,3:5,4:5,5:7})
        assert 4.9<bax[74]<5.2 and 4.3<bax[3200]<5
        assert abs(curve('BAX',{1:3})[24]+3.01)<0.03
        assert curve('BAX',{6:1})[20000]>curve('BAX',{6:2})[20000]>curve('BAX',{6:3})[20000]
        for g,f in [(3,2000),(7,350)]:
            normal=curve('UV',{g:9}); focus=curve('UV',{g:9,g+3:1})
            assert abs(normal[f]-9)<.01 and abs(focus[f]-18)<.01 and focus[f//2]<normal[f//2]
        hp=curve('UV',{13:2})
        assert abs(hp[40]+3.01)<.03 and 17.9<hp[20]-hp[10]<18.1
        assert abs(curve('UV',{14:-12})[1000]+12)<.01
        assert curve('nvelope',{5:2,1:12,2:1000})[10000]>11
        assert curve('nvelope',{5:2,3:-12,4:500})[30]<-11
        t=np.arange(sr)/sr
        def burst(f):return np.sin(2*np.pi*t*f)*np.exp(-t/.08)
        x=burst(3000)
        for m in [0,1]:
            a=audio('nvelope',{1:10,5:m},x)
            b=audio('nvelope',{1:10,5:m,6:1},x)
            assert max(a)>2 and (max(b)<max(a) if not m else np.allclose(a,b,atol=1e-10)),(m,max(a),max(b))
            y=burst(100)
            z=audio('nvelope',{3:10,5:m},y)
            assert np.linalg.norm(z[sr//10:])>np.linalg.norm(y[sr//10:])*1.4
        print('PASS',sr,'Hz • BAX, 560, UV and nvelope')
