"""Exercise Custom's stereo program and separate detector pair with actual JSFX."""
import ctypes as c
from pathlib import Path
import math, os, re, subprocess, sys, tempfile
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'research/classic-consoles'))
from offline_host import compile_host
fx=root/'Package/Effects/Ehrin'
zig=os.environ.get('CONSOLE_ZIG','zig')
with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
    work=Path(tmp)
    controls={}
    for path in sorted(fx.glob('custom_*.jsfx')):
        if not path.name.startswith(('custom_filters_','custom_comp_')): continue
        code=path.read_text().split('@gfx')[0]
        key=path.stem[7:]
        controls[key]=int(re.search(r'slider(\d+):.*-Console detector pair offset',code)[1])
        if 'file_open(' in code: continue
        code=re.sub(r'sliderchange\(slider\d+\);','',code.replace('!==','!=').replace('===','=='))
        (work/path.name).write_text(code)
    _,files=compile_host(work,zig,work,words=120000)
    subprocess.run([zig,'cc','-shared','-O2','-Wno-unused-value',str(work/'numeric.cpp'),'-o',str(work/'audio.dll')],check=True)
    lib=c.CDLL(str(work/'audio.dll'))
    D,P,I=c.c_double,c.c_void_p,c.c_int
    lib.create.argtypes=[I,D];lib.create.restype=P
    lib.side.argtypes=[I,P,P,P,P,P,I];lib.side.restype=None
    lib.param.argtypes=[I,P,I,D];lib.destroy.argtypes=[I,P]
    names=[f.stem[7:] for f in files]
    def render(name,main,key=None,params=None,sc=True):
        m=names.index(name)
        h=lib.create(m,sr)
        for k,v in (params or {}).items():lib.param(m,h,k,v)
        if sc:lib.param(m,h,controls[name],2)
        n=len(main)
        key=key if key is not None else [0]*n
        data=[(D*n)(*a) for a in (main,[-x*.25 for x in main],key,[-x*.25 for x in key])]
        lib.side(m,h,*data,n)
        lib.destroy(m,h)
        assert all(math.isfinite(v) for a in data for v in a),name
        if sc and name.startswith('comp_'):assert not any(data[2]) and not any(data[3]),name
        return data[0],data[2]
    def tone(hz,n):return [.2*math.sin(math.tau*i*hz/sr) for i in range(n)]
    def db(a):return 10*math.log10(max(1e-24,sum(x*x for x in a[len(a)//2:])/len(a)*4/.04))
    sr=48000
    a=tone(997,4096)
    for name in names:
        plain,_=render(name,a,sc=False)
        routed,key=render(name,a,a)
        if name.startswith('filters_'):
            assert max(abs(x-y) for x,y in zip(plain,key))<1e-7,name
            assert abs(db(routed))<.1,name
        else:assert max(abs(x-y) for x,y in zip(plain,routed))<1e-7,name
    print('PASS: matched detector and normal paths',len(names),'processors')
    for sr in (44100,48000,96000):
        for hz in (40,1000,14000):
            a=tone(hz,sr)
            params={1:350,2:3000,6:-10,7:0}
            program,key=render('filters_Gate_Exp',a,params=params)
            assert abs(db(program))<.1
            out,_=render('comp_130',program,key,{3:5,4:3,6:100})
            assert db(out)<-4 if hz==1000 else abs(db(out))<.2,(hz,db(out))
            for expand in (0,1):
                gated,tap=render('filters_Gate_Exp',a,params={**params,7:30,9:expand})
                assert list(tap)==list(key)
                assert abs(db(gated))<.1 if hz==1000 else db(gated)<-5,(hz,db(gated))
        print('PASS: HP/LP detector isolation and full-band gate/expander at',sr)
