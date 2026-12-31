-- Console processing. No project changes during discovery/read.
return function(M,R)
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
 if M.track_mode and M.track_mode(t)=='Drums' then
  local sub=named and t~=R.GetMasterTrack(0)
  if frameCache then frameCache.sub[t]=sub end
  return sub
 end
 local value=t~=R.GetMasterTrack(0) and (role=='submaster' or
  (named and (role~='normal' or (M.classics and M.classics[M.track_mode(t)]~=nil))))
 if frameCache then frameCache.sub[t]=value end
 return value
end
-- Bus processing is independent of the fixed Sub-Master bank.
function M.is_effect(t)
 return t~=R.GetMasterTrack(0) and ext(t,'role')=='effect' and not M.custom_sub(t)
end
function M.is_bus(t)
 return M.is_sub(t) or (t~=R.GetMasterTrack(0) and (ext(t,'role')=='bus' or ext(t,'role')=='effect'))
end
local function fixed_bus(t)
 return M.classics and M.classics[M.track_mode(t)] and M.is_sub(t)
end
function M.set_bus(t,on,effect)
 assert(M.valid(t) and t~=R.GetMasterTrack(0),'Choose A Track')
 if fixed_bus(t) or M.view(0,t)=='Drums' and M.custom_sub(t) then return end
 local was=M.is_bus(t)
 if on==was and (not on or M.is_effect(t)==(effect==true)) then return end
 local mode=M.view(0,t)
 local role=ext(t,'role')
 M.remember_modules(t,mode)
 if mode=='4000' then ext(t,'4000_model',tostring(M.model(t)))end
 ext(t,'role',effect and 'effect' or on and (M.name(t)=='Sub-Master' and 'submaster' or 'bus') or 'normal')
 M.end_frame()
 local job={project=0,previous=mode,target=mode,roleChanged=true,channel=true,tracks={t},snapshots={},index=1}
 local ok,err=pcall(M.mode_step,job)
 if not ok then M.mode_rollback(job);ext(t,'role',role);error(err)end
 M.mode_finish(job)
end
function M.make_bus(t)M.set_bus(t,true)end
function M.toggle_bus(source,targets)
 if fixed_bus(source) or M.view(0,source)=='Drums' and M.custom_sub(source) then return end
 local on=not M.is_bus(source) or M.is_effect(source)
 for _,t in ipairs(targets or M.control_targets(source))do
  if t~=R.GetMasterTrack(0) and M.valid(t) then M.set_bus(t,on) end
 end
end
function M.toggle_effect(source,targets)
 assert(R.GetPlayStateEx(0)&5==0,'Stop Playback Before Switching Effect Channels')
 local on=not M.is_effect(source)
 for _,t in ipairs(targets)do
  if M.valid(t) and t~=R.GetMasterTrack(0) and not M.custom_sub(t) then
   M.set_bus(t,on,on)
  end
 end
end
local function find_custom(t,kind)return M.stage_find(t,'4000',kind)end
M.find_custom=find_custom
function M.input4000_find(t)return find_custom(t,'input')end
function M.input4000_ensure(t)return M.stage_ensure(t,'4000','input')end
function M.input4000_read(t)
 local fx=M.input4000_find(t);return fx>=0 and R.TrackFX_GetParam(t,fx,0) or 0
end
function M.input4000_enabled(t)
 local fx=M.input4000_find(t);return fx>=0 and R.TrackFX_GetEnabled(t,fx) and R.TrackFX_GetParam(t,fx,1)>.5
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
 fx=M.input4000_ensure(t);R.TrackFX_SetParam(t,fx,1,on and 1 or 0)
 if on then R.TrackFX_SetEnabled(t,fx,true)end
end
function M.dynamics_fx(t)return find_custom(t,'comp')end
M.dyn_specs={
 [0]={0,1,0}, {1,20.1,1,true}, {-20,10,0}, {.1,4,.4,true}, {0,1,0},
 {-30,10,-20}, {0,40,0}, {.1,4,.4,true}, {0,1,0}, {0,1,0},
 [12]={0,1,0},[13]={0,1,0}
}
function M.dyn_read(t,p)
 if p==13 then return tonumber(ext(t,'4000_sc')) or 0 end
 if p==12 then return tonumber(ext(t,'4000_pre')) or 0 end
 local f=M.dynamics_fx(t)
 if f<0 then return M.dyn_specs[p] and M.dyn_specs[p][3] or 0 end
 if p==0 then return R.TrackFX_GetEnabled(t,f) and 1 or 0 end
 if p>=10 and not R.TrackFX_GetEnabled(t,f) then return 0 end
 return (R.TrackFX_GetParam(t,f,p))
