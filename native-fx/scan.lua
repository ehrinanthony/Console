local R=reaper
local home=debug.getinfo(1,'S').source:sub(2):match('^(.*[/\\])')..'../.cache/'
assert(R.GetResourcePath():find('Console%-REAPER%-Test') and R.CountTracks(0)==0)
R.Main_SaveProjectEx(0,home.."blank-native.rpp",0)
local f=assert(io.open(home..'native-fxscan.log','w'))
local function log(...)f:write(table.concat({...},' '),'\n');f:flush()end
local function run()
 R.InsertTrackAtIndex(0,false)
 local t=R.GetTrack(0,0)
 local env=setmetatable({file_exists=function()return false end},{__index=R})
 local base=home..'../Package/Scripts/Ehrin Stage Mixer/'
 local M=dofile(base..'native_fx.lua')(env)
 local T=dofile(base..'tape_engine.lua')(env)
 assert(M.selected() and not M.menu({}) and T.engine()=='native')
 local count=0
 for i=0,65535 do
  local ok,name,id=R.EnumInstalledFX(i)
  if not ok then break end
  local stem=id:match('^com%.ehrin%.console%.fx%.(.+)')
  if stem then
   local js=R.TrackFX_AddByName(t,'JS: Ehrin/'..stem..'.jsfx',false,-1)
   local c=M.add(t,'JS: Ehrin/'..stem..'.jsfx',false,-1)
   assert(js==0 and c==1,stem..' '..js..' '..c)
   local n,m=R.TrackFX_GetNumParams(t,0),R.TrackFX_GetNumParams(t,1)
   local _,actual=R.TrackFX_GetNamedConfigParm(t,1,'fx_ident')
   if n+(stem=='custom_eq_901_II' and 73 or 0)~=m or id~=actual then log('MISMATCH',stem,n,m,actual)end
   for k=0,n-4 do
    local _,a=R.TrackFX_GetParamName(t,0,k,'')
    local _,b=R.TrackFX_GetParamName(t,1,k,'')
    if a~=b then log('LABEL',stem,k,a,b)end
   end
   if stem:find('G%-Bus') or stem=='Roominator' or stem:find('True_Peak')then log(stem,name,n,m,select(2,R.TrackFX_GetNamedConfigParm(t,c,'pdc')))end
   R.TrackFX_Delete(t,1);R.TrackFX_Delete(t,0);count=count+1
  end
 end
 assert(count==88)
 log('count',count)
end
local ok,err=pcall(run)
if not ok then log(tostring(err))else log('done')end
f:close()
R.Main_SaveProjectEx(0,home..'native-fxscan.rpp',0)
R.Main_openProject('noprompt:'..home..'blank-native.rpp')
R.Main_OnCommand(40004,0)
