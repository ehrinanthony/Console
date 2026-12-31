from pathlib import Path
import ctypes as c, sys, os, tempfile, subprocess, math
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'research/classic-consoles'))
from offline_host import compile_host
zig=os.environ.get('CONSOLE_ZIG','zig')
with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
 p=Path(tmp)
 (p/'atb.jsfx').write_bytes((root/'tools/module_sources/atb_channel.jsfx').read_bytes())
 compile_host(p,zig,p)
 subprocess.run([zig,'cc','-shared','-O2','-Wno-unused-value',str(p/'numeric.cpp'),'-o',str(p/'test.dll')],check=True)
 dll=c.CDLL(str(p/'test.dll'))
 D,P,I=c.c_double,c.c_void_p,c.c_int
 dll.create.argtypes=[I,D];dll.create.restype=P
 dll.render.argtypes=[I,P,P,P,I]
 dll.param.argtypes=[I,P,I,D];dll.destroy.argtypes=[I,P]
 for rate in (44100,48000,96000):
  def tone(params,hz,level=-54):
   h=dll.create(0,rate)
   for k,v in params.items():dll.param(0,h,k,v)
   n=rate
   wave=[math.sin(math.tau*hz*j/rate)*10**(level/20) for j in range(n)]
   a=(D*n)(*wave);b=(D*n)()
   dll.render(0,h,a,b,n);dll.destroy(0,h)
   assert not any(b) and all(math.isfinite(v) for v in a)
   if not params:assert list(a)==wave
   tail=list(a)[n//2:]
   rms=math.sqrt(sum(v*v for v in tail)*2/len(tail))
   return 20*math.log10(rms)-level,tail
  def thd(f,dbu):
   gain,a=tone({1:1,2:1},f,dbu-22)
   def mag(m):
    w=math.tau*f*m/rate
    return math.hypot(sum(v*math.cos(w*j) for j,v in enumerate(a)),sum(v*math.sin(w*j) for j,v in enumerate(a)))
   return gain,100*math.hypot(*[mag(m) for m in (2,3,4,5,7)])/mag(1)
  gain,_=thd(20,-30)
  assert abs(gain+.5)<.02
  for f,d,target in [(20,-7,1),(20,-1,4),(30,-1.5,1),(50,5,1)]:
   measured=thd(f,d)[1]
   print(rate,f,d,round(measured,4),'% THD')
   assert abs(measured/target-1)<.1
  assert thd(1000,-50)[1]<.05
  tone({},1000)
  for f,k,v,want in [(80,14,1,-3.0103),(1000,3,6,6),(1000,4,30,30),
                      (12000,6,15,7.5),(60,12,-15,-7.5),(15000,8,15,15),(100,10,-15,-15)]:
   params={1:1,2:k==4,k:v} if k in (3,4) else {5:1,k:v}
   if k==8:params[9]=f
   if k==10:params[11]=f
   assert abs(tone(params,f,-70)[0]-want)<.02
  for f,k in [(120,12),(8000,6)]:
   assert abs(tone({5:1,k:12,k+1:1},f)[0]-6)<.01
  for f,k,center in [(500,10,330),(5000,8,3300)]:
   assert abs(tone({5:1,k:12,k+1:center},f)[0]+tone({5:1,k:-12,k+1:center},f)[0])<.01
  assert abs(tone({14:1},20)[0]+24.099)<.03
  assert abs(tone({1:1,2:1,4:54},1000,-72)[0]-54)<.02
  assert abs(tone({1:1,3:0},1000,-18)[0])<.01
  # Rapid automation, overload and return to bit-transparent bypass.
  h=dll.create(0,rate)
  for j in range(600):
   if j<240:
    for k,v in [(1,1),(2,j%2),(4,60),(5,1),(8,15),(9,1000+100*(j%141)),(10,-15),(14,j%2)]:
     dll.param(0,h,k,v)
   elif j==240:
    for k in (1,5,14):dll.param(0,h,k,0)
   a=(D*128)(*[math.sin((i+j*128)*.041) for i in range(128)])
   b=(D*128)();dry=list(a)
   dll.render(0,h,a,b,128)
   assert not any(b) and max(map(abs,a))<30 and all(map(math.isfinite,a))
  assert list(a)==dry
  dll.destroy(0,h)
  print('PASS ATB audio',rate)
 import _ctypes
 _ctypes.FreeLibrary(dll._handle)
