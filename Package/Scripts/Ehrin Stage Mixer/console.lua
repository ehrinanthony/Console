-- Console processing and migration. No project changes during discovery/read.
return function(M,R)
local old={};for _,k in ipairs({'find','ensure','enabled','toggle','bell','toggle_bell','read','write'}) do old[k]=M[k] end
local prefix='P_EXT:EhrinStageMixer.'
local frameCache=nil
function M.begin_frame()frameCache={fx={},sub={},model={}}end
function M.end_frame()frameCache=nil end
local function ext(t,key,value)
 local _,v=R.GetSetMediaTrackInfo_String(t,prefix..key,value or '',value~=nil);return v
end
function M.is_sub(t)
 if frameCache and frameCache.sub[t]~=nil then return frameCache.sub[t]end
 local role=ext(t,'role')
 local named=M.name(t)=='Sub-Master'
 local value=t~=R.GetMasterTrack(0) and (role=='submaster' or
  (named and (role~='normal' or (M.classics and M.classics[M.track_mode(t)]~=nil))))
 if frameCache then frameCache.sub[t]=value end
 return value
end
-- Bus processing is independent of the fixed Sub-Master bank.
function M.is_bus(t)
 return M.is_sub(t) or (t~=R.GetMasterTrack(0) and ext(t,'role')=='bus')
end
function M.set_bus(t,on)
 assert(M.valid(t) and t~=R.GetMasterTrack(0),'Choose A Track')
 if M.classics and M.classics[M.track_mode(t)] and M.is_sub(t)then return end
 local was=M.is_bus(t)
 if on==was then return end
 local active=M.mode and M.track_mode(t)
 if on and M.classics and M.classics[active] then
  -- Stage the EQ before the role change; if the compressor is missing restore the role.
  local oldRole=ext(t,'role')
  ext(t,'role','bus')
  if frameCache then frameCache.sub[t]=nil end
  local ok,err=pcall(M.classic_stage,t,active)
  if not ok then ext(t,'role',oldRole);if frameCache then frameCache.sub[t]=nil end;error(err)end
 end
 ext(t,'role',on and (M.name(t)=='Sub-Master' and 'submaster' or 'bus') or 'normal')
 if frameCache then frameCache.fx[t]=nil;frameCache.model[t]=nil;frameCache.sub[t]=nil end
 if M.classics and M.classics[active] then
  local fx=M.classic_find(t,M.classics[active][2])
  if fx>=0 then
   local key='role_bypass_'..R.TrackFX_GetFXGUID(t,fx)
   if not on then ext(t,key,R.TrackFX_GetEnabled(t,fx) and '1' or '0')end
   R.TrackFX_SetEnabled(t,fx,on and M.classic_bus(t) and ext(t,key)~='0')
  end
 end
 -- Keep settings and automation, but bypass the inactive type of processor.
 for i=0,R.TrackFX_GetCount(t)-1 do
  local _,id=R.TrackFX_GetNamedConfigParm(t,i,'fx_ident');id=(id or ''):gsub('\\','/')
  local bus=id:match('Ehrin/sub_master%.jsfx$') or id:match('Ehrin/console80_sub%.jsfx$')
  local channel=id:match('Ehrin/channel_dynamics%.jsfx$') or id:match('Ehrin/console_eq%.jsfx$') or id:match('Ehrin/console80_channel%.jsfx$')
  if bus or channel then
   local key='bus_enabled_'..R.TrackFX_GetFXGUID(t,i)
   if (bus~=nil)~=on then
    ext(t,key,R.TrackFX_GetEnabled(t,i) and '1' or '0')
    R.TrackFX_SetEnabled(t,i,false)
   else
    local saved=ext(t,key)
    local active80=M.mode and M.track_mode(t)=='80'
    local is80=id:match('Ehrin/console80_')~=nil
    if saved~='' and not (M.classics and M.classics[active]) and active80==is80 then R.TrackFX_SetEnabled(t,i,saved=='1') end
   end
  end
 end
