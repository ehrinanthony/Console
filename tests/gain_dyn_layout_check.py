from pathlib import Path
import sys

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tests/python-deps'))
from lupa.lua54 import LuaRuntime
lua=LuaRuntime(unpack_returned_tuples=True)
source=(root/'Package/Scripts/Ehrin Stage Mixer/Ehrin Stage Mixer.lua').read_text(encoding='utf-8-sig')
lua.execute('assert(load(...))',source)
block=source[source.index('local dynamicsView={}'):source.index('local function draw_strip(')]
lua.execute('''
zoom=1; colors={red={175,40,35},muted={90,90,90}}
local noop=function()end
gfx={circle=noop}; color=noop; rect=noop
R={GetTrackGUID=function(t)return t end}
local writes=0
E={dyn_specs={},dyn_read=function()return 0 end,dyn_write=function()writes=writes+1 end}
gainState={}
function E.input4000_read(t)return (gainState[t] or {}).value or 0 end
function E.input4000_enabled(t)return (gainState[t] or {}).on or false end
function E.input4000_write(t,v)gainState[t]=gainState[t] or {};gainState[t].value=v;writes=writes+1 end
function E.input4000_enable(t,on)gainState[t]=gainState[t] or {};gainState[t].on=on;writes=writes+1 end
for i=0,11 do E.dyn_specs[i]={0,24,0}end
function clamp(v,a,b)return math.max(a,math.min(b,v))end
items={}; rules={}
function text(s,x,y,w,size)items[#items+1]={kind='text',label=s,x=x,y=y,w=w,h=size}end
function line(x,y,x2,y2)rules[#rules+1]={x=x,y=y,x2=x2,y2=y2}end
function knob(key,label,x,y,r,cap,value,lo,hi,default,setter)
 items[#items+1]={kind='knob',key=key,label=label,x=x-r,y=y-r,w=2*r,h=2*r,value=value,set=setter,cap=cap,lo=lo,hi=hi}
end
function button(label,x,y,w,h,on,fn,key,plug,navigation)
 items[#items+1]={kind='button',label=label,x=x,y=y,w=w,h=h,on=on,click=fn,key=key,navigation=navigation}
end
function write_count()return writes end
''')
draw=lua.execute(block+'\nreturn draw_dynamics')
g=lua.globals()
for zoom in (.7,1,1.5,2):
    g.zoom=zoom
    for height in (450,550,700):
        g['items']=lua.table();g.rules=lua.table()
        draw('track-a',0,0,height*zoom)
        items=list(g['items'].values())
        for item in items:
            assert item['y']>=0 and item['y']+item['h']<=height*zoom+.001, (zoom,height,item['label'])
        gain=next(i for i in items if i['key']=='track-ainput4000')
        switch=next(i for i in items if i['key']=='track-ainput4000In')
        assert gain['value']==0 and gain['cap'][1]>gain['cap'][2]*2
        assert gain['lo']==0 and gain['hi']==36
        assert not switch['on']
        assert g.rules[1]['y']==110*zoom
        assert all(i['y']>g.rules[1]['y'] for i in items if i['key'] and 'dyn_' in i['key'])
        before=g.write_count();gain['set'](18);switch['click']()
        assert g.write_count()==before+2, 'Gain controls did not reach DSP'
        g['items']=lua.table();draw('track-a',0,0,height*zoom)
        assert next(i for i in g['items'].values() if i['key']=='track-ainput4000')['value']==18
        g['items']=lua.table();draw('track-b',0,0,height*zoom)
        assert next(i for i in g['items'].values() if i['key']=='track-binput4000')['value']==0
        gain['set'](0);switch['click']()
assert "showDyn and 'EQ' or 'Gain/Dyn'" in source
print('PASS: Lua syntax, 12 layout sizes, red gain cap, section bounds, independent gain state, DSP control callbacks.')
header=source[source.index('local function draw_header()'):source.index('local function draw_bulk_progress()')]
lua.execute('''
gfx.blit=function()end
hits={}; switched=nil; project=0; active='4000'
E.mode=function()return active end
E.mode_label=function(mode)return mode=='API' and '2448' or mode end
function hit(item,x,y,w,h)item.x=x;item.y=y;item.w=w;item.h=h;hits[#hits+1]=item end
function start_mode(target)switched=target end
function toggle_window()end
''')
draw_header=lua.execute(header+'\nreturn draw_header')
for dpi in (1,1.5,2):
    for width in (320,640,1280,1920):
        g.dpi=dpi;g.headerH=27*dpi;g.gfx.w=width*dpi;g.hits=lua.table()
        draw_header()
        buttons=[h for h in g.hits.values() if str(h['key']).startswith('modelSelect:')]
        assert [h['label'] for h in buttons]==['80','4000','610','2448','A-Range','ISA']
        for i,b in enumerate(buttons):
            assert b['x']>=0 and b['x']+b['w']<g.gfx.w-108*dpi
            if i: assert buttons[i-1]['x']+buttons[i-1]['w']<b['x']
            g.switched=None;b['click']()
            assert g.switched==(None if b['label']=='4000' else ('API' if b['label']=='2448' else b['label']))
print('PASS: model labels, 12 window-bar sizes, window-control clearance and all six selection callbacks.')
