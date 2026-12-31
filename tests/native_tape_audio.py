"""Load the actual CLAP binary. Compare it with Console Tape in the WDL test VM."""
from pathlib import Path
import ctypes as c, numpy as np, re, struct, time
root=Path(__file__).resolve().parents[1]
P,U,D,I=c.c_void_p,c.c_uint32,c.c_double,c.c_int64
F=c.CFUNCTYPE
class Host(c.Structure):
    _fields_=[('version',U*3),('user',P),('name',c.c_char_p),('vendor',c.c_char_p),('url',c.c_char_p),('release',c.c_char_p),('ext',F(P,P,P)),('restart',F(None,P)),('process',F(None,P)),('callback',F(None,P))]
class Entry(c.Structure):
    _fields_=[('version',U*3),('init',F(c.c_bool,c.c_char_p)),('exit',F(None)),('get',F(P,c.c_char_p))]
class Audio(c.Structure):
    _fields_=[('f32',P),('f64',P),('count',U),('latency',U),('mask',I)]
class Block(c.Structure):
    _fields_=[('start',I),('frames',U),('transport',P),('src',P),('dst',P),('ins',U),('outs',U),('events',P),('out',P)]
def method(obj,i,result,*types):
    return F(result,P,*types)(c.cast(obj,c.POINTER(P))[i])
dll=c.CDLL(str(root/'dist/ConsoleTape.clap'))
entry=Entry.in_dll(dll,'clap_entry')
assert entry.init(b'ConsoleTape.clap')
factory=entry.get(b'clap.plugin-factory')
host=Host((1,2,6),None,b'Tests',b'Console',b'',b'1',F(P,P,P)(lambda *_:None),*[F(None,P)(lambda *_:None) for _ in range(3)])
src=(root/'Package/Effects/Ehrin/Console_Tape.jsfx').read_text()
defaults={int(k):float(v) for k,v in re.findall(r'(?m)^slider(\d+):([^<]+)<',src)}
class Native:
    def __init__(self,params,sr=48000,block=512):
        self.sr=sr
        p=self.p=method(factory,2,P,P,c.c_char_p)(factory,c.byref(host),b'com.ehrin.console.tape')
        assert p and method(p,2,c.c_bool)(p)
        ext=method(p,10,P,c.c_char_p)
        state=ext(p,b'clap.state')
        data=bytearray(struct.pack('41d',64801,*defaults.values()))
        for i,v in params.items():struct.pack_into('d',data,8*i,v)
        def read(_,dest,size):
            n=min(len(data),size,37)
            c.memmove(dest,bytes(data[:n]),n);del data[:n];return n
        callback=F(I,P,P,I)(read)
        stream=(P*2)(None,c.cast(callback,P))
        assert method(state,1,c.c_bool,P)(p,stream)
        assert method(p,4,c.c_bool,D,U,U)(p,sr,1,block)
        self.delay=method(ext(p,b'clap.latency'),0,U)(p)
        assert method(p,6,c.c_bool)(p)
        self.render=method(p,9,c.c_int,P)
    def run(self,x,frame):
        y=np.empty_like(x)
        left=(P*2)(x[0].ctypes.data,x[1].ctypes.data)
        right=(P*2)(y[0].ctypes.data,y[1].ctypes.data)
        a=Audio(None,c.addressof(left),2);b=Audio(None,c.addressof(right),2)
        tr=c.create_string_buffer(128)
        struct.pack_into('I',tr,16,20);struct.pack_into('q',tr,32,round(frame*2**31/self.sr))
        block=Block(frame,x.shape[1],c.addressof(tr),c.addressof(a),c.addressof(b),1,1,None,None)
        assert self.render(self.p,c.byref(block))==1
        return y
    def close(self):
        for i in [7,5,3]:method(self.p,i,None)(self.p)
vm=c.CDLL(str(root/'.cache/returns_eel.dll'))
vm.start();vm.build.restype=c.c_char_p;vm.param.restype=c.POINTER(D);vm.render.argtypes=[P,P,c.c_int]
def ref(x,params,sr):
    vm.clearvm()
    parts=re.split('@init|@slider|@block|@sample',src)
    for i,j in enumerate([1,2,4]):
        err=vm.build(parts[j].encode(),i)
        assert not err,err
    vm.param(b'srate')[0]=sr
    for k,v in (defaults|params).items():vm.param(f'slider{k}'.encode())[0]=v
    vm.setup(1)
    y=x.copy();vm.render(y[0].ctypes.data,y[1].ctypes.data,x.shape[1]);return y
def compare():
    x=np.random.default_rng(17).normal(0,.09,(2,4096))
    errors=[]
    for sr in (44100,48000,96000):
        for i in range(22):
            for phys in (0,1):
                params={1:i,2:1.5,5:1.74,6:-.5,10:1,11:1,12:phys,22:1.3,24:45678,31:2,34:65}
                h=Native(params,sr)
                y=np.hstack([h.run(x[:,k:k+512],k) for k in range(0,4096,512)])
                h.close()
                z=ref(x,params,sr)
                error=np.max(abs(y-z))
                if error>1e-7: print('DIFF',sr,i,phys,error)
                errors.append(error)
    print('maximum absolute error',max(errors))
    assert max(errors)<1e-7
def bleed(size,reverse=False):
    params={11:1,18:1,26:85523}
    tracks=[Native(params|{19:1+i},block=size) for i in range(3)]+[Native(params|{19:2,26:222},block=size)]
    assert all(h.delay==size+7 for h in tracks)
    zero=np.zeros((2,size));imp=zero.copy();imp[:,0]=.2
    outputs=[[] for _ in tracks]
    for n in range(6):
        for j in (reversed(range(4)) if reverse else range(4)):
            outputs[j].append(tracks[j].run(imp if j==0 and n==0 else zero,n*size))
    for h in tracks:h.close()
    a,b,cross,other=map(np.hstack,outputs)
    assert abs(b).max()>1e-5 and not cross.any() and not other.any()
    assert np.argmax(abs(a[0]))==size+7
    return b
def benchmark():
    # Compare stereo A800 Full processing. No neighboring instances.
    x=np.random.default_rng(17).normal(0,.09,(2,512))
    for bleed_on in [0,1]:
        params={5:1.74,11:bleed_on,18:1,19:1,20:1,22:1.3,26:6123000}
        h=Native(params)
        ref(x,params,48000)
        vm.param(b'shift')[0]=512*bleed_on
        vm.param(b'pdc_delay')[0]=7+512*bleed_on
        vm.param(b'exchange')[0]=bleed_on
        def js(i):
            y=x.copy()
            vm.render(y[0].ctypes.data,y[1].ctypes.data,512)
        def native(i):h.run(x,i*512)
        results=[[],[]]
        for j in range(8):
            for k in [j%2,1-j%2]:
                render=[js,native][k]
                start=time.perf_counter()
                for i in range(300):render(i+300*j)
                results[k].append((time.perf_counter()-start)/300*1e6)
        a,b=map(np.median,results)
        print(f'Bleed send {bleed_on}, JSFX {a:.2f} us, native {b:.2f} us, speedup {a/b:.2f}x')
        h.close()

if __name__=='__main__':
    import sys
    if '--benchmark' in sys.argv:
        benchmark()
    else:
        for size in [64,128,256,512,1024,2048,4096]:
            np.testing.assert_array_equal(bleed(size),bleed(size,True))
        print('PASS: order, timing, adjacent bleed, reel isolation and no regeneration')
        compare()
    entry.exit()
