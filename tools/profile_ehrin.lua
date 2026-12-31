-- Run from REAPER with Console closed and the project stopped. Uses the
-- installed renderer. No staging, transport commands, edits or preference writes.
local home=debug.getinfo(1,'S').source:sub(2):match('^(.*[/\\])')
local dir=reaper.GetResourcePath()..'/Scripts/Ehrin Stage Mixer/'
local file=assert(io.open(home..'../.cache/ehrin-profile.csv','w'))
local function log(...)file:write(table.concat({...},',')..'\n');file:flush()end
local R,G=reaper,gfx
local now=R.time_precise
local proj=R.EnumProjects(-1,'')
local tracks=R.CountTracks(proj)
log('tracks',tracks)
if tracks<2 or R.GetPlayStateEx(proj)~=0 or now()-(tonumber(R.GetExtState('EhrinStageMixer','heartbeat')) or -100)<2 then
 log('Open a stopped project with Console closed');file:close();return
end
local step,last,start,mark=0,now()
local stats={}
local function add(k,t) stats[k]=(stats[k] or 0)+t end
local function timed(f,k)
 return function(...)
  local t=now()
  local a,b,c,d=f(...)
  add(k,now()-t)
  return a,b,c,d
 end
end
local api=setmetatable({},{__index=R})
local screen=setmetatable({mouse_x=-100,mouse_y=-100,mouse_cap=0,mouse_wheel=0,mouse_hwheel=0},
 {__index=G,__newindex=G})
local env=setmetatable({reaper=api,gfx=screen},{__index=_G})
local noop=function()end
api.set_action_options=noop
api.SetExtState=noop
api.get_action_context=noop
api.Main_OnCommand=noop
api.MB=function(msg)log('ERROR',msg)end
api.GetExtState=function(k,v)if v=='heartbeat' or v=='close' then return '' end;return R.GetExtState(k,v)end
for _,k in ipairs({'TrackFX_GetParam','TrackFX_GetEnabled','TrackFX_GetCount','TrackFX_GetNamedConfigParm','TrackFX_GetOffline'})do
 api[k]=timed(R[k],'fx')
end
for _,k in ipairs({'GetTrackGUID','ValidatePtr2','GetTrackName','GetMediaTrackInfo_Value','GetSetMediaTrackInfo_String','Track_GetPeakInfo','GetTrackColor','IsTrackSelected'})do
 api[k]=timed(R[k],'track')
end
for _,k in ipairs({'drawstr','measurestr'})do rawset(screen,k,timed(G[k],'text'))end
rawset(screen,'blit',function(i,...)
 if i>=800 and i<864 then add('copies',1)end
 local t=now();G.blit(i,...);add('blit',now()-t)
end)
rawset(screen,'getchar',function()return G.getchar()<0 and -1 or 0 end)
rawset(screen,'update',timed(G.update,'present'))
rawset(screen,'setfont',function(i,...)
 if select('#',...)>0 then add('fonts',1)end
 local t=now();G.setfont(i,...);add('font',now()-t)
end)
local function read(path)
 local f=assert(io.open(path,'r'));local s=f:read('a');f:close();return s
end
env.dofile=function(path)
 local s=read(path)
 if path:match('drums_ui.lua$') then
  s=s:gsub('    paint%(%)','    local paintStart=timer();paint();paintDone(paintStart)')
 end
 local m=assert(load(s,'@'..path,'t',env))()
 if path:match('engine.lua$') then
  m.meter_start=noop;m.meter_reset=noop;m.sync_classic_tracks=noop
 elseif path:match('native.lua$') then
  local create=m
  return function(...)
   local n=create(...);n.follow_selection=function()return {count=0}end;return n
  end
 end
 return m
end
env.timer=now
env.paintDone=function(t)add('paint',now()-t);add('paints',1)end
local total=90
local function tick(fn)
 if R.EnumProjects(-1,'')~=proj or R.GetPlayStateEx(proj)~=0 or step>=total then log('done');return end
 step=step+1
 stats={}
 screen.mouse_wheel=step<=10 and 0 or step<=60 and -120 or step<=80 and (step%2==0 and 120 or -120) or 0
 start=now()
 local gap=start-last
 local ok,err=xpcall(fn,debug.traceback)
 last=now()
 if not ok then log('ERROR',err);return end
 local function ms(x)return ('%.3f'):format((x or 0)*1000)end
 log(step,G.w,G.h,ms(gap),ms(last-start),ms(stats.fx),ms(stats.paint),ms(stats.blit),ms(stats.present),
 stats.copies or 0,stats.paints or 0,stats.fonts or 0,R.GetProjectStateChangeCount(proj),ms(stats.track),ms(stats.font),ms(stats.text))
end
api.defer=function(fn)R.defer(function()tick(fn)end)end
R.atexit(function()file:close()end)
log('frame','width','height','wait_ms','work_ms','fx_ms','paint_ms','blit_ms','update_ms','copies','paints','font_loads','revision','track_ms','font_ms','text_ms')
local path=dir..'Ehrin Stage Mixer.lua'
tick(assert(load(read(path),'@'..path,'t',env)))
