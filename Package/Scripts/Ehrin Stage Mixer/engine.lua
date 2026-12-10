-- REAPER-only backend. Reading the mixer never adds FX or changes a project.
local R=reaper
local M={}
local prefix='P_EXT:EhrinStageMixer.'
local names={eq='Ehrin Console EQ',filters='Ehrin Console Filters'}
local types={eq={0,8,8,1},filters={4,3,8,8}}
local function valid(t) return t and R.ValidatePtr2(0,t,'MediaTrack*') end
M.valid=valid
function M.find(t,kind)
 if not valid(t) then return -1 end
 local _,guid=R.GetSetMediaTrackInfo_String(t,prefix..kind,'',false)
 for i=0,R.TrackFX_GetCount(t)-1 do
  if guid~='' and R.TrackFX_GetFXGUID(t,i)==guid then return i end
 end
 -- A duplicated track receives new FX GUIDs but preserves the managed FX names.
 for i=0,R.TrackFX_GetCount(t)-1 do
  local _,name=R.TrackFX_GetNamedConfigParm(t,i,'renamed_name')
  if name==names[kind] then return i end
 end
 return -1
end
local function band_id(t,fx,band)
 local ok,kind,index=R.TrackFX_GetEQParam(t,fx,band*3)
 if not ok then error('The managed EQ is no longer a ReaEQ instance.') end
 return kind,index
end
local function set_raw(t,fx,band,param,v)
 local kind,index=band_id(t,fx,band)
 assert(R.TrackFX_SetEQParam(t,fx,kind,index,param,v,false),'ReaEQ parameter update failed')
end
function M.ensure(t,kind)
 assert(valid(t),'Track no longer exists')
 local fx=M.find(t,kind)
 if fx>=0 then return fx end
 -- New filters precede the existing chain; new EQ follows it. Existing managed
 -- instances retain their position so later manual reordering is respected.
 fx=R.TrackFX_AddByName(t,'ReaEQ (Cockos)',false,kind=='filters' and -1000 or -1)
 assert(fx>=0,'REAPER could not load its built-in ReaEQ effect.')
 R.TrackFX_SetNamedConfigParm(t,fx,'renamed_name',names[kind])
 R.GetSetMediaTrackInfo_String(t,prefix..kind,R.TrackFX_GetFXGUID(t,fx),true)
 for band=0,3 do
  R.TrackFX_SetNamedConfigParm(t,fx,'BANDTYPE'..band,tostring(types[kind][band+1]))
  R.TrackFX_SetNamedConfigParm(t,fx,'BANDENABLED'..band,(kind=='filters' and band>=2) and '0' or '1')
  set_raw(t,fx,band,1,1)
  set_raw(t,fx,band,2,(kind=='eq' and (band==1 or band==2)) and 0.944824 or 1)
 end
 -- Disable any extra bands inherited from a user/default ReaEQ preset.
 local band=4
 while R.TrackFX_GetNamedConfigParm(t,fx,'BANDTYPE'..band) do
  R.TrackFX_SetNamedConfigParm(t,fx,'BANDENABLED'..band,'0');band=band+1
  if band>64 then break end
 end
 local freqs=kind=='eq' and {200,1000,3000,8000} or {20,20000,1000,3000}
 for b=0,3 do set_raw(t,fx,b,0,freqs[b+1]) end
 if kind=='filters' then
  R.TrackFX_SetNamedConfigParm(t,fx,'BANDENABLED0','0')
  R.TrackFX_SetNamedConfigParm(t,fx,'BANDENABLED1','0')
 end
 -- Reset inherited global gain, wet, bypass, and delta to a neutral state.
 for p=0,R.TrackFX_GetNumParams(t,fx)-1 do
  local _,name=R.TrackFX_GetParamName(t,fx,p)
  if name=='Global Gain' then R.TrackFX_SetParam(t,fx,p,1)
  elseif name=='Wet' then R.TrackFX_SetParam(t,fx,p,1)
  elseif name=='Bypass' or name=='Delta' then R.TrackFX_SetParam(t,fx,p,0) end
 end
 R.TrackFX_SetEnabled(t,fx,true)
 return fx
end
function M.enabled(t,kind)
 local fx=M.find(t,kind);return fx>=0 and R.TrackFX_GetEnabled(t,fx)
end
function M.toggle(t,kind)
 local fx=M.find(t,kind)
 if fx<0 then M.ensure(t,kind) else R.TrackFX_SetEnabled(t,fx,not R.TrackFX_GetEnabled(t,fx)) end
end
function M.bell(t,band)
 local fx=M.find(t,'eq');if fx<0 then return false end
 local _,kind=R.TrackFX_GetEQParam(t,fx,band*3);return kind==2
end
function M.toggle_bell(t,band)
 local fx=M.ensure(t,'eq');local bell=M.bell(t,band)
 R.TrackFX_SetNamedConfigParm(t,fx,'BANDTYPE'..band,tostring(bell and (band==0 and 0 or 1) or 8))
end
function M.read(t,kind,band,param,default)
 local fx=M.find(t,kind);if fx<0 then return default end
 local ok,str=R.TrackFX_GetFormattedParamValue(t,fx,band*3+param)
 if not ok then return default end
 local value=tonumber(str:match('[%+%-]?%d+%.?%d*'))
 if not value then return default end
 if param==0 and str:lower():find('khz',1,true) then value=value*1000 end
 if param==2 then
  local a=2^(value/2);return 1/(a-1/a) -- ReaEQ octave bandwidth -> Q
 end
 return value