end
function M.make_bus(t)M.set_bus(t,true)end
function M.toggle_bus(t)M.set_bus(t,not M.is_bus(t))end
local function find_custom(t,kind)
 if not M.valid(t) then return -1 end
 if frameCache and frameCache.fx[t] and frameCache.fx[t][kind]~=nil then return frameCache.fx[t][kind]end
 local function found(value)
  if frameCache then frameCache.fx[t]=frameCache.fx[t] or {};frameCache.fx[t][kind]=value end
  return value
 end
 local name=kind=='filters' and 'Ehrin SSL Filters' or (M.is_bus(t) and 'Ehrin Sub Master' or 'Ehrin SSL EQ')
 local guid=ext(t,'ssl_'..kind)
 for i=0,R.TrackFX_GetCount(t)-1 do
  local _,n=R.TrackFX_GetNamedConfigParm(t,i,'renamed_name')
  if (guid~='' and R.TrackFX_GetFXGUID(t,i)==guid) or n==name then
   -- Renaming an ordinary channel must not bind compressor controls to its EQ.
   local compatible=true
   if kind=='eq' then
    local _,ident=R.TrackFX_GetNamedConfigParm(t,i,'fx_ident')
    compatible=(ident:gsub('\\','/'):match('sub_master%.jsfx$')~=nil)==M.is_bus(t)
   end
   if compatible then return found(i)end
  end
 end
 return found(-1)
end
M.find_custom=find_custom
-- Managed Jensen input stage: lazy discovery, host bypass, first-slot insertion.
local inputName='Ehrin 4000 Jensen Input'
function M.input4000_find(t)
 if not M.valid(t) then return -1 end
 local guid=ext(t,'input4000')
 for i=0,R.TrackFX_GetCount(t)-1 do
  local _,id=R.TrackFX_GetNamedConfigParm(t,i,'fx_ident')
  local _,name=R.TrackFX_GetNamedConfigParm(t,i,'renamed_name')
  if (id or ''):gsub('\\','/'):match('Ehrin Classics/4000%-Jensen%-Input%.jsfx$') and
     ((guid~='' and R.TrackFX_GetFXGUID(t,i)==guid) or name==inputName) then return i end
 end
 return -1
end
function M.input4000_ensure(t)
 local fx=M.input4000_find(t);if fx>=0 then return fx end
 assert(M.valid(t) and t~=R.GetMasterTrack(0),'Choose A Channel Or Bus')
 fx=R.TrackFX_AddByName(t,'JS: Ehrin Classics/4000-Jensen-Input.jsfx',false,-1000)
 assert(fx>=0,'Install The 4000 Jensen Input Effect')
 R.TrackFX_SetNamedConfigParm(t,fx,'renamed_name',inputName)
 ext(t,'input4000',R.TrackFX_GetFXGUID(t,fx))
 R.TrackFX_SetEnabled(t,fx,false)
 if frameCache then frameCache.fx[t]=nil end
 return fx
end
function M.input4000_read(t)
 local fx=M.input4000_find(t);return fx>=0 and R.TrackFX_GetParam(t,fx,0) or 0
end
function M.input4000_enabled(t)
 local fx=M.input4000_find(t);return fx>=0 and R.TrackFX_GetEnabled(t,fx)
end
function M.input4000_write(t,v)
 if M.track_mode(t)~='4000' or not M.valid(t) or t==R.GetMasterTrack(0) then return end
 local fx=M.input4000_ensure(t)
 R.TrackFX_SetParam(t,fx,0,math.max(0,math.min(36,v)))
 R.TrackFX_EndParamEdit(t,fx,0)
end
function M.input4000_enable(t,on)
 if M.track_mode(t)~='4000' or not M.valid(t) or t==R.GetMasterTrack(0) then return end
 local fx=M.input4000_find(t)
 if fx<0 and not on then return end
 fx=M.input4000_ensure(t);R.TrackFX_SetEnabled(t,fx,on)
end
function M.legacy_dynamics(t)
 for i=0,R.TrackFX_GetCount(t)-1 do
  local _,id=R.TrackFX_GetNamedConfigParm(t,i,'fx_ident')
  if (id or ''):gsub('\\','/'):match('Ehrin/channel_dynamics%.jsfx$') then return i end
 end
 return -1
