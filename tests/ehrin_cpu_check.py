"""Compare current JSFX with a supplied pre-change directory in the numeric host."""
from pathlib import Path
import sys,os,tempfile,statistics
root=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(root/'research/classic-consoles'),str(root/'research/libs')]
from verify_audio import Host,Effect,compile_host,np
old=Path(sys.argv[1])
new=root/'Package/Effects/Ehrin'
tmp=tempfile.TemporaryDirectory()
path=Path(tmp.name)
for unit in ('filters','comp','gain','eq'):
 for tag,folder in [('old',old),('new',new)]:
  s=(folder/f'drums_{unit}.jsfx').read_text().replace('sliderchange(slider9);','')
  (path/f'{unit}_{tag}.jsfx').write_text(s)
h=Host(*compile_host(path,os.environ.get('CONSOLE_ZIG','zig'),path,words=85000))
def make(unit,tag,rate,params):
 e=Effect(h,unit+'_'+tag,rate)
 for n,v in params.items():h.param(e.id,e.h,n,v)
 return e
import ctypes as ct
k=ct.windll.kernel32
k.GetCurrentThread.restype=ct.c_void_p
clock=k.QueryThreadCycleTime
clock.argtypes=[ct.c_void_p,ct.POINTER(ct.c_ulonglong)]
handle=k.GetCurrentThread()
def cycles():
 n=ct.c_ulonglong()
 assert clock(handle,ct.byref(n))
 return n.value
def timing(unit,params):
 rate=48000
 data=np.random.default_rng(10).normal(0,.13,rate)
 effects=[make(unit,tag,rate,params) for tag in ['old','new']]
 costs=[[],[]]
 for i in range(21):
  for j in [i%2,1-i%2]:
   a=data.copy();b=-a.copy()
   t=cycles();effects[j].run(a,b);dt=cycles()-t
   if i>2:costs[j].append(dt/rate)
 for e in effects:e.close()
 times=[statistics.median(c) for c in costs]
 print(unit,params,'cycles/frame',*[round(t) for t in times], 'change %',round(100*(times[1]/times[0]-1),1),flush=True)
 return times
def compare(unit,rate,params,events,block=128):
 rng=np.random.default_rng(2026)
 effects=[make(unit,tag,rate,params) for tag in ['old','new']]
 worst=0
 for i in range(160):
  for n,v in events.get(i,{}).items():
   for e in effects:h.param(e.id,e.h,n,v)
  raw=rng.normal(0,.22,(2,block))
  if i<2 or 90<=i<105:raw*=0
  if i==2:raw*=0;raw[0,0]=1
  a,b=raw.copy(),raw.copy()
  effects[0].run(*a);effects[1].run(*b)
  err=np.max(np.abs(a-b))
  assert err<1e-10,(unit,rate,params,i,err,np.max(abs(a)),np.max(abs(b)))
  worst=max(worst,err)
 for e in effects:e.close()
 return worst
for sr in (44100,48000,96000,192000):
 errors=[]
 for quality in range(5):
  errors.append(compare('filters',sr,{4:quality},{24:{1:80},42:{2:7200},45:{1:220},60:{1:20,2:20000},107:{3:1,2:8700},125:{2:20000},150:{1:45,3:2}},257))
 for block in (32,128,1024):
  errors.append(compare('filters',sr,{}, {1:{1:120},3:{2:6000},20:{1:20,2:20000},55:{4:4},63:{1:100},90:{4:2},92:{1:20},114:{1:80},145:{3:2}},block))
  errors.append(compare('eq',sr,{21:0},{22:{21:1,12:7},33:{15:3},55:{21:0},100:{21:1,1:0,3:9},122:{21:0},133:{24:2}},block))
  errors.append(compare('comp',sr,{8:0},{12:{7:3,8:1},35:{5:0},55:{8:0},76:{5:7,3:310},102:{8:1},123:{7:2},139:{7:0}},block))
 print('Worst null',sr,max(errors),flush=True)
summary={}
for name,opts in [('filters',{}),('filters',{1:90}),('filters',{1:90,2:10000}),('comp',{8:0}),('comp',{}),('gain',{}),('eq',{21:0}),('eq',{21:1,12:7})]:
 summary[name,str(opts)]=timing(name,opts)

for label,filters,comp,eq in [('Out',{}, {8:0},{21:0}),('HP',{1:90},{},{21:1,12:7}),('HP+LP',{1:90,2:10000},{},{21:1,12:7})]:
 total=np.sum([summary[k,str(v)] for k,v in [('gain',{}),('filters',filters),('comp',comp),('eq',eq)]],axis=0)
 print(label,'combined change %',round(100*(total[1]/total[0]-1),1))

# 168 independent chains. Two thirds have filters Out, 1/6 high-pass,
# 1/6 both, with compression and EQ enabled on alternating channels.
def session(tag):
 channels=[]
 for i in range(168):
  options=[('gain',{1:i%9}),('filters',{} if i%6<4 else {1:90} if i%6==4 else {1:90,2:12000}),
           ('comp',{8:i%2,7:i%4}),('eq',{21:i%2,12:7})]
  channels.append([make(name,tag,48000,opts) for name,opts in options])
 return channels
def run(bank,data):
 start=cycles()
 for fx,pair in zip(bank,data):
  for effect in fx:effect.run(*pair)
 return cycles()-start
banks=[session('old'),session('new')]
rng=np.random.default_rng(168)
costs=[[],[]];worst=0
for i in range(54):
 data=rng.normal(0,.1,(168,2,256))
 outputs=[data.copy(),data.copy()]
 for j in (i%2,1-i%2):
  duration=run(banks[j],outputs[j])
  if i>=32:costs[j].append(duration)
 worst=max(worst,np.max(np.abs(outputs[0]-outputs[1])))
assert worst<1e-10
print('168 mixed channels, 48 kHz / 256 samples: worst residual',worst,'median paired CPU change %',round((statistics.median(a/b for a,b in zip(costs[1],costs[0]))-1)*100,1))
for bank in banks:
 for chain in bank:
  for e in chain:e.close()
