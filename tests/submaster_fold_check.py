"""Drive the real Console frame and click both Sub-Master controls in every renderer."""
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
local sub,child,nested,leaf=tracks[2],tracks[3],tracks[4],tracks[5]
tracks={tracks[1],sub,child}
sub.I_FOLDERDEPTH=1;child.I_FOLDERDEPTH=-1
local ext={}
reaper.GetTrackName=function(t)return true,t==sub and 'Sub-Master' or 'Other' end
reaper.GetParentTrack=function(t)if t==child then return sub end end
reaper.GetExtState=function(_,k)return ext[k] or '' end
reaper.SetExtState=function(_,k,v)ext[k]=v end
reaper.GetTrackNumSends=zero
reaper.GetTrackSendInfo_Value=zero
local button,folder,strip,childShown,viewport
local keys,shown
local blit=gfx.blit
local labelX,labelW
gfx.blit=function(id,scale,angle,sx,sy,sw,sh,x,y,w,h)
 if id==790 then
  assert(gfx.dest==-1 and h>w and x>=0 and x+w<=gfx.w)
  labelX,labelW=x,w
 end
 return blit(id,scale,angle,sx,sy,sw,sh,x,y,w,h)
end
function observe(items,channels,w)
 keys,shown={},{}
 button=nil;folder=nil;strip=nil;childShown=false;viewport=w
 for _,v in ipairs(items) do
  if v.key then keys[v.key]=v end
  if v.key=='#2:foldSub' then button=v end
  if v.key=='#2:folder' then folder=v end
 end
 for _,v in ipairs(channels) do
  shown[v.track]=v
  if v.track==sub then strip=v end
  if v.track==child then childShown=true end
 end
end
assert(load(script,'@'..dir..'Ehrin Stage Mixer.lua'))()
engine.sync_classic_tracks=noop;engine.pending_tracks=zero
local function step(cap)
 gfx.mouse_cap=cap;clock=clock+.2;boundary=nil;nextFrame()
end
local function click(b)
 gfx.mouse_x=b.x+b.w/2;gfx.mouse_y=b.y+b.h/2
 step(1);step(0)
end
for _,narrow in ipairs({false,true})do
engine.narrow=function(t)return narrow and t==sub end
for _,size in ipairs({{1920,1080},{1366,768},{1280,720},{960,640},{3840,2160}})do
gfx.w,gfx.h=size[1],size[2]
for _,mode in ipairs(engine.track_views)do
 engine.track_mode=function(t)return t==sub and mode or 'Drums' end
 state=state+1
 step(0)
 assert(button and folder and childShown and not strip.folded,mode)
 assert(not narrow or strip.narrow)
 assert(button.x>=folder.x+folder.w and button.x+button.w<=strip.x+strip.w+1,mode)
 local full=viewport
 click(button)
 assert(strip.folded and button and not folder and not childShown and viewport>full,mode)
 assert(strip.w<=36 and button.label=='Expand Sub-Master')
 assert(labelX>=strip.x-1 and labelX+labelW<=strip.x+strip.w+1)
 click(button)
 assert(not strip.folded and childShown and math.abs(viewport-full)<.01,mode)
 click(folder)
 assert(not childShown and button and not strip.folded)
 click(button);click(button)
 assert(not childShown and not strip.folded and folder)
 click(folder);assert(childShown)
 end
 print('PASS: all modes',gfx.w,gfx.h,'narrow',narrow)
end
end
-- A folded Tape strip must remain an expand target even if a child
-- folder was closed independently or the Sub-Master is excluded.
tracks={tracks[1],sub,child,nested,leaf}
child.I_FOLDERDEPTH=1;nested.I_FOLDERDEPTH=1;leaf.I_FOLDERDEPTH=-3
local parent={[child]=sub,[nested]=child,[leaf]=nested}
reaper.GetParentTrack=function(t)return parent[t] end
local original=reaper.GetSetMediaTrackInfo_String
local excluded=false
reaper.GetSetMediaTrackInfo_String=function(t,k,v,set)
 if k=='P_EXT:EhrinStageMixer.excludeTape' then return true,excluded and '1' or '' end
 if k=='P_EXT:EhrinStageMixer.globalTapeView' then
  if set then t.tape=v;state=state+1 end
  return true,t.tape or ''
 end
 return original(t,k,v,set)
