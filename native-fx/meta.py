from generate import *
from adapters import adapt
import wave
import numpy as np
def assets():
 indices=[0]
 with (out/'assets.bin').open('wb') as f:
  for name in files:
   p=next(x for x in fx.iterdir() if x.name.lower()==name)
   if name.endswith('.txt'):samples=np.loadtxt(p)
   else:
    with wave.open(str(p)) as w:
     assert w.getsampwidth()==3 and w.getframerate()==48000 and w.getnchannels()==2
     pcm=np.frombuffer(w.readframes(w.getnframes()),dtype=np.uint8).reshape(-1,3)
     samples=((pcm.astype(np.int32)@[1,256,65536]).astype(np.int32)<<8)/2**31
   samples.astype('<f8').tofile(f)
   indices.append(f.tell()//8)
 (out/'tables.inc').write_text('static const unsigned offsets[]={'+','.join(map(str,indices))+'};')
 (out/'assets.s').write_text('.section .rdata,"dr"\n.balign 64\n.globl fxdata\nfxdata:\n.incbin "'+(out/'assets.bin').as_posix()+'"\n')
def meta(path):
 s=path.read_text(encoding='utf8').split('@gfx')[0];stem=path.stem
 params={};det=mon=0
 for k,d,lo,hi,step,labels,name in re.findall(r'^slider(\d+):([^<]+)<([^,]+),([^,>]+),([^,{>]+)(?:,?\{([^}]*)\})?>-?(.*)$',s,re.M):
  i=int(k)
  if 'detector pair offset' in name:det=i
  if 'monitor pair offset' in name:mon=i
  meter=bool(re.search(r'\bslider'+k+r'\s*=(?!=)',s)) and bool(re.search(r'Reduction|GR|Meter|Input Peak|Peak \(|LUFS|Threshold \(dB\)|THD|Indicator|VU|DB \(|RMS|Correlation|overload|Boost|Limiting|Cut|Input \(dB\)|Return Gain|Automatic Output Trim',name,re.I))
  if stem=='custom_comp_5-Band_Comp' and 40<=i<=49 or stem=='custom_eq_Smooth' and i>=13 or stem=='custom_filters_Stereo_Width' and i>=4:meter=True
  if stem=="custom_eq_901_II" and i>=36:meter=True
  params[i]=[float(d),float(lo),float(hi),float(step),name,labels,meter]
 ids=sorted(params)
 det=ids.index(det)+1 if det else 0
 mon=ids.index(mon)+1 if mon else 0
 words={'Roominator':16777216,'return_space':33554432,'custom_comp_True_Peak_Limit':1250000}.get(stem,4194304 if stem.startswith('return_') else 262144)
 limit=re.search(r'options:maxmem=(\d+)',s)
 if limit:words=int(limit[1])
 if stem.startswith('custom_gain_') and stem not in ('custom_gain_Jensen','custom_gain_737','custom_gain_737_Output'):words=8192
 if stem.startswith('custom_comp_') and stem not in ('custom_comp_G-Bus','custom_comp_True_Peak_Limit'):words=min(words,131072)
 title=stem.replace('custom_','').replace('_',' ').replace('return ','Return ')
 return dict(stem=stem,name='Console Native '+title,id='com.ehrin.console.fx.'+stem,ids=ids,params=[[0,0,1,1,'Reserved','',False]]+[params[i] for i in ids],det=det,mon=mon,words=words)
def build():
 assets()
 info=[];includes=[];entries=[]
 for path in sorted(fx.glob('*.jsfx'),key=lambda p:p.name.lower()):
  if path.stem=='Console_Tape':continue
  m=meta(path);i=len(info);info.append(m)
  original=adapt(path.stem,source(path))
  # REAPER compacts sparse slider numbers into a dense parameter list.
  order={n:k+1 for k,n in enumerate(m['ids'])}
  if max(order)!=len(order):
   original=re.sub(r'\bslider(\d+)\b',lambda a:'slider'+str(order.get(int(a[1]),int(a[1]))),original)
  c=Compiler(original);code=c.compile('Effect'+str(i))
  if path.stem=='custom_eq_550':code=code.replace('void init(){','void init(){pdc_delay=8;')
  decl='static const Spec spec'+str(i)+'[]={\n'+',\n'.join('{'+','.join(map(json.dumps,p))+'}' for p in m['params'])+'};\n'
  (out/(path.stem+'.inc')).write_text(code+decl)
  includes.append('#include "'+path.stem+'.inc"')
  entries.append('model<Effect%d,%d,%d>("%s","%s",spec%d,%d,%d)'%(i,m['det'],m['mon'],m['id'],m['name'],i,len(m['params'])-1,m['words']))
 (out/'models.inc').write_text('\n'.join(includes)+'\nstatic const Model models[]={\n'+',\n'.join(entries)+'};\n')
 (out/'models.json').write_text(json.dumps(info,indent=1))
 print('Generated',len(info),'native effects')
if __name__=='__main__':build()
