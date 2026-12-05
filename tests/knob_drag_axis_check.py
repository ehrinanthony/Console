from pathlib import Path
import sys,math
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tests/python-deps'))
from lupa.lua54 import LuaRuntime
lua=LuaRuntime(unpack_returned_tuples=True)
source=(root/'Package/Scripts/Ehrin Stage Mixer/Ehrin Stage Mixer.lua').read_text()
a=source.index('  local h=drag.item;local dx=');b=source.index('  if (cap&8)==8',a)
move=lua.execute('return function(drag,x,y,zoom) local gfx={mouse_x=x,mouse_y=y}; '+source[a:b]+' return delta end')
def drag():return lua.table_from({'item':lua.table_from({'kind':'knob','dragSteps':10}),'startX':0,'startY':0})
for z in [.75,1,2]:
 for reverse in (False,True):
  d=drag();d.item.reverse=reverse
  for x,y,expected in [(16,0,.1),(-16,0,-.1),(0,-16,.1),(0,16,-.1),(16,-16,.2),(-16,16,-.2),(16,16,0)]:
   assert abs(move(d,x*z,y*z,z)-expected)<1e-10
  values=[move(d,x*z,y*z,z) for x,y in [(0,0),(0,-16),(16,-16),(32,-16),(32,-32)]]
  assert all(a<b for a,b in zip(values,values[1:]))
 for start,steps,expected in [(4,[0,16,32],[4,5,6]),(6,[0,-16,-32],[6,5,4])]:
  d=drag();values=[math.floor(start+10*move(d,0,-dy*z,z)+.5) for dy in steps]
  assert values==expected,values
print('PASS: up/right increase, down/left decrease; continuous diagonal motion and axis changes, reversed artwork and stepped detents at three scales.')