end
function M.dyn_write(t,p,v)
 if not M.valid(t) or M.is_bus(t) or t==R.GetMasterTrack(0) or M.track_mode(t)~='4000' then return end
 if p==13 then M.stage_sc(t,v>.5)
 elseif p==12 then M.stage_pre(t,'4000',v>.5)
 elseif p==0 then R.TrackFX_SetEnabled(t,M.stage_ensure(t,'4000','comp'),v>.5);M.route4000(t)
 else M.stage_write(t,'4000','comp',p,v)end
end
function M.model(t)
 if frameCache and frameCache.model[t]~=nil then return frameCache.model[t]end
 local value=tonumber(ext(t,'4000_model'))
 if not value then
  -- Prior releases always used Pink on buses, even if the old input model was Black.
  local legacyBus=M.is_bus(t) and ext(t,'active_mode')=='4000'
  value=legacyBus and 2 or tonumber(ext(t,'model')) or 0
 end
 if frameCache then frameCache.model[t]=value end
 return value
end
-- UV indices are zero-based JSFX parameters. Focus scales the displayed
-- gain and Q while the processor retains its original knob positions.
function M.uv_read(t,p)
 return M.stage_read(t,'4000','eq',p,M.uv_specs[p+1].default)
end
function M.uv_binding(t,p)
 if p>=12 or M.model(t)~=3 or M.track_mode(t)~='4000' then return end
 local spec=M.uv_specs[p+1]
 local focus=(p==2 or p==3) and 5 or (p==6 or p==7) and 9
 local scale=focus and M.uv_read(t,focus)>.5 and (p%2==0 and 2 or 4) or 1
 return {lo=spec.lo*scale,hi=spec.hi*scale,default=spec.default*scale,scale=scale,
  log=p==3 or p==4 or p==7 or p==8,options=spec.options,
  get=function()return M.uv_read(t,p)*scale end,
  set=function(v)
   if M.model(t)~=3 or M.track_mode(t)~='4000' then return end
   local n=math.floor(v/(scale*spec.step)+.5)*spec.step
   M.stage_write(t,'4000','eq',p,math.max(spec.lo,math.min(spec.hi,n)))
  end}
end
function M.range(t,band)
 local m=M.model(t)
 if band==0 or band==3 then return m==2 and (band==0 and 18 or 20) or (m==1 and M.bell(t,band)) and 18 or 15 end
 return m==0 and 15 or m==1 and 18 or 22
end
function M.qmax(t) return M.model(t)==1 and 4.5 or 2.5 end
M.find=find_custom
function M.ensure(t,kind)return M.stage_ensure(t,'4000',kind)end
function M.enabled(t,kind)
 local f=find_custom(t,kind)
 if f<0 then return false end
 if kind=='eq' and M.model(t)==3 then return R.TrackFX_GetEnabled(t,f)end
 return R.TrackFX_GetEnabled(t,f) and R.TrackFX_GetParam(t,f,kind=='eq' and 15 or 4)>.5
end
function M.toggle(t,kind)
 if M.find(t,kind)<0 and not (kind=='eq' and M.is_bus(t)) then M.ensure(t,kind);return end
 local f=M.ensure(t,kind)
 local active=M.enabled(t,kind)
 if kind=='eq' and M.model(t)==3 then R.TrackFX_SetEnabled(t,f,not active);return end
 R.TrackFX_SetParam(t,f,kind=='eq' and 15 or 4,active and 0 or 1)
 R.TrackFX_SetEnabled(t,f,true)
 if kind=='filters' then M.route4000(t)end
end
function M.read(t,kind,b,p,default)
 local f=find_custom(t,kind);if f<0 then return default end
 if kind=='filters' then return R.TrackFX_GetParam(t,f,b) end
 local v=R.TrackFX_GetParam(t,f,b*3+p)
 if p==1 then return v*M.range(t,b) elseif p==2 then return .5*(M.qmax(t)/.5)^v end
 return v
