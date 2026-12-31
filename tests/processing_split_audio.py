"""Compare extracted filter/input equations with the original inline processors."""
from pathlib import Path
import sys,shutil,json,os
root=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(root/'research/libs'),str(root/'research/classic-consoles')]
import numpy as np
from offline_host import compile_host
from verify_audio import Host,Effect
out=root/'.cache/processing-layout/offline';out.mkdir(parents=True,exist_ok=True)
fx=out/'effects';fx.mkdir(exist_ok=True)
base=root/'research/processing-layout-baseline/Effects'
new=root/'Package/Effects'
models=[('80','Ehrin/console80_channel.jsfx',{8:3,5:8,4:2,1:6}, {1:6,2:1},{1:3,2:1}),
 ('2448','Ehrin Classics/2448-EQ.jsfx',{10:1,6:8,23:6},{1:6,2:1},{1:1,2:0}),
 ('A-Range','Ehrin Classics/A-Range-EQ.jsfx',{9:1,12:1,4:6,17:6},{1:6,2:1},{1:1,4:1,7:1}),
 ('ISA','Ehrin Classics/ISA110-EQ.jsfx',{13:3,14:2,7:6,17:6},{1:6,2:1},{1:3,2:2})]
for name,path,*_ in models:
 shutil.copy2(base/path,fx/(name+'-old.jsfx'))
 shutil.copy2(new/path,fx/(name+'-eq.jsfx'))
 for part in ['Gain','Filters']:shutil.copy2(new/'Ehrin Classics'/f'{name}-{part}.jsfx',fx/f'{name}-{part}.jsfx')
shutil.copy2(new/'Ehrin/console80_sub.jsfx',fx/'80-sub.jsfx')
shutil.copy2(base/'Ehrin Classics/2254-Bus.jsfx',fx/'2254.jsfx')
ir,files=compile_host(out,os.environ.get('CONSOLE_ZIG','zig'),fx);h=Host(ir,files)
def render(parts,rate):
 effects=[]
 for name,params in parts:
  e=Effect(h,name,rate)
  for p,v in params.items():h.param(e.id,e.h,p,v)
  effects.append(e)
 t=np.arange(rate*2)/rate
 l=(.03*np.sin(2*np.pi*67*t)+.02*np.sin(2*np.pi*997*t)+.01*np.sin(2*np.pi*7103*t))
 r=l.copy()*.4
 for i in range(0,len(l),256):
  for e in effects:e.run(l[i:i+256],r[i:i+256])
 for e in effects:e.close()
 assert np.isfinite(l).all() and np.isfinite(r).all()
 return l[rate:],r[rate:]
rows=[]
for name,path,eq,gain,filters in models:
 for rate in (44100,48000,96000):
  original=render([(name+'-old',eq)],rate)
  split=render([(name+'-Gain',gain),(name+'-Filters',filters),(name+'-eq',{**eq,63:1,64:1})],rate)
  error=max(float(np.max(abs(a-b))) for a,b in zip(original,split))
  # Moving linear filters before EQ preserves the steady transfer function.
  assert error<1e-7,(name,rate,error)
  rows.append(dict(mode=name,rate=rate,max_sample_error=error))
for rate in (44100,48000,96000):
 front=[('80-Gain',{1:6,2:1}),('80-Filters',{1:3,2:1})]
 reference=render(front+[('2254',{3:4,4:-15,2:6}),('80-old',{10:0,3:8,5:6,2:-3})],rate)
 bus=render(front+[('80-sub',{63:1,64:1,3:8,5:6,2:-3,11:-15,12:6,13:4,15:1})],rate)
 error=max(float(np.max(abs(a-b))) for a,b in zip(reference,bus))
 assert error<1e-7,('80 bus order',rate,error)
 rows.append(dict(mode='80 bus Gain-Filters-Compressor-EQ',rate=rate,max_sample_error=error))
(out/'results.json').write_text(json.dumps(rows,indent=2))
print('PASS: 12 split-vs-inline and 3 explicit 80 bus-order stereo comparisons, 44.1/48/96 kHz.')
