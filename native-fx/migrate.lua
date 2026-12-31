local R=reaper
local home=debug.getinfo(1,'S').source:sub(2):match('^(.*[/\\])')..'../.cache/'
assert(R.GetResourcePath():find('Console%-REAPER%-Test') and R.CountTracks(0)==0)
R.Main_SaveProjectEx(0,home.."blank-native.rpp",0)
local f=assert(io.open(home..'native-fxmigrate.log','w'))
local function log(...)f:write(table.concat({...},' '),'\n');f:flush()end
local function run()
 local E=dofile(home..'../Package/Scripts/Ehrin Stage Mixer/engine.lua')
 local M=E.nativeFX
 assert(M.available())
 local stems={}
 for i=0,65535 do
  local ok,name,id=R.EnumInstalledFX(i)
  if not ok then break end
  local stem=id:match('^com%.ehrin%.console%.fx%.(.+)')
  if stem then stems[#stems+1]=stem end
 end
 assert(#stems==88)
 local function switch(on,count)
  local ok,n,skip=M.switch(on)
  assert(ok,n)
  assert(n==count,tostring(n)..' '..table.concat(skip,','))
 end
 local function check(t,list,on)
  assert(R.TrackFX_GetCount(t)==#list)
  for i,stem in ipairs(list)do
   local _,id=R.TrackFX_GetNamedConfigParm(t,i-1,'fx_ident')
   local _,alias=R.TrackFX_GetNamedConfigParm(t,i-1,'renamed_name')
   assert(id==(on and 'com.ehrin.console.fx.'..stem or 'Ehrin/'..stem..'.jsfx'),stem..' got '..id)
   assert(alias=='Test '..stem and R.TrackFX_GetEnabled(t,i-1)==(i%2==0),'alias or bypass '..stem)
  end
 end
 R.InsertTrackAtIndex(0,false)
 local t=R.GetTrack(0,0)
 for base=1,#stems,8 do
  local list={}
  for i=base,math.min(#stems,base+7) do
   local stem=stems[i]
   local k=R.TrackFX_AddByName(t,'JS: Ehrin/'..stem..'.jsfx',false,-1)
   assert(k==#list,stem)
   list[#list+1]=stem
   R.TrackFX_SetNamedConfigParm(t,k,'renamed_name','Test '..stem)
   R.TrackFX_SetEnabled(t,k,#list%2==0)
  end
  switch(true,#list);coroutine.yield();check(t,list,true)
  switch(false,#list);coroutine.yield();check(t,list,false)
  for i=#list-1,0,-1 do R.TrackFX_Delete(t,i)end
  log('round trip',base+#list-1)
 end
 R.Undo_BeginBlock2(0)
 local items={{'custom_comp_G-Bus',16,-6,'Console [comp] G-Bus'},{'Roominator',3,68,'Console [effect] Roominator'},{'custom_comp_True_Peak_Limit',1,-1.4,'Console [compC] True Peak Limit'}}
 for i,row in ipairs(items)do
  local k=R.TrackFX_AddByName(t,'JS: Ehrin/'..row[1]..'.jsfx',false,-1)
  R.TrackFX_SetNamedConfigParm(t,k,'renamed_name',row[4])
  R.TrackFX_SetParam(t,k,row[2],row[3])
  R.TrackFX_SetEnabled(t,k,i~=2)
 end
 assert(R.TrackFX_SetParam(t,0,26,.81))
 R.Undo_EndBlock2(0,'Prepare fixture',-1)
 log('before',R.TrackFX_GetParam(t,2,1),select(2,R.TrackFX_GetNamedConfigParm(t,2,'renamed_name')))
 coroutine.yield()
 switch(true,3);coroutine.yield()
 log('after',R.TrackFX_GetParam(t,2,1),select(2,R.TrackFX_GetNamedConfigParm(t,2,'renamed_name')))
 R.Undo_DoUndo2(0);coroutine.yield()
 log('undo',R.TrackFX_GetParam(t,2,1),select(2,R.TrackFX_GetNamedConfigParm(t,2,'renamed_name')))
 assert(select(2,R.TrackFX_GetNamedConfigParm(t,0,'fx_ident'))=='Ehrin/custom_comp_G-Bus.jsfx')
 switch(true,3);coroutine.yield()
 assert(M.set(t,1,3,55));items[2][3]=55
 R.Main_SaveProjectEx(0,home..'native-fx-recall.rpp',0)
 R.Main_openProject('noprompt:'..home..'native-fx-recall.rpp')
 coroutine.yield()
 t=R.GetTrack(0,0)
 assert(M.selected())
 for i,row in ipairs(items)do
  assert(math.abs(R.TrackFX_GetParam(t,i-1,row[2])-row[3])<.00001,'recall '..row[1])
  local d=E.custom_instance(t,i-1)
  log(row[1],d and d.name or 'unknown')
  assert(d,row[1])
 end
 assert(math.abs(R.TrackFX_GetParam(t,0,26)-.81)<.00001)
 local master=R.GetMasterTrack(0)
 local k=M.add(master,'JS: Ehrin/custom_comp_True_Peak_Limit.jsfx',false,-1)
 assert(select(2,R.TrackFX_GetNamedConfigParm(master,k,'fx_ident'))=='com.ehrin.console.fx.custom_comp_True_Peak_Limit')
 assert(R.GetFXEnvelope(t,1,0,true))
 switch(false,3)
 assert(select(2,R.TrackFX_GetNamedConfigParm(t,1,'fx_ident'))=='com.ehrin.console.fx.Roominator')
 log('PASS recall, undo, wet, aliases, bypass, master, automation guard')
end
local co=coroutine.create(run)
local function step()
 local ok,err=coroutine.resume(co)
 if ok and coroutine.status(co)~='dead' then
  local start=R.time_precise()
  local function wait()if R.time_precise()-start<.15 then R.defer(wait)else step()end end
  R.defer(wait);return
 end
 if not ok then log(tostring(err))else log('done')end
 f:close()
 R.Main_SaveProjectEx(0,home..'native-fxmigrate.rpp',0)
 R.Main_openProject('noprompt:'..home..'blank-native.rpp')
 R.Main_OnCommand(40004,0)
end
step()
