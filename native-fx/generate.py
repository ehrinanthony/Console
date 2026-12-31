"""Compile the DSP-only EEL subset used by Console into typed C++ processors."""
from pathlib import Path
import re, json, struct, sys
here=Path(__file__).resolve().parent
root=here.parent
fx=root/'Package/Effects/Ehrin'
out=root/'.cache/fxgen'
out.mkdir(exist_ok=True,parents=True)
# Precedence follows WDL eel2.y (in particular / before * and - before +).
ops={op:i for i,line in enumerate(['?','&& ||','== === != !== < > <= >=','& |','+','-','*','/','% << >>','^','= += -= *= /='],1) for op in line.split()}
token=re.compile(r'"[^"]*"|[a-z_$][\w.$]*|(?:\d+\.?\d*|\.\d+)(?:e[+-]?\d+)?|===|!==|==|!=|>=|<=|&&|\|\||<<|>>|\+=|-=|\*=|/=|\S')
class Parser:
 def __init__(self,s):
  self.functions={}
  self.tokens=token.findall(s.lower())+['EOF']
  self.i=0
 def peek(self):return self.tokens[self.i]
 def pop(self,expected=None):
  x=self.peek()
  if expected and x!=expected:raise ValueError((expected,self.tokens[self.i-6:self.i+8]))
  self.i+=1
  return x
 def eat(self,k):
  if self.peek()==k:self.pop();return True
 def names(self):
  self.pop('(');a=[]
  while not self.eat(')'):
   a.append(self.pop());
   if self.eat('*'):a[-1]+='*'
   self.eat(',')
  return a
 def seq(self):
  a=[]
  while self.peek() not in ('EOF',')',','):
   if self.eat(';'):continue
   if self.eat('function'):
    name=self.pop();args=self.names();scope={}
    while self.peek() in ('instance','local','global'):
     k=self.pop();scope[k]=self.names()
    self.pop('(');body=self.seq();self.pop(')')
    self.functions[name]=(args,scope,body)
   else:
    a.append(self.expr())
    if not self.eat(';'):break
  return ('seq',*a)
 def expr(self,m=1):
  op=self.pop()
  if op=='(':
   a=self.seq();self.pop(')')
  elif op in ('-','+','!'):a=('u'+op,self.expr(11))
  elif re.match(r'[\w.$"]',op):a=('id',op)
  else:raise ValueError(self.tokens[self.i-7:self.i+6])
  while True:
   if self.eat('['):
    b=self.seq();self.pop(']');a=('ram',a,b)
   elif self.eat('('):
    args=[]
    if not self.eat(')'):
     while True:
      args.append(self.seq())
      if not self.eat(','):break
     self.pop(')')
    if a[0]=='call' and a[1]=='while':a=('call','prewhile',a[2],*args)
    else:
     assert a[0]=='id',a[:2]
     a=('call',a[1],*args)
   elif ops.get(self.peek(),0)>=m:
    k=self.pop();n=ops[k]
    if k=='?':
     b=self.expr() if self.peek()!=':' else ('id','0')
     a=(k,a,b,self.expr() if self.eat(':') else ('id','0'))
    else:a=(k,a,self.expr(1 if n==11 else n+1))
   else:return a

