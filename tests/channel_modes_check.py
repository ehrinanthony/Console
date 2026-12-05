from pathlib import Path
import runpy
root=Path(__file__).resolve().parents[1]
ctx=runpy.run_path(str(root/'tests/input4000_integration.py'))
lua=ctx['lua'];scripts=ctx['scripts'];lua.globals().dir=scripts.resolve().as_posix()+'/'
lua.execute('''
dofile(dir..'classic_fx.lua')(M,R,dir)
function R.GetPlayStateEx()return 0 end
function R.CountTracks()return #tracks end
function R.GetTrack(_,i)return tracks[i+1]end
function R.GetTrackGUID(t)return tostring(t)end
local state=0
function R.GetProjectStateChangeCount()return state end
function R.MarkProjectDirty()state=state+1 end
function R.IsTrackSelected()return true end
function R.CountSelectedTracks()return #tracks end
function R.GetSelectedTrack(_,i)return tracks[i+1]end
function R.GetMediaTrackInfo_Value()return 1 end
function R.MB(message)error(message)end
local function switch(target,t)
 local job=M.mode_begin(target,0,t)
 while not M.mode_step(job)do end
 M.mode_finish(job);return job
end
local function active(t,target)
 assert(M.track_mode(t)==target)
 for i=0,#t.fx-1 do
  local family=M.fx_family(t,i)
  if family and family~=target then assert(not R.TrackFX_GetEnabled(t,i),family..' still enabled')end
 end
end
channel={fx={},ext={}};bus={fx={},ext={['P_EXT:EhrinStageMixer.role']='bus'}}
master={fx={},ext={}};tracks={channel,bus};mode='4000'
R.TrackFX_AddByName(channel,'Instrument',false,-1)
local instrument=channel.fx[1]
for _,target in ipairs(M.mode_order)do
 local before=#bus.fx
 switch(target,channel)
 assert(mode=='4000' and M.track_mode(bus)=='4000' and #bus.fx==before)
 assert(M.track_mode(master)=='4000')
 active(channel,target);assert(instrument.enabled)
 if M.classics[target] then
  local f=M.classic_find(channel,M.classics[target][1]);assert(f>=0 and R.TrackFX_GetEnabled(channel,f))
  local spec=M.classic_spec(target,1,0);M.classic_write(channel,target,1,0,spec.hi)
  assert(R.TrackFX_GetParam(channel,f,0)==spec.hi)
 end
end
switch('610');switch('ISA',channel);switch('80',bus)
assert(mode=='610');active(channel,'ISA');active(bus,'80');active(master,'610')
-- Background discovery must preserve both overrides under a classic project default.
for i=1,5 do M.sync_classic_tracks(0)end
active(channel,'ISA');active(bus,'80')
-- Switching the already-selected top mode still resets every channel and master.
switch('610');for _,t in ipairs({channel,bus,master})do active(t,'610')end
local f=M.classic_find(channel,'610A-EQ');R.TrackFX_SetEnabled(channel,f,false)
switch('610');assert(not R.TrackFX_GetEnabled(channel,f),'Same-mode reset changed existing bypass')
-- A channel transaction changes only that track and can be cancelled cleanly.
local job=M.mode_begin('A-Range',0,channel);M.mode_step(job);M.mode_rollback(job)
active(channel,'610');active(bus,'610');assert(mode=='610')
assert(M.classic_find(channel,'A-Range-EQ')>=0) -- recalled from earlier, retained
local fxCount=#bus.fx;job=M.mode_begin('ISA',0,bus);M.mode_step(job);M.mode_rollback(job)
assert(#bus.fx==fxCount);active(bus,'610')
-- A partial global reset rolls back a mixed session to each original family.
switch('ISA',channel);switch('80',bus)
job=M.mode_begin('API',0);M.mode_step(job);M.mode_step(job);M.mode_rollback(job)
active(channel,'ISA');active(bus,'80');assert(mode=='610')
-- Group gestures on model-specific controls cannot alter another family.
local otherCount=#bus.fx
local change=M.control_gesture(channel,'classic_1_0');change(2)
assert(#bus.fx==otherCount and M.track_mode(bus)=='80')
-- Native controls still link across families.
assert(#M.control_targets(channel)==2)
switch('4000');for _,t in ipairs({channel,bus,master})do active(t,'4000')end
assert(instrument.enabled)
''')
print('PASS: all six per-channel modes, independent FX and controls, global reset including same mode, sync preservation, cancellation, mixed global rollback, user FX preservation.')
