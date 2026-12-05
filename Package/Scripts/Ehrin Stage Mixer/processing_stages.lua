-- Independent input/filter inserts. Discovery is read-only; migration runs only
-- in a stopped mode transaction or an explicit control edit.
return function(M,R)
local prefix='P_EXT:EhrinStageMixer.'
local defs={
 ['80']={name='80',input={[0]=0,[9]=1},filters={[7]=0},eqIn=8,filterIn=1},
 API={name='2448',input={[22]=0,[21]=1,[24]=2},filters={[9]=0},eqIn=20,module=0,filterIn=2},
 ['A-Range']={name='A-Range',input={[16]=0,[15]=1,[18]=2},filters={[8]=0,[9]=1,[10]=2,[11]=3,[12]=4,[13]=5},eqIn=14,filterIn=6},
 ISA={name='ISA',input={[16]=0,[15]=1,[18]=2},filters={[12]=0,[13]=1},eqIn=14}}
local function ext(t,k,v)local _,s=R.GetSetMediaTrackInfo_String(t,prefix..k,v or '',v~=nil);return s end
local function byguid(t,g)
 for i=0,R.TrackFX_GetCount(t)-1 do if R.TrackFX_GetFXGUID(t,i)==g then return i end end
 return -1
end
local function stageid(mode,kind)return defs[mode].name..(kind=='input' and '-Gain' or '-Filters')end
function M.stage_find(t,mode,kind)
 if not defs[mode] then return -1 end
 local id=stageid(mode,kind);local g=ext(t,'stage.'..id)
 for i=0,R.TrackFX_GetCount(t)-1 do
  local _,file=R.TrackFX_GetNamedConfigParm(t,i,'fx_ident')
  local _,name=R.TrackFX_GetNamedConfigParm(t,i,'renamed_name')
  if (file or ''):gsub('\\','/'):match('Ehrin Classics/([^/]+)%.jsfx$')==id and
     ((g~='' and R.TrackFX_GetFXGUID(t,i)==g) or name=='Console / '..id)then return i end
 end
 return -1
end
local owner=M.classic_owner
function M.classic_owner(t,i,id,name)
 for mode in pairs(defs)do
  if i==M.stage_find(t,mode,'input') or i==M.stage_find(t,mode,'filters') then return mode end
 end
 return owner(t,i,id,name)
end
local function location(t,fx,label)
 for p=0,R.TrackFX_GetNumParams(t,fx)-1 do
  local _,name=R.TrackFX_GetParamName(t,fx,p)
  if name and name:find(label,1,true)then return p end
 end
 error('Reinstall Console: Missing '..label)
end
-- Copy existing automation to its new active parameter, with a distinct envelope
-- GUID. The old envelope remains attached to its now-inactive legacy parameter.
function M.copy_stage_envelope(t,source,p,dest,q)
 if not R.GetFXEnvelope then return end
 local e=R.GetFXEnvelope(t,source,p,false);if not e then return end
 local ok,chunk=R.GetEnvelopeStateChunk(e,'',false);assert(ok,'Could Not Read Automation')
 local target=R.GetFXEnvelope(t,dest,q,true);assert(target,'Could Not Create Automation')
 local valid,existing=R.GetEnvelopeStateChunk(target,'',false);assert(valid)
 local first=existing:match('^[^\r\n]+')
 chunk=chunk:gsub('^[^\r\n]+',first,1)
 local g=existing:match('EGUID ([^\r\n]+)')
 if g then chunk=chunk:gsub('EGUID [^\r\n]+','EGUID '..g)end
 assert(R.SetEnvelopeStateChunk(target,chunk,false),'Could Not Copy Automation')
end
local function add(t,mode,kind,index)
 local f=M.stage_find(t,mode,kind);if f>=0 then return f,false end
 local id=stageid(mode,kind)
 f=R.TrackFX_AddByName(t,'JS: Ehrin Classics/'..id..'.jsfx',false,-1000-index)
 assert(f>=0,'Missing Console Effect: '..id)
 R.TrackFX_SetNamedConfigParm(t,f,'renamed_name','Console / '..id)
 ext(t,'stage.'..id,R.TrackFX_GetFXGUID(t,f))
 M.end_frame();return f,true
end
function M.stages_ready(t,mode)
 if not defs[mode] then return true end
 local eq=mode=='80' and M.find80(t) or M.classic_find(t,M.classics[mode][1])
 if eq<0 or M.stage_find(t,mode,'input')<0 or M.stage_find(t,mode,'filters')<0 then return false end
 return R.TrackFX_GetParam(t,eq,location(t,eq,'Input Stage Location'))>.5 and
        R.TrackFX_GetParam(t,eq,location(t,eq,'Filter Stage Location'))>.5
