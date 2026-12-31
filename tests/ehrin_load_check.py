"""Run the real deferred mixer loop against 168 synthetic Ehrin tracks."""
from pathlib import Path
import sys
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tests/python-deps'))
from lupa.lua54 import LuaRuntime
lua=LuaRuntime()
lua.globals().dir=(root/'Package/Scripts/Ehrin Stage Mixer').as_posix()+'/'
lua.execute("""
local visible={}
local boundary,overlaps=nil,0
local signal=.2
local playing=0
local tracks,master,images={}, {id=0},{}
local state,clock,nextFrame,metrics=1,10,nil,{}
for i=1,168 do tracks[i]={id=i,D_VOL=1}end
local function noop()end
local function zero()return 0 end
local function count(key)metrics[key]=(metrics[key] or 0)+1 end
local prefs={gain='1073',filters='Brown',comp='Stressor',eq='550'}
local ids={'gain_80','filters_Brown','comp_Stressor','eq_550'}
local R={GetMasterTrack=function()return master end,GetExtState=function()return '' end,
 GetTrackName=function(t)return true,'Track '..t.id end,GetTrackGUID=function(t)return '#'..t.id..':' end,
 GetProjExtState=function()return true,'' end,GetSetMediaTrackInfo_String=function(t,k)return true,prefs[k:match('custom_(%w+)$')] or '' end,
 GetMousePosition=function()return 0,0 end,my_getViewport=function()return 0,0,1920,1080 end,
 GetResourcePath=function()return dir end,file_exists=function(path)return path==dir..'/UserPlugins/reaper_console_menu64.dll' end,
 GetOS=function()return 'Win64' end,GetTrack=function(_,i)return tracks[i+1]end,CountTracks=function()return #tracks end,
 GetMediaTrackInfo_Value=function(t,k)return k=='B_SHOWINMIXER' and 1 or k=='I_FXEN' and 1 or t[k] or 0 end,
 GetProjectStateChangeCount=function()return state end,GetPlayStateEx=function()return playing end,GetParentTrack=noop,GetTrackNumSends=zero,
 EnumProjects=zero,GetToggleCommandState=zero,GetTrackColor=zero,CountSelectedTracks=zero,IsTrackSelected=function()return false end,
 ValidatePtr2=function()return true end,ValidatePtr=function()return true end,
 TrackFX_GetCount=function(t)return t==master and 0 or 8 end,TrackFX_GetRecCount=function()return 1 end,
 TrackFX_GetNamedConfigParm=function(t,i,k)
  if t==master then return true,'Ehrin Master Meter' end
  if k=='renamed_name' and ids[i+1] then return true,'Console ['..ids[i+1]:match('^(%w+)_')..'] Test' end
  return true,ids[i+1] and 'Ehrin/custom_'..ids[i+1]..'.jsfx' or 'User FX'
 end,
 TrackFX_AddByName=function(t,name,rec,instantiate)assert(instantiate==0);return -1 end,
 TrackFX_GetNumParams=zero,TrackFX_GetFXGUID=function()return 'meter'end,
 TrackFX_GetEnabled=function()return true end,TrackFX_GetOffline=function()return false end,
 TrackFX_GetParam=function(t,i,p)
  if i==2 then return ({0,10,120,0,3,0,0,1,4,0,0})[p+1] or 0 end
  if i==1 then return p==0 and 20 or 20000 end
  return 0
 end,
 Track_GetPeakInfo=function(t)visible[t.id]=true;return signal end,time_precise=function()return clock end,
 SetMediaTrackInfo_Value=function(t,k,v)assert(k~='B_MUTE');t[k]=v;state=state+1 end,
 SetTrackUIMute=function(t,v,flags)assert(flags==3);t.B_MUTE=v;state=state+1 end,
 TrackList_AdjustWindows=noop,TrackList_UpdateAllExternalSurfaces=noop,
 CSurf_OnVolumeChangeEx=function(t,v)t.D_VOL=v;state=state+1 end,
 defer=function(f)nextFrame=f end,MB=function(s)error(s)end,
 SetExtState=noop,get_action_context=noop,atexit=noop,Undo_BeginBlock2=noop,Undo_EndBlock2=noop}
reaper={}
for k,f in pairs(R)do reaper[k]=function(...)count(k);count('total');return f(...)end end
gfx=setmetatable({w=1920,h=1080,mouse_cap=0,mouse_x=110,mouse_y=870,mouse_wheel=0,mouse_hwheel=0,dest=-1,texth=11,
 blit=function(i,scale,angle,sx,sy,sw,sh,x,y,w,h)
  if gfx.dest==-1 and i>=800 and i<864 then
   -- The pinned master intentionally covers the last partial channel.
   if x+w<gfx.w and boundary and x<boundary then overlaps=overlaps+1 end
   boundary=x+w
   count('panels')
  end
 end,
 dock=function()return 0,0,0 end,clienttoscreen=function()return 0,0 end,getchar=zero,
 setimgdim=function(i,w,h)images[i]={w,h}end,getimgdim=function(i)return table.unpack(images[i] or {54,117})end,
 loadimg=function(i)return i end,measurestr=function(s)return #s*6,11 end}, {__index=function()return noop end})
local engine,original=nil,dofile
function dofile(path)
 local mod=original(path)
 if path==dir..'engine.lua' then engine=mod end
 return mod
end
dofile(dir..'Ehrin Stage Mixer.lua')
local function frames(n,step)
 metrics={}
 local start=os.clock()
 for i=1,n do boundary=nil;visible={};clock=clock+1/30;if step then step(i)end;nextFrame()end
 print(n,'frames',string.format('%.2f ms/frame',1000*(os.clock()-start)/n),'calls',metrics.total//n,'track', (metrics.GetTrack or 0)//n,'settings',(metrics.GetSetMediaTrackInfo_String or 0)//n,'metadata',(metrics.TrackFX_GetNamedConfigParm or 0)//n,'params',(metrics.TrackFX_GetParam or 0)//n)
 return metrics
end
local shown
gfx.showmenu=function(menu)shown=menu;return 0 end
for _,item in ipairs({{27,94,'!1073|'},{83,94,'!Brown'},{22,228,'!Stressor'},{34,458,'!550'}})do
 gfx.mouse_x=item[1];gfx.mouse_y=item[2];gfx.mouse_cap=2;shown=nil;frames(1)
 assert(shown and shown:find(item[3],1,true) and shown:match('No Module$'),tostring(shown))
 gfx.mouse_cap=0;frames(1)
end
gfx.mouse_x=110;gfx.mouse_y=870
local idle=frames(30)
gfx.mouse_cap=1;frames(1)
local drag=frames(20,function(i)gfx.mouse_y=870-3*i end)
gfx.mouse_cap=0;frames(1)
gfx.mouse_x=34;gfx.mouse_y=990;gfx.mouse_cap=1
frames(1);gfx.mouse_cap=0
local release=frames(1)
assert(tracks[1].B_MUTE==1)
local scroll=frames(30,function()gfx.mouse_wheel=-120 end)
assert(tracks[1].D_VOL~=1 and not visible[1])
assert(overlaps==0,'Panel copies overwrote neighboring pixels '..overlaps..' times')
for _,sample in ipairs({idle,drag,release,scroll})do
 assert(not sample.GetTrack,'Full session rescan during a local gesture')
end
assert(idle.total<30*1000 and drag.total<20*1100 and scroll.total<30*1200)
assert(idle.TrackFX_GetParam<30*200 and idle.TrackFX_GetNamedConfigParm<30*15)
gfx.mouse_wheel=120*100;frames(1);assert(visible[1])
-- Silent stopped channels must wake on the first input event.
signal=0;gfx.mouse_x=110;gfx.mouse_y=870
frames(6)
local sleeping=frames(30)
assert(sleeping.total<30*350 and (sleeping.panels or 0)<150)
gfx.mouse_cap=1;frames(1)
local before=tracks[1].D_VOL
local quietDrag=frames(20,function(i)gfx.mouse_y=870+2*i end)
assert(before~=tracks[1].D_VOL and quietDrag.panels-20<100 and quietDrag.total<20*400)
print('Silent drag:',quietDrag.panels,'strip copies in 20 frames;',quietDrag.total//20,'calls/frame')
gfx.mouse_cap=0;frames(1)
gfx.mouse_x=34;gfx.mouse_y=990;frames(4)
gfx.mouse_cap=1;frames(1);assert(tracks[1].B_MUTE==0)
gfx.mouse_cap=0;frames(1)
gfx.mouse_y=870;frames(5)
playing=1;local active=frames(3);assert(active.panels>=30)
playing=0;signal=.2;gfx.mouse_y=990;frames(4)
-- A same-size external reorder must invalidate cached order and targets.
tracks[1],tracks[168]=tracks[168],tracks[1];state=state+1
frames(1);assert(visible[168] and not visible[1])
gfx.mouse_cap=1;frames(1);gfx.mouse_cap=0;frames(1)
assert(tracks[1].B_MUTE==1)
table.remove(tracks,1);state=state+1;frames(1)
assert(visible[2] and not visible[168])
gfx.w=3840;gfx.h=2160;frames(1)
assert(images[1][1]<=2048 and images[1][2]<=2048)
local high=frames(10)
assert(high.total<10*1100 and not high.GetTrack)
for _,size in pairs(images)do assert(size[1]<=2048 and size[2]<=2048)end
assert(overlaps==0)
-- Verify the actual frame loop defers insertion, announces it, and resumes.
local status,loaded=nil,0
function gfx.drawstr(s)if s:find('Loading') then status=s end end
local function reset()status=nil end
engine.pending_tracks=function()return math.max(0,2-loaded)end
engine.sync_classic_tracks=function(_,paused)if not paused then loaded=loaded+1 end end
gfx.mouse_wheel=120;frames(1)
assert(status and status:find('Paused') and status:find('2 Tracks Left'))
frames(50,function(i)gfx.mouse_x=100+i end)
assert(loaded==0)
frames(38);assert(loaded==0)
gfx.mouse_hwheel=-120;frames(1);frames(40);assert(loaded==0)
clock=clock+1;frames(1,reset)
assert(loaded==1 and status and status:find('Loading FX') and status:find('1 Track Left'))
frames(1,reset);assert(loaded==2 and status==nil)
print('PASS: 168-track Ehrin frame budget, drag, click, wheel, external reorder/removal and 4K.')
""")