end
function M.dynamics_fx(t)return find_custom(t,'eq')end
M.dyn_specs={
 [0]={0,1,0}, {1,20.1,1,true}, {-20,10,0}, {.1,4,.4,true}, {0,1,0},
 {-30,10,-20}, {0,40,0}, {.1,4,.4,true}, {0,1,0}, {0,1,0},
 [12]={0,1,0}
}
function M.channel_upgrade(t)
 if M.is_bus(t) or t==R.GetMasterTrack(0) then return end
 local legacy=M.legacy_dynamics(t);if legacy<0 then return end
 local oldGuid=R.TrackFX_GetFXGUID(t,legacy)
 local values={};for p=0,9 do values[p]=R.TrackFX_GetParam(t,legacy,p)end
 local active=R.TrackFX_GetEnabled(t,legacy)
 local remembered=ext(t,'mode_bypass_'..oldGuid)
 if M.track_mode(t)~='4000' and remembered~='' then active=remembered=='1' end
 local eq=find_custom(t,'eq')
 if eq<0 then M.set_model(t,M.model(t));eq=find_custom(t,'eq')end
 local eqGuid=R.TrackFX_GetFXGUID(t,eq)
 local eqActive=R.TrackFX_GetEnabled(t,eq)
 local eqRemembered=ext(t,'mode_bypass_'..eqGuid)
 if M.track_mode(t)~='4000' and eqRemembered~='' then eqActive=eqRemembered=='1' end
 for i=0,R.TrackFX_GetCount(t)-1 do if R.TrackFX_GetFXGUID(t,i)==oldGuid then legacy=i end end
 for p=0,9 do
  R.TrackFX_SetParam(t,eq,24+p,values[p])
  if M.copy_stage_envelope then M.copy_stage_envelope(t,legacy,p,eq,24+p)end
 end
 if not active then R.TrackFX_SetParam(t,eq,24,0)end
 if not eqActive then R.TrackFX_SetParam(t,eq,15,0)end
 R.TrackFX_SetParam(t,eq,36,eq<legacy and 1 or 0)
 R.TrackFX_SetEnabled(t,eq,active or eqActive)
 ext(t,'mode_bypass_'..eqGuid,(active or eqActive) and '1' or '0')
 R.TrackFX_Delete(t,legacy);M.end_frame()
end
function M.dyn_read(t,p)
 local legacy=M.legacy_dynamics(t)
 local fx=legacy>=0 and legacy or M.dynamics_fx(t)
 if fx<0 or legacy>=0 and p==12 then return M.dyn_specs[p] and M.dyn_specs[p][3] or 0 end
 if (p==0 or p==10 or p==11) and not R.TrackFX_GetEnabled(t,fx) then return 0 end
 return R.TrackFX_GetParam(t,fx,legacy>=0 and p or 24+p)
end
function M.dyn_write(t,p,v)
 if not M.valid(t) or M.is_bus(t) or t==R.GetMasterTrack(0) or M.track_mode(t)~='4000' then return end
 M.channel_upgrade(t)
 local fx=M.dynamics_fx(t)
 if fx<0 then M.set_model(t,M.model(t));fx=M.dynamics_fx(t)end
 R.TrackFX_SetParam(t,fx,24+p,v)
 if p==0 and v==1 then R.TrackFX_SetEnabled(t,fx,true)end
 R.TrackFX_EndParamEdit(t,fx,24+p)
end
-- Internal FIR oversampling preserves the audible band. Existing host choices
-- remain untouched unless the user explicitly selects recommended quality.
local function quality_set(t,kind,fx)
 local parameter=kind=='filters' and 3 or 23
 local valid,name=R.TrackFX_GetParamName(t,fx,parameter,'')
 if not valid or name~='Processing Quality' then return false end
 R.TrackFX_SetParam(t,fx,parameter,0)
 local ok=R.TrackFX_SetNamedConfigParm(t,fx,'instance_oversample_shift','0')
 local read,value=R.TrackFX_GetNamedConfigParm(t,fx,'instance_oversample_shift')
 return ok and read and tonumber(value)==0 and R.TrackFX_GetParam(t,fx,parameter)==0
