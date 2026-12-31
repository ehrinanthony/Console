-- Console families. Only managed track FX participate; instruments, user FX,
-- monitoring FX and routing are never replaced.
return function(M,R)
local section='EhrinStageMixer'
local prefix='P_EXT:EhrinStageMixer.'
local function ext(t,k,v)
 local _,s=R.GetSetMediaTrackInfo_String(t,prefix..k,v or '',v~=nil);return s
end
-- Keep project keys stable across display-name changes.
local labels={['80']='1073',API='2448',Avalon='737',Drums='Custom'}
function M.mode_label(mode)return labels[mode] or mode end
function M.mode(project)
 local _,v=R.GetProjExtState(project or 0,section,'console_mode')
 return (v=='Avalon' or v=='Abbey' or v=='ATB' or v=='4000' or v=='80' or v=='Drums' or M.classics[v]) and v or 'Drums'
end
-- A display choice, independent of processing family and channel role.
function M.narrow(t)return ext(t,'narrow')=='1' end
function M.toggle_narrow(source,targets)
 local value=M.narrow(source) and '' or '1'
 for _,t in ipairs(targets)do
  if M.valid(t) then ext(t,'narrow',value) end
 end
end
function M.track_mode(t,project)
 local v=ext(t,'active_mode')
 return (v=='Avalon' or v=='Abbey' or v=='ATB' or v=='4000' or v=='80' or v=='Drums' or M.classics[v]) and v or M.mode(project)
end
-- Preserve the extension's return codes across display order changes.
M.native_views={'4000','80','610','API','A-Range','ISA','Avalon','Drums','Abbey','ATB'}
M.track_views={'Drums','610','Avalon','80','API','4000','A-Range','Abbey','ATB','ISA'}
function M.view(project,t)return t and M.track_mode(t,project) or M.mode(project)end
-- The header follows the project default even when channels have overrides.
function M.mode_bar_view(project)return M.mode(project)end
function M.abbey_find(t)return M.stage_find(t,'Abbey','input')end
function M.response_find(t)return M.stage_find(t,'Avalon','comp')end
local function tubeRole(p)
 return p<5 and 'input' or p<7 and 'filters' or (p<16 or p==32) and 'comp' or p<30 and 'eq' or 'output'
end
function M.response_read(t,p)return M.stage_read(t,'Avalon',tubeRole(p),p)end
function M.response_write(t,p,v)
 if M.view(0,t)~='Avalon' then return end
 M.stage_write(t,'Avalon',tubeRole(p),p,v)
 -- The high pass fit depends on input drive. The optical detector uses
 -- the same mid bands as the EQ when Mids To Sidechain is engaged.
 if p==1 then M.stage_write(t,'Avalon','filters',p,5+v/2)
 elseif p==11 then M.stage_pre(t,'Avalon',v>.5)
 elseif p>=18 and p<=25 or p==28 then M.stage_write(t,'Avalon','comp',p,v)
 elseif p==31 then
  for _,role in ipairs({'input','filters','comp','eq'})do M.stage_write(t,'Avalon',role,p,v)end
 end
end
function M.abbey_peaks(t)
 local fx=M.abbey_find(t)
 local armed=R.GetMediaTrackInfo_Value(t,'I_RECARM')~=0
 -- Unmonitored recording inputs do not pass through the normal FX chain.
 if not (armed and R.GetMediaTrackInfo_Value(t,'I_RECMON')==0)
   and fx>=0 and R.GetMediaTrackInfo_Value(t,'I_FXEN')~=0
   and R.TrackFX_GetEnabled(t,fx) and not R.TrackFX_GetOffline(t,fx) then
  local left=R.TrackFX_GetParam(t,fx,10)
  local right=R.TrackFX_GetParam(t,fx,11)
  return left,right
 end
 local left=R.Track_GetPeakInfo(t,0)
 local right=R.Track_GetPeakInfo(t,1)
 if armed then
  local input=R.GetMediaTrackInfo_Value(t,'I_RECINPUT')
  if input>=0 and input<1024 then return left,left end
 end
 return left,right
end
function M.atb_find(t)return M.stage_find(t,'ATB','input')end
function M.atb_comp_find(t)return M.stage_find(t,'ATB','comp')end
function M.atb_comp_set(t,p,v)
 if M.view(0,t)~='ATB' or not M.is_bus(t) then return end
 if p==nil then R.TrackFX_SetEnabled(t,M.stage_ensure(t,'ATB','comp'),v)
 else M.stage_write(t,'ATB','comp',p,v)end