end
function M.write(t,kind,band,param,value)
 local fx=M.ensure(t,kind)
 local raw=value
 if param==1 then raw=10^(value/20)
 elseif param==2 then local u=1/(2*value);raw=2*math.log(u+math.sqrt(u*u+1))/math.log(2) end
 set_raw(t,fx,band,param,raw)
 if kind=='filters' then
  local on=(band==0 and value>20.001) or (band==1 and value<19999)
  R.TrackFX_SetNamedConfigParm(t,fx,'BANDENABLED'..band,on and '1' or '0')
 end
 R.TrackFX_EndParamEdit(t,fx,band*3+param)
end
function M.tracks(collapsed)
 local list={}
 for i=0,R.CountTracks(0)-1 do
  local t=R.GetTrack(0,i)
  local hidden=R.GetMediaTrackInfo_Value(t,'B_SHOWINMIXER')==0
  if collapsed then
   local parent=R.GetParentTrack(t)
   while parent do
    if collapsed(R.GetTrackGUID(parent)) then hidden=true;break end
    parent=R.GetParentTrack(parent)
   end
  end
  if not hidden then list[#list+1]=t end
 end
 -- Read the native mixer preference each frame so changes apply immediately.
 -- 40081: Mixer: Toggle folder tracks grouping to left.
 if R.GetToggleCommandState(40081)==1 then
  local folders,ordinary={},{}
  for _,t in ipairs(list) do
   local target=R.GetMediaTrackInfo_Value(t,'I_FOLDERDEPTH')>0 and folders or ordinary
   target[#target+1]=t
  end
  for _,t in ipairs(ordinary) do folders[#folders+1]=t end
  list=folders
 end
 return list,R.GetMasterTrack(0)
end
function M.name(t)
 if t==R.GetMasterTrack(0) then return 'Master' end
 local _,name=R.GetTrackName(t);return name
end
function M.color(t)
 local native=R.GetTrackColor(t)
 if native==0 then return {150,154,155} end
 local r,g,b=R.ColorFromNative(native);return {r,g,b}
end
function M.sends(t)
 local sends={}
 for i=0,R.GetTrackNumSends(t,0)-1 do
  local dest=R.GetTrackSendInfo_Value(t,0,i,'P_DESTTRACK')
  local src=R.GetTrackSendInfo_Value(t,0,i,'I_SRCCHAN')
  if valid(dest) and src~=-1 then
   sends[#sends+1]={index=i,dest=dest,guid=R.GetTrackGUID(dest),name=M.name(dest),color=M.color(dest)}
  end
 end
 return sends
end
function M.send_valid(t,send)
 return valid(t) and valid(send.dest) and R.GetTrackSendInfo_Value(t,0,send.index,'P_DESTTRACK')==send.dest
end
function M.amp_db(v) return v<=0 and -90 or math.max(-90,20*math.log(v,10)) end
function M.db_amp(db) return db<=-90 and 0 or 10^(db/20) end
function M.send_db(t,send)
 if not M.send_valid(t,send) then return -90 end
 return M.amp_db(R.GetTrackSendInfo_Value(t,0,send.index,'D_VOL'))
end
function M.set_send(t,send,db)
 if M.send_valid(t,send) then R.SetTrackSendUIVol(t,R.GetTrackNumSends(t,1)+send.index,M.db_amp(db),0) end
end
function M.routing(t)
 return {main=R.GetMediaTrackInfo_Value(t,'B_MAINSEND')~=0,
 sends=R.GetTrackNumSends(t,0),receives=R.GetTrackNumSends(t,-1),hardware=R.GetTrackNumSends(t,1)}
end
function M.route_check(source,destination)
 if not valid(source) or not valid(destination) then return false,'Track Is No Longer Available' end
 if source==destination then return false,'Choose Another Channel' end
 if source==R.GetMasterTrack(0) or destination==R.GetMasterTrack(0) then return false,'Use The Master Routing Window' end
 for i=0,R.GetTrackNumSends(source,0)-1 do
  if R.GetTrackSendInfo_Value(source,0,i,'P_DESTTRACK')==destination then return false,'Send Already Exists' end
 end
 local seen={}
 local function reaches(t)
  if t==source then return true end
  if not valid(t) or seen[t] then return false end
  seen[t]=true
  if R.GetMediaTrackInfo_Value(t,'B_MAINSEND')~=0 then
   local parent=R.GetParentTrack(t)
   if parent and reaches(parent) then return true end
  end
  for i=0,R.GetTrackNumSends(t,0)-1 do
   if reaches(R.GetTrackSendInfo_Value(t,0,i,'P_DESTTRACK')) then return true end
  end
  return false
 end
 if reaches(destination) then return false,'Route Would Create Feedback' end
 return true,'Create Send To '..M.name(destination)
end
function M.create_route(source,destination)
 local ok,reason=M.route_check(source,destination)
 if not ok then return false,reason end
 local index=R.CreateTrackSend(source,destination)
 return index>=0,index>=0 and 'Send Created' or 'Could Not Create Send'
end
function M.open_routing(t)
 if not valid(t) then return end
 local selected={}
 for i=0,R.CountSelectedTracks2(0,true)-1 do selected[#selected+1]=R.GetSelectedTrack2(0,i,true) end
 R.SetOnlyTrackSelected(t)
 R.Main_OnCommand(40293,0)
 R.SetTrackSelected(t,false)
 for _,track in ipairs(selected) do if valid(track) then R.SetTrackSelected(track,true) end end
end
local dir=debug.getinfo(1,'S').source:sub(2):match('^(.*[/\\])')
dofile(dir..'console.lua')(M,R)
dofile(dir..'classic_fx.lua')(M,R,dir)
dofile(dir..'modes.lua')(M,R)
dofile(dir..'processing_stages.lua')(M,R)
return M
