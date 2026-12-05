local R=reaper
local root=R.GetResourcePath():gsub('\\','/')..'/'
assert(root:match('/jensen%-preamp/native/$'))
R.OnStopButton();R.Main_OnCommand(40859,0)
assert(R.CountTracks(0)==0)
R.Main_SaveProjectEx(0,root..'Jensen Progressive CPU.rpp',8)
R.GetSetProjectInfo(0,'PROJECT_SRATE',48000,true);R.GetSetProjectInfo(0,'PROJECT_SRATE_USE',1,true)
local master=R.GetMasterTrack(0)
for i=R.GetTrackNumSends(master,1)-1,0,-1 do R.RemoveTrackSend(master,1,i)end
local tracks={}
for i=1,16 do
 R.InsertTrackAtIndex(i-1,false);local tr=R.GetTrack(0,i-1);tracks[i]=tr
 R.SetMediaTrackInfo_Value(tr,'B_MUTE',1)
 local item=R.AddMediaItemToTrack(tr);local take=R.AddTakeToMediaItem(item)
 R.SetMediaItemTake_Source(take,R.PCM_Source_CreateFromFile(root..'input-48000.wav'))
 R.SetMediaItemInfo_Value(item,'D_LENGTH',60);R.SetMediaItemInfo_Value(item,'B_LOOPSRC',1)
 R.SetMediaItemTakeInfo_Value(take,'D_STARTOFFS',(i%8)*.25)
 for _,name in ipairs({'Reference','Dot','Console'})do
  local fx=R.TrackFX_AddByName(tr,'JS: Jensen/'..name..'.jsfx',false,-1);assert(fx>=0)
  R.TrackFX_SetParam(tr,fx,0,18);R.TrackFX_SetEnabled(tr,fx,false)
 end
end
local function state(s)local f=assert(io.open(root..'../results/progressive-state.txt','w'));f:write(s);f:close()end
local phases={{'Bypass 8',8,-1,1},{'Reference 4x 8',8,0,1},{'Exact 4x 8',8,1,1},{'Exact 2x 8',8,1,0},{'Console 2x 8',8,2,0},{'Console 2x 16',16,2,0}}
local index=0;local started=0;local last=0
local log=assert(io.open(root..'../results/progressive-host.tsv','w'))
log:write('phase\telapsed\tposition\taudio_xrun\tmedia_xrun\tclock\n')
local function advance()
 state('Transition\t0');R.OnStopButton();index=index+1
 if index>#phases then log:close();state('Complete');R.Main_SaveProject(0,false);return false end
 local p=phases[index]
 for i,tr in ipairs(tracks)do
  R.SetMediaTrackInfo_Value(tr,'B_MUTE',i<=p[2] and 0 or 1)
  for fx=0,2 do R.TrackFX_SetEnabled(tr,fx,i<=p[2] and fx==p[3]);if fx==p[3]then R.TrackFX_SetParam(tr,fx,2,p[4])end end
 end
 R.SetEditCurPos(0,false,false);started=R.time_precise();last=0;state(p[1]..'\t0');R.OnPlayButton();return true
end
local function tick()
 local elapsed=R.time_precise()-started
 if elapsed-last>=.5 then
  last=elapsed;local a,m,c=R.GetUnderrunTime();local position=R.GetPlayPosition()
  log:write(table.concat({phases[index][1],elapsed,position,a,m,c},'\t')..'\n');log:flush();state(phases[index][1]..'\t'..elapsed)
  if elapsed>4 and position<elapsed*.75 then
   R.OnStopButton();log:write('STOPPED: playback fell behind\n');log:close();state('Complete');return
  end
 end
 if elapsed>=12 then if not advance()then return end end
 R.defer(tick)
end
if advance()then R.defer(tick)end
return 'Started bounded progressive test, maximum 16 active instances'
