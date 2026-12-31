from pathlib import Path
import sys
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tests/python-deps'))
from lupa.lua54 import LuaRuntime
folder=root/'Package/Scripts/Ehrin Stage Mixer'
s=(folder/'Ehrin Stage Mixer.lua').read_text(encoding='utf8')
lua=LuaRuntime()
lua.globals().source=s
lua.globals().modes=str(folder/'modes.lua')
assert 'Set Recommended Processing Quality' not in s and 'function context_menu(' not in s
lua.execute("""
assert(load(source))
local E,R,colors,gfx={},{},{},{mouse_x=0,mouse_y=0,mouse_cap=0}
dofile(modes)(E,R)
local hits,state,count,choice,removed,undos={},0,0,7,0,0
local function noop()end
local background,line,rect,text=noop,noop,noop,noop
local function hit(h,x,y,w,height)h.x=x;h.w=w;hits[h.key]=h end
function E.mode_bar_view()return '80' end
function R.GetPlayStateEx()return state end
function R.MB(msg,title,flags)if flags==4 then return choice end end
function R.time_precise()return 10 end
local operation=noop
local function cancel_bulk()bulkJob=nil end
function R.CountTracks()return 0 end
function R.GetMasterTrack()return {}end
function R.GetProjectStateChangeCount()return 0 end
function R.Undo_BeginBlock2()undos=undos+1 end
function R.Undo_EndBlock2()end
function E.end_frame()end
function E.scan_cleanup_track(plan,t)
 assert(state==0);plan.count=count;plan[1]={1,2,3}
end
function E.cleanup(plan)removed=removed+plan.count;return plan.count end
local function run()while bulkJob do bulkJob.step(bulkJob)end end
""" + s[s.index('local function clean_unused()'):s.index('local function draw_bulk_progress()')] + """
for _,ratio in ipairs({1,1.5,2})do
 for _,width in ipairs({480,760,1024,1920})do
  for _,native in ipairs({false,true})do
   dpi=ratio;headerH=27*dpi;gfx.w=width*dpi;gfx.h=800*dpi;mixerWindow=native
   hits={};loading.remaining=2;draw_header()
   local c=hits.cleanUnused
   assert(c.label=='Clean' and c.navigation)
   for _,mode in ipairs(E.track_views)do
    local b=hits['modelSelect:'..mode];assert(b.x+b.w<=c.x)
   end
   assert(c.x+c.w<hits[native and 'windowControl1' or 'windowControl3'].x)
  end
 end
end
local click=hits.cleanUnused.click
state=1;click();assert(not bulkJob);state=4;click();assert(not bulkJob);state=0;click();run()
count=3;click();run();assert(removed==0 and undos==0)
choice=6;click();run();assert(removed==3 and undos==1)
print('PASS: header sizing, window controls, playback, recording, empty plan, cancel and single undo')
""")
