"""Drive the real Console frame and exercise the narrow master in every renderer."""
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

local t=master;tracks={tracks[1]};master.D_VOL=1
local sends=8
reaper.GetTrackNumSends=function(tr,k)return tr==t and k==0 and sends or 0 end
reaper.GetTrackSendInfo_Value=zero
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
 for i=1,sends do list[i]={name='Send '..i,guid='dst'..i,index=i,color={132,190,208}}end
 return list
end
engine.send_db=function()return -18 end
local adjusted
engine.set_send=function(tr,send,v)assert(tr==t);adjusted={send.index,v}end
local function step(cap)
 gfx.mouse_cap=cap;clock=clock+.3;boundary=nil;nextFrame()
end
local function click(key)
 local b=hits['#0:'..key]
 if not b then for k,v in pairs(hits) do if k:find('send') then print(k,v.label)end end end
 assert(b,key..engine.track_mode(t))
 gfx.mouse_x=b.x+b.w/2;gfx.mouse_y=b.y+b.h/2
 step(1);step(0)
end

local reset,mono,mute=0,0,0
engine.meter_reset=function()reset=reset+1 end
engine.meter_read=function()return {m=-12,s=-18,i=-20,peak=-1}end
reaper.Main_OnCommand=function(k)if k==40917 then mono=mono+1 end end
reaper.CSurf_OnMuteChange=function(track,v)assert(track==master and v==-1);mute=mute+1 end
engine.narrow=function(tr)return tr==master end
for _,size in ipairs({{1920,1080},{1366,768},{1280,720}})do
 gfx.w,gfx.h=size[1],size[2]
 for _,mode in ipairs(engine.track_views)do
  engine.track_mode=function()return mode end
  state=state+1;step(0)
  assert(strip.narrow)
  local width=strip.w
  for _,key in ipairs({'mono','mute','reset','viewtape','routing','plugins','sends','pan','volume'})do
   local h=assert(hits['#0:'..key],mode..key)
   assert(h.x>=strip.x-1 and h.x+h.w<=gfx.w+1 and h.y>26 and h.y+h.h<=gfx.h-15,mode..key)
  end
  local volume=hits['#0:volume']
  local input=assert(hits['#1:volume'])
  assert(math.abs(volume.travel-input.travel)<.001,mode..' input travel mismatch')
  if mode=='Abbey' then
   local first=hits['#0:reset']
   for j,key in ipairs({'reset','viewtape','plugins','routing','sends','mono','mute'})do
    local b=hits['#0:'..key]
    assert(b.w==b.h and b.w==first.w)
    assert(b.x==first.x and b.y==first.y+(j-1)*b.h)
   end
  elseif mode=='4000' then
   local mono,cut=hits['#0:mono'],hits['#0:mute']
   local value=hits['#0:volumetext']
   assert(mono.y==cut.y and mono.y==hits['#1:solo'].y and cut.y==hits['#1:mute'].y)
   assert(value.y>=volume.y+volume.h and value.y+value.h<=mono.y)
   assert(math.abs(input.y-volume.y)<1)
  end
  assert(volume.kind==(mode=='610' and 'knob' or 'fader'))
  for _,v in ipairs({-90,-60,-15,-3,0,5,12})do
   assert(math.abs(volume.fromFraction(volume.toFraction(v))-v)<.01)
  end
  click('reset');click('mono');click('mute')
  click('sends');assert(engine.sendPage(t) and hits['#0:nextsends'] and not hits['#0:reset'])
  click('sends');assert(not engine.sendPage(t) and hits['#0:reset'] and strip.w==width)
 end
end
assert(reset==30 and mono==30 and mute==30)
print('PASS: Narrow master controls, level curves, Sends return, 10 modes at 3 sizes')
""")
