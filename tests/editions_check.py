"""Exercise the portable edition with no CLAP scripts, no Tape resources and a stale project flag."""
from pathlib import Path
import sys,tempfile
root=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(root/'tools'),str(root/'tests/python-deps')]
from editions import PKG,UI,cross_platform
from lupa.lua54 import LuaRuntime
lua=LuaRuntime()
data=cross_platform({p.relative_to(PKG).as_posix():p.read_bytes()
                     for name in ('Scripts','Effects','ColorThemes')
                     for p in (PKG/name).rglob('*') if p.is_file()})
assert 'Effects/Ehrin/Tape.jsfx' in data and 'Effects/Ehrin/custom_tape_Vintage_Exciter.jsfx' in data
host=(root/'tests/ehrin_load_check.py').read_text().split('lua.execute("""',1)[1].split('local shown',1)[0]
host=host.replace("dofile(dir..'Ehrin Stage Mixer.lua')","")
with tempfile.TemporaryDirectory() as temp:
    for n,d in data.items():
        if not n.endswith('.lua'):continue
        lua.execute('assert(load(...))',d.decode('utf-8-sig'))
        p=Path(temp)/n
        p.parent.mkdir(exist_ok=True,parents=True)
        p.write_bytes(d)
    lua.globals().dir=(Path(temp)/UI).as_posix()+'/'
    source=data[UI+'Ehrin Stage Mixer.lua'].decode('utf8')
    lua.globals().script=source.replace(' E.end_frame() -- Never reuse',' observe(hits); E.end_frame() -- Never reuse')
    lua.execute(host+"""
tracks={tracks[1]}
local read=reaper.GetSetMediaTrackInfo_String
reaper.GetSetMediaTrackInfo_String=function(t,k,v,set)
 if k=='P_EXT:EhrinStageMixer.globalTapeView' then return true,'1' end
 return read(t,k,v,set)
end
reaper.EnumInstalledFX=function()error('Unexpected native scan')end
gfx.getpixel=function()return .2,.2,.2 end
local count=0
function observe(items)
 for _,item in ipairs(items)do
  local k=(item.key or ''):lower()
  assert(not k:find('viewtape') and not k:find('tape_machine'),k)
  if k=='#0:volume' then count=count+1 end
 end
end
assert(load(script,'@'..dir..'Ehrin Stage Mixer.lua'))()
assert(not engine.nativeFX and not engine.toggleTape and not engine.maintainTape)
engine.sync_classic_tracks=noop;engine.pending_tracks=zero
engine.meter_read=function()return {m=-12,s=-18,i=-20,peak=-1}end
for _,size in ipairs{{1920,1080},{1366,768},{1280,720}}do
 gfx.w,gfx.h=size[1],size[2]
 for _,mode in ipairs(engine.track_views)do
  engine.track_mode=function()return mode end
  for _,narrow in ipairs{false,true}do
   engine.narrow=function()return narrow end
   state=state+1;clock=clock+.3;boundary=nil
   local before=count
   nextFrame()
   assert(count>before,mode..' missing master volume')
  end
 end
end
print('PASS portable JSFX edition, no Tape page or CLAP, full and narrow layouts at 1920x1080, 1366x768 and 1280x720.')
""")
