"""Numerical tests of the actual JSFX sample code using Console's offline host."""
from pathlib import Path
import ctypes as c, sys, os, tempfile, subprocess, math
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'research/classic-consoles'))
from offline_host import compile_host
zig=os.environ.get('CONSOLE_ZIG','zig')
with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
 p=Path(tmp)
 for name in ('1176','LA-2A'):
  src=root/'Package/Effects/Ehrin'/('custom_comp_'+name+'.jsfx')
  # Optional pre-amplifier gain probe for the right channel only.
  code=src.read_text().split('@gfx')[0].replace('@init','slider12:0<0,1,1>Probe\n@init')
  code=code.replace('spl0=amp(l*gain,100);','probe=r; spl0=amp(l*gain,100);') if name=='LA-2A' else code.replace('spl0-=baselineL;', 'probe=spl1; spl0-=baselineL;')
  (p/(name+'.jsfx')).write_text(code+'\nslider12 ? spl1=probe;\n')
 for name in ['atb_channel','custom_eq_ATB']:
  (p/('z_'+name+'.jsfx')).write_bytes((root/('tools/module_sources' if name=='atb_channel' else 'Package/Effects/Ehrin')/(name+'.jsfx')).read_bytes())
 compile_host(p,zig,p)
 subprocess.run([zig,'cc','-shared','-O2','-Wno-unused-value',str(p/'numeric.cpp'),'-o',str(p/'test.dll')],check=True)
 dll=c.CDLL(str(p/'test.dll'))
 D,P,I=c.c_double,c.c_void_p,c.c_int
 dll.create.argtypes=[I,D];dll.create.restype=P
 dll.render.argtypes=[I,P,P,P,I];dll.render.restype=None
 dll.param.argtypes=[I,P,I,D];dll.destroy.argtypes=[I,P]
 for sr in (44100,48000,96000):
  def render(m,params,seconds=.25,level=.6,tail=.15):
   h=dll.create(m,sr)
   dll.param(m,h,12,1)
   for k,v in params.items():dll.param(m,h,k,v)
   n=int(sr*seconds);end=n+int(sr*tail)
   # Probe the gain using a quiet second channel.
   # Alternating polarity keeps the Q1 source bypass capacitor free
   # of DC charge. The level and the full-wave detector input stay fixed.
   square=[1 if i%32<16 else -1 for i in range(end)]
   a=(D*end)(*(level*x for x in square[:n]))
   b=(D*end)(*(.0001*x for x in square))
   dll.render(m,h,a,b,end);dll.destroy(m,h)
   assert all(math.isfinite(x) for x in a) and all(math.isfinite(x) for x in b)
   return [-20*math.log10(max(1e-15,abs(x)/.0001)) for x in b],n
  for m in (0,1):
   for hz in (60,1000,10000):
    h=dll.create(m,sr)
    a=(D*sr)(*(.6*math.sin(math.tau*hz*i/sr) for i in range(sr)))
    b=(D*sr)(*a)
    dll.render(m,h,a,b,sr);dll.destroy(m,h)
    assert all(x==y and math.isfinite(x) for x,y in zip(a,b))
    tail=a[sr//2:]
    assert abs(sum(tail)/len(tail))<.001
    assert .01<math.sqrt(sum(x*x for x in tail)/len(tail))<.45
  for m,settings in [(0,{1:36,2:24,5:4}),(1,{1:100,2:0}),(1,{1:100,2:100})]:
   h=dll.create(m,sr)
   for k,v in settings.items():dll.param(m,h,k,v)
   a=(D*(sr*2))(*(4*math.sin(math.tau*10000*i/sr) for i in range(sr//5)))
   b=(D*(sr*2))()
   dll.render(m,h,a,b,sr*2);dll.destroy(m,h)
   assert all(math.isfinite(x) and abs(x)<50 for x in a)
   assert max(map(abs,a[-sr//10:]))<.00001,(m,settings,max(map(abs,a[-sr//10:])))
   assert max(map(abs,b))<.00001
  for shelf in (0,1):
   for hpf in (0,1):
    outputs=[]
    for m in [2,3]:
     h=dll.create(m,sr)
     for k,v in {1:m-2,5:1,6:4,7:shelf,8:-6,9:2123,10:8,11:780,12:-3,13:shelf,14:hpf}.items():
      dll.param(m,h,k,v)
     a=(D*8192)(.5);b=(D*8192)(-.3)
     dll.render(m,h,a,b,8192);dll.destroy(m,h)
     outputs.append(list(a)+list(b))
    assert outputs[0]==outputs[1] and outputs[0][0]!=.5
    if not hpf:unfiltered=outputs[0]
    else:assert outputs[0]!=unfiltered
  for i,ratio in enumerate([4,8,12,20]):
   l,n=render(0,{5:i},level=.35);h,_=render(0,{5:i},level=.7)
   assert abs((h[n-1]-l[n-1])-6.0206*(1-1/ratio))<.06
  fast,n=render(0,{3:7,4:7});slow,_=render(0,{3:1,4:1})
  assert fast[int(.0001*sr)]>slow[int(.0001*sr)]+5 and fast[-1]<slow[-1]
  all_in,_=render(0,{5:4});assert all_in[n-1]>fast[n-1]
  off,_=render(1,{2:0});assert abs(off[n-1])<.001
  comp,_=render(1,{2:55});limit,_=render(1,{2:55,3:1})
  assert limit[n-1]>comp[n-1]>0
  short,n=render(1,{2:55},.08,tail=.6)
  long,j=render(1,{2:55},3,tail=.6)
  half=long[j+int(sr*.06)]/long[j-1]
  print(sr,'LA-2A residual at 60 ms',round(half,3),'at 600 ms short / long',round(short[-1],2),round(long[-1],2))
  assert .35<half<.68 and long[-1]>short[-1]+1
  for m,params in [(0,{1:36,2:24,3:7,4:7,5:4}),(1,{1:100,2:100,3:1})]:
   render(m,params,level=4)
print('PASS: ratios, timing, stereo link, optical memory, limiting and extreme drive')

