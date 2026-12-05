-- Console families. Only managed track FX participate; instruments, user FX,
-- monitoring FX and routing are never replaced.
return function(M,R)
local section='EhrinStageMixer'
local prefix='P_EXT:EhrinStageMixer.'
local function ext(t,k,v)
 local _,s=R.GetSetMediaTrackInfo_String(t,prefix..k,v or '',v~=nil);return s
end
function M.mode_label(mode)return mode=='API' and '2448' or mode end
function M.mode(project)
 local _,v=R.GetProjExtState(project or 0,section,'console_mode')
 return (v=='80' or M.classics[v]) and v or '4000'
end
function M.track_mode(t,project)
 local v=ext(t,'active_mode')
 return (v=='4000' or v=='80' or M.classics[v]) and v or M.mode(project)
end
M.mode_order={'4000','80','610','API','A-Range','ISA'}
local function family(t,i)
 local _,id=R.TrackFX_GetNamedConfigParm(t,i,'fx_ident');id=(id or ''):gsub('\\','/')
 local _,name=R.TrackFX_GetNamedConfigParm(t,i,'renamed_name')
 if i==M.input4000_find(t) then return '4000' end
 local classic=M.classic_owner(t,i,id,name);if classic then return classic end
 if id:match('Ehrin/console80_channel%.jsfx$') or id:match('Ehrin/console80_sub%.jsfx$') then return '80' end
 if id:match('Ehrin/channel_dynamics%.jsfx$') or id:match('Ehrin/console_eq%.jsfx$') or id:match('Ehrin/console_filters%.jsfx$') or id:match('Ehrin/sub_master%.jsfx$') then return '4000' end
 if name=='Ehrin Console EQ' or name=='Ehrin Console Filters' then return '4000' end
 for _,key in ipairs({'eq','filters','ssl_eq','ssl_filters'})do
  local guid=ext(t,key);if guid~='' and guid==R.TrackFX_GetFXGUID(t,i)then return '4000' end
 end
end
M.fx_family=family
local function has_enabled_fx(t)
 local count=R.TrackFX_GetCount(t)
 for i=0,count-1 do if R.TrackFX_GetEnabled(t,i) then return true end end
 return count==0
end
function M.plugins_enabled(t)
 return R.GetMediaTrackInfo_Value(t,'I_FXEN')~=0 and has_enabled_fx(t)
end
function M.set_plugins_enabled(t,on)
 -- The chain switch preserves individual bypass settings during a bulk bypass.
 if on and not has_enabled_fx(t) then
  local mode=M.track_mode(t)
  for i=0,R.TrackFX_GetCount(t)-1 do
   local fam=family(t,i)
   local allowed=not fam or fam==mode and M.classic_allowed(t,mode,i)
   if allowed and fam=='80' then
    local _,id=R.TrackFX_GetNamedConfigParm(t,i,'fx_ident')
    if (id or ''):match('console80_')then allowed=i==M.find80(t)end
   end
   if allowed and fam=='4000' then
    local _,id=R.TrackFX_GetNamedConfigParm(t,i,'fx_ident')
    if (id or ''):match('channel_dynamics%.jsfx$') then allowed=not M.is_bus(t)
    elseif (id or ''):match('sub_master%.jsfx$') then allowed=M.is_bus(t) end
   end
   if i==M.input4000_find(t) then allowed=false end -- Saturation is explicitly opt-in.
   if allowed then R.TrackFX_SetEnabled(t,i,true) end
  end
 end
 R.SetMediaTrackInfo_Value(t,'I_FXEN',on and 1 or 0)
end
local function statekey(guid)return 'mode_bypass_'..guid end
function M.find80(t)
 local sub=M.is_bus(t)
 for i=0,R.TrackFX_GetCount(t)-1 do
  local _,id=R.TrackFX_GetNamedConfigParm(t,i,'fx_ident');id=(id or ''):gsub('\\','/')
  if id:match(sub and 'Ehrin/console80_sub%.jsfx$' or 'Ehrin/console80_channel%.jsfx$')then return i end
 end
 return -1
end
local function add80(t)
 local f=M.find80(t);if f>=0 then
  if M.ensure_stages then M.ensure_stages(t,'80',f);f=M.find80(t)end
  return f
 end
 if M.is_sub(t)then ext(t,'role','submaster')end
 local file=M.is_bus(t) and 'console80_sub.jsfx' or 'console80_channel.jsfx'
 f=R.TrackFX_AddByName(t,'JS: Ehrin/'..file,false,-1)
 assert(f>=0,'Could Not Load Console 80 Processor: '..file)
 R.TrackFX_SetEnabled(t,f,false)
 R.TrackFX_SetNamedConfigParm(t,f,'renamed_name',M.is_bus(t) and 'Console 80 Sub-Master' or 'Console 80 EQ')
 if M.ensure_stages then M.ensure_stages(t,'80',f,true);f=M.find80(t)end
 return f
