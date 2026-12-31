"""Integration test for switch, deferred cleanup, and opening a changed chain."""
from pathlib import Path
import runpy
ctx=runpy.run_path(str(Path(__file__).with_name('channel_modes_check.py')))
lua=ctx['lua']
s=(ctx['scripts']/'Ehrin Stage Mixer.lua').read_text(encoding='utf8')
lua.execute("""
local project,E,bulkJob,pendingPlugins=0,M
local clock,playing,choice,opened,depth,undos=0,0,6,0,0,0
local function operation()end
gfx={mouse_cap=1}
function R.EnumProjects()return project end
function R.ValidatePtr()return true end
function R.GetPlayStateEx()return playing end
function R.time_precise()clock=clock+0.01;return clock end
function R.TrackFX_Delete(t,i)assert(depth==1);table.remove(t.fx,i+1);return true end
function R.Undo_BeginBlock2()assert(depth==0);depth=1 end
function R.Undo_EndBlock2()assert(depth==1);depth=0;undos=undos+1 end
function R.TrackFX_Show(t,i,how)
 assert(depth==0 and gfx.mouse_cap==0 and t==channel and i==0 and how==1)
 opened=opened+1
end
local warning
function R.MB(message,title,flags)
 if flags==4 then return choice end
 warning=message
end
local function switch(t,target)
 local j=M.mode_begin(target,0,t)
 while not M.mode_step(j)do end
 M.mode_finish(j)
end
local function manual(t)return R.TrackFX_AddByName(t,'User plugin',false,-1)end
for i=3,32 do tracks[i]={fx={},ext={}} end
for _,t in ipairs(tracks)do
 manual(t);switch(t,'Abbey');switch(t,'4000')
end
local function pump()
 process_bulk()
 assert(depth==0)
end
""".replace('local function pump()', 'local process_bulk;local function pump()') +
s[s.index('local function cancel_bulk()'):s.index('local editor=nil')].replace('local function process_bulk()', 'function process_bulk()') +
s[s.index('local function clean_unused()'):s.index('local function toggle_window()')] +
s[s.index('local function open_pending_plugins()'):s.index('local function frame()')] + """
local function confirm()
 clean_unused()
 for i=1,40 do
  pump()
  if not bulkJob or bulkJob.phase=='Cleaning' then return end
 end
 error('cleanup scan stalled')
end
clean_unused();pump();assert(bulkJob.completed==0)
gfx.mouse_cap=0;pump();assert(bulkJob.completed==1)
cancel_bulk();assert(undos==0)
choice=7;confirm();assert(not bulkJob and undos==0)
choice=6;confirm();playing=1;pump();assert(undos==0);playing=0
pump();assert(undos==1 and bulkJob.completed==1)
cancel_bulk();assert(not bulkJob and #channel.fx==5 and #bus.fx==9)
confirm()
local row=bulkJob.plan[1]
local fx=row.track.fx[row[1].index+1]
local saved=fx.guid;fx.guid='different'
pump();assert(not bulkJob and warning:find('FX chain changed') and #bus.fx==9)
fx.guid=saved
confirm();R.MarkProjectDirty();pump()
assert(not bulkJob and warning:find('Project changed') and #bus.fx==9)
confirm()
for i=1,31 do assert(bulkJob);pump() end
assert(not bulkJob and E.cleanup_plan(0).count==0)
for _,t in ipairs(tracks)do
 assert(#t.fx==5 and t.fx[1].fx_ident=='User plugin' and M.stages_ready(t,'4000'))
end
pendingPlugins={track=channel,project=project,guid='stale'}
assert(not open_pending_plugins() and not pendingPlugins)
pendingPlugins={track=channel,project=project,guid=R.GetTrackGUID(channel)}
gfx.mouse_cap=1;assert(not open_pending_plugins() and opened==0)
gfx.mouse_cap=0;assert(open_pending_plugins() and opened==1)
assert(not open_pending_plugins() and opened==1)
print('PASS: 32 tracks to 4000, deferred scans and removals, cancellation, transport, stale FX, Undo boundaries and Plugins release')
""")
