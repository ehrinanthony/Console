"""Count host metadata requests, not wall time. Exercise the production Lua backend."""
from pathlib import Path
import sys
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tests/python-deps'))
from lupa.lua54 import LuaRuntime
lua=LuaRuntime()
lua.globals().dir=(root/'Package/Scripts/Ehrin Stage Mixer').as_posix()+'/'
lua.execute("""
local R,master,tracks={}, {}, {}
reaper=R
local active,state,metadata,paramNames,params,settings
function R.GetMasterTrack()return master end
function R.GetTrackGUID(t)return tostring(t)end
function R.GetTrackName()return true,'Track' end
function R.ValidatePtr2()return true end
function R.GetTrack(_,i)return tracks[i+1]end
function R.CountTracks()return #tracks end
function R.GetPlayStateEx()return 0 end
function R.GetProjectStateChangeCount()return state end
function R.GetProjExtState(_,_,k)return true,k=='console_mode' and active or '' end
function R.GetSetMediaTrackInfo_String(t,k,_,write)
 assert(not write);settings=settings+1
 local prefs={gain='1073',filters='Brown',comp='Stressor',eq='550'}
 if #t>1 and prefs[k:match('custom_(%w+)$')] then return true,prefs[k:match('custom_(%w+)$')]end
 if k:match('custom_comp$') and t.saved then return true,'Stressor' end
 return true,k:match('active_mode$') and active or ''
end
function R.TrackFX_GetCount(t)return #t end
function R.TrackFX_GetNamedConfigParm(t,i,k)
 metadata=metadata+1
 local item=t[i+1]
 return true,k=='fx_ident' and item[1] or item[2] or ''
end
function R.TrackFX_GetNumParams()return 64 end
function R.TrackFX_GetParamName(t,f,p)
 paramNames=paramNames+1
 return true,p==63 and 'Input Stage Location' or p==62 and 'Filter Stage Location' or 'Param'
end
function R.TrackFX_GetParam(t,i,p)params=params+1;return p>=62 and 1 or i end
function R.TrackFX_GetEnabled()return true end
local M=dofile(dir..'engine.lua')
local function reset()metadata,paramNames,params,settings=0,0,0,0 end
local function sample(t)
 if active=='4000' then
  M.input4000_read(t);M.input4000_enabled(t)
  for p=0,12 do M.dyn_read(t,p)end
  for b=0,3 do for p=0,2 do M.read(t,'eq',b,p,0)end end
 elseif active=='Drums' then
  local f=M.drum_fx(t)
  for p=0,8 do R.TrackFX_GetParam(t,f.comp,p)end
 elseif active=='80' then
  for i=1,2 do for p=0,9 do M.read80(t,p)end end
 else
  for p=0,24 do M.classic_read(t,active,1,p)end
 end
end
for _,mode in ipairs({'4000','80','API','Drums'})do
 active=mode;state=1;reset()
 for i=1,48 do
  local t={}
  for n=1,4 do t[n]={'User FX'}end
  if mode=='Drums' then
   for _,id in ipairs({'gain_80','filters_Brown','comp_Stressor','eq_550'})do
    t[#t+1]={'Ehrin/custom_'..id..'.jsfx','Console ['..id:match('^(%w+)_')..'] Test'}
   end
  else
   local plan=M.module_chain(t,mode)
   for _,role in ipairs(plan)do t[#t+1]={'Ehrin/'..plan[role]..'.jsfx','Console / '..mode..' / '..role..' / Test'}end
  end
  tracks[i]=t
 end
 M.sync_classic_tracks(0)
 reset();state=2;M.sync_classic_tracks(0)
 local scans=metadata+paramNames
 reset();M.begin_frame()
 for i=1,12 do sample(tracks[i])end
 M.end_frame()
 print(M.mode_label(mode),'sync metadata',scans,'display metadata',metadata,'parameter reads',params)
 assert(scans==0,'Unchanged mode/role caused an FX rescan')
 assert(metadata<=({['4000']=168,['80']=120,API=168,Drums=144})[mode],'Repeated display chain scans')
 -- Each visible 4000 strip also reads the Jensen input's internal In switch.
 assert(params==({['4000']=12*(1+1+11+12),['80']=120,API=300,Drums=108})[mode],'Expected a single read per displayed control')
 local t=tracks[1]
 if mode=='80' then
  local prior=params
  M.begin_frame();M.read80(t,0);M.read80(t,0);M.end_frame()
  M.begin_frame();M.read80(t,0);M.end_frame()
  M.read80(t,0);M.read80(t,0)
  assert(params==prior+4,'Control cache must expire before edits or next frame')
 end
 local function index()
  if mode=='4000' then return M.find(t,'eq')end
  if mode=='80' then return M.find80(t)end
  if mode=='API' then return M.classic_find(t,'2448-EQ')end
  return M.drum_fx(t).eq
 end
 M.begin_frame();assert(index()==#t-1);M.end_frame()
 table.insert(t,1,table.remove(t))
 M.begin_frame();assert(index()==0,'Stale FX index after reorder');M.end_frame()
 table.remove(t,1)
 assert((index() or -1)==-1,'Stale index outside display')
 if mode=='Drums' then
  local newTrack={{'User FX'}}
  tracks[49]=newTrack;state=3
  local queued=false
  M.mode_step=function(job)queued=job.tracks[1]==newTrack;return true end
  R.MarkProjectDirty=function()end
  M.sync_classic_tracks(0,true)
  assert(not queued and M.pending_tracks(0)==0,'Empty Custom strips need no staging')
  newTrack={{'User FX'},saved=true};tracks[49]=newTrack;state=4
  for i=1,20 do M.sync_classic_tracks(0,true);assert(not queued and M.pending_tracks(0)==1)end
  M.sync_classic_tracks(0,false);assert(queued and M.pending_tracks(0)==0,'New tracks must still be staged')
 end
end
""")