def ident(s):return 'v_'+s.replace('.','__')
class Compiler:
 def __init__(self,src):
  self.vars=set();self.methods={};self.sections={}
  p=Parser('')
  for name,s in re.findall(r'@(init|slider|block|sample)\b([^@]*)',src):
   p=Parser(s);body=p.seq();p.pop('EOF')
   self.__dict__.setdefault('fn',{}).update(p.functions)
   self.sections.setdefault(name,[]).append(body)
  self.ctx=('',[],{})
 def resolve(self,x):
  ns,args,scope=self.ctx
  base=x.split('.')[0]
  if base in scope.get('alias',{}):return scope['alias'][base]+x[len(base):]
  if x.startswith('this.'):return ns+x[5:]
  if base in scope.get('instance',[]):return ns+x
  return x
 def var(self,x):
  ns,args,scope=self.ctx
  if x.startswith('"'):return str(files[x.strip('"')])+'.0'
  if x=='$pi':return '3.141592653589793'
  if x[0].isdigit() or x[0]=='.':return repr(float(x))
  if x in args or x in scope.get('local',[]):return 'a_'+x
  x=self.resolve(x)
  if re.fullmatch('slider[0-9]+',x):return 'p['+x[6:]+']'
  if x in ('srate','samplesblock','num_ch','pdc_delay','spl0','spl1','play_state','play_position','ext_tail_size'):return x
  self.vars.add(ident(x))
  return ident(x)
 def emit(self,node):
  k,*a=node
  if k=='id':return self.var(a[0])
  if k=='call':
   name=a.pop(0)
   b=[self.emit(i) for i in a]
   if name=='loop':return '({int left=limitCount('+b[0]+');while(left-->0){'+b[1]+';}0.;})'
   if name=='prewhile':return '({int left=1000000;while(left-->0&&yes('+b[0]+')){'+b[1]+';}0.;})'
   if name=='while':return '({int left=1000000;do{}while(yes('+b[0]+')&&--left);0.;})'
   if name in ('sliderchange','fft_ipermute','fft_permute','file_close'):return '0.'
   if name=='file_open':return b[0]
   if name=='file_riff':return '('+b[1]+'=2.,'+b[2]+'=48000.)'
   if name=='mem_set_values':return '({static const double data[]={'+','.join(b[1:])+'};put('+b[0]+',data,sizeof(data)/8);})'
   if name.split('.')[-1] in self.fn:
    name=self.resolve(name);ns,_,fn=name.rpartition('.')
    method='fn_'+name.replace('.','__')
    args,scope,body=self.fn[fn]
    alias={x[:-1]:self.resolve(a[i][1][1]) for i,x in enumerate(args) if x.endswith('*')}
    if alias:
     method+='__'+'_'.join(ident(v) for v in alias.values())
     b=[v for v,x in zip(b,args) if not x.endswith('*')]
     args=[x for x in args if not x.endswith('*')]
     scope=dict(scope,alias=alias)
    if method not in self.methods:
     self.methods[method]=''
     old=self.ctx;self.ctx=(ns+'.' if ns else '',args,scope)
     code=self.emit(body)
     self.ctx=old
     decl=''.join('double a_'+x+'=0.;' for x in dict.fromkeys(scope.get('local',[])) if x not in args)
     self.methods[method]='double '+method+'('+','.join('double a_'+x for x in args)+'){'+decl+'return '+code+';}\n'
    name=method
   else:name={'memset':'fill','memcpy':'copy','mem_multiply_sum':'dot','min':'minimum','max':'maximum','abs':'fabs','slider':'param','log':'logSafe','sqrt':'root','fft':'forward','ifft':'inverse'}.get(name,name)
   return name+'('+','.join(b)+')'
  b=[self.emit(i) for i in a]
  if k=='seq':return '('+','.join(b or ['0.'])+')'
  if k=='ram':return 'word('+b[0]+'+'+b[1]+')'
  if k=='?':return '(yes('+b[0]+')?double('+b[1]+'):double('+b[2]+'))'
  if k=='u!':return 'double(!yes('+b[0]+'))'
  if k in ('u+','u-'):return '('+k[1]+b[0]+')'
  x,y=b
  if k=='^':return 'pow('+x+','+y+')'
  if k in ('==','!='):return 'double(fabs('+x+'-('+y+'))'+('<' if k=='==' else '>=')+'1e-5)'
  if k in ('&&','||'):return 'double(yes('+x+')'+k+'yes('+y+'))'
  if k in ('&','|','<<','>>','%'):
   if k=='%':return 'modulo('+x+','+y+')'
   return 'double(integer('+x+')'+k+'integer('+y+'))'
  if k in ('===','!==','<','>','>=','<='):return 'double('+x+k[:2]+y+')'
  return '('+x+k+y+')'
 def compile(self,name):
  methods=''
  for key in ('init','slider','block','sample'):
   methods+='void '+key+'(){\n'
   for section in self.sections.get(key,[]):
    methods+=''.join(self.emit(x)+';\n' for x in section[1:])
   methods+='}\n'
  return 'struct '+name+':Base {\n'+''.join('double '+v+';\n' for v in sorted(self.vars))+''.join(self.methods.values())+methods+'};\n'

files={'console_detector_table.txt':0,'737_curves.txt':1,'openair_room.wav':2,'openair_hall.wav':3,'hopkins_emt140.wav':4}
def source(path):
 s=path.read_text(encoding='utf8').split('@gfx')[0]
 parts=[]
 for imp in re.findall(r'^import (.+)',s,re.M):
  if imp.strip() not in ('console_entry.jsfx-inc','console_studio.jsfx-inc'):parts.append((fx/imp.strip()).read_bytes().split(b'@gfx')[0].split(b'function meter(')[0].decode('utf8'))
 parts.append(s[s.index('@init'):])
 return re.sub(r'//[^\n]*|/\*.*?\*/','','\n'.join(parts),flags=re.S)
