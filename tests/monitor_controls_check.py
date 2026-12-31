from pathlib import Path
import sys
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tests/python-deps'))
from lupa.lua54 import LuaRuntime
lua=LuaRuntime(unpack_returned_tuples=True)
p=root/'Package/Scripts/Ehrin Stage Mixer'
for name in ('monitor_controls.lua','ui80.lua','classic_ui.lua'):
    lua.execute('assert(load(...))',(p/name).read_text())
lua.execute('''
local noop=function()end
gfx=setmetatable({},{__index=function()return noop end})
state=0;adjusted=0;hits={}
R={GetTrackGUID=function()return 'track'end,
 GetMediaTrackInfo_Value=function(t,key)assert(key=='I_RECMON');return state end,
 SetTrackUIInputMonitor=function(t,v,flags)assert(flags==3);state=v end,
 TrackList_AdjustWindows=function()adjusted=adjusted+1 end}
A={R=R,text=noop,hit=function(item,x,y,w,h)item.x=x;item.y=y;item.w=w;item.h=h;hits[#hits+1]=item end}
''')
m=lua.eval('dofile')((p/'monitor_controls.lua').resolve().as_posix())(lua.globals().A)
g=lua.globals()
for scale in (.6,1,1.5,2):
    for state in range(3):
        g.state=state;g.hits=lua.table()
        m.button('track',12*scale,551*scale,12*scale,12*scale,scale)
        hit=g.hits[1];hit.click()
        assert g.state==(state+1)%3
        g.hits=lua.table();m.slider('track',3*scale,333*scale,scale)
        for i in range(1,4):
            g.hits[i].click();assert g.state==i-1
        g.hits=lua.table();m.hit('track',66*scale,158*scale,30*scale,30*scale,True)
        hit=g.hits[1]
        for value,expected in [(-1,0),(.6,1),(1.6,2),(4,2)]:
            hit.set(value);assert g.state==expected
print('PASS: Lua syntax; monitor cycle, slider detents, rotary rounding/clamping at four scales; only I_RECMON written.')

# Exercise the actual 80 strip dispatcher for channel, bus and master layouts.
source=(p/'ui80.lua').read_text()
block=source[source.rindex('return function(t,x,y,w,scale,master,height)'):]
lua.execute("""
local noop=function()end
drawLevel=noop;instrument=noop;panel=noop;loudness=noop;output=noop;compressor=noop;eqcell=noop;text=noop;param=noop;value=noop;toggle=noop;phase=noop;color_switch=noop;eq=noop;hp=noop;eqbuttons=noop;utilities=noop;pan=noop;muteSolo=noop;name=noop
E={is_bus=function(t)return t=='bus'end,read80=function()return 0 end};buttons={}
function button(t,key,label,x,y,w,h,on,click)buttons[#buttons+1]={key=key,x=x,y=y,w=w,h=h,click=click}end
function route(t,x,y,w)routeY=y end
""")
render=lua.execute(block[:-4])
for scale in (.6,1,1.5,2):
    for role in ('channel','bus','master'):
        g.buttons=lua.table();g.state=0
        render(role,0,0,140*scale,scale,role=='master',940*scale)
        monitors=[b for b in g.buttons.values() if b.key=='monitor']
        assert len(monitors)==(0 if role=='master' else 1)
        for b in monitors:
            assert b.y+b.h<g.routeY
            b.click();assert g.state==1
print('PASS: 80 channel/bus monitor sits above Routing at four scales, cycles state; master remains an output strip.')
