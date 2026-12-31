import ctypes as c, numpy as np, struct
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
host=Host((1,2,6),None,b'Tests',b'Console',b'',b'1',F(P,P,P)(lambda *_:None),*[F(None,P)(lambda *_:None) for _ in range(3)])
class Native:
    def __init__(self,m,params,sr=48000,block=512,factory=None,version=64802):
        self.sr=sr
        p=self.p=method(factory,2,P,P,c.c_char_p)(factory,c.byref(host),m['id'].encode())
        assert p and method(p,2,c.c_bool)(p)
        ext=method(p,10,P,c.c_char_p)
        state=ext(p,b'clap.state')
        data=bytearray(struct.pack('d'*(len(params)+1),version,*params.values()))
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
