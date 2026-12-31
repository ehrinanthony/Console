-- REAPER-only backend. Reading the mixer never adds FX or changes a project.
-- Share only immutable FX identity reads across the display lookups.
-- Do not retain meter readings in the identity cache or reuse display data for edits.
local display
local dir=debug.getinfo(1,'S').source:sub(2):match('^(.*[/\\])')
--@windows
local nativeFX=dofile(dir..'native_fx.lua')(reaper)
--@endwindows
local R=setmetatable({}, {__index=reaper})
function R.TrackFX_GetNamedConfigParm(t,i,k)
 if not display or (k~='fx_ident' and k~='renamed_name') then
--@windows
  return nativeFX.config(t,i,k)
--@endwindows
--@portable return reaper.TrackFX_GetNamedConfigParm(t,i,k)
 end
 local row=display[t]
 if not row then row={};display[t]=row end
 local column=row[k]
 if not column then column={};row[k]=column end
 local v=column[i]
 if v~=nil then return true,v end
--@windows
 local ok,value=nativeFX.config(t,i,k)
--@endwindows
--@portable local ok,value=reaper.TrackFX_GetNamedConfigParm(t,i,k)
 if ok then column[i]=value end
 return ok,value
end
--@windows
R.TrackFX_AddByName=nativeFX.add
R.TrackFX_SetParam=nativeFX.set
local M={nativeFX=nativeFX}
--@endwindows
--@portable local M={}
local prefix='P_EXT:EhrinStageMixer.'
local function valid(t) return t and R.ValidatePtr2(0,t,'MediaTrack*') end
M.valid=valid
function M.tracks(collapsed,allTracks)
 local list={}
 for i=0,R.CountTracks(0)-1 do
  local t=R.GetTrack(0,i)
  if allTracks then allTracks[i+1]=t end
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
   sends[#sends+1]={index=i,dest=dest,src=src,guid=R.GetTrackGUID(dest),name=M.name(dest),color=M.color(dest)}
  end
 end
 return sends
end
function M.send_valid(t,send)
 return valid(t) and valid(send.dest)
  and R.GetTrackSendInfo_Value(t,0,send.index,'P_DESTTRACK')==send.dest
  and (not send.src or R.GetTrackSendInfo_Value(t,0,send.index,'I_SRCCHAN')==send.src)
end
function M.send_pre(t,send)
 local mode=R.GetTrackSendInfo_Value(t,0,send.index,'I_SENDMODE')
 return mode==3 or mode==1 or mode==2
end
function M.toggle_send_pre(t,send)
 if not M.send_valid(t,send) then return end
 local mode=M.send_pre(t,send) and 0 or 3
 R.SetTrackSendInfo_Value(t,0,send.index,'I_SENDMODE',mode)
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
function M.route_check(source,destination,sourcePair)
 if not valid(source) or not valid(destination) then return false,'Track Is No Longer Available' end
 if source==destination then return false,'Choose Another Channel' end
 if source==R.GetMasterTrack(0) or destination==R.GetMasterTrack(0) then return false,'Use The Master Routing Window' end
 for i=0,R.GetTrackNumSends(source,0)-1 do
  if R.GetTrackSendInfo_Value(source,0,i,'P_DESTTRACK')==destination and
   (not sourcePair or R.GetTrackSendInfo_Value(source,0,i,'I_SRCCHAN')==sourcePair) then return false,'Send Already Exists' end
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
 if t==R.GetMasterTrack(0) then R.Main_OnCommand(42235,0);return end
 local selected={}
 for i=0,R.CountSelectedTracks2(0,true)-1 do selected[#selected+1]=R.GetSelectedTrack2(0,i,true) end
 R.SetOnlyTrackSelected(t)
 R.Main_OnCommand(40293,0)
 R.SetTrackSelected(t,false)
 for _,track in ipairs(selected) do if valid(track) then R.SetTrackSelected(track,true) end end
end
dofile(dir..'console.lua')(M,R)
M.center_caption=dofile(dir..'button_center.lua')
dofile(dir..'classic_fx.lua')(M,R,dir)
dofile(dir..'modes.lua')(M,R)
dofile(dir..'processing_stages.lua')(M,R,dir)
dofile(dir..'drums.lua')(M,R,dir)
dofile(dir..'splitter.lua')(M,R)

-- Rendering is read-only. Resolve each insert once per visible track during
-- that pass, including missing inserts (-1). Never retain indices for edits,
-- the next frame, or a project switch. Sample each displayed control once per pass.
local beginFrame,endFrame=M.begin_frame,M.end_frame
function M.begin_frame()
 beginFrame()
 display={}
end
function M.end_frame()
 display=nil
 endFrame()
end
local function cacheLookup(name,makeKey,withRow)
 local lookup=M[name]
 M[name]=function(t,a,b)
  if not display then return lookup(t,a,b)end
  local row=display[t]
  if not row then row={};display[t]=row end
  local key=makeKey and makeKey(a,b) or name
  local result=row[key]
  if result==nil then result=lookup(t,a,b,withRow and row or nil);row[key]=result end
  return result
 end
end
for _,name in ipairs({'input4000_find','find80','abbey_find','atb_find','atb_comp_find','drum_fx','is_bus','is_effect','name','plugins_enabled','plugin_lamp'})do
 cacheLookup(name)
end
cacheLookup('read80',function(p)return '80control:'..p end)
cacheLookup('dyn_read',function(p)return 'dyn:'..p end)
cacheLookup('bell',function(p)return 'shape:'..p end)
cacheLookup('classic_find',function(id)return 'classic:'..id end)
cacheLookup('stage_find',function(mode,kind)return mode..':'..kind end,true)
cacheLookup('find',function(kind)return 'strip:'..kind end)
return M