end
M.spec80={
 [0]={0,20,0,'Input Gain'},[1]={-20,20,0,'Output Trim'},
 [2]={-16,16,0,'High Gain'},[3]={0,5,3,'Mid Frequency',true},[4]={-18,18,0,'Mid Gain'},
 [5]={0,3,2,'Low Frequency',true},[6]={-16,16,0,'Low Gain'},[7]={0,4,0,'High Pass',true},
 [8]={0,1,1,'EQ In',true},[9]={0,1,1,'Color In',true},
 [10]={-20,10,0,'Threshold'},[11]={0,20,0,'Make-Up'},[12]={0,4,1,'Ratio',true},
 [13]={0,3,1,'Recovery',true},[14]={0,1,1,'Comp In',true}}
function M.read80(t,p)
 local f=M.find80(t);return f>=0 and R.TrackFX_GetParam(t,f,p) or (M.spec80[p] and M.spec80[p][3] or 0)
end
function M.write80(t,p,v)
 local spec=assert(M.spec80[p]);v=math.max(spec[1],math.min(spec[2],v));if spec[5]then v=math.floor(v+.5)end
 local f=add80(t);R.TrackFX_SetEnabled(t,f,true);R.TrackFX_SetParam(t,f,p,v);R.TrackFX_EndParamEdit(t,f,p)
end
local binding=M.control_binding
function M.control_binding(t,key)
 local p=tonumber(key:match('^n80_(%d+)$'))
 if M.track_mode(t)=='80' and p and M.spec80[p] and (p<10 or M.is_bus(t)) then
  local s=M.spec80[p];return {get=function()return M.read80(t,p)end,set=function(v)M.write80(t,p,v)end,lo=s[1],hi=s[2]}
 end
 local unit,index=key:match('^classic_(%d)_(%d+)$')
 if unit then
  unit,index=tonumber(unit),tonumber(index);local mode=M.track_mode(t)
  if not M.classics[mode] or (unit==2 and not M.classic_bus(t)) then return end
  local spec=M.classic_spec(mode,unit,index)
  local id=M.classics[mode][unit]
  return {lo=spec.lo,hi=spec.hi,get=function()if M.classic_read then return M.classic_read(t,mode,unit,index)end;local fx=M.classic_find(t,id);return fx>=0 and R.TrackFX_GetParam(t,fx,index) or spec.default end,
   set=function(v)M.classic_write(t,mode,unit,index,v)end}
 end
 return binding(t,key)
end
local button=M.control_button
function M.control_button(t,key,enqueue)
 local p=tonumber(key:match('^n80toggle_(%d+)$'))
 if not p then return button(t,key,enqueue) end
 local desired=M.read80(t,p)>.5 and 0 or 1
 local targets=M.control_targets(t)
 local function apply(tr)if M.track_mode(tr)=='80' and (p~=14 or M.is_bus(tr))then M.write80(tr,p,desired)end end
 if enqueue and #targets>8 then enqueue(targets,apply)else for _,tr in ipairs(targets)do apply(tr)end end
 return true
