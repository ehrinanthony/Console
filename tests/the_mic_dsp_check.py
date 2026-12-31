from pathlib import Path
import re,sys
"""Run the actual tape sample loop with the local WDL test VM and synthetic tones."""
root=Path(__file__).resolve().parents[1]
import ctypes as c
import numpy as np
host=c.CDLL(str(root/'.cache/returns_eel.dll'))
host.start()
host.build.restype=c.c_char_p
host.param.restype=c.POINTER(c.c_double)
host.render.argtypes=[c.c_void_p,c.c_void_p,c.c_int]
def put(k,v):
 host.param(k.encode())[0]=v
def render(x,y):
 l,r=np.array(x,dtype='d'),np.array(y,dtype='d')
 host.render(l.ctypes.data,r.ctypes.data,len(l))
 assert np.isfinite(l).all() and np.isfinite(r).all()
 return np.column_stack((l,r))
def test(idx,f=1000,db=0,sr=48000,probe=False,**kw):
 src=(root/'Package/Effects/Ehrin/Console_Tape.jsfx').read_text()
 if probe:
  src=src.replace('v=this.enc.codec(v,0);','detected=v;v=this.enc.codec(v,0);')+'\nspl0=detected*outgain;'
 host.clearvm()
 chunks=re.split('@init|@slider|@block|@sample',src)
 for j,block in enumerate([chunks[1],chunks[2],chunks[4]]):
  err=host.build(block.encode(),j)
  assert not err,err
 put('srate',sr)
 for n,v in re.findall(r'(?m)^slider(\d+):([^<]+)<',src):put('slider'+n,float(v))
 put('slider1',idx)
 for k,v in kw.items():put('slider'+k[1:],v)
 host.setup(1)
 t=np.arange(sr)/sr
 x=np.sin(2*np.pi*f*t)*10**((db-18)/20)
 y=render(x,x)[sr//2:,0]
 ft=abs(np.fft.rfft(y))*2/len(y)
 amp=ft[f//2]
 return np.round([20*np.log10(amp+1e-20)+18-db,100*np.linalg.norm(ft[f::f//2])/(amp+1e-20)],4)
for sr in (44100,48000,96000):
 for model,ref,hot in [(18,.95,3),(19,1.5,3.4)]:
  for db,target in [(0,ref),(4,hot)]:
   thd=test(model,db=db,sr=sr)[1]
   print(sr,model,db,thd)
   assert abs(thd-target)<.02
 a=test(20,8000,-40,sr)[0]
 b=test(21,8000,-40,sr)[0]
 assert b-a>6
 assert abs(test(21,8000,-40,sr,s33=2)[0]-a)<.01
 drop=test(18,db=4,sr=sr,s31=2,probe=True)[0]
 print('limiter dB',drop)
 assert abs(drop+1)<.1
assert test(18,10000,-20)[0]<test(19,10000,-20)[0]-.9
assert test(21,s12=0,s34=0)[0]==test(21,s12=0,s34=100)[0]
assert test(21,s12=1,s34=0)[0]!=test(21,s12=1,s34=100)[0]
assert test(20,s30=1,s32=1,s33=1)[0]==test(19)[0]
print('PASS: The Mic saturation, response, limiter, Dolby, input and battery modes')

