-- Console native effects. Only the Console backend sees the compatibility paths.
-- Keep the actual plug-in identity for conversion and host automation checks.
return function(H)
 local M={}
 local prefix='com.ehrin.console.fx.'
 local key='P_EXT:EhrinStageMixer.nativeFX'
 local models={
-- GENERATED MODELS
 }
 local function native(id)
  if not id or id:sub(1,#prefix)~=prefix then return end
  return models[id:sub(#prefix+1)]
 end
 local function js(id)
  local stem=(id or ''):gsub('\\','/'):match('Ehrin/([^/]+)%.jsfx$')
  return models[stem]
 end
 for stem,d in pairs(models)do
  d.extra=stem=='custom_eq_901_II' and 73 or 0
  d.id=prefix..stem
  d.path='Ehrin/'..stem..'.jsfx'
 end
 local scanned,installed=false,false
 function M.available()
  if not scanned and H.EnumInstalledFX then
   scanned=true
   for i=0,65535 do
    local ok,name,id=H.EnumInstalledFX(i)
    if not ok or ok==0 then break end
    local d=native(id)
    if d then d.name=name;installed=true end
   end
  end
  return installed
 end
 local legacy
 function M.legacy()
  if legacy==nil then
   legacy=not H.file_exists or not H.GetResourcePath or H.file_exists(H.GetResourcePath()..'/Effects/Ehrin/custom_comp_G-Bus.jsfx')
  end
  return legacy
 end
 function M.selected()
  if not M.legacy() then return true end
  return select(2,H.GetSetMediaTrackInfo_String(H.GetMasterTrack(0),key,'',false))~='0'
 end
 function M.config(t,i,k)
  local ok,v=H.TrackFX_GetNamedConfigParm(t,i,k)
  local d=k=='fx_ident' and native(v)
  return ok,d and d.path or v
 end
 local function identify(t,i)
  local _,v=H.TrackFX_GetNamedConfigParm(t,i,'fx_ident')
  return native(v),js(v)
 end
 local function pins(t,f,d,pair)
  if not d.det and not d.mon then return end
  for side=0,1 do
   local ch=pair+side
   for output=0,1 do
    for half=0,1 do
     local n=ch-half*64
     local mask=pair>=2 and n>=0 and n<64 and (1<<n) or 0
     H.TrackFX_SetPinMappings(t,f,output,2+side+half*0x1000000,mask&0xffffffff,(mask>>32)&0xffffffff)
    end
   end
  end
 end
 function M.add(t,name,rec,pos)
  local d=not rec and pos<0 and js(name)
  if d and M.available() and d.name and M.selected() then
   local f=H.TrackFX_AddByName(t,d.name,false,pos)
   if f>=0 then
    if identify(t,f)==d then pins(t,f,d,0);return f end
    H.TrackFX_Delete(t,f)
   end
  end
  if d and not M.legacy() then return -1 end
  return H.TrackFX_AddByName(t,name,rec,pos)
 end
 local alphabet='ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/'
 local function encode(data)
  local result={}
  for i=1,#data,3 do
   local a,b,c=data:byte(i,i+2)
   local n=(a<<16)|((b or 0)<<8)|(c or 0)
   for shift=18,0,-6 do
    local k=((n>>shift)&63)+1
    result[#result+1]=(shift==0 and not c or shift==6 and not b)and '=' or alphabet:sub(k,k)
   end
  end
  return table.concat(result)
 end
 local function read(t,i,d)
  local p={}
  for k=1,d.n do p[k]=d.meters[k] or H.TrackFX_GetParam(t,i,k-1) end
  return p
 end
 local function apply(t,i,d,p)
  local data=encode(string.pack('<'..string.rep('d',d.n+1),64802,table.unpack(p)))
  if not H.TrackFX_SetNamedConfigParm(t,i,'clap_chunk',data)then return false end
  local ok,v=H.TrackFX_GetNamedConfigParm(t,i,'clap_chunk')
  return ok and v==data
 end
 function M.set(t,i,k,v)
  local d=identify(t,i)
  if d and k>=0 and k<d.n then
   if k+1==d.det or k+1==d.mon then
    local other=d.det
    if k+1==d.det then other=d.mon end
    local pair=v
    if other and pair<2 then pair=H.TrackFX_GetParam(t,i,other-1)end
    pins(t,i,d,pair)
   end
   -- A bypassed CLAP may never receive queued parameter events.
   if not H.TrackFX_GetEnabled(t,i) then
    local p=read(t,i,d);p[k+1]=v
    return apply(t,i,d,p)
   end
  end
  return H.TrackFX_SetParam(t,i,k,v)
 end
 local function safe(t,f,d)
  local count=d.n+(identify(t,f) and d.extra or 0)
  if H.TrackFX_GetOffline(t,f) or H.TrackFX_GetNumParams(t,f)~=count+3 then return 'Offline Or Incompatible' end
  for k=0,count+2 do
   if H.GetFXEnvelope(t,f,k,false)then return 'Automation' end
   for _,option in ipairs({'plink.active','lfo.active','acs.active','learn.midi1','learn.osc'})do
    local _,v=H.TrackFX_GetNamedConfigParm(t,f,'param.'..k..'.'..option)
    if v and v~='' and v~='0'then return 'Modulation Or Learn' end
   end
  end
  local _,parallel=H.TrackFX_GetNamedConfigParm(t,f,'parallel')
  if parallel and tonumber(parallel) and tonumber(parallel)~=0 then return 'Parallel FX' end
  if d.mon and H.TrackFX_GetParam(t,f,d.mon-1)>=2 then return 'Monitor Routing' end
 end
 local function replace(j,toNative)
  local t,i,d=j.t,j.i,j.d
  local new=H.TrackFX_AddByName(t,toNative and d.name or 'JS: '..d.path,false,-1)
  assert(new>=0,'Cannot load '..d.path)
  j.new=new
  H.TrackFX_SetEnabled(t,new,false)
  local a,b=identify(t,new)
  local src=d.n+(toNative and 0 or d.extra)
  local dst=d.n+(toNative and d.extra or 0)
  assert((toNative and a or b)==d and H.TrackFX_GetNumParams(t,new)==dst+3,'Unexpected FX for '..d.path)
  local p=read(t,i,d)
  if toNative then
   assert(apply(t,new,d,p),'State mismatch for '..d.path)
   pins(t,new,d,d.det and p[d.det] or 0)
  else
   for k=1,d.n do
    if not d.meters[k] then
     assert(H.TrackFX_SetParam(t,new,k-1,p[k]))
     assert(math.abs(H.TrackFX_GetParam(t,new,k-1)-p[k])<.00001,d.path..' parameter '..k)
    end
   end
  end
  for side=0,1 do
   for output=0,1 do
    for _,base in ipairs({0,0x1000000})do
     local lo,hi=H.TrackFX_GetPinMappings(t,i,output,base+side)
     H.TrackFX_SetPinMappings(t,new,output,base+side,lo,hi)
    end
   end
  end
  for k=1,2 do assert(H.TrackFX_SetParam(t,new,dst+k,(H.TrackFX_GetParam(t,i,src+k))))end
  local _,alias=H.TrackFX_GetNamedConfigParm(t,i,'renamed_name')
  if alias and alias~='' then assert(H.TrackFX_SetNamedConfigParm(t,new,'renamed_name',alias))end
 end
 function M.switch(toNative)
  if not toNative and not M.legacy() then return false,'Console JSFX are archived.' end
  if H.GetPlayStateEx(0)~=0 then return false,'Stop playback before switching effects.' end
  if toNative and not M.available() then return false,'ConsoleFX.clap is unavailable.' end
  local jobs,skip={},{}
  local blockedLinks={}
  for n=-1,H.CountTracks(0)-1 do
   local t=n<0 and H.GetMasterTrack(0) or H.GetTrack(0,n)
   for i=H.TrackFX_GetCount(t)-1,0,-1 do
    local a,b=identify(t,i)
    local d=toNative and b or (not toNative and a)
    if d then
     local reason=toNative and not d.name and 'Missing Plug-In' or safe(t,i,d)
     local link=d.id==prefix..'custom_comp_4000' and H.TrackFX_GetParam(t,i,14) or 0
     if reason then
      if link>=2 then blockedLinks[link//2]=true end
      skip[#skip+1]=(n<0 and 'Master' or 'Track '..(n+1))..' / '..d.path..' / '..reason
     else jobs[#jobs+1]={t=t,i=i,d=d,link=link,enabled=H.TrackFX_GetEnabled(t,i)} end
    end
   end
  end
  -- Keep both halves of a shared stereo detector on the same engine.
  for j=#jobs,1,-1 do
   if blockedLinks[jobs[j].link//2]then
    skip[#skip+1]='4000 / Linked To A Skipped Processor'
    table.remove(jobs,j)
   end
  end
  H.Undo_BeginBlock2(0)
  H.PreventUIRefresh(1)
  local committed=false
  local ok,err=pcall(function()
   for _,j in ipairs(jobs)do replace(j,toNative)end
   local removed={}
   for _,j in ipairs(jobs)do
    local t,i=j.t,j.i
    assert(H.TrackFX_Delete(t,i),'Could not replace '..j.d.path)
    committed=true
    removed[t]=(removed[t] or 0)+1
    local pos=j.new-removed[t]
    if pos~=i then H.TrackFX_CopyToTrack(t,pos,t,i,true)end
    local a,b=identify(t,i)
    assert((toNative and a or b)==j.d,'Could not restore FX order')
    H.TrackFX_SetEnabled(t,i,j.enabled)
   end
   H.GetSetMediaTrackInfo_String(H.GetMasterTrack(0),key,toNative and '1' or '0',true)
  end)
  if not ok and not committed then
   for i=#jobs,1,-1 do local j=jobs[i];if j.new then H.TrackFX_Delete(j.t,j.new)end end
  end
  H.PreventUIRefresh(-1)
  H.Undo_EndBlock2(0,'Switch Console FX Engine',-1)
  if not ok then
   if committed then H.Undo_DoUndo2(0)end
   return false,tostring(err)
  end
  return true,#jobs,skip
 end
 function M.menu(items)
  if not M.available() or not M.legacy() then return false end
  local on=M.selected()
  items[#items+1]='>Project FX Engine'
  items[#items+1]=(on and '!' or '')..'Native C++'
  items[#items+1]='<'..(on and '' or '!')..'JSFX'
  return true
 end
 function M.choose(on)
  local ok,result,skip=M.switch(on)
  if not ok then H.MB(result,'Console FX',0)
  else
   local msg=result..' effects switched. Tape has its own engine menu.'
   if #skip>0 then msg=msg..'\n\nUnchanged effects\n'..table.concat(skip,'\n')end
   H.MB(msg,'Console FX',0)
  end
 end
 return M
end
