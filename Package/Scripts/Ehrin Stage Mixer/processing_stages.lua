-- Presets own instances, never the processor files. A manual insert has no Console tag.
return function(M,R,dir)
local catalog={}
for _,d in ipairs(dofile(dir..'custom_catalog.lua'))do catalog[d.id]=d end
local function ext(t,k,v)
 local _,s=R.GetSetMediaTrackInfo_String(t,'P_EXT:EhrinStageMixer.'..k,v or '',v~=nil)
 return s or ''
end
dofile(dir..'routing4000.lua')(M,R,ext)
-- Input, filters, dynamics, EQ, output. Bus-only dynamics are marked with *.
local chains={
 Abbey={'Abbey','Abbey','Abbey','Abbey'},
 ATB={'ATB',false,'*1176','ATB'},
 Avalon={'737','737','737','737','737_Output'},
 ['80']={'80','80','*2254','1073'},
 ['610']={'610',false,'*176','610-A'},
 API={'2448',false,'*2500','550'},
 ['A-Range']={'A-Range','A-Range','*9146','A-Range'},
 ISA={'ISA','ISA','*130','ISA_110'},
}
M.uv_specs=catalog.custom_eq_UV.params
local slots={'gain','filters','comp','eq','gain'}
local roles={'input','filters','comp','eq','output'}
function M.module_chain(t,mode)
 local models=chains[mode]
 if mode=='API' and M.classic_bus(t) then models={'2448',false,'*2500','560'} end
 if mode=='4000' then
  local color=({'Brown','Black','Pink','UV'})[M.model(t)+1]
  local filters=color=='UV' and 'Pink' or color
  models={'Jensen',filters,M.is_bus(t) and 'G-Bus' or '4000',color}
 end
 local list={}
 if not models or t==R.GetMasterTrack(0) then return list end
 for n,name in ipairs(models)do
  if name and (name:sub(1,1)~='*' or M.classic_bus(t)) then
   local id='custom_'..slots[n]..'_'..name:gsub('^%*','')
   assert(catalog[id],id)
   list[#list+1]=roles[n];list[roles[n]]=id
  end
 end
 if mode=='4000' and not M.is_bus(t) then M.ssl_order(t,list)
 elseif (mode=='4000' or mode=='Avalon') and ext(t,mode..'_pre')=='1' then
  list[3],list[4]=list[4],list[3]
 end
 return list
end
local function owner(t,i)
 local _,path=R.TrackFX_GetNamedConfigParm(t,i,'fx_ident')
 local id=(path or ''):gsub('\\','/'):match('Ehrin/(custom_[^/]+)%.jsfx$')
 if not catalog[id] then return end
 local _,tag=R.TrackFX_GetNamedConfigParm(t,i,'renamed_name')
 local mode,role=(tag or ''):match('^Console / ([^/]+) / (%w+) / ')
 if chains[mode] or mode=='4000' then return mode,role,id end
end
function M.fx_family(t,i)
 local mode=owner(t,i)
 if mode then return mode end
 if M.custom_instance(t,i) then return 'Drums' end
end
function M.stage_find(t,mode,role,row)
 -- During drawing, walk the chain only as far as needed and reuse earlier
 -- matches for the other controls. Edits never receive a display row.
 if row then
  local scan=row.stages
  if not scan or scan.mode~=mode then
   scan={mode=mode,plan=M.module_chain(t,mode),next=0,count=R.TrackFX_GetCount(t),found={}}
   row.stages=scan
  end
  if not scan.plan[role] then return -1 end
  while not scan.found[role] and scan.next<scan.count do
   local i=scan.next
   scan.next=i+1
   local m,r,id=owner(t,i)
   if m==mode and scan.plan[r]==id and not scan.found[r] then scan.found[r]=i end
  end
  return scan.found[role] or -1
 end
 local id=M.module_chain(t,mode)[role]
 if id then
  for i=0,R.TrackFX_GetCount(t)-1 do
   local m,r,key=owner(t,i)
   if m==mode and role==r and id==key then return i end
  end
 end
 return -1
end
function M.classic_allowed(t,mode,i)
 local m,r,key=owner(t,i)
 return m==mode and M.module_chain(t,mode)[r]==key
end
function M.stages_ready(t,mode)
 -- Restage older UV strips once, even if a bypassed Pink bank already exists.
 if mode=='4000' and M.model(t)==3 and ext(t,'4000_uv_filters')~='' then return false end
 for _,role in ipairs(M.module_chain(t,mode))do
  if M.stage_find(t,mode,role)<0 then return false end
 end
 return true
end
function M.stage_modules(t,mode)
 M.end_frame()
 local plan=M.module_chain(t,mode)
 -- Insert backwards so adding a bus compressor also works on a complete input strip.
 local nextIndex=R.TrackFX_GetCount(t)
 for n=#plan,1,-1 do
  local role=plan[n]
  local id=plan[role]
  local f=M.stage_find(t,mode,role)
  if f<0 then
   f=R.TrackFX_AddByName(t,'JS: Ehrin/'..id..'.jsfx',false,-1000-nextIndex)
   assert(f>=0,'Cannot Load '..id)
   R.TrackFX_SetNamedConfigParm(t,f,'renamed_name','Console / '..mode..' / '..role..' / '..catalog[id].name)
   assert(M.stage_find(t,mode,role)==f,'Cannot Identify '..id)
   if mode=='Abbey' and role=='comp' or mode=='ATB' and role=='comp' or mode=='4000' and (role=='input' or id=='custom_comp_4000') then
    R.TrackFX_SetEnabled(t,f,false)
   end
   if mode=='ATB' and M.atb_switch_defaults[role] then
    -- Only initialize a new ATB stage. Recalled stages and Custom share the
    -- same JSFX files but must retain their own settings.
    for p,v in pairs(M.atb_switch_defaults[role])do R.TrackFX_SetParam(t,f,p,v)end
   end
   if mode=='Avalon' and role=='filters' then R.TrackFX_SetParam(t,f,5,0)end
  elseif f>=nextIndex then
   R.TrackFX_CopyToTrack(t,f,t,nextIndex,true)
   f=nextIndex
  end
  nextIndex=f
 end
 if mode=='4000' and M.model(t)==3 and ext(t,'4000_uv_filters')~='' then
  ext(t,'4000_uv_filters','')
 end
 if mode=='4000' and not M.is_bus(t) then M.ssl_place(t)end
end
function M.route4000(t)
 if t==R.GetMasterTrack(0) then return end
 local filter=M.stage_find(t,'4000','filters')
 if M.is_bus(t) then
  if filter>=0 and R.TrackFX_GetParam(t,filter,5)~=0 then R.TrackFX_SetParam(t,filter,5,0)end
  return
 end
 local comp=M.stage_find(t,'4000','comp')
 if filter<0 or comp<0 then return end
 M.ssl_route(t)
 local pair=0
 if ext(t,'4000_sc')=='1' and R.TrackFX_GetEnabled(t,comp) and R.TrackFX_GetEnabled(t,filter) then
  local width=math.max(2,R.GetMediaTrackInfo_Value(t,'I_NCHAN'))
  pair=tonumber(ext(t,'4000_pair')) or width
  if width<pair+2 then
   pair=width
   if pair>126 or not R.SetMediaTrackInfo_Value(t,'I_NCHAN',pair+2) then
    ext(t,'4000_sc','0')
    R.MB('Filter SC needs an available stereo pair.','Console',0)
    pair=0
   end
  end
  if pair>0 then ext(t,'4000_pair',tostring(pair))end
 end
 -- With dynamics bypassed, leave the program dry and emit no detector audio.
 local tap=pair==0 and ext(t,'4000_sc')=='1' and 1 or pair
 for _,target in ipairs({{filter,5,tap},{comp,12,pair}})do
  if R.TrackFX_GetParam(t,target[1],target[2])~=target[3] then R.TrackFX_SetParam(t,target[1],target[2],target[3])end
 end
end
function M.stage_sc(t,on)
 ext(t,'4000_sc',on and '1' or '0')
 M.stage_modules(t,'4000')
 M.route4000(t)
end
function M.stage_pre(t,mode,on)
 ext(t,mode..'_pre',on and '1' or '0')
 M.stage_modules(t,mode)
end
function M.stage_read(t,mode,role,p,default)
 local f=M.stage_find(t,mode,role)
 if f<0 then return default or 0 end
 return (R.TrackFX_GetParam(t,f,p))
end
function M.stage_ensure(t,mode,role)
 local f=M.stage_find(t,mode,role)
 if f<0 then M.stage_modules(t,mode);f=M.stage_find(t,mode,role)end
 return f
end
function M.stage_write(t,mode,role,p,v)
 local f=M.stage_ensure(t,mode,role)
 if f<0 then return end
 R.TrackFX_SetParam(t,f,p,v)
 R.TrackFX_EndParamEdit(t,f,p)
end
end
