local R=reaper
local home=debug.getinfo(1,'S').source:sub(2):match('^(.*[/\\])')..'../.cache/'
assert(R.GetResourcePath():find('Console%-REAPER%-Test') and R.CountTracks(0)==0)
R.Main_SaveProjectEx(0,home.."blank-native.rpp",0)
local f=assert(io.open(home..'native-scan.log','w'))
local function log(...)f:write(table.concat({...},' '),'\n');f:flush()end
local function done()
 f:close()
 R.Main_SaveProjectEx(0,home..'native-scan.rpp',0)
 R.Main_openProject("noprompt:"..home.."blank-native.rpp")
 R.Main_OnCommand(40004,0)
end
local function run()
 for i=0,65535 do
  local ok,name,id=R.EnumInstalledFX(i)
  if not ok then break end
  if name:find('Tape Native')then log(name,id)end
 end
 R.InsertTrackAtIndex(0,false)
 local t=R.GetTrack(0,0)
 local x=R.TrackFX_AddByName(t,'CLAP: Console Tape Native',false,-1)
 log('index',x)
 if x<0 then return done()end
 log('id',select(2,R.TrackFX_GetNamedConfigParm(t,x,'fx_ident')))
 for _,key in ipairs{'clap_chunk','vst_chunk','state','chunk'}do
  local ok,v=R.TrackFX_GetNamedConfigParm(t,x,key)
  log(key,tostring(ok),#(v or ''))
 end
 log('params',R.TrackFX_GetNumParams(t,x))
 for _,k in ipairs{0,1,2,10,17,19,24,25,35,38,39,40}do
  log(k,select(2,R.TrackFX_GetParamName(t,x,k,'')),R.TrackFX_GetParam(t,x,k))
 end
 for _,kv in ipairs{{1,4.75},{17,1},{25,555555},{10,1}}do R.TrackFX_SetParam(t,x,kv[1],kv[2])end
 local started=R.time_precise()
 local function step()
  if R.time_precise()-started<1.2 then R.defer(step);return end
  for _,k in ipairs{1,17,25,10}do log('after',k,R.TrackFX_GetParam(t,x,k))end
  log('pdc',select(2,R.TrackFX_GetNamedConfigParm(t,x,'pdc')))
  log('done')
  done()
 end
 R.defer(step)
end
local ok,err=pcall(run)
if not ok then log(err);done()end