end
engine.track_mode=function()return 'Drums' end
engine.narrow=function(t)return t==sub end
local function press(t,key)
 local ch=assert(shown[t])
 gfx.mouse_x=ch.x+ch.w/2;gfx.mouse_y=100;step(0)
 click(assert(keys[key],key));step(0)
end
for _,size in ipairs({{1920,1080},{1366,768},{1280,720},{960,640},{3840,2160}})do
 gfx.w,gfx.h=size[1],size[2]
 for _,exclude in ipairs({false,true})do
  excluded=exclude;state=state+1;step(0)
  press(master,'#0:viewTape')
  gfx.mouse_x=strip.x+strip.w/2;step(0)
  assert(engine.tapeView() and button and folder and shown[leaf])
  assert(button.x>=folder.x+folder.w and button.x+button.w<=strip.x+strip.w+1)
  local full=viewport
  press(sub,'#2:foldSub')
  assert(strip.folded and not shown[child] and not shown[nested] and not shown[leaf])
  assert(button.label=='Expand Sub-Master' and not keys['#2:tape_assign'] and viewport>full)
  press(sub,'#2:foldSub')
  assert(not strip.folded and shown[child] and shown[nested] and shown[leaf])
  press(nested,'#4:folder')
  assert(not shown[leaf] and shown[nested])
  press(sub,'#2:foldSub')
  press(master,'#0:viewTape')
  assert(not engine.tapeView() and strip.folded)
  press(master,'#0:viewTape')
  assert(engine.tapeView() and strip.folded and not shown[child])
  press(sub,'#2:foldSub')
  assert(shown[nested] and not shown[leaf])
  press(nested,'#4:folder')
  assert(shown[leaf])
  press(master,'#0:viewTape')
 end
 print('PASS: Tape nested folding, independent child state, Mixer switch and exclusions',gfx.w,gfx.h)
end
-- ATB bus folders move independently of their visible children.
local fx,bus,first=tracks[1],child,{id=6,D_VOL=1}
tracks={fx,first,bus,nested,leaf,sub}
parent[child]=nil
leaf.I_FOLDERDEPTH=-2
sub.I_FOLDERDEPTH=0
local roles={[fx]='effect',[bus]='bus'}
reaper.GetSetMediaTrackInfo_String=function(t,k,...)
 if k=='P_EXT:EhrinStageMixer.role' then return true,roles[t] or '' end
 return original(t,k,...)
end
engine.track_mode=function()return 'ATB' end
engine.narrow=function()return false end
for _,size in ipairs({{1920,1080},{1366,768},{960,640}})do
 gfx.w,gfx.h=size[1],size[2]
 state=state+1;step(0)
 assert(shown[first].x<shown[nested].x and shown[nested].x<shown[leaf].x)
 assert(shown[leaf].x<shown[bus].x and shown[fx].x<viewport)
 assert(shown[bus].x<shown[fx].x and shown[fx].x<shown[sub].x)
 press(bus,'#3:folder')
 assert(not shown[nested] and not shown[leaf] and shown[first] and shown[bus])
 press(bus,'#3:folder')
 assert(shown[nested] and shown[leaf].x<viewport)
 roles[fx]='bus';state=state+1;step(0)
 assert(shown[fx].x<shown[bus].x)
 roles[fx]='effect'
 local fixedX,fullWidth=shown[sub].x,viewport
 for i=7,46 do
  local t={id=i,D_VOL=1}
  tracks[#tracks+1]=t;roles[t]='bus'
 end
 state=state+1;step(0)
 assert(viewport==fullWidth and shown[sub].x==fixedX and not shown[fx])
 assert(math.abs(shown[first].z*1440-(gfx.h-27-16))<1)
 gfx.mouse_hwheel=-12000;step(0)
 assert(not shown[bus] and shown[fx].x<viewport and shown[sub].x==fixedX)
 assert(math.abs(shown[fx].z*1440-(gfx.h-27-16))<1)
 gfx.mouse_hwheel=12000;step(0)
 assert(shown[bus] and not shown[fx])
 for i=46,7,-1 do roles[tracks[i]]=nil;tracks[i]=nil end
 print('PASS: ATB bus order, folders, scrolling and full height',gfx.w,gfx.h)
end
""")