end
function M.ensure_stages(t,mode,eq,newSource)
 local d=defs[mode];if not d or eq<0 then return end
 local eqGuid=R.TrackFX_GetFXGUID(t,eq)
 local enabled=R.TrackFX_GetEnabled(t,eq)
 local remembered=ext(t,'mode_bypass_'..eqGuid)
 if M.track_mode(t)~=mode and remembered~='' then enabled=remembered=='1'end
 if newSource then enabled=true end
 local inputFlag=location(t,eq,'Input Stage Location')
 local filterFlag=location(t,eq,'Filter Stage Location')
 local migrate=R.TrackFX_GetParam(t,eq,inputFlag)<.5 or R.TrackFX_GetParam(t,eq,filterFlag)<.5
 local input,newInput=add(t,mode,'input',0)
 local filter,newFilter=add(t,mode,'filters',input+1)
 eq=byguid(t,eqGuid);input=M.stage_find(t,mode,'input')
 if migrate or newInput or newFilter then
  for kind,map in pairs({input=d.input,filters=d.filters})do
   local dest=M.stage_find(t,mode,kind)
   if migrate or (kind=='input' and newInput) or (kind=='filters' and newFilter) then
    for p,q in pairs(map)do
     R.TrackFX_SetParam(t,dest,q,R.TrackFX_GetParam(t,eq,p))
     M.copy_stage_envelope(t,eq,p,dest,q)
    end
   end
  end
  if d.filterIn then
   R.TrackFX_SetParam(t,filter,d.filterIn,R.TrackFX_GetParam(t,eq,d.eqIn))
   M.copy_stage_envelope(t,eq,d.eqIn,filter,d.filterIn)
  end
  if d.module then
   R.TrackFX_SetParam(t,filter,1,R.TrackFX_GetParam(t,eq,0))
   M.copy_stage_envelope(t,eq,0,filter,1)
  end
  R.TrackFX_SetParam(t,eq,inputFlag,1);R.TrackFX_SetParam(t,eq,filterFlag,1)
  -- A host-bypassed inline EQ must not become audible when its stages split.
  for kind,isNew in pairs({input=newInput,filters=newFilter})do
   if isNew then
    local f=M.stage_find(t,mode,kind)
    R.TrackFX_SetEnabled(t,f,enabled)
    ext(t,'mode_bypass_'..R.TrackFX_GetFXGUID(t,f),enabled and '1' or '0')
   end
  end
  -- Only the initial split changes bus ordering. Subsequent manual moves persist.
  if mode~='80' and M.classic_bus(t) then
   local comp=M.classic_find(t,M.classics[mode][2])
   if comp>=0 and R.TrackFX_CopyToTrack then
    R.TrackFX_CopyToTrack(t,comp,t,M.stage_find(t,mode,'filters')+1,true)
   end
  end
 end
 M.end_frame()
end
local stage=M.classic_stage
function M.classic_stage(t,mode)
 local newSource=M.classic_find(t,M.classics[mode][1])<0
 stage(t,mode)
 if defs[mode]then M.ensure_stages(t,mode,M.classic_find(t,M.classics[mode][1]),newSource)end
end
function M.classic_read(t,mode,unit,p)
 local d=unit==1 and defs[mode]
 if d then
  local kind=d.input[p]~=nil and 'input' or d.filters[p]~=nil and 'filters'
  if kind then local f=M.stage_find(t,mode,kind);if f>=0 then return R.TrackFX_GetParam(t,f,d[kind][p])end end
 end
 local f=M.classic_find(t,M.classics[mode][unit])
 return f>=0 and R.TrackFX_GetParam(t,f,p) or M.classic_spec(mode,unit,p).default
end
local write=M.classic_write
function M.classic_write(t,mode,unit,p,v)
 if M.track_mode(t)~=mode then return end
 local d=unit==1 and defs[mode]
 if not d then return write(t,mode,unit,p,v)end
 M.classic_stage(t,mode)
 local kind=d.input[p]~=nil and 'input' or d.filters[p]~=nil and 'filters'
 if kind then
  local s=M.classic_spec(mode,unit,p);v=math.max(s.lo,math.min(s.hi,s.lo+math.floor((v-s.lo)/s.step+.5)*s.step))
  local f=M.stage_find(t,mode,kind);R.TrackFX_SetParam(t,f,d[kind][p],v)
  R.TrackFX_EndParamEdit(t,f,d[kind][p])
 else
  write(t,mode,unit,p,v)
  if d.module and p==0 then R.TrackFX_SetParam(t,M.stage_find(t,mode,'filters'),1,v)end
 end
end
local read80,write80=M.read80,M.write80
function M.read80(t,p)
 local d=defs['80'];local kind=d.input[p]~=nil and 'input' or d.filters[p]~=nil and 'filters'
 if kind then local f=M.stage_find(t,'80',kind);if f>=0 then return R.TrackFX_GetParam(t,f,d[kind][p])end end
 return read80(t,p)
end
function M.write80(t,p,v)
 local d=defs['80'];local kind=d.input[p]~=nil and 'input' or d.filters[p]~=nil and 'filters'
 if kind then
  local f=M.find80(t)
  if f<0 then write80(t,p,v);f=M.find80(t)end
  M.ensure_stages(t,'80',f)
  local s=M.spec80[p];v=math.max(s[1],math.min(s[2],v));if s[5]then v=math.floor(v+.5)end
  f=M.stage_find(t,'80',kind);R.TrackFX_SetParam(t,f,d[kind][p],v);R.TrackFX_SetEnabled(t,f,true)
  R.TrackFX_EndParamEdit(t,f,d[kind][p])
 else write80(t,p,v)end
end
-- Whole-track snapshots cover inserted stages, transferred envelopes and legacy
-- dynamics removal if a mode change fails or is cancelled.
local step,rollback=M.mode_step,M.mode_rollback
function M.mode_step(job)
 local t=job.tracks[job.index]
 if t and M.valid(t) and R.GetTrackStateChunk then
  job.stageSnapshots=job.stageSnapshots or {}
  local ok,chunk=R.GetTrackStateChunk(t,'',false);assert(ok,'Could Not Snapshot Track')
  job.stageSnapshots[#job.stageSnapshots+1]={track=t,chunk=chunk}
 end
 if t and job.target=='4000' and not M.is_bus(t) and t~=R.GetMasterTrack(job.project) and M.channel_upgrade then M.channel_upgrade(t)end
 return step(job)
end
function M.mode_rollback(job)
 rollback(job)
 for _,s in ipairs(job.stageSnapshots or {})do
  if M.valid(s.track)then assert(R.SetTrackStateChunk(s.track,s.chunk,false),'Could Not Restore Track')end
 end
 M.end_frame()
end
end
