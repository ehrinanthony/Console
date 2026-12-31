local R=reaper
local tests=debug.getinfo(1,'S').source:sub(2):match('^(.*[/\\])')
local dir=tests..'processing-layout/native/'
local scripts=tests..'../Package/Scripts/Ehrin Stage Mixer/'
local function test()
 assert(R.GetResourcePath():gsub('\\','/'):lower()==dir:sub(1,-2):gsub('\\','/'):lower())
 R.Main_OnCommand(40859,0)
 assert(R.CountTracks(0)==0)
 R.Main_SaveProjectEx(0,dir..'verification.rpp',0)
 R.GetSetProjectInfo_String(0,'RECORD_PATH',dir,true)
 local E=dofile(scripts..'engine.lua')
 local master=R.GetMasterTrack(0)
 for i=R.GetTrackNumSends(master,1)-1,0,-1 do R.RemoveTrackSend(master,1,i)end
 local function track()
  local n=R.CountTracks(0);R.InsertTrackAtIndex(n,false);return R.GetTrack(0,n)
 end
 local function switch(t,mode)
  local job=E.mode_begin(mode,0,t);while not E.mode_step(job)do end;E.mode_finish(job);return job
 end
 local function loc(t,fx,text)
  for p=0,R.TrackFX_GetNumParams(t,fx)-1 do local _,n=R.TrackFX_GetParamName(t,fx,p);if n:find(text,1,true)then return p end end
  error('Missing parameter '..text)
 end
 -- Every family stages on channels and buses, with filter controls on their own FX.
 for _,mode in ipairs({'80','API','A-Range','ISA'})do
  for _,bus in ipairs({false,true})do
   local t=track();if bus then E.set_bus(t,true)end
   switch(t,mode)
   local input,filter=E.stage_find(t,mode,'input'),E.stage_find(t,mode,'filters')
   assert(input==0 and filter==1,mode..' input/filter order')
   local eq=mode=='80' and E.find80(t) or E.classic_find(t,E.classics[mode][1])
   assert(R.TrackFX_GetParam(t,eq,loc(t,eq,'Input Stage Location'))==1)
   assert(R.TrackFX_GetParam(t,eq,loc(t,eq,'Filter Stage Location'))==1)
   if bus and mode~='80' then assert(E.classic_find(t,E.classics[mode][2])==2 and eq==3,mode..' bus order')end
   local p=({['80']=7,API=9,['A-Range']=8,ISA=12})[mode]
   if mode=='80' then E.write80(t,p,1);assert(E.read80(t,p)==1)
   else E.classic_write(t,mode,1,p,1);assert(E.classic_read(t,mode,1,p)==1)end
   assert(R.TrackFX_GetParam(t,E.stage_find(t,mode,'filters'),0)==1,mode..' filter target')
   R.TrackFX_SetEnabled(t,E.stage_find(t,mode,'filters'),false)
   switch(t,'610');switch(t,mode)
   assert(R.TrackFX_GetEnabled(t,E.stage_find(t,mode,'filters')),mode..' incoming filter host bypass')
   local count=R.TrackFX_GetCount(t);switch(t,mode);assert(R.TrackFX_GetCount(t)==count,'Duplicate stages')
   -- Once created, moving a stage manually is respected.
   R.TrackFX_CopyToTrack(t,E.stage_find(t,mode,'filters'),t,count-1,true)
   local position=E.stage_find(t,mode,'filters');switch(t,mode)
   assert(E.stage_find(t,mode,'filters')==position,'Manual order was reset')
   local job=switch(t,'4000');E.mode_rollback(job)
   assert(E.track_mode(t)==mode,'Mode rollback')
  end
 end
 -- Existing filter automation is copied to the new stage before the inline stage is disabled.
 local t=track()
 local eq=R.TrackFX_AddByName(t,'JS: Ehrin Classics/ISA110-EQ.jsfx',false,-1)
 R.TrackFX_SetNamedConfigParm(t,eq,'renamed_name','Console / ISA110-EQ')
 R.TrackFX_SetParam(t,eq,12,3)
 local env=R.GetFXEnvelope(t,eq,12,true)
 R.InsertEnvelopePoint(env,.2,2,0,0,false,true);R.Envelope_SortPoints(env)
 switch(t,'ISA')
 local filter=E.stage_find(t,'ISA','filters');assert(R.TrackFX_GetParam(t,filter,0)==3)
 local moved=R.GetFXEnvelope(t,filter,0,false);assert(moved and R.CountEnvelopePoints(moved)==R.CountEnvelopePoints(env),'Filter automation not copied')
 for _,mode in ipairs({'80','API','A-Range','ISA'})do
  local tr=track()
  local file=mode=='80' and 'Ehrin/console80_channel.jsfx' or 'Ehrin Classics/'..E.classics[mode][1]..'.jsfx'
  local f=R.TrackFX_AddByName(tr,'JS: '..file,false,-1)
  if mode~='80'then R.TrackFX_SetNamedConfigParm(tr,f,'renamed_name','Console / '..E.classics[mode][1])end
  -- A same-mode migration preserves an existing manually bypassed source.
  R.GetSetMediaTrackInfo_String(tr,'P_EXT:EhrinStageMixer.active_mode',mode,true)
  R.TrackFX_SetEnabled(tr,f,false);switch(tr,mode)
  assert(not R.TrackFX_GetEnabled(tr,E.stage_find(tr,mode,'input')),mode..' bypassed input became audible')
  assert(not R.TrackFX_GetEnabled(tr,E.stage_find(tr,mode,'filters')),mode..' bypassed filter became audible')
 end
 -- A failed insertion restores the unsplit source and removes the partial input stage.
 local failTrack=track();local addOriginal=R.TrackFX_AddByName
 local failJob=E.mode_begin('ISA',0,failTrack)
 R.TrackFX_AddByName=function(tr,name,...)
  if tr==failTrack and name:find('ISA-Filters.jsfx',1,true)then return -1 end
  return addOriginal(tr,name,...)
 end
 local succeeded=pcall(E.mode_step,failJob);R.TrackFX_AddByName=addOriginal
 assert(not succeeded,'Insertion failure not injected');E.mode_rollback(failJob)
 assert(R.TrackFX_GetCount(failTrack)==0,'Partial migration survived rollback')
 -- Legacy dynamics parameters/envelopes become part of the existing EQ instance.
 t=track();switch(t,'4000');eq=E.find_custom(t,'eq')
 local eqGuid=R.TrackFX_GetFXGUID(t,eq)
 local dyn=R.TrackFX_AddByName(t,'JS: Ehrin/channel_dynamics.jsfx',false,-1000-eq)
 R.TrackFX_SetParam(t,dyn,0,1);R.TrackFX_SetParam(t,dyn,1,4);R.TrackFX_SetParam(t,dyn,2,-12)
 env=R.GetFXEnvelope(t,dyn,2,true);R.InsertEnvelopePoint(env,.2,-10,0,0,false,true);R.Envelope_SortPoints(env)
 local points=R.CountEnvelopePoints(env)
 switch(t,'4000');eq=E.find_custom(t,'eq')
 assert(E.legacy_dynamics(t)<0 and R.TrackFX_GetFXGUID(t,eq)==eqGuid,'Combined instance migration')
 assert(E.dyn_read(t,0)==1 and E.dyn_read(t,1)==4 and E.dyn_read(t,2)==-12,'Dynamics settings')
 assert(E.dyn_read(t,12)==0,'Default order must be post EQ')
 moved=R.GetFXEnvelope(t,eq,26,false);assert(moved and R.CountEnvelopePoints(moved)==points,'Dynamics automation')
 E.dyn_write(t,12,1);assert(R.TrackFX_GetParam(t,eq,36)==1)
 switch(t,'80');switch(t,'4000');assert(E.dyn_read(t,12)==1,'EQ Pre recall')
 -- Render comparison fixture for both internal orders.
 R.GetSetProjectInfo(0,'PROJECT_SRATE',48000,true);R.GetSetProjectInfo(0,'PROJECT_SRATE_USE',1,true)
 R.GetSetProjectInfo_String(0,'APPLYFX_FORMAT','ZXZhdyAAAQ==',true)
 local rows={};t=track();R.SetOnlyTrackSelected(t);R.SetMediaTrackInfo_Value(t,'B_MAINSEND',0)
 local function add(file,settings)
  local f=R.TrackFX_AddByName(t,'JS: '..file,false,-1);assert(f>=0,file)
  for p,v in pairs(settings)do R.TrackFX_SetParam(t,f,p-1,v)end
  return f
 end
 for model=0,1 do for pre=0,1 do for _,combined in ipairs({false,true})do
  local ep={[13]=model,[5]=.5,[8]=-.2,[16]=1}
  local dp={[1]=1,[2]=4,[3]=-12,[7]=12}
  if combined then
   for p,v in pairs(dp)do ep[p+24]=v end;ep[37]=pre
   local f=add('Ehrin/console_eq.jsfx',ep)
   local _,label=R.TrackFX_GetParamName(t,f,36);assert(label=='EQ Pre','Combined parameter ABI')
  elseif pre==0 then add('Ehrin/channel_dynamics.jsfx',dp);add('Audit/legacy_eq.jsfx',ep)
  else add('Audit/legacy_eq.jsfx',ep);add('Ehrin/channel_dynamics.jsfx',dp)end
  R.SetEditCurPos(0,false,false);R.InsertMedia(dir..'probe.wav',0)
  local item=R.GetTrackMediaItem(t,0);R.SetMediaItemInfo_Value(item,'D_FADEINLEN',0);R.SetMediaItemInfo_Value(item,'D_FADEOUTLEN',0)
  R.SetMediaItemSelected(item,true);R.Main_OnCommand(40209,0);assert(R.CountTakes(item)>1)
  rows[#rows+1]=model..'\t'..pre..'\t'..tostring(combined)..'\t'..R.GetMediaSourceFileName(R.GetMediaItemTake_Source(R.GetActiveTake(item)),'')
  R.DeleteTrackMediaItem(t,item);for i=R.TrackFX_GetCount(t)-1,0,-1 do R.TrackFX_Delete(t,i)end
 end end end
 local f=assert(io.open(dir..'renders.tsv','w'));f:write(table.concat(rows,'\n'));f:close()
 R.Main_SaveProjectEx(0,dir..'verification.rpp',0)
end
local ok,err=xpcall(test,debug.traceback)
local f=assert(io.open(dir..'result.txt','w'));f:write(ok and 'PASS: Stage order, controls, bypass, rollback, migration, automation, EQ Pre recall and native renders.' or err);f:close()
R.Main_SaveProjectEx(0,dir..'verification.rpp',0)
R.Main_OnCommand(40004,0)
