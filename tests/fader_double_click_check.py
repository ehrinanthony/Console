from pathlib import Path
import sys
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tests/python-deps'))
from lupa.lua54 import LuaRuntime
lua=LuaRuntime(unpack_returned_tuples=True)
s=(root/'Package/Scripts/Ehrin Stage Mixer/Ehrin Stage Mixer.lua').read_text(encoding='utf-8')
a=s.index("   local second=not h.resetOnClick")
b=s.index("   lastClick=now;lastKey=h.key",a)
press=s[a:b]
a=s.index(' if drag and down then');b=s.index('\nend\nlocal function interact()',a)
move=s[a:b]
run=lua.execute("return function(second,motion,kind,ctrl) local value=-12; local h={kind=kind or 'fader',default=kind and 1.25 or nil,key='volume',label='Volume',value=-12,lo=-90,hi=12,travel=200,set=function(v)value=v end}; local lastKey=second and 'volume' or '';local lastClick=0;local now=.4;local drag;local gfx={mouse_x=0,mouse_y=0};local zoom=1;local cap=ctrl and 5 or 1;local function edit_control()value=999 end;local down=true;local function begin_undo()end;local function finish_drag()drag=nil end;local function clamp(v,a,b)return math.max(a,math.min(b,v))end;local function normalize(v,a,b)return (v-a)/(b-a)end;local function denormalize(v,a,b)return a+v*(b-a)end;"+press+";gfx.mouse_y=-motion;"+move+";down=false;"+move+";return value end")
assert run(True,0)==0, 'Stationary double-click must reset to 0 dB'
assert run(False,0)==-12, 'Single click must preserve volume'
assert run(True,12)>-12 and run(True,12)!=0, 'Second-click drag must move instead of resetting'
assert abs(run(True,12)-run(False,12))<1e-9, 'Dragging must behave identically on either press'
assert run(True,0,'knob')==1.25
assert run(False,0,'knob')==-12
assert run(True,0,'knob',True)==999
assert run(True,12,'knob')==run(False,12,'knob')!=-12
print('PASS: double-click resets on release; dragging either press takes precedence.')

# Exercise consecutive frames, including a mid-gesture sensitivity change.
step=lua.execute("""
local value=0
local h={kind='fader',incremental=true,travel=145,lo=0,hi=48,set=function(v)value=v end}
local drag={item=h,startX=0,startY=0,startValue=0}
local function clamp(v,a,b)return math.max(a,math.min(b,v))end
local function normalize(v,a,b)return (v-a)/(b-a)end
local function denormalize(v,a,b)return a+v*(b-a)end
local function frame(y,cap)
 local gfx={mouse_x=0,mouse_y=y}
 local down=true
 """+move+"""
end
return function(y,cap)frame(y,cap);return value end
""")
for y,cap,travel in [(-1,1,1),(-50,1,50),(-50,9,50),(-51,9,50.15),
                     (-52,1,51.15),(-300,1,145),(-299,1,144),(0,1,0),(-1,1,1)]:
 assert abs(step(y,cap)-48*travel/145)<1e-9
print('PASS: Compactor tracks single pixels, Shift changes and immediate reversals at both bounds.')
