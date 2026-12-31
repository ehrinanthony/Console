"""Drive the real Console frame and exercise the Sends view in every renderer."""
from pathlib import Path
import sys
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tests/python-deps'))
from lupa.lua54 import LuaRuntime
lua=LuaRuntime()
lua.globals().dir=(root/'Package/Scripts/Ehrin Stage Mixer').as_posix()+'/'
host=(root/'tests/ehrin_load_check.py').read_text().split('lua.execute("""',1)[1].split('local shown',1)[0]
host=host.replace("dofile(dir..'Ehrin Stage Mixer.lua')","")
source=(Path(lua.globals().dir)/'Ehrin Stage Mixer.lua').read_text(encoding='utf-8-sig')
lua.globals().script=source.replace(' E.end_frame() -- Never reuse',' observe(hits,channels,viewW); E.end_frame() -- Never reuse')
lua.execute(host+"""

local t=tracks[1];tracks={t}
local sends=8
reaper.GetTrackNumSends=function(tr,k)return tr==t and k==0 and sends or 0 end
local modes,dests={},{}
for i=1,8 do dests[i]={id=i+10} end
reaper.GetTrackSendInfo_Value=function(tr,k,i,key)
 if key=='I_SENDMODE' then return modes[i] or 0 end
 if key=='P_DESTTRACK' then return dests[i] end
 return 0
end
reaper.SetTrackSendInfo_Value=function(tr,k,i,key,v)
 assert(tr==t and k==0 and key=='I_SENDMODE')
 modes[i]=v;state=state+1;return true
end
gfx.getpixel=function()return .2,.2,.2 end
local hits,strip
function observe(items,channels,w)
 hits={}
 for _,v in ipairs(items)do if v.key then hits[v.key:lower()]=v end end
 for _,v in ipairs(channels)do if v.track==t then strip=v end end
end
assert(load(script,'@'..dir..'Ehrin Stage Mixer.lua'))()
engine.sync_classic_tracks=noop;engine.pending_tracks=zero
engine.sends=function(tr)
 local list={}
 for i=1,sends do list[i]={name='Send '..i,guid='dst'..i,index=i,dest=dests[i],color={132,190,208}}end
 return list
end
engine.send_db=function()return -18 end
local adjusted
engine.set_send=function(tr,send,v)assert(tr==t);adjusted={send.index,v}end
local function step(cap)
 gfx.mouse_cap=cap;clock=clock+.3;boundary=nil;nextFrame()
end
local function click(key)
 local b=hits['#1:'..key]
 if not b then for k,v in pairs(hits) do if k:find('send') then print(k,v.label)end end end
 assert(b,key..engine.track_mode(t))
 gfx.mouse_x=b.x+b.w/2;gfx.mouse_y=b.y+b.h/2
 step(1);step(0)
end
for _,size in ipairs({{1920,1080},{1366,768},{1280,720}})do
 gfx.w,gfx.h=size[1],size[2]
 for _,mode in ipairs(engine.track_views)do
  engine.track_mode=function()return mode end
  for _,narrow in ipairs({false,true})do
   engine.narrow=function(tr)return tr==t and narrow end
   sends=8;state=state+1;step(0)
   assert(engine.has_sends(t) and not engine.sendPage(t))
   local width=strip.w
   click('sends')
   assert(engine.sendPage(t) and strip.narrow,mode)
   local a,b=hits['#1:prevsends'],hits['#1:nextsends']
   assert(a and b and a.w==b.w)
   if mode=='Abbey' then
    local sendsButton=hits['#1:sends']
    assert(a.x+a.w==sendsButton.x and sendsButton.x+sendsButton.w==b.x and a.w==sendsButton.w)
   else assert(math.abs(a.x+a.w-b.x)<.01)end
   assert(not hits['#1:monitor'] and hits['#1:pan'] and hits['#1:volume'])
   click('nextsends')
   local start=size[1]==1920 and 7 or 5
   assert(engine.sendPage(t).first==start,mode..gfx.w.."/"..engine.sendPage(t).first)
   local level=hits['#1:sendlevel'..start..'dst'..start]
   assert(level)
   local pre='sendlevel'..start..'dst'..start..'pre'
   local button=assert(hits['#1:'..pre])
   local upper=mode=='610' or mode=='API' or mode=='Abbey' or mode=='ATB' or mode=='ISA'
   assert(button.label==(upper and 'PRE' or 'Pre'),mode)
   assert(button.x>=level.x+level.w-.001 and button.x+button.w<=strip.x+strip.w+.001)
   click(pre);assert(modes[start]==3 and not modes[1])
   click(pre);assert(modes[start]==0)
   level.set(-12);assert(adjusted[1]==start and adjusted[2]==-12)
   click('prevsends');assert(engine.sendPage(t).first==1)
   sends=0;state=state+1;step(0);assert(engine.has_sends(t))
   click('sends')
   assert(not engine.sendPage(t) and not engine.has_sends(t))
   assert((strip.narrow or false)==narrow and math.abs(strip.w-width)<.01)
  end
 end
 print('PASS: Sends navigation, levels, Pre on/off, empty sends, original width and light state',gfx.w,gfx.h)
end
""")
