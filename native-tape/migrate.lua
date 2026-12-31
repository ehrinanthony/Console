local R=reaper
local home=debug.getinfo(1,'S').source:sub(2):match('^(.*[/\\])')..'../.cache/'
assert(R.GetResourcePath():find('Console%-REAPER%-Test') and R.CountTracks(0)==0)
R.Main_SaveProjectEx(0,home.."blank-native.rpp",0)
local f=assert(io.open(home..'native-migrate.log','w'))
local function log(...)f:write(table.concat({...},' '),'\n');f:flush()end
local function run()
 local M=dofile(home..'../Package/Scripts/Ehrin Stage Mixer/tape_engine.lua')(R)
 log(M.engine())
 assert(M.engine()=='native')
 for i=0,1 do
  R.InsertTrackAtIndex(i,false)
  local t=R.GetTrack(0,i)
  assert(R.TrackFX_AddByName(t,'JS: Ehrin/Console_Tape.jsfx',false,-1)==0)
  for _,kv in ipairs{{1,4.75},{17,1},{18,i+1},{25,555555},{10,1},{41,.75}}do assert(R.TrackFX_SetParam(t,0,kv[1],kv[2]))end
  R.TrackFX_SetEnabled(t,0,i==0)
  assert(R.TrackFX_AddByName(t,'ReaEQ',false,-1)==1)
 end
 local function check(name)
  coroutine.yield()
  assert(M.engine()==name)
  for i=0,1 do
   local t=R.GetTrack(0,i)
   log(name,i,select(2,R.TrackFX_GetNamedConfigParm(t,0,'fx_ident')),R.TrackFX_GetParam(t,0,41))
   assert(M.find(t)==0 and R.TrackFX_GetCount(t)==2 and R.TrackFX_GetEnabled(t,0)==(i==0))
   for _,kv in ipairs{{1,4.75},{17,1},{18,i+1},{25,555555},{10,1},{41,.75}}do
    assert(math.abs(R.TrackFX_GetParam(t,0,kv[1])-kv[2])<.00001,'Wrong value '..kv[1])
   end
  end
 end
 check('jsfx')
 assert(M.switchEngine('native'))
 check('native')
 R.Undo_DoUndo2(0)
 check('jsfx')
 assert(M.switchEngine('native'))
 check('native')
 R.Main_SaveProjectEx(0,home..'recall-native.rpp',0)
 R.Main_openProject('noprompt:'..home..'recall-native.rpp')
 check('native')
 assert(M.switchEngine('jsfx'))
 check('jsfx')
 assert(R.GetFXEnvelope(R.GetTrack(0,1),0,1,true))
 local ok,err=M.switchEngine('native')
 assert(not ok and err:find('automation'))
 check('jsfx')
 log('PASS migration, recall and automation guard')
 R.Main_SaveProjectEx(0,home..'guard-native.rpp',0)
 R.Main_openProject('noprompt:'..home..'blank-native.rpp')
 for i=0,30 do R.InsertTrackAtIndex(i,false)end
 local function master(k,v)M.set(M.controller(R.GetMasterTrack(0)),k,v)end
 master('machine',1)
 coroutine.yield()
 master('crosstalk',true)
 coroutine.yield()
 master('enabled',true)
 coroutine.yield()
 local reel
 for i=0,30 do
  local t=R.GetTrack(0,i)
  assert(M.find(t)==0 and R.TrackFX_GetEnabled(t,0))
  local function get(k)return (R.TrackFX_GetParam(t,0,k))end
  reel=reel or get(25)
  assert(get(17)==1 and get(10)==1 and reel==get(25) and reel>0,'routing '..i)
  assert(R.GetMediaTrackInfo_Value(t,'I_PERFFLAGS')&2==2,'anticipation')
  assert(select(2,R.TrackFX_GetNamedConfigParm(t,0,'pdc'))=='1031','latency')
 end
 for _,on in ipairs{false,true}do
  master('crosstalk',on)
  coroutine.yield()
  for i=0,30 do
   local t=R.GetTrack(0,i)
   assert(R.TrackFX_GetParam(t,0,10)==(on and 1 or 0),'Bleed switch '..i)
   local _,pdc=R.TrackFX_GetNamedConfigParm(t,0,'pdc')
   assert(pdc==(on and '1031' or '7'),'PDC '..i..' '..pdc)
  end
 end
 log('PASS 31 linked native instances with shared Bleed and PDC switching')
end
local co=coroutine.create(run)
local function step()
local ok,err=coroutine.resume(co)
if ok and coroutine.status(co)~='dead' then
 local start=R.time_precise()
 local function wait()if R.time_precise()-start<.35 then R.defer(wait)else step()end end
 R.defer(wait);return
end
if not ok then log(tostring(err))end
f:close()
R.Main_SaveProjectEx(0,home..'native-migrate.rpp',0)
R.Main_openProject('noprompt:'..home..'blank-native.rpp')
R.Main_OnCommand(40004,0)

end
step()