end
function M.write(t,kind,b,p,v)
 local f=M.ensure(t,kind)
 local param=kind=='filters' and b or b*3+p
 if kind=='eq' then
  if p==1 then v=v/M.range(t,b) elseif p==2 then v=math.log(v/.5)/math.log(M.qmax(t)/.5) end
 end
 R.TrackFX_SetParam(t,f,param,v);R.TrackFX_EndParamEdit(t,f,param)
end
function M.bell(t,b)
 if M.model(t)==3 then return false end
 local f=find_custom(t,'eq');if f<0 then return false end
 return R.TrackFX_GetParam(t,f,b==0 and 13 or 14)>.5
end
function M.toggle_bell(t,b)
 if M.model(t)==3 then return end
 local f=M.ensure(t,'eq');
 local p=b==0 and 13 or 14;R.TrackFX_SetParam(t,f,p,M.bell(t,b) and 0 or 1);R.TrackFX_EndParamEdit(t,f,p)
end
function M.set_model(t,model)
 if t==R.GetMasterTrack(0) or M.track_mode(t)~='4000' then return end
 local old=M.model(t)
 if model==old then return end
 M.remember_modules(t,'4000')
 ext(t,'4000_model',tostring(model));M.end_frame()
 local job={project=0,target='4000',channel=true,roleChanged=true,tracks={t},snapshots={},index=1}
 local ok,err=pcall(M.mode_step,job)
 if not ok then M.mode_rollback(job);ext(t,'4000_model',tostring(old));error(err)end
 M.mode_finish(job)
end
function M.convert_sub(t)
 local added=not M.is_bus(t)
 if added then M.set_bus(t,true)end
 return M.stage_find(t,M.view(0,t),'eq'),added
end
function M.convert_project()
 local count=0
 for i=0,R.CountTracks(0)-1 do local t=R.GetTrack(0,i)
  if M.name(t)=='Sub-Master' then local _,added=M.convert_sub(t);if added then count=count+1 end end
 end
 return count
end
function M.comp_read(t,p,default)
 if p==21 then return M.comp_enabled(t) and 1 or 0 end
 return M.stage_read(t,'4000','comp',p,default)
end
function M.comp_write(t,p,v)M.stage_write(t,'4000','comp',p,v)end
function M.comp_enabled(t)
 local f=M.dynamics_fx(t)
 return f>=0 and R.TrackFX_GetEnabled(t,f)
