local R=reaper
local root=R.GetResourcePath():gsub('\\','/')..'/'
assert(root:match('/jensen%-preamp/native/$'),'Isolated test instance required')
R.OnStopButton();R.Main_OnCommand(40859,0)
assert(R.CountTracks(0)==0,'New empty test tab required')
R.Main_SaveProjectEx(0,root..'Jensen 168 Strip Benchmark.rpp',8)
R.GetSetProjectInfo(0,'PROJECT_SRATE',48000,true)
R.GetSetProjectInfo(0,'PROJECT_SRATE_USE',1,true)
local master=R.GetMasterTrack(0)
for i=R.GetTrackNumSends(master,1)-1,0,-1 do R.RemoveTrackSend(master,1,i) end
local tracks={}
R.PreventUIRefresh(1)
for i=1,168 do
 R.InsertTrackAtIndex(i-1,false);local t=R.GetTrack(0,i-1);tracks[i]=t
 R.GetSetMediaTrackInfo_String(t,'P_NAME',i<=128 and ('Input '..i) or i<=160 and ('Bus '..(i-128)) or ('Group '..(i-160)),true)
 if i<=128 then
  local item=R.AddMediaItemToTrack(t);local take=R.AddTakeToMediaItem(item)
  R.SetMediaItemTake_Source(take,R.PCM_Source_CreateFromFile(root..'input-48000.wav'))
  R.SetMediaItemInfo_Value(item,'D_LENGTH',120);R.SetMediaItemInfo_Value(item,'B_LOOPSRC',1)
  R.SetMediaItemTakeInfo_Value(take,'D_STARTOFFS',(i%8)*.25)
 end
 for _,variant in ipairs({'Reference','Dot'})do
  local fx=R.TrackFX_AddByName(t,'JS: Jensen/'..variant..'.jsfx',false,-1)
  assert(fx>=0);R.TrackFX_SetParam(t,fx,0,18);R.TrackFX_SetParam(t,fx,2,1)
  R.TrackFX_SetEnabled(t,fx,false)
 end
end
for i=1,160 do
 R.SetMediaTrackInfo_Value(tracks[i],'B_MAINSEND',0)
 local destination=i<=128 and (128+math.floor((i-1)/4)+1) or (160+math.floor((i-129)/4)+1)
 local send=R.CreateTrackSend(tracks[i],tracks[destination])
 R.SetTrackSendInfo_Value(tracks[i],0,send,'D_VOL',.25)
end
for i=161,168 do R.SetMediaTrackInfo_Value(tracks[i],'D_VOL',.125)end
R.PreventUIRefresh(-1);R.UpdateArrange();R.Main_SaveProject(0,false)
local phases={{'Bypassed',-1,1},{'Optimized 2x',1,0},{'Optimized 4x',1,1},{'Reference 4x',0,1},{'Optimized 4x Repeat',1,1}}
local phase=0;local started=0;local lastlog=0
local report=assert(io.open(root..'../results/realtime-host.tsv','w'))
report:write('phase\telapsed\tplay_position\taudio_xrun\tmedia_xrun\tclock\n')
local function state(text)local f=assert(io.open(root..'../results/realtime-state.txt','w'));f:write(text);f:close()end
local function startphase()
 phase=phase+1
 if phase>#phases then R.OnStopButton();report:close();state('Complete');return false end
 R.OnStopButton()
 local p=phases[phase]
 for _,t in ipairs(tracks)do
  for fx=0,1 do R.TrackFX_SetEnabled(t,fx,fx==p[2]);if fx==p[2]then R.TrackFX_SetParam(t,fx,2,p[3])end end
 end
 R.SetEditCurPos(0,false,false);started=R.time_precise();lastlog=0
 state(p[1]..'\t0');R.OnPlayButton();return true
end
local function tick()
 local elapsed=R.time_precise()-started
 if elapsed-lastlog>=1 then
  lastlog=elapsed;local a,m,c=R.GetUnderrunTime()
  report:write(table.concat({phases[phase][1],elapsed,R.GetPlayPosition(),a,m,c},'\t')..'\n');report:flush()
  state(phases[phase][1]..'\t'..elapsed)
 end
 if elapsed>=18 then if not startphase()then return end end
 R.defer(tick)
end
local info=assert(io.open(root..'../results/realtime-device.txt','w'))
for _,key in ipairs({'MODE','BSIZE','SRATE'})do local ok,value=R.GetAudioDeviceInfo(key);info:write(key..'='..tostring(ok)..':'..value..'\n')end
info:close()
if startphase()then R.defer(tick)end
return 'Started 128 inputs + 32 buses + 8 groups; 168 saturation instances'