end
function M.quality_plan(force)
 local plan={}
 if not force then return plan end -- No project mutations during discovery/open.
 for i=-1,R.CountTracks(0)-1 do
  local t=i<0 and R.GetMasterTrack(0) or R.GetTrack(0,i)
  for _,kind in ipairs({'eq','filters'}) do
   local fx=find_custom(t,kind)
   if fx>=0 then
    local ok,value=R.TrackFX_GetNamedConfigParm(t,fx,'instance_oversample_shift')
    local current=ok and tonumber(value)
    local parameter=kind=='filters' and 3 or 23
    local valid,name=R.TrackFX_GetParamName(t,fx,parameter,'')
    if valid and name=='Processing Quality' and (current~=0 or R.TrackFX_GetParam(t,fx,parameter)~=0) then
     plan[#plan+1]={track=t,kind=kind,fx=fx}
    end
   end
  end
 end
 return plan
end
function M.upgrade_quality(force)
 local plan=M.quality_plan(force);if #plan==0 then return 0 end
 R.Undo_BeginBlock2(0)
 local count=0
 for _,p in ipairs(plan) do if quality_set(p.track,p.kind,p.fx) then count=count+1 end end
 R.Undo_EndBlock2(0,'Set SSL Processing Quality',-1)
 return count
end
function M.model(t)
 if frameCache and frameCache.model[t]~=nil then return frameCache.model[t]end
 local value
 if M.is_bus(t)then value=2 else
  local fx=find_custom(t,'eq');value=fx>=0 and math.floor(R.TrackFX_GetParam(t,fx,12)+.5) or tonumber(ext(t,'model')) or 0
 end
 if frameCache then frameCache.model[t]=value end
 return value
end
function M.range(t,band)
 local m=M.model(t)
 if band==0 or band==3 then return m==2 and (band==0 and 18 or 20) or (m==1 and M.bell(t,band)) and 18 or 15 end
 return m==0 and 15 or m==1 and 18 or 22
end
function M.qmax(t) return M.model(t)==1 and 4.5 or 2.5 end
local function create(t,kind,bypass)
 local fx=find_custom(t,kind);if fx>=0 then return fx end
 local file=kind=='filters' and 'console_filters.jsfx' or (M.is_bus(t) and 'sub_master.jsfx' or 'console_eq.jsfx')
 fx=R.TrackFX_AddByName(t,'JS: Ehrin/'..file,false,kind=='filters' and (M.input4000_find(t)==0 and -1001 or -1000) or -1)
 assert(fx>=0,'Install the Ehrin console JSFX effects before using these controls.')
 R.TrackFX_SetNamedConfigParm(t,fx,'renamed_name',kind=='filters' and 'Ehrin SSL Filters' or (M.is_bus(t) and 'Ehrin Sub Master' or 'Ehrin SSL EQ'))
 ext(t,'ssl_'..kind,R.TrackFX_GetFXGUID(t,fx))
 R.TrackFX_SetParam(t,fx,kind=='filters' and 2 or 12,M.is_bus(t) and 2 or (tonumber(ext(t,'model')) or 0))
 if kind=='eq' and M.is_bus(t) then
  R.TrackFX_SetParam(t,fx,15,bypass and 0 or 1);R.TrackFX_SetParam(t,fx,21,0)
 end
 R.TrackFX_SetEnabled(t,fx,not bypass)
 quality_set(t,kind,fx)
 return fx
end
function M.find(t,kind)
 local f=find_custom(t,kind);return f>=0 and f or old.find(t,kind)
end
function M.ensure(t,kind)
 if kind=='eq' and M.is_bus(t) then local f=find_custom(t,kind);return f>=0 and f or M.convert_sub(t) end
 local fx=M.find(t,kind);return fx>=0 and fx or create(t,kind,false)
end
function M.enabled(t,kind)
 local f=find_custom(t,kind)
 if f<0 then return not (kind=='eq' and M.is_bus(t)) and old.enabled(t,kind) end
 return R.TrackFX_GetEnabled(t,f) and (kind~='eq' or R.TrackFX_GetParam(t,f,15)>.5)
end
function M.toggle(t,kind)
 if M.find(t,kind)<0 and not (kind=='eq' and M.is_bus(t)) then M.ensure(t,kind);return end
 local f=M.ensure(t,kind)
 if find_custom(t,kind)<0 then return old.toggle(t,kind) end
 if kind=='eq' then
  local active=M.enabled(t,kind);R.TrackFX_SetEnabled(t,f,true);R.TrackFX_SetParam(t,f,15,active and 0 or 1)
 else R.TrackFX_SetEnabled(t,f,not R.TrackFX_GetEnabled(t,f)) end
end
function M.read(t,kind,b,p,default)
 local f=find_custom(t,kind);if f<0 then if kind=='eq' and M.is_bus(t) then return default end;return old.read(t,kind,b,p,default) end
 if kind=='filters' then return R.TrackFX_GetParam(t,f,b) end
 local v=R.TrackFX_GetParam(t,f,b*3+p)
 if p==1 then return v*M.range(t,b) elseif p==2 then return .5*(M.qmax(t)/.5)^v end
 return v
end
function M.write(t,kind,b,p,v)
 local f=M.ensure(t,kind)
 if find_custom(t,kind)<0 then return old.write(t,kind,b,p,v) end
 local param=kind=='filters' and b or b*3+p
 if kind=='eq' then
  if p==1 then v=v/M.range(t,b) elseif p==2 then v=math.log(v/.5)/math.log(M.qmax(t)/.5) end
 end
 R.TrackFX_SetParam(t,f,param,v);R.TrackFX_EndParamEdit(t,f,param)
end
function M.bell(t,b)
 local f=find_custom(t,'eq');if f<0 then return not M.is_bus(t) and old.bell(t,b) end
 return R.TrackFX_GetParam(t,f,b==0 and 13 or 14)>.5
end
function M.toggle_bell(t,b)
 local f=M.ensure(t,'eq');if find_custom(t,'eq')<0 then return old.toggle_bell(t,b) end
 local p=b==0 and 13 or 14;R.TrackFX_SetParam(t,f,p,M.bell(t,b) and 0 or 1);R.TrackFX_EndParamEdit(t,f,p)
end
function M.set_model(t,model)
 assert(not M.is_bus(t),'Sub Master always uses Pink Knob EQ')
 model=model==1 and 1 or 0
 -- Leave legacy FX and their automation intact. Explicit model selection replaces
 -- their audible function with a new processor, preserving their knob positions.
 local legacy=old.find(t,'eq');local vals={};local bells={};local wasEnabled=old.enabled(t,'eq')
 if find_custom(t,'eq')<0 and legacy>=0 then
  for b=0,3 do vals[b]={old.read(t,'eq',b,0,({200,1000,3000,8000})[b+1]),old.read(t,'eq',b,1,0),old.read(t,'eq',b,2,1.5)} end
  bells={old.bell(t,0),old.bell(t,3)}
 end
 ext(t,'model',tostring(model));local f=create(t,'eq',false)
 R.TrackFX_SetParam(t,f,12,model)
 if next(vals) then
  for b=0,3 do
   R.TrackFX_SetParam(t,f,b*3,vals[b][1]);R.TrackFX_SetParam(t,f,b*3+1,vals[b][2]/15)
   R.TrackFX_SetParam(t,f,b*3+2,math.max(0,math.min(1,math.log(vals[b][3]/.5)/math.log(6))))
  end
  R.TrackFX_SetParam(t,f,13,bells[1] and 1 or 0);R.TrackFX_SetParam(t,f,14,bells[2] and 1 or 0)
  R.TrackFX_SetParam(t,f,15,wasEnabled and 1 or 0)
  -- Keep the replacement at the legacy processor's position in the chain.
  R.TrackFX_SetEnabled(t,legacy,false)
  R.TrackFX_CopyToTrack(t,f,t,legacy,true)
 end
 local filters=find_custom(t,'filters');if filters>=0 then R.TrackFX_SetParam(t,filters,2,model) end
 if filters<0 then
  local legacyFilter=old.find(t,'filters')
  if legacyFilter>=0 then
   local hp=old.read(t,'filters',0,0,20);local lp=old.read(t,'filters',1,0,20000)
   local active=R.TrackFX_GetEnabled(t,legacyFilter)
   local legacyGuid=R.TrackFX_GetFXGUID(t,legacyFilter)
   filters=create(t,'filters',not active)
   R.TrackFX_SetParam(t,filters,0,hp);R.TrackFX_SetParam(t,filters,1,lp)
   -- Insertion at the front changes indices; identify the old effect by GUID.
   for i=0,R.TrackFX_GetCount(t)-1 do
    if R.TrackFX_GetFXGUID(t,i)==legacyGuid then
     R.TrackFX_SetEnabled(t,i,false);R.TrackFX_CopyToTrack(t,filters,t,i,true);break
    end
   end
  end
 end
end
function M.convert_sub(t)
 assert(M.valid(t) and t~=R.GetMasterTrack(0),'Choose an ordinary Sub-Master track')
 if M.is_sub(t) or not M.is_bus(t) then ext(t,'role','submaster') end;local f=find_custom(t,'eq')
 if f>=0 then return f,false end
 f=create(t,'eq',true);return f,true
end
function M.convert_project()
 local count=0
 for i=0,R.CountTracks(0)-1 do local t=R.GetTrack(0,i)
  if M.name(t)=='Sub-Master' then local _,added=M.convert_sub(t);if added then count=count+1 end end
 end
 return count
end
function M.comp_read(t,p,default)
 local f=find_custom(t,'eq');if f<0 then return default end
 return R.TrackFX_GetParam(t,f,p)
end
function M.comp_write(t,p,v)
 local f=find_custom(t,'eq');if f<0 then f=M.convert_sub(t) end
 R.TrackFX_SetParam(t,f,p,v);R.TrackFX_EndParamEdit(t,f,p)
end
function M.comp_enabled(t)
 local f=find_custom(t,'eq');return f>=0 and R.TrackFX_GetEnabled(t,f) and M.comp_read(t,21,0)>.5
end
function M.comp_toggle(t)
 local active=M.comp_enabled(t);local f=find_custom(t,'eq');if f<0 then f=M.convert_sub(t) end
 R.TrackFX_SetEnabled(t,f,true);R.TrackFX_SetParam(t,f,21,active and 0 or 1)
end
function M.input_name(t)
 local n=math.floor(R.GetMediaTrackInfo_Value(t,'I_RECINPUT'))
 if n<0 then return 'No Input' end
 if n&4096~=0 then
  local dev=(n>>5)&127;local ch=n&31
  local _,name=R.GetMIDIInputName(dev,'');return (dev==63 and 'All MIDI Inputs' or name or 'MIDI')..(ch==0 and '' or ' Ch '..ch)
 end
 local ch=n&1023;local first=R.GetInputChannelName(ch) or ('Input '..(ch+1))
 return n&1024~=0 and (first..' / '..(R.GetInputChannelName(ch+1) or tostring(ch+2))) or first
end
function M.input_choices()
 local list={{name='No Input',value=-1}}
 for i=0,R.GetNumAudioInputs()-1 do list[#list+1]={name=R.GetInputChannelName(i) or ('Input '..(i+1)),value=i} end
 for i=0,R.GetNumAudioInputs()-2,2 do list[#list+1]={name=(R.GetInputChannelName(i) or tostring(i+1))..' / '..(R.GetInputChannelName(i+1) or tostring(i+2)),value=1024+i} end
 list[#list+1]={name='All MIDI Inputs â€” All Channels',value=4096+(63<<5)}
 for i=0,R.GetMaxMidiInputs()-1 do local ok,name=R.GetMIDIInputName(i,'')
  if ok then for ch=0,16 do list[#list+1]={name=name..(ch==0 and ' â€” All Channels' or ' â€” Ch '..ch),value=4096+(i<<5)+ch} end end
 end
 return list
end
-- The bundled Cockos meter runs first in Monitoring FX: after Master volume,
-- before room correction. It passes audio unchanged, and never renders into a mix.
function M.meter_find()
 local t=R.GetMasterTrack(0)
 for i=0,R.TrackFX_GetRecCount(t)-1 do local f=0x1000000+i
  local _,name=R.TrackFX_GetNamedConfigParm(t,f,'renamed_name');if name=='Ehrin Master Meter' then return f end
 end
 return -1
end
function M.meter_start()
 local t=R.GetMasterTrack(0);local f=M.meter_find()
 if f<0 then
  f=R.TrackFX_AddByName(t,'JS: Loudness Meter Peak/RMS/LUFS (Cockos)',true,-1000)
  assert(f>=0,'REAPER bundled Loudness Meter is not installed.')
  f=f|0x1000000;R.TrackFX_SetNamedConfigParm(t,f,'renamed_name','Ehrin Master Meter')
  local settings={[0]=1,[3]=1,[4]=1,[5]=0,[6]=1,[10]=0,[11]=0,[14]=0}
  for p,v in pairs(settings) do R.TrackFX_SetParam(t,f,p,v) end
 end
 return f
end
function M.meter_read()
 local f=M.meter_find();if f<0 then return nil end
 local t=R.GetMasterTrack(0);if not R.TrackFX_GetEnabled(t,f) or R.TrackFX_GetOffline(t,f) then return nil end
 -- JSFX slider numbers have gaps: locate outputs by name, not ordinal guesses.
 local values={}
 for p=0,R.TrackFX_GetNumParams(t,f)-1 do
  local _,name=R.TrackFX_GetParamName(t,f,p)
  if name:find('LUFS%-M') then values.m=R.TrackFX_GetParam(t,f,p)
  elseif name:find('LUFS%-S') then values.s=R.TrackFX_GetParam(t,f,p)
  elseif name:find('LUFS%-I') then values.i=R.TrackFX_GetParam(t,f,p)
  elseif name:find('peak dB') then values.peak=R.TrackFX_GetParam(t,f,p) end
 end
 return values
end
function M.meter_reset()
 local f=M.meter_start();R.TrackFX_SetParam(R.GetMasterTrack(0),f,15,1)
end
-- Selection linking is scoped to explicit mixer gestures, never passive reads.
function M.control_targets(source)
 local out={source}
 if source==R.GetMasterTrack(0) or not R.IsTrackSelected(source) then return out end
 for i=0,R.CountSelectedTracks(0)-1 do
  local t=R.GetSelectedTrack(0,i)
  if t~=source then out[#out+1]=t end
 end
 return out
end
local function clamp(v,lo,hi)return math.max(lo,math.min(hi,v))end
function M.control_binding(t,key)
 if key=='input4000' and M.track_mode(t)=='4000' and t~=R.GetMasterTrack(0) then
  return {get=function()return M.input4000_read(t)end,set=function(v)M.input4000_write(t,v)end,lo=0,hi=36}
 end
 local dp=tonumber(key:match('^dyn_(%d+)$'))
 if dp then
  if not M.valid(t) or M.is_bus(t) or t==R.GetMasterTrack(0) then return end
  local s=M.dyn_specs[dp]
  return {get=function()return M.dyn_read(t,dp)end,set=function(v)M.dyn_write(t,dp,v)end,lo=s[1],hi=s[2],log=s[4]}
 end
 if not M.valid(t) then return end
 local function track_value(par,lo,hi)
  return {get=function()return R.GetMediaTrackInfo_Value(t,par)end,
   set=function(v)R.SetMediaTrackInfo_Value(t,par,v)end,lo=lo,hi=hi}
 end
 if key=='volume' then
  local b=track_value('D_VOL',-90,12)
  b.get=function()return M.amp_db(R.GetMediaTrackInfo_Value(t,'D_VOL'))end
  b.set=function(v)R.CSurf_OnVolumeChangeEx(t,M.db_amp(v),false,false)end
  return b
 elseif key=='pan' then
  local b=track_value('D_PAN',-1,1)
  b.set=function(v)R.CSurf_OnPanChangeEx(t,v,false,false)end;return b
 end
 local kind,b,p=key:match('^(eq)(%d)(%d)$')
 if not kind then kind,b,p=key:match('^(filters)(%d)(%d)$') end
 if kind then
  b=tonumber(b);p=tonumber(p)
  local lo,hi,default,log
  if kind=='filters' then lo=b==0 and 20 or 3000;hi=b==0 and 350 or 20000;default=b==0 and 20 or 20000;log=true
  elseif p==0 then lo=({30,200,600,1500})[b+1];hi=({450,2500,7000,16000})[b+1];default=({200,1000,3000,8000})[b+1];log=true
  elseif p==1 then hi=M.range(t,b);lo=-hi;default=0
  else lo=.5;hi=M.qmax(t);default=1.5;log=true end
  return {get=function()return M.read(t,kind,b,p,default)end,set=function(v)M.write(t,kind,b,p,v)end,lo=lo,hi=hi,log=log}
 end
 local p=tonumber(key:match('^comp(%d+)$'))
 if p and M.is_bus(t) then
  local spec=({[16]={-15,15,0},[17]={0,15,0},[18]={0,5,4},[19]={0,4,4},[20]={0,2,1}})[p]
  if spec then return {get=function()return M.comp_read(t,p,spec[3])end,set=function(v)M.comp_write(t,p,p>=18 and math.floor(v+.5) or v)end,lo=spec[1],hi=spec[2]} end
 end
end
function M.control_gesture(source,key,enqueue)
 local sourceBinding=M.control_binding(source,key);if not sourceBinding then return end
 local initial=sourceBinding.get();local items={};local missing=false
 local kind=key:match('^filters') and 'filters' or (key:match('^eq') or key:match('^comp')) and 'eq' or nil
 for _,t in ipairs(M.control_targets(source))do
  local binding=(key=='volume' or key=='pan' or M.track_mode(t)==M.track_mode(source)) and M.control_binding(t,key)
  if binding then
   items[#items+1]={track=t,binding=binding,value=binding.get()}
   if kind and M.find(t,kind)<0 then missing=true end
  end
 end
 return function(value)
  local function apply(item)
   if not M.valid(item.track)then return end
   local b=item.binding
   local v=sourceBinding.log and item.value*value/initial or item.value+value-initial
   b.set(clamp(v,b.lo,b.hi))
  end
  if enqueue and missing and #items>8 then
   local targets,lookup={},{}
   for _,item in ipairs(items)do targets[#targets+1]=item.track;lookup[item.track]=item end
   enqueue(targets,function(t)apply(lookup[t])end)
  else for _,item in ipairs(items)do apply(item)end end
 end
end
function M.control_button(source,key,enqueue)
 local targets=M.control_targets(source)
 local common={polarity=true,solo=true,soloDefeat=true,mute=true,record=true,monitor=true,plugins=true}
 if not common[key] then
  local matching={};for _,t in ipairs(targets)do if M.track_mode(t)==M.track_mode(source)then matching[#matching+1]=t end end
  targets=matching
 end
 local function apply(action)
  if enqueue and #targets>8 then enqueue(targets,action);return end
  for _,t in ipairs(targets)do if M.valid(t)then action(t)end end
 end
 local dp=tonumber(key:match('^dyntoggle_(%d+)$'))
 if key=='input4000In' then
  local desired=not M.input4000_enabled(source)
  apply(function(t)M.input4000_enable(t,desired)end)
 elseif dp then
  local desired=M.dyn_read(source,dp)>.5 and 0 or 1
  apply(function(t)M.dyn_write(t,dp,desired)end)
 elseif key=='eqIn' or key=='filtersIn' then
  local kind=key=='eqIn' and 'eq' or 'filters';local desired=not M.enabled(source,kind)
  apply(function(t)if M.enabled(t,kind)~=desired then M.toggle(t,kind)end end)
 elseif key=='eqModel' then
  local desired=M.model(source)==1 and 0 or 1
  apply(function(t)if not M.is_bus(t)then M.set_model(t,desired)end end)
 elseif key=='hfBell' or key=='lfBell' then
  local band=key=='hfBell' and 3 or 0;local desired=not M.bell(source,band)
  local pink=M.model(source)==2
  apply(function(t)
   -- Pink's frequency multipliers are not E-series Bell switches.
   if (M.model(t)==2)==pink and M.bell(t,band)~=desired then M.toggle_bell(t,band)end
  end)
 elseif key=='compIn' then
  local desired=not M.comp_enabled(source)
  apply(function(t)if M.is_bus(t) and M.comp_enabled(t)~=desired then M.comp_toggle(t)end end)
 else
  local specs={mute={'B_MUTE',R.CSurf_SetSurfaceMute},solo={'I_SOLO',R.CSurf_SetSurfaceSolo},soloDefeat={'B_SOLO_DEFEAT'},record={'I_RECARM',R.CSurf_SetSurfaceRecArm},polarity={'B_PHASE'},monitor={'I_RECMON'}}
  local spec=specs[key];if not spec then return false end
  local old=R.GetMediaTrackInfo_Value(source,spec[1])
  local desired=key=='monitor' and (old+1)%3 or (old==0 and 1 or 0)
  for _,t in ipairs(targets)do
   R.SetMediaTrackInfo_Value(t,spec[1],desired)
  end
  R.TrackList_AdjustWindows(false)
  R.TrackList_UpdateAllExternalSurfaces()
 end
 return true
end
end
