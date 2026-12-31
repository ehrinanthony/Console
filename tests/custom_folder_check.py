from pathlib import Path
import sys
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tests/python-deps'))
from lupa.lua54 import LuaRuntime
directory=(root/'Package/Scripts/Ehrin Stage Mixer').as_posix()+'/'
host=(root/'tests/ehrin_load_check.py').read_text().split('lua.execute("""',1)[1].split('local shown',1)[0]
host=host.replace("dofile(dir..'Ehrin Stage Mixer.lua')","")
source=Path(directory,'Ehrin Stage Mixer.lua').read_text(encoding='utf-8-sig')
source=source.replace(' E.end_frame() -- Never reuse',' observe(hits,channels); E.end_frame() -- Never reuse')
source=source.replace('  drawOnTape(closed,left,top,size,size*76/96)',
                      '  observeArrow(drawOnTape,closed,left,top,size,size*76/96)')
test=host+"""
local direction
function observeArrow(draw,...)
 local line=gfx.line
 gfx.line=function(x,y,x2,y2,...)
  direction=direction or x2-x
  return line(x,y,x2,y2,...)
 end
 draw(...)
 gfx.line=line
end
tracks={tracks[1],tracks[2],tracks[3]}
local parent,child=tracks[1],tracks[2]
parent.I_FOLDERDEPTH=1
child.I_FOLDERDEPTH=-1
reaper.GetParentTrack=function(t)if t==child then return parent end end
local settings={}
reaper.GetExtState=function(_,k)return settings[k] or '' end
reaper.SetExtState=function(_,k,v)settings[k]=v end
local button,strips
function observe(items,channels)
 button=nil
 for _,v in ipairs(items)do if v.key=='#1:folder' then button=v end end
 strips={}
 for _,ch in ipairs(channels)do strips[ch.track]=ch end
end
assert(load(script,'@'..dir..'Ehrin Stage Mixer.lua'))()
engine.sync_classic_tracks=noop;engine.pending_tracks=zero
engine.meter_read=function()return {m=-12,s=-18,i=-20,peak=-1}end
local function draw()
 direction=nil
 clock=clock+.3;nextFrame()
 assert(button,'Missing folder control')
 return strips[parent]
end
for _,size in ipairs({{1920,1080},{1366,768},{1280,720}})do
 gfx.w,gfx.h=size[1],size[2]
 for _,manual in ipairs({false,true})do
  engine.narrow=function(t)return t==parent and manual end
  state=state+1
  local open=draw()
  assert(strips[child] and (not not open.narrow)==manual)
  if manual then assert(direction<0,'Open folder must point left') end
  button.click()
  local closed=draw()
  assert((not not closed.narrow)==manual and not strips[child] and not strips[tracks[3]].narrow)
  assert(closed.w==open.w)
  if manual then assert(direction>0,'Closed folder must point right') end
  assert(button.label=='Expand Folder')
  button.click()
  assert(draw().w==open.w and strips[child])
  print('PASS',gfx.w,gfx.h,open.w,closed.w)
 end
end
"""
if __name__=='__main__':
    lua=LuaRuntime()
    lua.globals().dir=directory
    lua.globals().script=source
    lua.execute(test)
