from pathlib import Path
import sys
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tests/python-deps'))
from lupa.lua54 import LuaRuntime
lua=LuaRuntime(unpack_returned_tuples=True)
s=(root/'Package/Scripts/Ehrin Stage Mixer/Ehrin Stage Mixer.lua').read_text(encoding='utf-8')
a=s.index("   if h.kind=='fader' then\n    -- Always")
b=s.index("   elseif not h.resetOnClick",a)
press=s[a:b]+" end"
a=s.index(' if drag and down then');b=s.index('\nend\nlocal function interact()',a)
move=s[a:b]
run=lua.execute("return function(second,motion) local value=-12; local h={kind='fader',key='volume',label='Volume',value=-12,lo=-90,hi=12,travel=200,set=function(v)value=v end}; local lastKey=second and 'volume' or '';local lastClick=0;local now=.4;local drag;local gfx={mouse_x=0,mouse_y=0};local zoom=1;local cap=1;local down=true;local function begin_undo()end;local function finish_drag()drag=nil end;local function clamp(v,a,b)return math.max(a,math.min(b,v))end;local function normalize(v,a,b)return (v-a)/(b-a)end;local function denormalize(v,a,b)return a+v*(b-a)end;"+press+";gfx.mouse_y=-motion;"+move+";down=false;"+move+";return value end")
assert run(True,0)==0, 'Stationary double-click must reset to 0 dB'
assert run(False,0)==-12, 'Single click must preserve volume'
assert run(True,12)>-12 and run(True,12)!=0, 'Second-click drag must move instead of resetting'
assert abs(run(True,12)-run(False,12))<1e-9, 'Dragging must behave identically on either press'
print('PASS: double-click resets on release; dragging either press takes precedence.')
