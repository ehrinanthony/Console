"""Exercise the actual 4000 signal paths at three rates in the offline JSFX host."""
import ctypes as c, math, os, sys, subprocess, tempfile
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'research/classic-consoles'))
from offline_host import compile_host
zig=os.environ.get('CONSOLE_ZIG','zig')
with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
    work=Path(folder)
    for name in ['comp_4000','eq_Brown','eq_Black','filters_Brown','filters_Black']:
        p=root/'Package/Effects/Ehrin'/('custom_'+name+'.jsfx')
        code=p.read_text('utf8').split('@gfx')[0].replace('!==','!=').replace('===','==')
        if name.startswith('eq'):
            # The numeric host has no FFT. Test the actual routing wrapper
            # around an easily identified gain in place of the EQ core.
            code=code[:code.index('@init')]+'@init\n@slider\n@block\n'+code[code.index('@sample'):code.index('ssl_in=max',code.index('@sample'))]+'spl0*=.5;spl1*=.5;\n'+code[code.rindex('ssl_mon ? ('):]
        (work/p.name).write_text(code)
    _,files=compile_host(work,zig,work,words=120000)
    # The stock numeric host translates all memory access as per-instance.
    cpp=work/'numeric.cpp'
    src=cpp.read_text()
    assert src.count('mem[(int)(gmem+')==4
    cpp.write_text('static double ports[64];\n'+src.replace('mem[(int)(gmem+','ports[(int)(0+'))
    subprocess.run([zig,'cc','-shared','-O1','-Wno-unused-value',str(cpp),'-o',str(work/'audio.dll')],check=True)
    lib=c.CDLL(str(work/'audio.dll'))
    D,P,I=c.c_double,c.c_void_p,c.c_int
    lib.create.argtypes=[I,D];lib.create.restype=P
    lib.side.argtypes=[I,P,P,P,P,P,I];lib.side.restype=None
    lib.param.argtypes=[I,P,I,D];lib.destroy.argtypes=[I,P]
    names=[p.stem[7:] for p in files]
    def create(name,params):
        i=names.index(name);h=lib.create(i,sr)
        for k,v in params.items():lib.param(i,h,k,v)
        return i,h
    def run(f,main,aux):
        n=len(main)
        data=[(D*n)(*a) for a in (main,[-x*.25 for x in main],aux,[-x*.25 for x in aux])]
        lib.side(*f,*data,n)
        return list(data[0]),list(data[2])
    def render(name,params,main,aux):
        f=create(name,params); out=run(f,main,aux);lib.destroy(*f)
        return out
    def rms(x):return math.sqrt(sum(t*t for t in x[len(x)//2:])*2/len(x))
    for sr in (44100,48000,96000):
        a=[.2*math.sin(math.tau*i*150/sr) for i in range(sr//2)]
        quiet=[0]*len(a)
        for name in names:
            params={38:2,2:.5} if name.startswith('eq') else {7:2,1:350} if name.startswith('filters') else {14:2,2:6,3:-10}
            out,mon=render(name,params,a,a)
            assert out==a and all(map(math.isfinite,mon)) and rms(mon)>0 and abs(rms(mon)-rms(a))>.005,(name,rms(mon))
        g={6:-15,7:35,8:.1,13:2}
        original,_=render('comp_4000',g,a,quiet)
        keyed,_=render('comp_4000',{**g,16:1},a,quiet)
        assert rms(original)>.13 and rms(keyed)<.01
        left=create('comp_4000',{15:2})
        right=create('comp_4000',{15:3,6:-10,7:40,8:.1})
        for i in range(140):
            run(left,[.5]*128,[0]*128)
            received,_=run(right,[.0001]*128,[0]*128)
        assert rms(received)>.00009
        for i in range(140):out,_=run(right,[.0001]*128,[0]*128)
        assert rms(out)<.000005
        lib.destroy(*left);lib.destroy(*right)
        print('PASS: isolated Mon (EQ wrapper only), filtered gate, link activity and expiry at',sr)