end
local switch={0,1,0,1}
local band={-15,15,0,.1}
local atbSpec={
 [0]=switch,switch,{0,10,0,.1},{0,60,0,.1},switch,band,switch,
 band,{1000,15000,3300,1,true},band,{100,1500,330,1,true},band,switch,switch
}
-- Parameter values, not button positions. Mic and 8 kHz are both value 1.
M.atb_switch_defaults={input={[0]=1,[1]=1},eq={[4]=1,[6]=1,[12]=0,[13]=0}}
function M.atb_binding(t,index,fx)
 local spec=atbSpec[index]
 if not spec then return end
 local role=index<4 and 'input' or 'eq'
 local initial=M.atb_switch_defaults[role][index] or spec[3]
 return {lo=spec[1],hi=spec[2],default=initial,log=spec[5],
  get=function()
   return M.stage_read(t,'ATB',role,index,initial)
  end,
  set=function(v)
   if M.view(0,t)~='ATB' then return end
   local step=spec[4]
   v=math.max(spec[1],math.min(spec[2],math.floor(v/step+.5)*step))
   M.stage_write(t,'ATB',role,index,v)
  end}
end
-- An Effect track changes faceplates, but its return and EQ belong to Custom.
local function effectTrack(t)return M.is_effect and M.is_effect(t) or false end
local function family(t,i)return M.fx_family(t,i)end
-- Bypass is independent of selection. Custom ownership includes the slot.
local function unused(t,i,mode,keep)
 if mode=='Drums' and M.split_linked(t,i) then return false end
 if effectTrack(t) then keep='Drums' end
 return mode and (mode~=keep or mode=='Drums' and not M.classic_allowed(t,mode,i))
