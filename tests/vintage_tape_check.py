"""Drive the real Console frame and exercise vintage Tape navigation and hit regions."""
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
tracks={tracks[1],tracks[2],tracks[3]}
local original=reaper.GetSetMediaTrackInfo_String
reaper.GetSetMediaTrackInfo_String=function(t,k,v,set)
 if k=='P_EXT:EhrinStageMixer.tapeChoice' then
  if set then t.choice=v;state=state+1 end
  return true,t.choice or ''
 end
 if k=='P_EXT:EhrinStageMixer.excludeTape' then
  if set then t.skip=v;state=state+1 end
  return true,t.skip or ''
 end
 if k~='P_EXT:EhrinStageMixer.globalTapeView' then return original(t,k,v,set)end
 if set then t.page=v;state=state+1 end
 return true,t.page or ''
end
local hits,strips={},{}
function observe(items,channels,w)
 hits={};strips={}
 for _,ch in ipairs(channels)do strips[ch.track.id]=ch end
 for _,v in ipairs(items)do if v.key then hits[v.key]=v end end
end
assert(load(script,'@'..dir..'Ehrin Stage Mixer.lua'))()
engine.sync_classic_tracks=noop;engine.pending_tracks=zero
engine.track_mode=function(t)return t==tracks[3] and '80' or 'Drums' end
local oldName=reaper.GetTrackName
reaper.GetTrackName=function(t)
 if t==tracks[2] then return true,'Sub-Master' end
 return oldName(t)
end
local narrow=false
engine.narrow=function(t)return narrow and t==tracks[1]end
local function step(cap)
 gfx.mouse_cap=cap;clock=clock+.3;boundary=nil;nextFrame()
end
local function button(s)return hits['#1:'..s]end
local function click(id,strip)
 local b=assert(hits[(strip or '#0:')..(id or 'viewTape')],id or 'master toggle')
 gfx.mouse_x=b.x+b.w/2;gfx.mouse_y=b.y+b.h/2
 step(0);step(1);step(0);step(0)
end
local function focus(x)
 gfx.mouse_x=x;gfx.mouse_y=110;step(0);step(0)
end

gfx.getpixel=function()return .2,.2,.2 end
engine.meter_read=function()return {m=-12,s=-18,i=-20,peak=-1}end
for _,size in ipairs({{1920,1080},{1366,768},{1280,720}})do
 gfx.w,gfx.h=size[1],size[2]
 for _,mode in ipairs({'Drums','610','Avalon','80','API','4000','A-Range','Abbey','ATB','ISA'})do
  engine.track_mode=function()return mode end
  state=state+1;focus(gfx.w-45)
  assert(hits['#0:viewTape'],mode)
  click()
  focus(gfx.w-100)
  assert(engine.tapeView() and hits['#0:tape_machine'] and hits['#0:viewTape'],mode..' entry')
  assert(not hits['#0:volume'] and hits['#0:tape_wow'],mode..' controls')
  click('tape_trims')
  assert(hits['#0:tape_input'],mode..' trims')
  click('tape_trims')
  assert(not hits['#0:tape_page1'] and not hits['#0:tape_page2'])
  local first,last=assert(hits['#0:tape_monitor1']),assert(hits['#0:tape_monitor3'])
  local sync=assert(hits['#0:tape_monitor2'])
  assert(math.abs(first.x+last.x+last.w-2*sync.x-sync.w)<.01)
  focus(35)
  click('tape_page2','#1:')
  assert(button('tape_assign') and button('tape_stereo') and not button('tape_input'),mode..' deck')
  click('tape_page1','#1:')
  assert(button('tape_input') and not button('tape_stereo'),mode..' mix')
  focus(gfx.w-100)
  click()
  focus(gfx.w-45)
  assert(not engine.tapeView() and hits['#0:volume'],mode..' exit')
  print(mode,gfx.w,'PASS')
 end
end
""")
