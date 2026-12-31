"""Exercise the built CLAP processors against the original DSP in WDL EEL2."""
from generate import *
import ctypes as c, numpy as np, time
from clap_host import *
dll=c.CDLL(str(root/'dist/ConsoleFX.clap'))
entry=Entry.in_dll(dll,'clap_entry')
assert entry.init(b'ConsoleFX.clap')
factory=entry.get(b'clap.plugin-factory')
from clap_host import Native as HostPlugin
class Native(HostPlugin):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,factory=factory,**kwargs)
vm=c.CDLL(str(root/'.cache/returns_eel.dll'))
vm.start();vm.build.restype=c.c_char_p;vm.param.restype=c.POINTER(D);vm.render.argtypes=[P,P,c.c_int]
models=json.loads((out/'models.json').read_text())
assets=np.fromfile(out/'assets.bin','<f8')
offsets=list(map(int,re.findall(r'\d+',(out/'tables.inc').read_text())))
vm.ram.restype=P
def put(k,v):vm.param(k.encode())[0]=v
def init(m,v,sr):
 vm.clearvm()
 s=source(fx/(m['stem']+'.jsfx'))
 if m['stem']=='custom_comp_4000':
  s=re.sub(r'ssl_tx=slider15.*?ssl_last=ssl_seq;\);','0;',s,flags=re.S)
 if m['stem']=='custom_eq_901_II':
  s=re.sub(r'function claimPage.*?claimPage\(\);','',s,flags=re.S)
  s=re.sub(r'gmem\[page\]!=spectrumID.*?@sample','@sample',s,flags=re.S)
 def load(i,base):
  data=assets[offsets[i]:offsets[i+1]]
  for pos in range(0,len(data),65536):
   a=data[pos:pos+65536]
   c.memmove(vm.ram(base+pos),a.ctypes.data,a.nbytes)
 if 'loadIR' in s:
  s=re.sub(r'function loadIR.*?\n\);','function loadIR(dest,words)(1);',s,flags=re.S)
  if m['stem']=='Roominator':load(2,131072)
  else:load([4,2,3][int(v[7])],589824)
 if 'file_open' in s:
  g=m['stem']=='custom_comp_G-Bus'
  load(0 if g else 1,40000 if g else 0)
  s=re.sub(r'file_open.*?file_close\([^;]+;','0;'+('lookup_ready' if g else 'ready')+'=1;',s,flags=re.S)
 s=re.sub(r'\bsliderchange\(([^)]+)\)',r'(\1)',s)
 s=re.sub(r'\bspl\(([^)]+)\)',r'29000000[\1]',s)
 s=re.sub(r'\bslider\(([^)]+)\)',r'29001000[\1]',s)
 sections=['','','']
 for name,body in re.findall(r'@(init|slider|block|sample)\b([^@]*)',s):
  sections[dict(init=0,slider=0,block=1,sample=2)[name]]+=body+'\n;'
 for i,body in enumerate(sections):
  err=vm.build(('0;'+body).encode(),i)
  if err:raise RuntimeError(err[:120])
 for k,b in v.items():
  put('slider'+str(m['ids'][k-1]),b)
  c.cast(vm.ram(29001000+k),c.POINTER(D))[0]=b
 for k,b in dict(srate=sr,num_ch=2,samplesblock=512,play_state=1).items():put(k,b)
 vm.setup(1)
def run(m,overrides={},sr=48000,length=8192,bench=False):
 values={i:p[0] for i,p in enumerate(m['params']) if i}
 values.update(overrides)
 x=np.random.default_rng(1234).normal(0,.21,(2,length))
 x[0,50]=1.6;x[1,150]=-.91
 init(m,values,sr)
 h=Native(m,values,sr)
 try:
  z=x.copy();y=x.copy()
  t=time.perf_counter()
  for j in range(0,length,512):
   vm.setup(0)
   vm.render(z[0,j:].ctypes.data,z[1,j:].ctypes.data,min(512,length-j))
  w=time.perf_counter()
  for j in range(0,length,512):y[:,j:j+512]=h.run(x[:,j:j+512],j)
  end=time.perf_counter()
  err=abs(z-y).max()
  if bench:print('TIMING',m['stem'],sr,overrides,'JS/native ms',round(1000*(w-t),2),round(1000*(end-w),2),'max error',err,'pdc',h.delay)
  assert h.delay==int(vm.param(b'pdc_delay')[0]),('pdc',h.delay,vm.param(b'pdc_delay')[0])
  assert err<1e-6,(err,np.max(abs(z)),np.max(abs(y)),np.argmax(abs(z-y)))
 finally:h.close()
def alltests():
 failures=[]
 for m in models:
  if len(sys.argv)>1 and not any(a in m['stem'] for a in sys.argv[1:]):continue
  try:
   for rate in (44100,48000,96000):
    run(m,sr=rate,length=32768 if m['stem'].startswith(('return','Room')) or m['stem']=='custom_eq_Smooth' else 8192)
    changes={}
    for i,(d,lo,hi,step,name,labels,meter) in enumerate(m['params']):
     if meter or name=='Reserved' or 'link endpoint' in name or 'offset' in name or 'Stage Location' in name:continue
     v=lo+.61*(hi-lo)
     changes[i]=round(v) if step==1 else v
    run(m,changes,rate,16384)
  except Exception as e:print('FAIL',m['stem'],repr(e));failures.append(m['stem'])
 print('Failed',len(failures))
 return failures
if __name__=='__main__':
 failures=alltests()
 entry.exit()
 if failures:sys.exit(1)