end
function M.comp_toggle(t)
 local f=M.stage_ensure(t,'4000','comp')
 R.TrackFX_SetEnabled(t,f,not R.TrackFX_GetEnabled(t,f))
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
 list[#list+1]={name='All MIDI Inputs — All Channels',value=4096+(63<<5)}
 for i=0,R.GetMaxMidiInputs()-1 do local ok,name=R.GetMIDIInputName(i,'')
  if ok then for ch=0,16 do list[#list+1]={name=name..(ch==0 and ' — All Channels' or ' — Ch '..ch),value=4096+(i<<5)+ch} end end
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
local meterLayout
function M.meter_read()
 local f=M.meter_find();if f<0 then return nil end
 local t=R.GetMasterTrack(0);if not R.TrackFX_GetEnabled(t,f) or R.TrackFX_GetOffline(t,f) then return nil end
 -- JSFX slider numbers have gaps: locate outputs by name, not ordinal guesses.
 local guid=R.TrackFX_GetFXGUID(t,f)
 local count=R.TrackFX_GetNumParams(t,f)
 if not meterLayout or meterLayout.guid~=guid or meterLayout.count~=count then
  local fields={}
  for p=0,count-1 do
   local _,name=R.TrackFX_GetParamName(t,f,p)
   if name:find('LUFS%-M') then fields.m=p
   elseif name:find('LUFS%-S') then fields.s=p
   elseif name:find('LUFS%-I') then fields.i=p
   elseif name:find('peak dB') then fields.peak=p end
  end
  meterLayout={guid=guid,count=count,fields=fields}
 end
 local values={}
 for key,p in pairs(meterLayout.fields)do values[key]=R.TrackFX_GetParam(t,f,p)end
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
 if key=='volume' then
  return {lo=-90,hi=12,get=function()return M.amp_db(R.GetMediaTrackInfo_Value(t,'D_VOL'))end,
   set=function(v)R.CSurf_OnVolumeChangeEx(t,M.db_amp(v),false,false)end}
 elseif key=='pan' then
  return {lo=-1,hi=1,get=function()return R.GetMediaTrackInfo_Value(t,'D_PAN')end,
   set=function(v)R.CSurf_OnPanChangeEx(t,v,false,false)end}
 end
 local uv=tonumber(key:match('^uv4000_(%d+)$'))
 if uv then return M.uv_binding(t,uv)end
 local kind,b,p=key:match('^(eq)(%d)(%d)$')
 if not kind then kind,b,p=key:match('^(filters)(%d)(%d)$') end
 if kind then
  if kind=='eq' and M.model(t)==3 then return end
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
 local kind=key:match('^filters') and 'filters' or key:match('^eq') and 'eq' or key:match('^comp') and 'comp' or nil
 for _,t in ipairs(M.control_targets(source))do
  local binding=(key=='volume' or key=='pan' or key:match('^atb_') or key:match('^abbey_') or M.track_mode(t)==M.track_mode(source)) and M.control_binding(t,key)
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
 -- Consume disabled clicks so the renderer cannot fall back to a native toggle.
 if key=='record' and R.GetMediaTrackInfo_Value(source,'I_RECMODE')==2 then return true end
 local targets=M.control_targets(source)
 -- The 610 slider has separate Off, On and Auto buttons.
 local monitorMode=tonumber(key:match('^monitor([012])$'))
 if monitorMode then key='monitor' end
 local common={polarity=true,solo=true,soloDefeat=true,mute=true,record=true,monitor=true,plugins=true}
 if not common[key] then
  local matching={};for _,t in ipairs(targets)do if not M.is_effect(t) and M.track_mode(t)==M.track_mode(source)then matching[#matching+1]=t end end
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
 elseif key=='uvHMF' or key=='uvLMF' then
  local p=key=='uvHMF' and 5 or 9
  local desired=M.uv_read(source,p)>.5 and 0 or 1
  apply(function(t)local b=M.uv_binding(t,p);if b then b.set(desired)end end)
 elseif key=='eqBlack' or key=='eqBrown' or key=='eqPink' then
  local selected=key=='eqBlack' and 1 or key=='eqPink' and 2 or 0
  local desired=M.model(source)==selected and 3 or selected
  apply(function(t)M.set_model(t,desired)end)
 elseif key=='hfBell' or key=='lfBell' then
  local band=key=='hfBell' and 3 or 0;local desired=not M.bell(source,band)
  local pink=M.model(source)==2
  apply(function(t)
   -- Pink's frequency multipliers are not E-series Bell switches.
   if M.model(t)~=3 and (M.model(t)==2)==pink and M.bell(t,band)~=desired then M.toggle_bell(t,band)end
  end)
 elseif key=='compIn' then
  local desired=not M.comp_enabled(source)
  apply(function(t)if M.is_bus(t) and M.comp_enabled(t)~=desired then M.comp_toggle(t)end end)
 else
  -- Console already expands the selection. Ask REAPER to apply each change
  -- once, without a second pass through track groups or selected tracks.
  local specs={
   solo={'I_SOLO',R.SetTrackUISolo},mute={'B_MUTE',R.SetTrackUIMute},
   record={'I_RECARM',R.SetTrackUIRecArm},monitor={'I_RECMON',R.SetTrackUIInputMonitor},
   polarity={'B_PHASE',R.SetTrackUIPolarity},soloDefeat={'B_SOLO_DEFEAT'}
  }
  local spec=specs[key];if not spec then return false end
  local old=R.GetMediaTrackInfo_Value(source,spec[1])
  local desired=monitorMode or (key=='monitor' and (old+1)%3 or (old==0 and 1 or 0))
  for _,t in ipairs(targets)do
   if key=='soloDefeat' then
    R.SetMediaTrackInfo_Value(t,'B_SOLO_DEFEAT',desired)
   elseif key~='record' or R.GetMediaTrackInfo_Value(t,'I_RECMODE')~=2 then
    spec[2](t,desired,3)
   end
  end
  if key~='soloDefeat' then return true end
  R.TrackList_AdjustWindows(false)
  R.TrackList_UpdateAllExternalSurfaces()
 end
 return true
end
end
