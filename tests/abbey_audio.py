from pathlib import Path
import ctypes as c, sys, os, tempfile, subprocess, math
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'research/classic-consoles'))
from offline_host import compile_host
zig=os.environ.get('CONSOLE_ZIG','zig')
with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
 p=Path(tmp)
 (p/'abbey.jsfx').write_bytes((root/'Package/Effects/Ehrin/abbey_channel.jsfx').read_bytes())
 compile_host(p,zig,p)
 with (p/'numeric.cpp').open('a') as f:
  f.write('\nextern "C" __declspec(dllexport) double inputpeak(void *p,int channel){Effect0 *e=(Effect0*)p;return channel==1 ? e->slider11 : channel==2 ? e->slider12 : e->slider9;}\n')
 subprocess.run([zig,'cc','-shared','-O2','-Wno-unused-value',str(p/'numeric.cpp'),'-o',str(p/'test.dll')],check=True)
 dll=c.CDLL(str(p/'test.dll'))
 D,P,I=c.c_double,c.c_void_p,c.c_int
 dll.create.argtypes=[I,D];dll.create.restype=P
 dll.render.argtypes=[I,P,P,P,I]
 dll.param.argtypes=[I,P,I,D];dll.destroy.argtypes=[I,P]
 dll.inputpeak.argtypes=[P,I];dll.inputpeak.restype=D
 for rate in (44100,48000,96000):
  h=dll.create(0,rate)
  dll.param(0,h,10,1)
  a=(D*128)(*[.02]*128); b=(D*128)(*[.125]*128)
  dll.render(0,h,a,b,128);dll.render(0,h,a,b,128)
  assert list(a)==[.02]*128 and list(b)==[.125]*128 and dll.inputpeak(h,0)==.125
  assert dll.inputpeak(h,1)==.02 and dll.inputpeak(h,2)==.125
  dll.param(0,h,10,0);dll.param(0,h,3,6);dll.param(0,h,4,2);dll.param(0,h,5,100)
  for _ in range(rate//128):
   for j in range(128):a[j]=b[j]=.125
   dll.render(0,h,a,b,128)
  assert abs(dll.inputpeak(h,0)-.125*10**.3)<.0001
  dll.destroy(0,h)
  def rms(params,hz=1000,phase=1,level=-36):
   data=[10**(level/20)*math.sin(i*math.tau*hz/rate) for i in range(rate)]
   a=(D*rate)(*data);b=(D*rate)(*[v*phase for v in data])
   h=dll.create(0,rate)
   for n,v in params.items():dll.param(0,h,n,v)
   dll.render(0,h,a,b,rate);dll.destroy(0,h)
   assert all(math.isfinite(v) for v in a) and (phase==-1 or list(a)==list(b))
   return 10*math.log10(max(1e-30,sum(v*v for v in a[rate//2:])*4/rate))
  dry=rms({})
  assert abs(dry+36)<.1 and rms({1:1},phase=-1)<-120
  assert abs(rms({3:6})-dry-6)<.01
  for f,n,v,want in [(5000,7,10,10),(10000,7,-10,-5),(50,8,10,5),(50,8,-10,-5)]:
   db=rms({n:v},f)-rms({},f)
   assert abs(db-want)<.1,(f,db)
  for mode,ratio in [(1,2),(2,7)]:
   levels=[rms({4:mode},level=level) for level in (-24,-18,-12,-6)]
   print(rate,mode,levels,flush=True)
   assert abs((levels[-1]-levels[0])-18/ratio)<.5
   assert rms({4:mode,5:100},level=-48)<-67
  # A falling 1 kHz burst exercises all six recovery positions.
  tail=[]
  for recovery in range(1,7):
   h=dll.create(0,rate)
   dll.param(0,h,4,1);dll.param(0,h,6,recovery)
   a=(D*rate)(*[(.6 if i<rate//2 else .02)*math.sin(i*math.tau*1000/rate) for i in range(rate)])
   b=(D*rate)(*a)
   dll.render(0,h,a,b,rate);dll.destroy(0,h)
   tail.append(max(abs(v) for v in a[-rate//20:]))
  print('Recovery',tail,flush=True)
  assert all(x>y for x,y in zip(tail,tail[1:]))
  assert abs(rms({2:4},phase=-1)-dry-4)<.05
  print('PASS Abbey audio',rate)
 import _ctypes
 _ctypes.FreeLibrary(dll._handle)

