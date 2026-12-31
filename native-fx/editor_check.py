"""CLAP editor creation and teardown without a display."""
from check import *
errors=[]
@F(None,P,c.c_int,c.c_char_p)
def note(_,level,msg):errors.append(msg.decode(errors='replace'))
log=(P*1)(c.cast(note,P))
@F(P,P,P)
def extension(_,k):
 if c.string_at(k)==b'clap.log':return c.addressof(log)
host.ext=extension
count=0
for m in models:
 stem=m['stem']
 v={i:p[0] for i,p in enumerate(m['params']) if i}
 a=Native(m,v)
 api=method(a.p,10,P,c.c_char_p)(a.p,b'clap.gui')
 assert bool(api)==('@gfx' in (fx/(stem+'.jsfx')).read_text())
 if api:
  print(stem,flush=True)
  for _ in range(2):
   if not method(api,2,c.c_bool,c.c_char_p,c.c_bool)(a.p,b'win32',False):
    print('FAILED',stem,errors[-1:] or 'create');break
   method(api,3,None)(a.p)
  else:count+=1
 a.close()
assert count==78,count
entry.exit()
print('PASS',count,'editors opened twice')