end
function M.scan_cleanup_track(plan,t)
  local project=plan.project
  local keep=M.view(project,t)
  local row={track=t,keep=keep,effect=effectTrack(t)}
  for i=R.TrackFX_GetCount(t)-1,0,-1 do
   local mode=family(t,i)
   if unused(t,i,mode,keep) then
    row[#row+1]={index=i,guid=R.TrackFX_GetFXGUID(t,i),mode=mode}
    plan.count=plan.count+1
   end
  end
  if #row>0 then plan[#plan+1]=row end
end
function M.cleanup_plan(project)
 M.end_frame()
 local plan={project=project,count=0}
 for n=-1,R.CountTracks(project)-1 do
  M.scan_cleanup_track(plan,n==-1 and R.GetMasterTrack(project) or R.GetTrack(project,n))
 end
 return plan
end
function M.cleanup(plan)
 local project=plan.project
 assert(R.EnumProjects(-1,'')==project,'Return to the original project before cleanup.')
 assert(R.GetPlayStateEx(project)&5==0,'Stop playback before cleanup.')
 M.end_frame()
 -- Validate the complete plan after the confirmation dialog, before deleting.
 for _,row in ipairs(plan)do
  local t=row.track
  assert(M.valid(t) and M.view(project,t)==row.keep and effectTrack(t)==row.effect,'Track mode changed. Run Cleanup again.')
  for _,fx in ipairs(row)do
   assert(R.TrackFX_GetFXGUID(t,fx.index)==fx.guid and family(t,fx.index)==fx.mode and unused(t,fx.index,fx.mode,row.keep),
    'FX chain changed. Run Cleanup again.')
  end
 end
 for _,row in ipairs(plan)do
  for _,fx in ipairs(row)do
   assert(R.TrackFX_Delete(row.track,fx.index),'Cleanup interrupted. Use Undo to restore removed effects.')
  end
 end
 M.end_frame()
 return plan.count
end
-- The context menu follows the chain switch alone.
-- Individual insert bypass states survive both directions of the toggle.
function M.plugins_enabled(t)
 return R.GetMediaTrackInfo_Value(t,'I_FXEN')~=0
end
-- A bypassed chain still uses the illuminated hardware, with a red indication.
function M.plugin_lamp(t)
 if R.TrackFX_GetCount(t)==0 then return false end
 return M.plugins_enabled(t) or 'bypass'
end
-- The clicked channel leads a mixed selection. Skip empty chains so
-- inserting a plugin later never inherits a group bypass by accident.
function M.plugin_toggle_targets(source)
 local changes,enable={}
 for _,t in ipairs(M.control_targets(source))do
  if M.valid(t) and R.TrackFX_GetCount(t)>0 then
   local enabled=M.plugins_enabled(t)
   if enable==nil then enable=not enabled end
   if enabled~=enable then changes[#changes+1]=t end
  end
 end
 return changes,enable
end
function M.set_plugins_enabled(t,on)
 R.SetMediaTrackInfo_Value(t,'I_FXEN',on and 1 or 0)
end
local function statekey(guid)return 'mode_bypass_'..guid end
function M.find80(t)return M.stage_find(t,'80','eq')end
M.spec80={
 [0]={0,20,0,'Input Gain'},[1]={-20,20,0,'Output Trim'},
 [2]={-16,16,0,'High Gain'},[3]={0,5,3,'Mid Frequency',true},[4]={-18,18,0,'Mid Gain'},
 [5]={0,3,2,'Low Frequency',true},[6]={-16,16,0,'Low Gain'},[7]={0,4,0,'High Pass',true},
 [8]={0,1,1,'EQ In',true},[9]={0,1,1,'Color In',true},
 [10]={-20,10,0,'Threshold'},[11]={0,20,0,'Make-Up'},[12]={0,4,1,'Ratio',true},
 [13]={0,3,1,'Recovery',true},[14]={0,1,1,'Comp In',true}}
local map80={
 [0]={'input',0},{'eq',9},{'eq',4},{'eq',2},{'eq',3},{'eq',0},{'eq',1},
 {'filters',0},{'eq',6},{'input',1},{'comp',3},{'comp',1},{'comp',2},
 {'comp',4},{'comp',5},{'comp',12}}
function M.read80(t,p)
 local link=map80[p]
 return M.stage_read(t,'80',link[1],link[2],M.spec80[p] and M.spec80[p][3] or 0)
end
function M.write80(t,p,v)
 local spec=assert(M.spec80[p]);v=math.max(spec[1],math.min(spec[2],v));if spec[5]then v=math.floor(v+.5)end
 M.stage_write(t,'80',map80[p][1],map80[p][2],v)
end
local binding=M.control_binding
local abbeySpec={
 [0]={0,1,0,1},{-12,4,0},{0,12,0},{0,2,0,1},{0,100,0,1},{1,6,1,1},{-10,10,0,2},{-10,10,0,2}
}
function M.control_binding(t,key)
 if key~='volume' and key~='pan' and effectTrack(t) and M.view(0,t)~='Drums' then return end
 local atb=tonumber(key:match('^atb_(%d+)$'))
 if atb then
  if M.view(0,t)=='ATB' then return M.atb_binding(t,atb) end
  return
 end
 local index=tonumber(key:match('^abbey_(%d+)$'))
 if index then
  local spec=abbeySpec[index]
  if not spec or t==R.GetMasterTrack(0) or M.view(0,t)~='Abbey' then return end
  return {lo=spec[1],hi=spec[2],default=spec[3],get=function()
   local role=index<3 and 'input' or index<6 and 'comp' or 'eq'
   if index==3 then
    local f=M.stage_find(t,'Abbey',role)
    return f>=0 and R.TrackFX_GetEnabled(t,f) and M.stage_read(t,'Abbey',role,index)+1 or 0
   end
   return M.stage_read(t,'Abbey',role,index,spec[3])
  end,set=function(v)
   local role=index<3 and 'input' or index<6 and 'comp' or 'eq'
   v=math.max(spec[1],math.min(spec[2],v))
   if spec[4] then v=math.floor(v/spec[4]+.5)*spec[4]end
   if index==3 then
    R.TrackFX_SetEnabled(t,M.stage_ensure(t,'Abbey',role),v>0)
    if v==0 then return end
    v=v-1
   end
   M.stage_write(t,'Abbey',role,index,v)
  end}
 end
 local p=tonumber(key:match('^n80_(%d+)$'))
 if M.track_mode(t)=='80' and p and M.spec80[p] and (p<10 or M.is_bus(t)) then
  local s=M.spec80[p];return {get=function()return M.read80(t,p)end,set=function(v)M.write80(t,p,v)end,lo=s[1],hi=s[2]}
 end
 local band=tonumber(key:match('^api560_(%d)$'))
 if band then
  if M.track_mode(t)~='API' or not M.classic_bus(t) then return end
  return {lo=-12,hi=12,get=function()return M.stage_read(t,'API','eq',band)end,
   set=function(v)M.stage_write(t,'API','eq',band,math.max(-12,math.min(12,math.floor(v*10+.5)/10)))end}
 end
 local unit,index=key:match('^classic_(%d)_(%d+)$')
 if unit then
  unit,index=tonumber(unit),tonumber(index);local mode=M.track_mode(t)
  if not M.classics[mode] or (unit==2 and not M.classic_bus(t)) then return end
  if mode=='API' and unit==1 and index<=20 and M.classic_bus(t) then return end
  local spec=M.classic_spec(mode,unit,index)
  local id=M.classics[mode][unit]
  return {lo=spec.lo,hi=spec.hi,get=function()if M.classic_read then return M.classic_read(t,mode,unit,index)end;local fx=M.classic_find(t,id);return fx>=0 and R.TrackFX_GetParam(t,fx,index) or spec.default end,
   set=function(v)M.classic_write(t,mode,unit,index,v)end}
 end
 return binding(t,key)
end
local button=M.control_button
function M.control_button(t,key,enqueue)
 local response=tonumber(key:match('^response_(%d+)$'))
 if response and M.view(0,t)=='Avalon' then
  if M.response_find(t)<0 then return true end
  local desired=M.response_read(t,response)>.5 and 0 or 1
  for _,tr in ipairs(M.control_targets(t))do
   if M.valid(tr) and M.view(0,tr)=='Avalon' and M.response_find(tr)>=0 then
    M.response_write(tr,response,desired)
   end
  end
  return true
 end
 if atbSpec[tonumber(key:match('^atb_(%d+)$'))]==switch or key=='abbey_0' or key=='abbey_3' then
  local source=M.control_binding(t,key)
  if not source then return false end
  local nextValue=(math.floor(source.get()+.5)+1)%(source.hi+1)
  for _,tr in ipairs(M.control_targets(t))do
   local b=M.control_binding(tr,key)
   if b then b.set(nextValue)end
  end
  return true
 end
 local p=tonumber(key:match('^n80toggle_(%d+)$'))
 if not p then return button(t,key,enqueue) end
 local desired=M.read80(t,p)>.5 and 0 or 1
 local targets=M.control_targets(t)
 local function apply(tr)if not effectTrack(tr) and M.track_mode(tr)=='80' and (p~=14 or M.is_bus(tr))then M.write80(tr,p,desired)end end
 if enqueue and #targets>8 then enqueue(targets,apply)else for _,tr in ipairs(targets)do apply(tr)end end
 return true
end
-- Deferred switch transaction with explicit rollback. A snapshot is captured
-- BEFORE insertion so failure/cancel also removes only newly-created managed FX.
function M.mode_begin(target,project,track)
 assert(target=='ATB' or target=='Abbey' or target=='Avalon' or target=='80' or target=='4000' or target=='Drums' or M.classics[target]);project=project or 0
 assert(R.GetPlayStateEx(project)&5==0,'Stop Playback Before Switching Console Modes')
 local job={project=project,target=target,previous=M.mode(project),tracks={},snapshots={},index=1}
 if track then assert(M.valid(track));job.channel=true;job.tracks={track};return job end
 for i=0,R.CountTracks(project)-1 do job.tracks[#job.tracks+1]=R.GetTrack(project,i)end
 job.tracks[#job.tracks+1]=R.GetMasterTrack(project)
 return job
end
function M.remember_modules(t,previous)
 if effectTrack(t) then return end
 -- A legacy UV strip may have a dormant Pink bank. Its temporary bypass
 -- must not replace the stored Pink enable state before the first restage.
 local dormant=-1
 if previous=='4000' and M.model(t)==3 then
  local old=ext(t,'4000_uv_filters')
  if old=='0' or old=='1' then dormant=M.stage_find(t,'4000','filters')end
 end
 for i=0,R.TrackFX_GetCount(t)-1 do
  if i~=dormant and family(t,i)==previous and previous~='Drums' and M.classic_allowed(t,previous,i) then
   ext(t,statekey(R.TrackFX_GetFXGUID(t,i)),R.TrackFX_GetEnabled(t,i) and '1' or '0')
  end
 end
end
function M.mode_step(job)
 M.end_frame()
 local t=job.tracks[job.index];if not t then return true end
 if not M.valid(t)then job.index=job.index+1;return job.index>#job.tracks end
 local ok,chunk=R.GetTrackStateChunk(t,'',false)
 assert(ok,'Could Not Snapshot Track')
 job.snapshots[#job.snapshots+1]={track=t,chunk=chunk}
 local previous=M.view(job.project,t)
 local effect=effectTrack(t)
 -- Existing returns must keep even native FX-window bypass edits. Only an
 -- explicit role change or an old, bus-staged project needs reconciliation.
 if effect and not job.roleChanged and (previous=='Drums' or ext(t,'return_chain')=='1') then
  ext(t,'return_chain','1')
  ext(t,'active_mode',job.target)
  job.index=job.index+1
  return job.index>#job.tracks
 end
 local processing=effect and 'Drums' or job.target
 if not job.roleChanged then M.remember_modules(t,previous)end
 if t~=R.GetMasterTrack(job.project) then
  if processing=='4000' and not job.roleChanged then
   if previous~='4000' or ext(t,'active_mode')=='' then
    ext(t,'4000_model','0')
   elseif ext(t,'4000_model')=='' then
    ext(t,'4000_model',tostring(M.model(t)))
   end
  end
  if processing=='Drums' then M.drum_stage(t,job.roleChanged)
  else M.stage_modules(t,job.target)end
 end
 for i=0,R.TrackFX_GetCount(t)-1 do
  local fam=family(t,i)
  if fam then
   local guid=R.TrackFX_GetFXGUID(t,i)
   local enabled=false
   if fam==processing and M.classic_allowed(t,fam,i) then
    if fam=='Drums' then enabled=M.custom_active(t,i)
    else
     local state=ext(t,statekey(guid))
     enabled=state=='1' or state=='' and R.TrackFX_GetEnabled(t,i)
    end
   end
   if enabled~=R.TrackFX_GetEnabled(t,i) then R.TrackFX_SetEnabled(t,i,enabled) end
  end
 end
 if effect then ext(t,'return_chain','1')
 elseif job.target=='4000' then M.route4000(t)
 elseif job.target=='Drums' then M.custom_route(t)end
 ext(t,'active_mode',job.target)
 job.index=job.index+1
 return job.index>#job.tracks
end
local scan={}
function M.note_control_edit(project,before,after)
 if scan.project==project and scan.count==before then scan.count=after end
end
function M.pending_tracks(project)
 return scan.project==project and #scan.pending or 0
end
function M.sync_classic_tracks(project,paused)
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
   -- Stage only the visible family on each input and bus.
   local mode=M.view(project,t)
   local id=R.GetTrackGUID(t);seen[id]=mode..(effectTrack(t) and 'effect' or mode=='Drums' and M.custom_sub(t) and 'submaster' or M.classic_bus(t) and 'bus' or 'input')
   -- A fader or pan change also bumps the project counter. Only a new
   -- track or a changed family/role is eligible for staging.
   if scan.seen[id]==seen[id] then goto continue end
   local needs
   if effectTrack(t) then
    needs=mode~='Drums' and ext(t,'return_chain')~='1'
   else
    needs=mode=='Drums' and not M.drum_ready(t) or mode~='Drums' and not M.stages_ready(t,mode)
   end
   if needs then
    scan.pending[#scan.pending+1]=t
   end
   ::continue::
  end
  scan.seen=seen;scan.count=count
 end
 -- Discover missing chains even on the first idle-delay frame so the
 -- header can report the queue before a single insert is created.
 if paused then return end
 local t=table.remove(scan.pending)
 if t and M.valid(t) then
  local mode=M.view(project,t)
  local job=M.mode_begin(mode,project,t)
  if R.Undo_BeginBlock2 then R.Undo_BeginBlock2(project)end
  local ok,err=pcall(M.mode_step,job)
  if not ok then M.mode_rollback(job);R.MB(tostring(err),'Console',0)end
  if ok then M.mode_finish(job)end
  if R.Undo_EndBlock2 then R.Undo_EndBlock2(project,'Update Console Processing Stages',-1)end
  -- A queued Ehrin insertion only changes this chain. Do not rediscover
  -- every track for each of the remaining channels in a large session.
  if ok and mode=='Drums' then
   scan.count=R.GetProjectStateChangeCount(project)
   return t,count,scan.count
  end
 end
end
function M.mode_finish(job)
 if not job.channel then R.SetProjExtState(job.project,section,'console_mode',job.target)end
 R.MarkProjectDirty(job.project);M.end_frame()
end
function M.mode_rollback(job)
 M.end_frame()
 for _,s in ipairs(job.snapshots)do if M.valid(s.track)then
  assert(R.SetTrackStateChunk(s.track,s.chunk,false),'Could Not Restore Track')
 end end
 if not job.channel then R.SetProjExtState(job.project,section,'console_mode',job.previous)end
end
end
