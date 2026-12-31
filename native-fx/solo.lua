-- Portable Dummy Audio regression. Independent tones go to opposite master channels.
local R=reaper
local home=debug.getinfo(1,'S').source:sub(2):match('^(.*[/\\])')..'../.cache/'
assert(R.GetResourcePath():find('Console%-REAPER%-Test') and R.CountTracks(0)==0)
R.Main_SaveProjectEx(0,home..'blank-native.rpp',0)
local f=assert(io.open(home..'native-fxsolo.log','w'))
local function log(...)f:write(table.concat({...},' '),'\n');f:flush()end
local function run()
 local M=dofile(home..'../Package/Scripts/Ehrin Stage Mixer/engine.lua')
 local master=R.GetMasterTrack(0)
 R.gmem_attach('ConsoleSoloTest')
 assert(R.TrackFX_AddByName(master,'JS: ConsoleNativeTest/solo_meter.jsfx',false,-1)>=0)
 local tracks={}
 for i=1,3 do
  R.InsertTrackAtIndex(i-1,false)
  local t=R.GetTrack(0,i-1)
  tracks[i]=t
  R.SetMediaTrackInfo_Value(t,'I_PERFFLAGS',2)
  R.SetMediaTrackInfo_Value(t,'D_PAN',i==3 and 1 or -1)
  R.SetMediaItemInfo_Value(R.AddMediaItemToTrack(t),'D_LENGTH',60)
  local fx=R.TrackFX_AddByName(t,'JS: ConsoleNativeTest/tone.jsfx',false,-1)
  assert(fx>=0)
  R.TrackFX_SetParam(t,fx,1,5+i)
  R.SetTrackSelected(t,false)
 end
 local a,b,c=table.unpack(tracks)
 R.InsertTrackAtIndex(3,false)
 local bus=R.GetTrack(0,3)
 R.SetTrackSelected(bus,false)
 R.SetMediaTrackInfo_Value(a,'B_MAINSEND',0)
 assert(R.CreateTrackSend(a,bus)>=0)
 local function check(label,left,right)
  coroutine.yield()
  local l,r=R.gmem_read(0),R.gmem_read(1)
  log(label,R.GetPlayState(),R.GetPlayPosition(),'blocks',R.gmem_read(2),'L',l,'R',r,'solo',R.GetMediaTrackInfo_Value(a,'I_SOLO'),R.GetMediaTrackInfo_Value(b,'I_SOLO'),R.GetMediaTrackInfo_Value(c,'I_SOLO'))
  assert((left and l>.001 or not left and l<.000001) and (right and r>.001 or not right and r<.000001),label)
 end
 coroutine.yield()
 R.SetEditCurPos(0,false,false)
 R.OnPlayButton()
 check('before',true,true)
 M.control_button(a,'solo')
 check('first click',true,false)
 M.control_button(a,'solo')
 check('release',true,true)
 R.SetTrackSelected(a,true);R.SetTrackSelected(b,true)
 M.control_button(a,'solo')
 check('selected pair',true,false)
 assert(R.GetMediaTrackInfo_Value(b,'I_SOLO')>0)
 M.control_button(b,'solo')
 check('pair release',true,true)
 M.control_button(c,'solo')
 check('unselected',false,true)
 M.control_button(c,'solo')
 check('restored',true,true)
 R.SetOnlyTrackSelected(bus)
 R.SetTrackUISolo(bus,1,3)
 local native=R.GetMediaTrackInfo_Value(bus,'I_SOLO')
 log('native bus mode',native)
 check('native bus',true,false)
 R.SetTrackUISolo(bus,0,3)
 check('native release',true,true)
 M.control_button(bus,'solo')
 log('Console bus mode',R.GetMediaTrackInfo_Value(bus,'I_SOLO'))
 check('Console bus',true,false)
 assert(R.GetMediaTrackInfo_Value(bus,'I_SOLO')==native,'solo mode mismatch')
 M.control_button(bus,'solo')
 check('bus release',true,true)
 M.control_button(c,'mute')
 check('mute first click',true,false)
 M.control_button(c,'mute')
 check('unmute',true,true)
 R.SetOnlyTrackSelected(a);R.SetTrackSelected(b,true)
 M.control_button(a,'mute')
 check('mute pair',false,true)
 M.control_button(b,'mute')
 check('unmute pair',true,true)
 R.OnStopButton()
 local function field(t,k)return R.GetMediaTrackInfo_Value(t,k)end
 for _,t in ipairs(tracks)do
  R.SetTrackUIInputMonitor(t,0,3)
  R.SetMediaTrackInfo_Value(t,'I_RECINPUT',-1)
 end
 for _,v in ipairs{1,2,0}do
  M.control_button(a,'monitor')
  assert(field(a,'I_RECMON')==v and field(b,'I_RECMON')==v and field(c,'I_RECMON')==0)
 end
 for _,v in ipairs{1,0}do
  M.control_button(a,'polarity')
  assert(field(a,'B_PHASE')==v and field(b,'B_PHASE')==v and field(c,'B_PHASE')==0)
 end
 log('PASS monitoring and polarity')
 for _,v in ipairs{1,0,1}do
  M.control_button(a,'record')
  coroutine.yield()
  assert(field(a,'I_RECARM')==v and field(b,'I_RECARM')==v and field(c,'I_RECARM')==0,'arm pair')
  log('record arm',field(a,'I_RECARM'),field(b,'I_RECARM'),field(c,'I_RECARM'))
 end
 local volume=assert(M.control_gesture(a,'volume'))
 volume(-6)
 assert(math.abs(M.amp_db(field(a,'D_VOL'))+6)<.01 and math.abs(field(b,'D_VOL')-field(a,'D_VOL'))<.001 and field(c,'D_VOL')==1,'volume')
 local pan=assert(M.control_gesture(a,'pan'))
 pan(-.4)
 assert(math.abs(field(a,'D_PAN')+.4)<.001 and math.abs(field(b,'D_PAN')+.4)<.001 and field(c,'D_PAN')==1,'pan')
 log('PASS fader and pan selection')
 local record=dofile(home..'../Package/Scripts/Ehrin Stage Mixer/record_controls.lua')(M,R)
 local show=gfx.showmenu
 gfx.showmenu=function()return 1 end
 record.menu(a,function(_,fn)fn()end)
 gfx.showmenu=show
 coroutine.yield()
 for _,t in ipairs{a,b}do
  assert(field(t,'I_RECMODE')==2 and field(t,'I_RECARM')==0 and field(t,'I_RECMON')==1,'monitor only')
 end
 M.control_button(a,'record')
 assert(field(a,'I_RECARM')==0 and field(b,'I_RECARM')==0)
 M.control_button(c,'record')
 assert(field(c,'I_RECARM')==1 and field(a,'I_RECARM')==0)
 M.control_button(c,'record')
 assert(field(c,'I_RECARM')==0)
 log('PASS monitor-only disarm and lock, independent arm')
 log('done')
end
local co=coroutine.create(run)
local function step()
 local ok,err=coroutine.resume(co)
 if ok and coroutine.status(co)~='dead' then
  local due=R.time_precise()+.85
  local function tick()if R.time_precise()<due then R.defer(tick)else step()end end
  R.defer(tick);return
 end
 if not ok then log(tostring(err)) end
 f:close()
 R.OnStopButton()
 R.Main_SaveProjectEx(0,home..'native-fxsolo.rpp',0)
 R.Main_openProject('noprompt:'..home..'blank-native.rpp')
 R.Main_OnCommand(40004,0)
end
step()