end
-- Deferred switch transaction with explicit rollback. A snapshot is captured
-- BEFORE insertion so failure/cancel also removes only newly-created managed FX.
function M.mode_begin(target,project,track)
 assert(target=='80' or target=='4000' or M.classics[target]);project=project or 0
 assert(R.GetPlayStateEx(project)&5==0,'Stop Playback Before Switching Console Modes')
 local job={project=project,target=target,previous=M.mode(project),tracks={},snapshots={},index=1}
 if track then assert(M.valid(track));job.channel=true;job.tracks={track};return job end
 for i=0,R.CountTracks(project)-1 do job.tracks[#job.tracks+1]=R.GetTrack(project,i)end
 job.tracks[#job.tracks+1]=R.GetMasterTrack(project)
 return job
end
function M.mode_step(job)
 M.end_frame()
 local t=job.tracks[job.index];if not t then return true end
 if not M.valid(t)then job.index=job.index+1;return job.index>#job.tracks end
 local snap={track=t,fx={},states={},slots={},active=ext(t,'active_mode')};job.snapshots[#job.snapshots+1]=snap
 local counts={}
 for i=0,R.TrackFX_GetCount(t)-1 do
  local guid=R.TrackFX_GetFXGUID(t,i);snap.fx[guid]=R.TrackFX_GetEnabled(t,i)
  local fam=family(t,i)
  if fam then
   snap.states[guid]=ext(t,statekey(guid))
   local input=i==M.input4000_find(t)
   if not input then counts[fam]=(counts[fam]or 0)+1 end
   local k=input and 'mode_slot_input4000' or 'mode_slot_'..fam..'_'..counts[fam];snap.slots[k]=ext(t,k)
  end
 end
 local master=t==R.GetMasterTrack(job.project)
 -- Stage the destination first, while the source is still intact.
 if not master then
  if M.classics[job.target] then M.classic_stage(t,job.target)
  elseif job.target=='80' then add80(t)
  else
   if M.find(t,'eq')<0 then M.ensure(t,'eq');local f=M.find_custom(t,'eq');if M.is_bus(t)then R.TrackFX_SetParam(t,f,21,1)end end
   if M.find(t,'filters')<0 then M.ensure(t,'filters')end
   M.input4000_ensure(t)
  end
 end
 counts={}
 for i=0,R.TrackFX_GetCount(t)-1 do
  local fam=family(t,i)
  if fam then
   local input=i==M.input4000_find(t)
   if not input then counts[fam]=(counts[fam]or 0)+1 end
   local slot=input and 'mode_slot_input4000' or 'mode_slot_'..fam..'_'..counts[fam]
   local guid=R.TrackFX_GetFXGUID(t,i)
   if fam~=job.target then
    -- Never overwrite the remembered state of an already inactive family.
    if (snap.active~='' and snap.active==fam) or (snap.active=='' and job.previous==fam) then
     ext(t,statekey(guid),R.TrackFX_GetEnabled(t,i) and '1' or '0')
     ext(t,slot,R.TrackFX_GetEnabled(t,i) and '1' or '0')
    end
    R.TrackFX_SetEnabled(t,i,false)
   else
    local saved=ext(t,statekey(guid))
    if saved=='' then saved=ext(t,slot)end -- duplicated tracks get new FX GUIDs
    local enabled=saved=='' and (snap.fx[guid]==nil and not input or snap.fx[guid]==true) or saved=='1'
    if snap.fx[guid]~=nil and (snap.active==job.target or snap.active=='' and job.previous==job.target)then enabled=snap.fx[guid]end
    -- Existing bypassed destination stays bypassed; source snapshots allow return.
    local _,id=R.TrackFX_GetNamedConfigParm(t,i,'fx_ident')
    if (id or ''):match('channel_dynamics%.jsfx$') and M.is_bus(t) then enabled=false end
    R.TrackFX_SetEnabled(t,i,enabled and M.classic_allowed(t,job.target,i))
   end
  end
 end
 ext(t,'active_mode',job.target)
 job.index=job.index+1
 return job.index>#job.tracks
end
local scan={}
function M.sync_classic_tracks(project)
 local mode=M.mode(project)
 if R.GetPlayStateEx(project)&5~=0 then return end
 if scan.project~=project or scan.mode~=mode then
  scan={project=project,mode=mode,pending={},seen={}}
 end
 local count=R.GetProjectStateChangeCount(project)
 if count~=scan.count then
  local seen={}
  for i=0,R.CountTracks(project)-1 do
   local t=R.GetTrack(project,i)
   local mode=M.track_mode(t,project)
   local id=R.GetTrackGUID(t);seen[id]=mode..(M.classic_bus(t) and 'bus' or 'input')
   local missingStages=M.stages_ready and not M.stages_ready(t,mode)
   local legacyDyn=mode=='4000' and not M.is_bus(t) and M.legacy_dynamics and M.legacy_dynamics(t)>=0
   if scan.seen[id]~=seen[id] and (missingStages or legacyDyn or (M.classics[mode] and
       (ext(t,'active_mode')~=mode or M.classic_find(t,M.classics[mode][1])<0 or
        (M.classic_bus(t) and M.classic_find(t,M.classics[mode][2])<0)))) then
    scan.pending[#scan.pending+1]=t
   end
  end
  scan.seen=seen;scan.count=count
 end
 local t=table.remove(scan.pending)
 if t and M.valid(t) then
  local mode=M.track_mode(t,project)
  if not M.classics[mode] and mode~='80' and mode~='4000' then return end
  local job=M.mode_begin(mode,project,t)
  if R.Undo_BeginBlock2 then R.Undo_BeginBlock2(project)end
  local ok,err=pcall(M.mode_step,job)
  if not ok then M.mode_rollback(job);R.MB(tostring(err),'Console',0)end
  if ok then M.mode_finish(job)end
  if R.Undo_EndBlock2 then R.Undo_EndBlock2(project,'Update Console Processing Stages',-1)end
 end
end
function M.mode_finish(job)
 if not job.channel then R.SetProjExtState(job.project,section,'console_mode',job.target)end
 R.MarkProjectDirty(job.project);M.end_frame()
end
function M.mode_rollback(job)
 M.end_frame()
 for _,s in ipairs(job.snapshots)do if M.valid(s.track)then
  for i=R.TrackFX_GetCount(s.track)-1,0,-1 do
   local guid=R.TrackFX_GetFXGUID(s.track,i)
   if s.fx[guid]==nil and family(s.track,i)then R.TrackFX_Delete(s.track,i)
   elseif s.fx[guid]~=nil then R.TrackFX_SetEnabled(s.track,i,s.fx[guid])end
  end
  for guid,value in pairs(s.states)do ext(s.track,statekey(guid),value)end
  for key,value in pairs(s.slots)do ext(s.track,key,value)end
  ext(s.track,'active_mode',s.active)
 end end
 if not job.channel then R.SetProjExtState(job.project,section,'console_mode',job.previous)end
end
end
