-- Keep the persisted Drums mode ID and native command slot. All Custom tracks
-- share a module catalog. Bypassed alternatives keep their GUIDs and automation.
return function(M,R,dir)
 dir=dir or debug.getinfo(1,'S').source:sub(2):match('^(.*[/\\])')
--@windows
 local tapeMachine=dofile(dir..'tape_engine.lua')(R)
--@endwindows
 local order={'busEQ','effect','gain','filters','comp','eqA','compB','tape','eq','compC'}
 local subOrder={'busEQ','comp','eqA','filters','gain','compB','tape','eq','compC'}
 local subRank={}
 for i,k in ipairs(subOrder)do subRank[k]=i end
 local banks={eqA='eq',compB='comp',compC='comp'}
 local function slot(d)return d.bank or d.slot end
 function M.custom_sub(t)
  return t~=R.GetMasterTrack(0) and M.name(t)=='Sub-Master'
 end
 function M.custom_section(t,u,v,includeTape)
  if v<0 then return end
  if not M.custom_sub(t) then
   if M.is_effect(t) then
    if v>=619 then return end
    if M.custom_pre(t,M.drum_fx(t),'busEQ') then return v<102 and 'busEQ' or 'effect' end
    return v<517 and 'effect' or 'busEQ'
   end
   if v<102 and M.is_bus(t) then return 'busEQ' end
   if v<102 then return u<54 and 'gain' or 'filters' end
   if v<619 then
    if M.custom_pre(t,M.drum_fx(t),'eq') then return v<384 and 'eq' or 'comp' end
    return v<337 and 'comp' or 'eq'
   end
  elseif u<164 then
   if v<102 then return 'busEQ' end
   if v<337 then return 'comp' end
   if v<619 then return 'eqA' end
   if v<719 then return u<110 and 'filters' or 'gain' end
   if v<954 then return 'compB' end
  elseif v<102 then return 'tape'
  elseif v>=102 and v<619 then return v<384 and 'eq' or 'compC'
  end
 end
 local busEQ={id='customBusEQ',slot='busEQ',name='Console Custom Bus ReaEQ'}

 local tape={id='Tape',name='Silky',slot='tape',params={
  {lo=0,hi=100,step=.1,default=0,options={}},
  {lo=0,hi=100,step=.1,default=0,options={}}}}
 local catalog=dofile(dir..'custom_catalog.lua')
 -- Share the processor and ranges, but keep channel recall independent of Sub-Master Silky.
 local tapeGain={id='custom_gain_Tape',source=tape.id,name=tape.name,slot='gain',layout='1 / 2',params=tape.params}
 catalog[#catalog+1]=tapeGain
 local byID,lists,rank,byName={[busEQ.id]=busEQ,[tape.id]=tape},{},{},{}
 for i,k in ipairs(order)do rank[k]=i;lists[k]={};byName[k]={}end
 for _,d in ipairs(catalog)do
  byID[d.id]=d;byName[slot(d)][d.name]=d
  local list=lists[slot(d)];list[#list+1]=d
  d.rows={}
  for row in d.layout:gmatch('[^/]+')do
   local cells={}
   for n in row:gmatch('%S+')do cells[#cells+1]=tonumber(n) or 0 end
   d.rows[#d.rows+1]=cells
  end
 end
 -- Separate recall keys, with the same JSFX and parameter table in each bank.
 for k,base in pairs(banks)do
  for _,src in ipairs(lists[base])do
   local d=setmetatable({bank=k,id=k..'_'..src.id,source=src.id},{__index=src})
   byID[d.id]=d;byName[k][d.name]=d;lists[k][#lists[k]+1]=d
  end
 end
 local function display(d)return d.editor=='exciter' and 'Exciter / Big Bottom' or d==busEQ and 'ReaEQ' or d.name=='EQP-1A' and 'Pul-Q' or d.name end
 local function naturalName(name)
  return (name:lower():gsub('%d+',function(v)return ('%08d'):format(tonumber(v))end))
 end
 local function natural(d)return naturalName(display(d))end
 for k,list in pairs(lists)do
  if k~='effect' then table.sort(list,function(a,b)return natural(a)<natural(b)end)end
 end
 -- Bus EQ and Saturation have defaults and independent instances. Only bus EQ is required.
 local defaults={busEQ=busEQ,tape=tape}
 local function register(k,d)
  lists[k][#lists[k]+1]=d
  byName[k][d.name]=d
  byID[d.id]=d
 end
 local function option(k,src,editor)
  register(k,setmetatable({slot=k,id=k..'_'..src.id,source=src.id,editor=editor},{__index=src}))
 end
 register('busEQ',busEQ)
 option('busEQ',byName.eq['7-Band Parametric EQ'],'seven')
 local dedicated=lists.tape
 lists.tape={}
 register('tape',tape)
 option('tape',byName.gain['Transformer Saturation'],'transformer')
 option('tape',byName.gain.Color,'color')
 for _,d in ipairs(dedicated)do register('tape',d)end
 option('tape',byName.eq.Exciter,'exciter')
 -- Keep Effect automation independent of the regular channel.
 local effects=dofile(dir..'effect_models.lua')(byName,lists.comp)
 local paths={}
 for _,d in ipairs(effects)do
  byID[d.id]=d;byName.effect[d.name]=d
  paths[d.path]=true
 end
 -- Sort by visible parent, then by the same natural order used by Custom.
 table.sort(effects,function(a,b)
  local ga,gb=a.menuGroup or display(a),b.menuGroup or display(b)
  if ga~=gb then return naturalName(ga)<naturalName(gb)end
  return natural(a)<natural(b)
 end)
 lists.effect=effects
 local function ext(t,k,v)
  if k=='filters' and M.custom_sub(t) then k='subFilters' end
  if k=='gain' and M.custom_sub(t) then k='subGain' end
  local _,s=R.GetSetMediaTrackInfo_String(t,'P_EXT:EhrinStageMixer.custom_'..k,v or '',v~=nil)
  return s or ''
 end
 local function supports(t,k)
  if k=='busEQ' then return M.custom_sub(t) or M.is_bus(t) end
  if k=='effect' then return M.is_effect(t) end
  if M.is_effect(t) then return false end
  if k=="tape" or banks[k] then return M.custom_sub(t) end
  if k=='gain' or k=='filters' then return M.custom_sub(t) or not M.is_bus(t) end
  return true
 end
 -- Defaults apply only to unassigned slots. An explicit 'none' stays empty.
 local subDefaults={busEQ='7-Band Parametric EQ',gain='Silky',filters='Mid/Side',comp='LA-2A',eqA='BAX',tape='Exciter',compB='SMC 2BM',eq='EQP-1A',compC='Compactor'}
 local function selected(t,k)
  if not supports(t,k) then return end
  local s=ext(t,k)
  -- Retain pre-Silky project selections and the original FX identifiers.
  if (k=='gain' or k=='tape') and s=='Tape' then s='Silky' end
  if s=='none' then return end
  if s=='' and subDefaults[k] and M.custom_sub(t) then s=subDefaults[k] end
  if defaults[k] then return byName[k][s] or defaults[k] end
  if s=='nvelope' then s='Envelope' end -- Existing EQ and sub-bank selections
  return byName[k][s]
 end
 function M.drum_width(t,master)
  local bus=not master and M.is_bus(t)
  local sub=bus and M.custom_sub(t)
  return sub and 328 or 164,sub,bus
 end
 function M.custom_bus_owned(t,i,id,name)
  if not (id or ''):lower():find('reaeq',1,true) then return false end
  if not name then local _;_,name=R.TrackFX_GetNamedConfigParm(t,i,'renamed_name')end
  return name==busEQ.name or ext(t,'busGUID')==R.TrackFX_GetFXGUID(t,i)
 end
 function M.drum_id(id)
  local key=id:gsub('\\','/'):match('Ehrin/(custom_[^/]+)%.jsfx$')
  if id:gsub('\\','/'):match('Ehrin/Tape%.jsfx$') then return tape end
  return byID[key]
 end
 local function model(t,i)
  local _,id=R.TrackFX_GetNamedConfigParm(t,i,'fx_ident')
  if M.custom_bus_owned(t,i,id) then return busEQ end
  local path=(id or ''):gsub('\\','/'):gsub('^JS: *',''):gsub('^.*/Effects/','')
  if path:lower():match('reasamplomatic%.%w+<1920167789') then path='reasamplomatic' end
  if path:lower()=='loser/3bandsplitter' and ext(t,'splitGUID')==R.TrackFX_GetFXGUID(t,i) then
   return byID.effect_Splitter
  end
  local d=M.drum_id(path)
  if not d and not paths[path] then return end
  local _,label=R.TrackFX_GetNamedConfigParm(t,i,'renamed_name')
  local key,title=(label or ''):match('^Console %[(%w+)%] (.+)$')
  if key=='effect' then
   local variant=byName.effect[title]
   if variant and variant.path==path then return variant end
   return
  end
  if not d then return end
  if d==tape and key=='gain' then return tapeGain end
  if defaults[key] and d.slot~=key then
   local variant=byName[key][d.name]
   if variant and variant.source==d.id then return variant end
   return
  end
  if not key or (banks[key] or key)~=d.slot then return end
  return banks[key]==d.slot and byName[key][d.name] or d
 end
 M.custom_instance=model
 local function scan(t)
  local fx={models={},all={}}
  for i=0,R.TrackFX_GetCount(t)-1 do
   local d=model(t,i)
   if d then
    fx.all[d.id]=i

   end
  end
  for _,k in ipairs(order)do
   local d=selected(t,k)
   fx.models[k]=d
   if d then fx[k]=fx.all[d.id] end
  end
  fx.sc=ext(t,'sc')=='1'
  return fx
 end
 -- A native FX-window bypass or removal can bypass the Console callbacks.
 -- Reconcile only armed tracks during the normal strip rescan.
 function M.drum_fx(t)
  local fx=scan(t)
  if fx.sc and M.view(0,t)=='Drums' then M.custom_route(t,fx)end
  return fx
 end
 -- Cache only display positions. Edits always resolve the active FX again.
 function M.narrow_effect_slot(t,state)
  local d=selected(t,'effect')
  if not d then state.effect=nil;return end
  local i=state.index
  local now=R.time_precise()
  if state.effect~=d or now>=state.rescan or state.count~=R.TrackFX_GetCount(t)
     or i and R.TrackFX_GetFXGUID(t,i)~=state.fxguid then
   i=M.drum_fx(t).effect
   state.effect,state.index,state.count=d,i,R.TrackFX_GetCount(t)
   state.fxguid=i and R.TrackFX_GetFXGUID(t,i)
   state.rescan=now+1
  end
  return d,i
 end
 local function partner(t,k)
  if k=='busEQ' then return 'effect' end
  if k=='eqA' then return 'comp' end
  return M.custom_sub(t) and 'compB' or 'comp'
 end
 function M.custom_pre(t,fx,k)
  local q,c=fx[k],fx[partner(t,k)]
  if q and c then return q<c end
  local value=ext(t,'pre_'..k)
  if k=='busEQ' then return value~='0' end
  return value=='1'
 end
 -- Swap the endpoints only. Verify the entire interval before committing.
 local function swap(t,q,c)
  local first,last=math.min(q,c),math.max(q,c)
  local expected={}
  for i=first,last do expected[i]=R.TrackFX_GetFXGUID(t,i) end
  expected[first],expected[last]=expected[last],expected[first]
  R.TrackFX_CopyToTrack(t,last,t,first,true)
  if last>first+1 then
   R.TrackFX_CopyToTrack(t,first+1,t,last,true)
   -- Some hosts interpret the destination before removing the source.
   if R.TrackFX_GetFXGUID(t,last-1)==expected[last] then
    R.TrackFX_CopyToTrack(t,last,t,last-1,true)
   end
  end
  for i=first,last do
   assert(R.TrackFX_GetFXGUID(t,i)==expected[i],'Could not swap EQ and processor safely.')
  end
 end
 local function order_pair(t,fx,k,pre)
  local q,c=fx[k],fx[partner(t,k)]
  if q and c and (q<c)~=pre then swap(t,q,c)end
 end
 local function set_pre(t,fx,k,pre)
  if not fx[k] or M.custom_pre(t,fx,k)==pre then return end
  local ok,chunk=R.GetTrackStateChunk(t,'',false)
  assert(ok,'Could not snapshot Custom channel')
  local success,err=pcall(order_pair,t,fx,k,pre)
  M.end_frame()
  if not success then assert(R.SetTrackStateChunk(t,chunk,false));error(err)end
  ext(t,'pre_'..k,pre and '1' or '0')
 end
 function M.custom_toggle_pre(t,d)
  if not M.valid(t) or M.view(0,t)~='Drums' then return end
  local k=slot(d)
  if k=='busEQ' and not M.is_effect(t) then return end
  local fx=scan(t)
  if fx.models[k]~=d or not fx[k] then return end
  local pre=not M.custom_pre(t,fx,k)
  for _,tr in ipairs(M.control_targets(t))do
   if tr==t then set_pre(t,fx,k,pre)
   elseif M.valid(tr) and M.view(0,tr)=='Drums' and not M.custom_sub(tr)
      and supports(tr,k) and (k~='busEQ' or M.is_effect(tr)) then
    set_pre(tr,scan(tr),k,pre)
   end
  end
 end
 function M.drum_ready(t)
  local fx=scan(t)
  if M.custom_sub(t) then
   local last=-1
   for _,k in ipairs(subOrder)do
    if fx[k] then
     if fx[k]<=last then return false end
     last=fx[k]
    end
   end
  end
  -- A rename can change the layout without adding or removing an FX instance.
  for id,i in pairs(fx.all)do
   local d=byID[id]
   local k=slot(d)
   if k~='eq' and k~='comp' and R.TrackFX_GetEnabled(t,i)~=M.custom_active(t,i) then return false end
  end
  for _,k in ipairs(order)do if fx.models[k] and not fx[k] then return false end end
  return true
 end
 local function loadClick(t,f,path)
  return R.TrackFX_SetNamedConfigParm(t,f,'FILE0',path)
     and R.TrackFX_SetNamedConfigParm(t,f,'DONE','')
 end
 function M.click_file(t,f)
  if not f then return '' end
  local _,file=R.TrackFX_GetNamedConfigParm(t,f,'FILE0')
  return (file or ''):match('[^/\\]+$') or ''
 end
 function M.import_click(t)
  local ok,path=R.GetUserFileNameForRead('','Import Click Sound','')
  if not ok or not M.valid(t) then return end
  local fx=scan(t)
  if not fx.effect or not fx.models.effect.sampler then return end
  local source=R.PCM_Source_CreateFromFile(path)
  if not source then R.ShowMessageBox('Choose a readable audio file.','Custom Click',0);return end
  R.PCM_Source_Destroy(source)
  if loadClick(t,fx.effect,path) then
   R.Undo_OnStateChangeEx('Import Click Sound',2,-1)
  else R.ShowMessageBox('Could not load this sound.','Custom Click',0)end
 end
 local function insert(t,d,fx)
  if d.splitter then M.split_channels(t) end
--@windows
  local pos=tapeMachine.find(t) or R.TrackFX_GetCount(t)
--@endwindows
--@portable   local pos=R.TrackFX_GetCount(t)
  local ranks=M.custom_sub(t) and subRank or rank
  for id,i in pairs(fx.all)do
   local other=ranks[slot(byID[id])]
   if other and other>ranks[slot(d)] then pos=math.min(pos,i) end
  end
  -- Keep alternatives next to the active slot, even if a manual FX lies beside it.
  if defaults[slot(d)] and fx[slot(d)] then pos=fx[slot(d)]+1 end
  local f=R.TrackFX_AddByName(t,d.sampler and 'ReaSamplOmatic5000 (Cockos)' or d==busEQ and 'ReaEQ (Cockos)' or 'JS: '..(d.path or 'Ehrin/'..(d.source or d.id)..'.jsfx'),false,-1000-pos)
  if d~=busEQ and f>=0 then
   R.TrackFX_SetNamedConfigParm(t,f,'renamed_name','Console ['..slot(d)..'] '..display(d))
  end
  if d==busEQ and f>=0 then
   R.TrackFX_SetNamedConfigParm(t,f,'renamed_name',d.name)
   ext(t,'busGUID',R.TrackFX_GetFXGUID(t,f))
  end
  assert(f>=0 and model(t,f)==d,'Could not load '..d.name..' '..d.slot)
  if d.splitter then
   for pin=0,5 do
    assert(R.TrackFX_SetPinMappings(t,f,1,pin,1<<pin,0),'Could not assign splitter outputs')
   end
  end
  R.TrackFX_SetEnabled(t,f,false)
  if d.sampler then
   assert(R.TrackFX_SetNamedConfigParm(t,f,'MODE','2'))
   local path=R.GetResourcePath()..'/Data/Console/Reaper Click.wav'
   if R.file_exists(path) then assert(loadClick(t,f,path))end
  end
  if d.initial then
   for n,v in ipairs(d.initial)do
    assert(R.TrackFX_SetParam(t,f,n-1,v)~=false,'Could not configure '..d.name)
    R.TrackFX_EndParamEdit(t,f,n-1)
   end
  end
  return f
 end
 -- Move recalled instances with their automation, preserving all other FX order.
 local function order_sub(t,fx)
  if not M.custom_sub(t) then return fx end
  -- Exchange only the selected endpoints. Leave user inserts and dormant FX in place.
  local positions={}
  for _,k in ipairs(subOrder)do
   if fx[k] then positions[#positions+1]=fx[k] end
  end
  table.sort(positions)
  local n=0
  for _,k in ipairs(subOrder)do
   if fx[k] then
    n=n+1
    if fx[k]~=positions[n] then
     swap(t,fx[k],positions[n])
     fx=scan(t)
     assert(fx[k]==positions[n],'Could not order Sub-Master '..k)
    end
   end
  end
  return fx
 end
 function M.drum_stage(t,roleChanged)
  local fx=scan(t)
  -- Remember the empty-slot preference before recreating a missing processor.
  local restore=fx.models.effect and (not fx.busEQ or not fx.effect)
  local pre=restore and M.custom_pre(t,fx,'busEQ')
  local activate=fx.models.busEQ and (roleChanged or not fx.busEQ)
  for _,k in ipairs(order)do
   local d=fx.models[k]
   if d and not fx[k] then insert(t,d,fx);fx=scan(t)end
  end
  fx=order_sub(t,fx)
  if activate then
   local chosen=fx.models.busEQ
   ext(t,'busEQ',chosen.name)
   ext(t,'in_'..chosen.id,'1')
   R.TrackFX_SetEnabled(t,fx.busEQ,true)
  end
  if restore then order_pair(t,fx,'busEQ',pre) end
 end
 local allowed=M.classic_allowed
 function M.classic_allowed(t,mode,i)
  if mode~='Drums' then return allowed(t,mode,i)end
  local d=model(t,i)
  return d and t~=R.GetMasterTrack(0) and selected(t,slot(d))==d or false
 end
 function M.custom_active(t,i)
  local d=model(t,i)
  if not d or t==R.GetMasterTrack(0) or selected(t,slot(d))~=d then return false end
  local state=ext(t,'in_'..d.id)
  if state=='' then
   return d.bank=='effect' or defaults[slot(d)]~=nil or d.slot=='gain' or d.slot=='filters'
    or (M.custom_sub(t) and subDefaults[slot(d)]==d.name)
  end
  return state=='1'
 end
 local function each_custom(targets,k,apply)
  for _,t in ipairs(targets)do
   if t~=R.GetMasterTrack(0) and M.valid(t) and M.view(0,t)=='Drums' and supports(t,k) then
    apply(t)
   end
  end
 end
 -- Offset zero uses the normal audio path. One keeps the filters off
 -- the program while the compressor is out, without emitting a key.
 function M.custom_sc_available(fx)
  return fx.filters and fx.comp and fx.models.comp.detector and fx.filters<fx.comp
 end
 function M.custom_route(t,fx)
  if t==R.GetMasterTrack(0) or not fx and ext(t,'sc')=='' then return end
  fx=fx or scan(t)
  local tap,pair=0,0
  -- Keep the requested route while bypassed, but disconnect its audio.
  local available=M.custom_sc_available(fx)
  if fx.sc and available and R.TrackFX_GetEnabled(t,fx.filters) then
   tap=1
   if R.TrackFX_GetEnabled(t,fx.comp) then
    local width=math.max(2,R.GetMediaTrackInfo_Value(t,'I_NCHAN'))
    pair=tonumber(ext(t,'sc_pair')) or width
    if pair<2 or pair%2~=0 or pair+2>width then
     pair=width
     if pair>126 or R.SetMediaTrackInfo_Value(t,'I_NCHAN',pair+2)==false then
      pair=0
      R.MB('Filter SC needs an available stereo pair.','Console',0)
     else ext(t,'sc_pair',tostring(pair))end
    end
    tap=pair
   end
  end
  if not available and fx.sc then fx.sc=false;ext(t,'sc','0')end
  -- Reset inactive alternatives too, so a later recall cannot consume a stale key.
  for id,i in pairs(fx.all)do
   local d=byID[id]
   if d.detector and not d.bank then
    local v=i==fx.filters and tap or i==fx.comp and pair or 0
    if R.TrackFX_GetParam(t,i,d.detector-1)~=v then
     R.TrackFX_SetParam(t,i,d.detector-1,v)
    end
   end
  end
 end
 function M.custom_sc(source,on)
  each_custom(M.control_targets(source),'filters',function(t)
   local fx=scan(t)
   if M.custom_sc_available(fx) then
    ext(t,'sc',on and '1' or '0')
    M.custom_route(t)
   end
  end)
  M.end_frame()
 end
 function M.custom_enable(source,d,on)
  -- Link by slot so each strip keeps its own processor and recall state.
  each_custom(M.control_targets(source),slot(d),function(t)
   local fx=scan(t)
   local f=fx[slot(d)]
   if f and (t~=source or fx.models[slot(d)]==d) then
    R.TrackFX_SetEnabled(t,f,on)
    ext(t,'in_'..fx.models[slot(d)].id,on and '1' or '0')
    if slot(d)=='filters' or slot(d)=='comp' then M.custom_route(t)end
   end
  end)
 end
 function M.custom_select(t,k,d)
  if not supports(t,k) then return end
  assert(M.valid(t) and M.view(0,t)=='Drums' and (not d or slot(d)==k))
  local fx=scan(t)
  if d==fx.models[k] and (not d or fx[k]) then return end
  local ok,chunk=R.GetTrackStateChunk(t,'',false)
  assert(ok,'Could not snapshot Custom channel')
  local pair=(k=='effect' or k=='busEQ' and M.is_effect(t)) and 'busEQ' or k=='eqA' and 'eqA' or k=='eq' and 'eq'
   or k=='comp' and (M.custom_sub(t) and 'eqA' or 'eq') or k=='compB' and 'eq'
  if M.custom_sub(t) then pair=nil end
  local pre=pair and M.custom_pre(t,fx,pair)
  local success,err=pcall(function()
   local linked=false
   if d and d.splitter then
    M.split_channels(t)
    if not fx.all[d.id] then
     local existing=M.split_existing(t)
     if existing then
      ext(t,'splitGUID',existing)
      linked=true
      fx=scan(t)
     end
    end
   end
   if d and not fx.all[d.id] then
    insert(t,d,fx);fx=scan(t)
   elseif d and d.id=='effect_Roominator' then
    -- A module selected again can reuse a bypassed JSFX. Use the same defaults as a fresh insert.
    local index=fx.all[d.id]
    for n,v in ipairs(d.initial)do
     assert(R.TrackFX_SetParam(t,index,n-1,v)~=false,'Could not configure Roominator')
     R.TrackFX_EndParamEdit(t,index,n-1)
    end
   end
   -- Exchange only the selected and dormant endpoints, including after a Pre swap.
   if d and defaults[k] and fx[k] and fx[k]~=fx.all[d.id] then
    swap(t,fx[k],fx.all[d.id])
    fx=scan(t)
   end
   local enable=d and ext(t,'in_'..d.id)~='0'
   for id,i in pairs(fx.all)do
    if slot(byID[id])==k then
     local on=byID[id]==d and enable
     if R.TrackFX_GetEnabled(t,i)~=on then R.TrackFX_SetEnabled(t,i,on)end
    end
   end
   ext(t,k,d and d.name or 'none')
   if d then ext(t,'in_'..d.id,enable and '1' or '0')end
   if pair and not linked then
    order_pair(t,scan(t),pair,pre)
    ext(t,'pre_'..pair,pre and '1' or '0')
   end
   if M.custom_sub(t) then order_sub(t,scan(t))end
   if k=='filters' or k=='comp' then M.custom_route(t)end
  end)
  M.end_frame()
  if not success then assert(R.SetTrackStateChunk(t,chunk,false));error(err)end
 end
 local function change_module(targets,k,d)
  if R.GetPlayStateEx(0)&5~=0 then R.MB('Stop playback before changing modules.','Custom',0);return end
  R.Undo_BeginBlock2(0)
  local ok,err=pcall(each_custom,targets,k,function(tr)M.custom_select(tr,k,d)end)
  R.Undo_EndBlock2(0,'Change Custom '..k,-1)
  if not ok then R.MB(tostring(err),'Custom',0)end
 end
 function M.custom_shortcut(t,k,remove)
  local fx=scan(t)
  local d=fx.models[k]
  if not d then return end
  if remove then
   change_module(M.control_targets(t),k,nil)
  elseif fx[k] then
   local on=not R.TrackFX_GetEnabled(t,fx[k])
   R.Undo_BeginBlock2(0)
   local ok,err=pcall(M.custom_enable,t,d,on)
   R.Undo_EndBlock2(0,'Toggle Custom '..k,-1)
   if not ok then R.MB(tostring(err),'Custom',0)end
  end
 end
 function M.custom_menu(t,k)
  if not supports(t,k) then return end
  local targets=M.control_targets(t)
  local current=scan(t).models[k]
  local list,items=lists[k],{}
  -- gfx.showmenu counts only selectable rows. Close each group on its last leaf.
  for i,d in ipairs(list)do
   local group=k=='effect' and d.menuGroup
   if group and (i==1 or list[i-1].menuGroup~=group) then
    items[#items+1]='>'..group
   end
   local last=group and (i==#list or list[i+1].menuGroup~=group)
   items[#items+1]=(last and '<' or '')..(d==current and '!' or '')..display(d)
  end
  items[#items+1]=(not current and '!' or '')..'No Module'
--@windows
  local engines=M.nativeFX and M.nativeFX.menu(items)
--@endwindows
  gfx.x,gfx.y=gfx.mouse_x,gfx.mouse_y
  local index=gfx.showmenu(table.concat(items,'|'))
  if index<=0 then return end
--@windows
  if engines and index>#list+1 then M.nativeFX.choose(index==#list+2);return end
--@endwindows
  change_module(targets,k,list[index])
 end
 -- Resolve a button value once on the clicked strip. Only parameter writes
 -- to the same module and slot are shared, never navigation or knob drags.
 local buttonSource
 function M.custom_button(t,click)
  local previous=buttonSource
  buttonSource=t
  local ok,err=pcall(click)
  buttonSource=previous
  if not ok then error(err,0)end
 end
 local function write_param(t,d,n,v)
  if not M.valid(t) or M.view(0,t)~='Drums' then return end
  local fx=scan(t)
  if fx.models[slot(d)]~=d or not fx[slot(d)] then return end
  local p=d.params[n]
  if d.name=='Smooth' and n<=2 then
   local other=R.TrackFX_GetParam(t,fx[slot(d)],2-n)
   v=n==1 and math.min(v,other-1) or math.max(v,other+1)
  elseif d.splitter then
   local other=R.TrackFX_GetParam(t,fx.effect,2-n)
   v=n==1 and math.min(v,other-1) or math.max(v,other+1)
  end
  if p.step>0 then v=p.lo+math.floor((v-p.lo)/p.step+.5)*p.step end
  v=math.max(p.lo,math.min(p.hi,v))
  if d.sampler then
   local other=math.floor(R.TrackFX_GetParam(t,fx.effect,8-n)*127+.5)
   v=(n==4 and math.min(v,other) or math.max(v,other))/127
  end
  R.TrackFX_SetParam(t,fx[slot(d)],n-1,v)
  R.TrackFX_EndParamEdit(t,fx[slot(d)],n-1)
 end
 function M.custom_write(t,d,n,v)
  if buttonSource~=t then return write_param(t,d,n,v)end
  for _,tr in ipairs(M.control_targets(t))do write_param(tr,d,n,v)end
 end
end
