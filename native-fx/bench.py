from check import *
by={m['stem']:m for m in models}
for name,params in [('custom_comp_G-Bus',{}),('custom_comp_True_Peak_Limit',{1:-8,2:-1}),('Roominator',{})]:
 m=by[name]
 v={i:p[0] for i,p in enumerate(m['params']) if i}
 v.update(params)
 init(m,v,48000)
 h=Native(m,v)
 x=np.random.default_rng(409).normal(0,.2,(2,512))
 def js(i):
  vm.setup(0)
  y=x.copy();vm.render(y[0].ctypes.data,y[1].ctypes.data,512)
 def cpp(i):h.run(x,i*512)
 times=[[],[]]
 for j in range(8):
  for k in [j%2,1-j%2]:
   fn=[js,cpp][k]
   start=time.perf_counter()
   for i in range(160):fn(j*160+i)
   times[k].append((time.perf_counter()-start)/160*1e6)
 a,b=map(np.median,times)
 print(name,'JSFX/native us',round(a,2),round(b,2),'reduction',round(100*(1-b/a),1))
 h.close()
m=by['Roominator']
x=np.zeros((2,65536));x[:,0]=1
def impulse(mute):
 v={i:p[0] for i,p in enumerate(m['params']) if i}
 v[5]=mute
 h=Native(m,v)
 y=np.hstack([h.run(x[:,j:j+512],j) for j in range(0,x.shape[1],512)])
 h.close()
 return y
on=impulse(1);off=impulse(0)
assert np.max(abs(off-on-x))<1e-10
print('Roominator direct path null',np.max(abs(off-on-x)),'wet onset',np.nonzero(abs(on[0])>1e-8)[0][0])
entry.exit()
