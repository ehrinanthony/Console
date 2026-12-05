from pathlib import Path
import sys
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tests/python-deps'))
from lupa.lua54 import LuaRuntime
lua=LuaRuntime(unpack_returned_tuples=True)
s=(root/'Package/Scripts/Ehrin Stage Mixer/classic_ui.lua').read_text(encoding='utf-8')
a=s.index(" if mode=='ISA' and bus then\n  gfx.set")
b=s.index(" if mode=='A-Range' and bus then range_face('GR'",a)
fn=lua.execute("return function(gr) local mode,bus,x,y,z,t,fx='ISA',true,0,0,1,{}, {[2]=3};local lit=0;local red,green=0,0;local gfx={set=function(r,g)red,green=r,g end,rect=function()end,circle=function(x,y,r)if math.abs(r-1.9)<.001 and (red>.5 or green>.5)then lit=lit+1 end end};local E={classic_reduction=function(t,fx,p)assert(fx==3 and p==7);return gr end};local function readout()end;"+s[a:b]+" return lit end")
for gr,expected in [(0,0),(.5,0),(1,1),(6,5),(20,8)]:assert fn(gr)==expected
print('PASS: ISA LEDs follow gain reduction thresholds and use the compressor enable parameter.')
