local R=reaper
local home=debug.getinfo(1,'S').source:sub(2):match('^(.*[/\\])')..'../.cache/'
assert(R.GetResourcePath():find('Console%-REAPER%-Test') and R.CountTracks(0)==0)
R.Main_SaveProjectEx(0,home.."blank-native.rpp",0)
local f=assert(io.open(home..'native-fxrouting.log','w'))
local function log(...)f:write(table.concat({...},' '),'\n');f:flush()end
local function run()
 local E=dofile(home..'../Package/Scripts/Ehrin Stage Mixer/engine.lua')
 local M=E.nativeFX
 assert(M.available())
 assert(M.switch(true))
 R.InsertTrackAtIndex(0,false)
 local t=R.GetTrack(0,0)
 R.SetMediaTrackInfo_Value(t,'I_NCHAN',6)
 R.SetMediaTrackInfo_Value(t,'I_PERFFLAGS',2)
 local item=R.AddMediaItemToTrack(t)
 R.SetMediaItemInfo_Value(item,'D_LENGTH',90)
 local gen=R.TrackFX_AddByName(t,'JS: ConsoleNativeTest/tone.jsfx',false,-1)
 assert(gen==0)
 R.TrackFX_SetParam(t,0,1,1)
 local filter=M.add(t,'JS: Ehrin/custom_filters_Mid_Side.jsfx',false,-1)
 local bus=M.add(t,'JS: Ehrin/custom_comp_G-Bus.jsfx',false,-1)
 assert(filter==1 and bus==2)
 M.set(t,filter,2,4);M.set(t,filter,0,12)
 M.set(t,bus,24,4);M.set(t,bus,16,-12)
 coroutine.yield()
 log('pins',R.TrackFX_GetPinMappings(t,filter,1,2),R.TrackFX_GetPinMappings(t,bus,0,2))
 assert(R.TrackFX_GetPinMappings(t,filter,1,2)==16 and R.TrackFX_GetPinMappings(t,bus,0,2)==16)
 R.OnPlayButton()
 coroutine.yield()
 local gr=R.TrackFX_GetParam(t,bus,22)
 log('GR',gr)
 R.OnStopButton()
 assert(gr>1,'Sidechain did not trigger compression')
 assert(M.switch(false))
 coroutine.yield()
 assert(R.TrackFX_GetParam(t,bus,24)==4 and R.TrackFX_GetParam(t,filter,2)==4)
 log('PASS stereo sidechain send and receive on channels 5/6')
end
local co=coroutine.create(run)
local function step()
 local ok,err=coroutine.resume(co)
 if ok and coroutine.status(co)~='dead' then
  local start=R.time_precise()
  local function wait()if R.time_precise()-start<1.0 then R.defer(wait)else step()end end
  R.defer(wait);return
 end
 if not ok then log(tostring(err))else log('done')end
 f:close()
 R.Main_SaveProjectEx(0,home..'native-fxrouting.rpp',0)
 R.Main_openProject('noprompt:'..home..'blank-native.rpp')
 R.Main_OnCommand(40004,0)
end
step()
