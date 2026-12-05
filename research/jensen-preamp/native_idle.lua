local R=reaper;local root=R.GetResourcePath():gsub('\\','/')..'/'
local opts=... or {};local count=opts.count or 162;local tag=opts.tag or 'idle'
assert(root:match('/jensen%-preamp/native/$'))
R.OnStopButton();R.Main_OnCommand(40859,0);assert(R.CountTracks(0)==0)
R.Main_SaveProjectEx(0,root..'Jensen '..count..' Idle Template.rpp',8)
R.GetSetProjectInfo(0,'PROJECT_SRATE',48000,true);R.GetSetProjectInfo(0,'PROJECT_SRATE_USE',1,true)
local master=R.GetMasterTrack(0)
if R.GetTrackNumSends(master,1)==0 then R.CreateTrackSend(master,nil)end
R.SetMediaTrackInfo_Value(master,'D_VOL',0)
local tracks={};local takes={}
for i=1,count do
 R.InsertTrackAtIndex(i-1,false);local tr=R.GetTrack(0,i-1);tracks[i]=tr
 local item=R.AddMediaItemToTrack(tr);local take=R.AddTakeToMediaItem(item);takes[i]=take
 R.SetMediaItemTake_Source(take,R.PCM_Source_CreateFromFile(root..'zero.wav'))
 R.SetMediaItemInfo_Value(item,'D_LENGTH',60);R.SetMediaItemInfo_Value(item,'B_LOOPSRC',1)
 local fx=R.TrackFX_AddByName(tr,'JS: Jensen/FinalV2.jsfx',false,-1);assert(fx>=0)
 R.TrackFX_SetParam(tr,fx,0,18);R.TrackFX_SetEnabled(tr,fx,false)
end
local function state(s)local f=assert(io.open(root..'../results/'..tag..'-state.txt','w'));f:write(s);f:close()end
local phases={'Bypassed '..count,'Silent Active '..count,'Audio 1 Of '..count}
local index=0;local started=0;local last=0
local log=assert(io.open(root..'../results/'..tag..'-host.tsv','w'));log:write('phase\telapsed\tposition\taudio_xrun\tmedia_xrun\tclock\n')
local function advance()
 state('Transition\t0');R.OnStopButton();index=index+1
 if index>#phases then log:close();state('Complete');R.Main_SaveProject(0,false);return false end
 if index==2 then for _,tr in ipairs(tracks)do R.TrackFX_SetEnabled(tr,0,true)end end
 if index==3 then R.SetMediaItemTake_Source(takes[1],R.PCM_Source_CreateFromFile(root..'input-48000.wav'))end
 R.SetEditCurPos(0,false,false);R.Audio_Init();started=R.time_precise();last=0;state(phases[index]..'\t0');R.OnPlayButton();return true
end
local function tick()
 local elapsed=R.time_precise()-started
 if elapsed-last>=.5 then
  last=elapsed;local a,m,c=R.GetUnderrunTime();local pos=R.GetPlayPosition()
  log:write(table.concat({phases[index],elapsed,pos,a,m,c},'\t')..'\n');log:flush();state(phases[index]..'\t'..elapsed)
  if elapsed>4 and pos<elapsed*.75 then R.OnStopButton();log:write('STOPPED: playback fell behind\n');log:close();state('Complete');return end
 end
 if elapsed>=12 then if not advance()then return end end
 R.defer(tick)
end
if advance()then R.defer(tick)end
return 'Started 162-instance idle/wake template test'
