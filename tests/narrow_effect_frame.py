"""Check the live narrow branch, normal sends, menu and gestures inside the mixer loop."""
from pathlib import Path
import sys
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tests/python-deps'))
from lupa.lua54 import LuaRuntime
lua=LuaRuntime()
lua.globals().dir=(root/'Package/Scripts/Ehrin Stage Mixer').as_posix()+'/'
host=(root/'tests/ehrin_load_check.py').read_text().split('lua.execute("""',1)[1].split('local shown',1)[0]
source=(Path(lua.globals().dir)/'Ehrin Stage Mixer.lua').read_text(encoding='utf-8-sig')
lua.globals().script=source.replace(' E.end_frame() -- Never reuse',' observe(hits,channels); E.end_frame() -- Never reuse')
lua.execute(host.replace("dofile(dir..'Ehrin Stage Mixer.lua')","")+"""
tracks={tracks[1],tracks[2],tracks[3]}
local t=tracks[2]
local prefs0=R.GetSetMediaTrackInfo_String
R.GetSetMediaTrackInfo_String=function(tr,key,...)
 if tr==t and key:match('%.role$')then return true,'effect' end
 if tr==t and key:match('custom_effect$')then return true,'Plate Reverb'end
 return prefs0(tr,key,...)
end
local named=R.TrackFX_GetNamedConfigParm
R.TrackFX_GetNamedConfigParm=function(tr,i,k)
 if tr==t and i==5 then return true,k=='renamed_name' and 'Console [effect] Plate Reverb' or 'Ehrin/return_space.jsfx' end
 return named(tr,i,k)
end
local vals={2,0,100,20,74,100,0}
local param=R.TrackFX_GetParam
R.TrackFX_GetParam=function(tr,i,n)if tr==t and i==5 then return vals[n+1] end return param(tr,i,n)end
reaper.TrackFX_GetNamedConfigParm=R.TrackFX_GetNamedConfigParm
reaper.GetSetMediaTrackInfo_String=R.GetSetMediaTrackInfo_String
reaper.TrackFX_GetParam=R.TrackFX_GetParam
reaper.TrackFX_SetParam=function(tr,i,n,v)assert(tr==t and i==5);vals[n+1]=v;state=state+1 end
reaper.TrackFX_EndParamEdit=noop
gfx.getpixel=function()return .15,.15,.15 end
local hits,ch
function observe(items,channels)
 hits={}
 for _,h in ipairs(items)do if h.track==t then hits[h.key:sub(#R.GetTrackGUID(t)+1)]=h end end
 for _,c in ipairs(channels)do if c.track==t then ch=c end end
end
assert(load(script,'@'..dir..'Ehrin Stage Mixer.lua'))()
engine.sync_classic_tracks=noop;engine.pending_tracks=zero
engine.narrow=function(track)return track==t end
for _,size in ipairs({{1920,1080},{1366,768},{1280,720}})do
 gfx.w,gfx.h=table.unpack(size);state=state+1
 frames(2)
 assert(ch.narrowEffect and ch.w==56 and hits.fxIn and hits.volume and hits.pan and hits.select)
 local dial=assert(hits.fxKnobeffect_Plate1)
 local old=vals[1]
 gfx.mouse_x=dial.x+10;gfx.mouse_y=dial.y+15;gfx.mouse_cap=1;frames(1)
 gfx.mouse_y=gfx.mouse_y-28;frames(1);gfx.mouse_cap=0;frames(2)
 assert(vals[1]>old and hits.fxKnobeffect_Plate1.value==vals[1])
 local function double(h)
  gfx.mouse_x=h.x+h.w/2;gfx.mouse_y=h.y+h.h/2
  for i=1,2 do gfx.mouse_cap=1;frames(1);gfx.mouse_cap=0;frames(1)end
 end
 double(hits.fxKnobeffect_Plate1)
 assert(vals[1]==2,'Knob did not restore Plate decay')
 local function enter(keys)
  local old=gfx.getchar
  for _,k in ipairs(keys)do gfx.getchar=function()return k end;frames(1)end
  gfx.getchar=old
 end
 double(hits.fxValueeffect_Plate1);enter({51,46,53,13})
 assert(vals[1]==3.5,'Readout did not accept 3.5 seconds')
 double(hits.fxValueeffect_Plate1);enter({49,27})
 assert(vals[1]==3.5,'Escape changed decay')
 double(hits.fxKnobeffect_Plate1);assert(vals[1]==2)
 local menu
 gfx.showmenu=function(s)menu=s;return 0 end
 gfx.mouse_cap=2;frames(1)
 assert(menu and menu:find('!Plate Reverb',1,true))
 gfx.mouse_cap=0;frames(1)
 engine.toggleSends(t);frames(2);assert(not ch.narrowEffect and not hits.fxIn)
 engine.toggleSends(t);frames(2);assert(ch.narrowEffect and hits.fxIn)
 print('PASS narrow effect, live knob, menu, sends',gfx.w,gfx.h)
end
""")
