"""Render the Custom Gate/Exp JSFX via the existing offline host."""
from pathlib import Path
import ctypes as c, sys, os, tempfile, subprocess, math
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'research/classic-consoles'))
from offline_host import compile_host
zig=os.environ.get('CONSOLE_ZIG','zig')
with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
 p=Path(tmp)
 source=(root/'Package/Effects/Ehrin/custom_filters_Gate_Exp.jsfx').read_text()
 # The numeric host uses C++ exact comparisons for !=.
 (p/'gate.jsfx').write_text(source.replace('!==','!='))
 compile_host(p,zig,p,words=90000)
 subprocess.run([zig,'cc','-shared','-O2','-Wno-unused-value',str(p/'numeric.cpp'),'-o',str(p/'test.dll')],check=True)
 dll=c.CDLL(str(p/'test.dll'))
 D,P,I=c.c_double,c.c_void_p,c.c_int
 dll.create.argtypes=[I,D];dll.create.restype=P
 dll.render.argtypes=[I,P,P,P,I];dll.render.restype=None
 dll.param.argtypes=[I,P,I,D];dll.destroy.argtypes=[I,P]
 for sr in (44100,48000,96000):
  def render(freq,level=.2,hp=20,lp=20000,sc=0,depth=0,expand=0):
   h=dll.create(0,sr)
   for k,v in [(1,hp),(2,lp),(6,-10),(7,depth),(8,.1),(9,expand),(11,sc)]:
    dll.param(0,h,k,v)
   n=sr//2
   a=(D*n)(*(level*math.sin(math.tau*i*freq/sr) for i in range(n)))
   b=(D*n)(*(-x*.25 for x in a))
   dll.render(0,h,a,b,n)
   dll.destroy(0,h)
   assert all(math.isfinite(x) and abs(x*.25+y)<1e-7 for x,y in zip(a,b))
   return 10*math.log10(sum(x*x for x in a[n//2:])*4/n/level**2)
  for hz,filters in [(40,dict(hp=350)),(14000,dict(lp=3000))]:
   audio=render(hz,**filters)
   dry=render(hz,sc=1,**filters)
   gated=render(hz,sc=1,depth=30,**filters)
   print(sr,hz,audio,dry,gated)
   assert audio<-15 and abs(dry)<.1 and abs(gated+30)<.2
  assert abs(render(1000,hp=350,lp=3000,sc=1,depth=30))<.1
  gate=render(1000,level=.005,depth=30)
  exp=render(1000,level=.005,depth=30,expand=1)
  assert abs(gate+30)<.2 and gate<exp<-3,(gate,exp)
  print('PASS',sr,'Hz, linked stereo, HP/LP audio and detector routing, gate and expansion')
