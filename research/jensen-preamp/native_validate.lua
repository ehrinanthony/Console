-- Run through the isolated native/bridge.lua, never in a user project.
local R=reaper
local opts=... or {}
local tag=opts.tag or 'native'
local root=R.GetResourcePath():gsub('\\','/')..'/'
assert(root:match('/jensen%-preamp/native/$'),'Isolated Jensen configuration required')
if opts.newtab then R.Main_OnCommand(40859,0)end
assert(R.CountTracks(0)==0,'Empty test project required')
R.Main_SaveProjectEx(0,root..'Jensen Native Validation.rpp',8)
local master=R.GetMasterTrack(0)
for i=R.GetTrackNumSends(master,1)-1,0,-1 do R.RemoveTrackSend(master,1,i) end
local report=assert(io.open(root..'../results/'..tag..'-renders.tsv','w'))
report:write('variant\trate\tquality\tdrive\tseconds\tfile\n');report:flush()
local cases={}
for _,rate in ipairs(opts.rates or {44100,48000,96000,192000})do
 for _,quality in ipairs(opts.qualities or {0,1,2})do
  for _,drive in ipairs(opts.drives or {0,18,36})do
   for _,variant in ipairs(opts.variants or {'Reference','Optimized'})do
    cases[#cases+1]={rate,quality,drive,variant}
   end
  end
 end
end
local index=0
local function next_case()
 local ok,err=xpcall(function()
  index=index+1
  if index>#cases then
   report:close();R.Main_SaveProject(0,false)
   local f=assert(io.open(root..'../results/'..tag..'-status.txt','w'));f:write('Complete');f:close()
   return
  end
  local c=cases[index];local sr,q,d,variant=table.unpack(c)
  R.GetSetProjectInfo(0,'PROJECT_SRATE',sr,true)
  R.GetSetProjectInfo(0,'PROJECT_SRATE_USE',1,true)
  R.InsertTrackAtIndex(R.CountTracks(0),false)
  local tr=R.GetTrack(0,R.CountTracks(0)-1)
  R.GetSetMediaTrackInfo_String(tr,'P_NAME',table.concat({variant,sr,q,d},' '),true)
  R.SetOnlyTrackSelected(tr);R.SetEditCurPos(0,false,false)
  R.Main_OnCommand(40289,0);R.InsertMedia(root..(opts.inputfile or ('input-'..sr..'.wav')),0)
  local fx=R.TrackFX_AddByName(tr,'JS: Jensen/'..variant..'.jsfx',false,-1)
  assert(fx>=0,'Plugin did not load: '..variant)
  local _,label=R.TrackFX_GetParamName(tr,fx,0);assert(label:find('Saturation'),'JSFX did not compile')
  R.TrackFX_SetParam(tr,fx,0,d);R.TrackFX_SetParam(tr,fx,2,q)
  local item=R.GetTrackMediaItem(tr,0);assert(item)
  R.SetMediaItemSelected(item,true)
  local started=R.time_precise();R.Main_OnCommand(40209,0)
  local elapsed=R.time_precise()-started
  assert(R.CountTakes(item)>1,'Render failed')
  local take=R.GetActiveTake(item)
  local file=R.GetMediaSourceFileName(R.GetMediaItemTake_Source(take),'')
  report:write(table.concat({variant,sr,q,d,elapsed,file},'\t')..'\n');report:flush()
  R.SetMediaTrackInfo_Value(tr,'B_MUTE',1)
  local f=assert(io.open(root..'../results/'..tag..'-status.txt','w'));f:write(index..'/'..#cases);f:close()
  R.defer(next_case)
 end,debug.traceback)
 if not ok then
  report:close();local f=assert(io.open(root..'../results/'..tag..'-status.txt','w'));f:write('ERROR '..err);f:close()
 end
end
next_case()
return 'Started isolated native renders'
