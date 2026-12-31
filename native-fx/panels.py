"""Pack the original standalone artwork and @gfx programs. No @sample in the editor."""
from generate import fx,out,here
import re,json,hashlib

def load(p):
 try:return p.read_text(encoding='utf8')
 except UnicodeDecodeError:return p.read_text(encoding='cp1252')

# Additional display data beyond the normal meter parameters. Histories are
# copied once per requested screen refresh and never shared as writable DSP data.
taps={
 'custom_comp_5-Band_Comp':('writepos',1024,1024,4096),
 'custom_eq_7-Band_Parametric_EQ':('pos',1024,1024,4096),
 'custom_eq_901_II':('wp meter '+' '.join(f'{band}.{k}' for band in ('lf','lm','hm','hf') for k in ('level','change','delta')),4096,4096,4096),
 'custom_eq_Smooth':('',49152,49152,128),
 'custom_filters_Stereo_Width':('scopepos',128,128,2048),
 'custom_gain_Clipper':('wp crest',64,64,568),
 'custom_gain_Transformer_Saturation':('ui_pos',0,0,920),
 'return_drumverb':('ui_ptr','a.v_ui_history',0,908),
 'return_duck_delay':('ui_ptr bpm',16,0,908),
 'custom_gain_Color':('il.power ir.power ol.power orr.power',0,0,0),
 'custom_tape_Vintage_Exciter':(' '.join(f'{ch}.{name}.power' for ch in 'lr' for name in ('signal','exc','final')),0,0,0),
}
def translate(s):
 s=re.sub(r'//[^\n]*','',s)
 s=re.sub(r'\bslider(\d+)\b',r'60000[\1]',s)
 while True:
  match=re.search(r'\bslider\s*\(',s)
  if not match:break
  end=match.end();depth=1
  while depth:
   depth+=(s[end]=='(')-(s[end]==')');end+=1
  s=s[:match.start()]+'60000['+s[match.end():end-1]+']'+s[end:]
 return s

def panel(stem,src):
 pre,body=src.split('@gfx',1)
 dims,gfx=body.split('\n',1)
 helpers=''
 for name in re.findall(r'^import (console_\S+)',pre,re.M):
  inc=load(fx/name).split('@init')[1]
  if name.startswith('console_saturation'):inc=inc[inc.index('function meter('):]
  helpers+=inc+'\n'
 init='lookup_ready=1;'
 frame=''
 if stem=='Roominator':
  helpers+=pre[pre.index('function path_ft'):pre.index('function flight')]
 if stem=='custom_filters_Sine_Kick':
  helpers+=pre[pre.index('function oscillator'):pre.index('slider6=0;')]
 if stem=='custom_eq_901_II':
  helpers+=pre[pre.index('function limit'):pre.index('function path(')]+pre[pre.index('function analyze'):pre.index('function claimPage')]
  init+=pre[pre.index('db=log(10)'):pre.index('function limit')]+pre[pre.index('window=24576'):pre.index('function analyze')]
  frame='setup();'
 if stem=='custom_eq_7-Band_Parametric_EQ':
  helpers+=pre[pre.index('function coeff'):pre.index('@slider')]
  init+='ring=1024;buf=8192;'
  frame='design_all();'
 if stem=='custom_eq_Smooth':init+='display=49152;'
 if stem=='custom_filters_Stereo_Width':init+='scope=128;'
 if stem=='custom_gain_Clipper':frame='wave=64;ceiling=10^(slider2/20);'
 if stem=='custom_comp_De-Esser':frame='gr=slider6;'
 # The native editor converts changes to CLAP value and gesture events.
 script=translate(helpers+'\n!panel_initialized ? (panel_initialized=1;'+init+');\n'+frame+'\n'+gfx)
 return list(map(int,dims.split())),script

def pack():
 models=json.loads((out/'models.json').read_text())
 defs=[];inc=[];snap=[]
 with (out/'panels.bin').open('wb') as data:
  for i,m in enumerate(models):
   stem=m['stem']
   src=load(fx/(stem+'.jsfx'))
   if '@gfx' not in src:continue
   (w,h),program=panel(stem,src)
   img=re.findall(r'^filename:0,(.+)',src,re.M)
   png=(fx/img[0].strip()).read_bytes() if img else b''
   start=data.tell()
   encoding='utf8'
   data.write(png);data.write(program.encode(encoding)+b'\0')
   fields,addr,base,n=taps.get(stem,('',0,0,0))
   names=fields.split()
   ids=','.join(map(str,[0]+m['ids']))
   signals=','.join(map(json.dumps,names))
   defs.append(f'{{"{m["id"]}",{i},{w},{h},{start},{len(png)},{{{ids}}},{len(names)},{{{signals}}},{base},{n}}}')
   if stem not in taps:continue
   inc.append(f'#include "{stem}.inc"')
   code=f'case {i}:{{auto& a=*static_cast<Effect{i}*>(x);'
   for j,name in enumerate(names):code+=f'b.scalar[{j}]=a.v_{name.replace(".","__")};'
   if n:code+=f'unsigned start=unsigned({addr});if(start+{n}<=a.capacity)memcpy(b.history,a.mem+start,{n}*sizeof(double));'
   snap.append(code+'break;}')
   if stem=='custom_eq_901_II':analyzer=i
   if stem=='return_duck_delay':delay=i
 assert len(defs)==78
 (out/'panels.inc').write_text('static const Panel panels[]={\n'+',\n'.join(defs)+'};\n')
 digest=hashlib.sha256((out/'panels.bin').read_bytes()).hexdigest()
 (out/'panels.s').write_text('# '+digest+'\n.section .rdata,"dr"\n.balign 64\n.globl paneldata\npaneldata:\n.incbin "'+(out/'panels.bin').as_posix()+'"\n')
 (out/'capture.inc').write_text('\n'.join(inc)+'''
void capture(Processor*x,DisplayData& b,int index){
 switch(index){
'''+'\n'.join(snap)+'''
 }
}
void listenBand(Processor*x,unsigned band){
 auto& a=*static_cast<Effect%d*>(x);
 a.v_listen=band;
 if(band)a.v_timeout=.35*a.srate;
}
void syncTempo(Processor*x,double bpm){
 static_cast<Effect%d*>(x)->v_tempo=bpm;
}
'''%(analyzer,delay))
 print('Embedded',len(defs),'editors and',len(taps),'meter feeds')
if __name__=='__main__':pack()
