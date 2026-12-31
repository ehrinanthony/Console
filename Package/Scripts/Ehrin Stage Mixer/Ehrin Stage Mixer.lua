-- @description Console
-- @version 7.0
-- Dockable analog mixer; no TCP, track layout, routing, or theme preference writes.
local R=reaper
if R.set_action_options then R.set_action_options(1) end -- Re-running the action toggles it off without a prompt.
local dir=debug.getinfo(1,'S').source:sub(2):match('^(.*[/\\])')
local E=dofile(dir..'engine.lua')
E.record=dofile(dir..'record_controls.lua')(E,R)
local Native=dofile(dir..'native.lua')(R)
local nativeSelection,requestedTrack,trackDrag={},nil,nil
local section='EhrinStageMixer'
-- A transparent analyzer in Monitoring FX is post-Master-fader.
local meterOK,meterError=pcall(E.meter_start)
if not meterOK then R.MB(tostring(meterError),'Master Meter',0) end
local now=R.time_precise()
if now-(tonumber(R.GetExtState(section,'heartbeat')) or -100)<1 then
 R.SetExtState(section,'close','1',false);return
end
R.SetExtState(section,'close','0',false)
Native.offer_menu_extension(dir)
-- Start at the current monitor's native scale, not a zoom saved on another display.
local zoomFactor=1
local zoom=zoomFactor
-- Ctrl+M always opens the console across the current monitor, not in a small docker.
local mouseX,mouseY=R.GetMousePosition()
local left,top,right,bottom=R.my_getViewport(0,0,0,0,mouseX,mouseY,mouseX+1,mouseY+1,true)
local width,height=right-left,bottom-top
local normalWidth,normalHeight=math.floor(width*.8),math.floor(height*.8)
local normalX,normalY=left+math.floor(width*.1),top+math.floor(height*.1)
local _,_,actionSection,actionID=R.get_action_context()
if actionID and actionID>0 then R.SetToggleCommandState(actionSection,actionID,1);R.RefreshToolbar2(actionSection,actionID) end
-- Leave the native mixer open when both mixers are in use.
gfx.ext_retina=1
gfx.init('Console',normalWidth-16,normalHeight-40,0,normalX,normalY)
-- Measure actual Windows/DPI chrome instead of assuming a title-bar height.
local _,wx,wy=gfx.dock(-1,0,0,0,0)
local clientX,clientY=gfx.clienttoscreen(0,0)
local border=math.max(0,clientX-wx)
local title=math.max(0,clientY-wy)
gfx.init('',math.max(320,normalWidth-border*2),math.max(240,normalHeight-title-border),0,normalX,normalY)
-- Use Windows' actual maximized state when the window-management extension is present.
local mixerWindow
if R.GetOS():match('^Win') and R.JS_Window_Find and R.JS_Window_Show and R.JS_Window_Move and R.JS_Window_GetRect then
 local window=R.JS_Window_Find('Console',true);mixerWindow=window
 if window then
  if R.JS_Window_SetStyle then
   R.JS_Window_SetStyle(window,'SIZEBOX,SYSMENU,MINIMIZEBOX,MAXIMIZEBOX')
  end
  R.JS_Window_Show(window,'SHOWMAXIMIZED')
 end
end
gfx.update()
local dpi=math.max(1,gfx.ext_retina or 1)
zoom=zoomFactor*dpi
local handle=gfx.loadimg(0,dir..'fader-handle.png')
local hw,hh=gfx.getimgdim(0)
local scrollX,scrollY=0,0
local hits,drag,previousCap,hover={},nil,0,nil
local contentW,contentH,viewW=0,0,0
local hitLimit=math.huge
local faderTravel=200
local headerH=0
local windowDrag=nil
local maximized=true
local lastClick,lastKey,pressedKey=0,'',nil
local project=R.EnumProjects(-1,'')
-- Temporary view, independent of the stored Narrow Fader preference.
local sendPages={}
function E.sendPage(t)return sendPages[R.GetTrackGUID(t)]end
function E.has_sends(t)return E.sendPage(t)~=nil or R.GetTrackNumSends(t,0)>0 end
local channels,routeDrag={},nil
local selectionAnchor,previousSelection,centerOnRelease=nil,{},nil
local controlTrack,controlGUID
local bank
local pendingPlugins
-- Keep only the latest operation. No project paths, track names or FX settings.
local function operation(stage)
 local f=io.open(R.GetResourcePath()..'/Console-last-operation.txt','w')
 if f then f:write(os.date('%Y-%m-%d %H:%M:%S '),stage,'\n');f:close() end
end
local bulkJob=nil
local modeJob=nil
local queue_group
local routeNotice,routeNoticeUntil='',0
local function collapsed(guid)return R.GetExtState(section,'folder:'..guid)=='1' end
local colors={ink={210,213,209},muted={166,172,172},red={141,36,33},green={35,75,54},blue={54,126,166},brown={100,75,69},gray={146,150,148},pan={76,134,170}}
local function clamp(x,a,b)return math.max(a,math.min(b,x))end
local function color(c,a)gfx.set(c[1]/255,c[2]/255,c[3]/255,a or 1)end
local function rect(x,y,w,h,c)color(c);gfx.rect(x,y,w,h,1)end
local function line(x,y,x2,y2,c)color(c);gfx.line(x,y,x2,y2)end
-- Reuse configured fonts across strips. Evict the least recently used
-- size when resizing or switching between console families.
local setfont
do
 local slots,current,tick={},nil,0
 function setfont(_,face,size,flags)
  flags=flags or 0
  tick=tick+1
  if current and current.face==face and current.size==size and current.flags==flags then
   current.used=tick;return
  end
  local oldest=1
  for i,font in ipairs(slots)do
   if font.face==face and font.size==size and font.flags==flags then
    current=font;font.used=tick;gfx.setfont(i);return
   end
   if font.used<slots[oldest].used then oldest=i end
  end
  local i=#slots<16 and #slots+1 or oldest
  current={face=face,size=size,flags=flags,used=tick}
  slots[i]=current;gfx.setfont(i,face,size,flags)
 end
end
local function text(str,x,y,w,size,c,buttonHeight)
 setfont(1,'Segoe UI',math.max(10,math.floor(size or 12)));color(c or colors.ink)
 str=tostring(str);local tw=gfx.measurestr(str)
 local shortened=false
 while tw>w and #str>3 do str=str:sub(1,-2);tw=gfx.measurestr(str..'…');shortened=true end
 if shortened then str=str..'…' end
 if buttonHeight then return E.center_caption(str,x+w/2,y+buttonHeight/2) end
 gfx.x=x+math.max(0,(w-tw)/2);gfx.y=y;gfx.drawstr(str)
end
local function gradient(x,y,w,h,top,bottom)
 gfx.gradrect(x,y,w,h,top[1]/255,top[2]/255,top[3]/255,1,0,0,0,0,(bottom[1]-top[1])/255/h,(bottom[2]-top[2])/255/h,(bottom[3]-top[3])/255/h,0)
end
-- Tile the same texture at any window size. Never allocate a display-sized
-- image or regenerate millions of noise samples during a resize.
local textureReady=false
local function background(start,height)
 local side=256
 if not textureReady then
  gfx.setimgdim(1,side,side);gfx.dest=1
  rect(0,0,side,side,{44,48,52})
  local seed=1729
  for y=0,side-1,2 do for x=0,side-1,2 do
   seed=(seed*16807)%2147483647;local n=(seed%9)-4
   rect(x,y,1,1,{44+n,48+n,52+n})
  end end
  gfx.dest=-1;textureReady=true
 end
 gfx.mode=0;gfx.a=1
 start=start or 0;height=height or gfx.h
 for y=0,height-1,side do
  local h=math.min(side,height-y)
  for x=start,gfx.w-1,side do
   local w=math.min(side,gfx.w-x)
   gfx.blit(1,1,0,0,0,w,h,x,y,w,h)
  end
 end
end
local panelCache
local function hit(item,x,y,w,h)
 if panelCache and panelCache.capture(item,x,y,w,h) then return item end
 if y+h<0 or y>gfx.h-12 or x+w<0 or x>=hitLimit then return end
 w=math.min(w,hitLimit-x)
 if controlTrack and item.key then
  local t=controlTrack;local guid=controlGUID or R.GetTrackGUID(t)
  controlGUID=guid
  if item.key:sub(1,#guid)==guid then
   local key=item.key:sub(#guid+1)
   if key=='select' then item.selectTrack=t end
   if key:lower()=='plugins' then item.pluginsTrack=t end
   if item.set and (key=='volume' or key=='pan' or key:match('^uv4000_%d+$') or key:match('^eq%d%d$') or key:match('^filters%d%d$') or key:match('^comp%d+$') or key:match('^dyn_%d+$') or key:match('^n80_%d+$') or key:match('^api560_%d$') or key:match('^atb_') or key:match('^abbey_') or key:match('^drum_') or key:match('^classic_%d_%d+$')) then
    local setter=nil
    item.set=function(value)
     if not setter then setter=E.control_gesture(t,key,queue_group)end
     if setter then setter(value)end
    end
   elseif item.kind=='button' and not item.navigation and t~=R.GetMasterTrack(0) then
    if key=='record' then
     E.record.bind(item,t,x,y,w,h)
    elseif key=='solo' then
     item.soloTrack=t
     item.defeated=R.GetMediaTrackInfo_Value(t,'B_SOLO_DEFEAT')~=0
     item.tooltip=true
     item.help=item.defeated and 'Solo Defeated (Right-Click To Disable)' or 'Solo (Right-Click For Solo Defeat)'
    end
    local click=item.click
    local deferred=key=='eqIn' or key=='filtersIn' or key=='eqBlack' or key=='eqBrown' or key=='eqPink' or key=='uvHMF' or key=='uvLMF' or key=='hfBell' or key=='lfBell' or key=='compIn' or key:match('^n80toggle_%d+$')
    item.bulk=deferred
    item.click=function()
     if E.control_button(t,key,deferred and queue_group or nil)then return end
     if E.track_mode(t)=='Drums' then E.custom_button(t,click)else click()end
    end
   end
  end
 end
 item.x=x;item.y=y;item.w=w;item.h=h;hits[#hits+1]=item;return item
end
panelCache=dofile(dir..'panel_cache.lua')(hit)
-- Rendering precedes interact(). Never infer a held button from double-click
-- history, especially on the first draw of a new mouse-down.
function panelCache.held(key)
 return (previousCap & gfx.mouse_cap & 1)~=0 and pressedKey==key
end
local function begin_undo(label)
 R.Undo_BeginBlock2(project)
end
local function end_undo(label)
 if R.ValidatePtr(project,'ReaProject*') then R.Undo_EndBlock2(project,label or 'Console Adjustment',-1) end
end
-- Level, pan and Custom controls do not change strip layout or FX ownership.
-- An external change before the gesture still forces normal discovery.
local function local_edit(item)
 if item.key and (item.key:match('customPre$') or item.key:match('tape_assign$')) then return end
 local d=bank and bank.geometry and bank.geometry.layouts[item.track]
 local stable=d and (d.mode=='Drums' or item.kind=='fader' or item.key and item.key:sub(-3)=='pan')
 if d and stable and not item.navigation and bank.project==project
    and bank.revision==R.GetProjectStateChangeCount(project) then return bank.revision end
end
local function finish_local_edit(before,item)
 if not before then return end
 local after=R.GetProjectStateChangeCount(project)
 E.note_control_edit(project,before,after)
 bank.revision=after
 if item.kind~='fader' then bank.edited=item.track end
end
local function single(label,fn)
 begin_undo(label);local ok,err=xpcall(fn,debug.traceback);end_undo(label)
 if not ok then R.MB(err,'Console',0) end
end
queue_group=function(targets,action)
 if drag then if not drag.navigation then end_undo(drag.label)end;drag=nil end
 if R.GetPlayStateEx(project)&5~=0 then
  R.MB('Stop playback before updating processing across more than eight selected tracks. No bulk changes were started.','Selected Track Processing',0)
  return
 end
 -- Each target has a complete Undo block within one UI turn. REAPER's
 -- native insertion Undo points must not span deferred callbacks.
 bulkJob={project=project,targets=targets,action=action,index=1,completed=0,last=0}
end
local function cancel_bulk()
 if not bulkJob then return end
 if bulkJob.clean then
  routeNotice='Clean Stopped — '..bulkJob.removed..' Effects Removed'
  operation('Clean stopped')
 else routeNotice=string.format('Stopped After %d Of %d Tracks',bulkJob.completed,#bulkJob.targets) end
 routeNoticeUntil=R.time_precise()+5;bulkJob=nil
end
local function process_bulk()
 local job=bulkJob;if not job then return end
 if job.project~=project or not R.ValidatePtr(job.project,'ReaProject*')then cancel_bulk();return end
 if R.GetPlayStateEx(job.project)&5~=0 then return end
 if job.clean then
  local ok,err=xpcall(function()job.step(job)end,debug.traceback)
  if not ok then cancel_bulk();R.MB(err,'Console Cleanup',0)end
  return
 end
 -- One target per UI turn, with time for Windows/audio between insertions.
 if R.time_precise()-job.last<.05 then return end
 local t=job.targets[job.index]
 if E.valid(t)then
  R.Undo_BeginBlock2(job.project)
  local ok,err=xpcall(function()job.action(t)end,debug.traceback)
  R.Undo_EndBlock2(job.project,string.format('Update Selected Track Processing (%d/%d)',job.index,#job.targets),-1)
  if not ok then cancel_bulk();R.MB(err,'Console',0);return end
 end
 job.index=job.index+1;job.completed=job.completed+1;job.last=R.time_precise()
 if job.index>#job.targets then
  routeNotice=string.format('Updated %d Tracks',job.completed);routeNoticeUntil=R.time_precise()+5;bulkJob=nil
 end
end
local editor=nil
local function start_edit(value,label,apply)
 if not hover then return end
 editor={key=hover.key,text=tostring(value),label=label,apply=apply,selected=true,caret=#tostring(value),x=hover.x,y=hover.y,w=hover.w,h=hover.h}
end
local function commit_edit()
 if not editor then return true end
 local e=editor
 if not e.apply(e.text) then e.invalid=true;return false end
 editor=nil;return true
end
local function edit_volume(t)
 local db=E.amp_db(R.GetMediaTrackInfo_Value(t,'D_VOL'))
 start_edit(db<=-90 and '-inf' or string.format('%.1f',db),'Volume',function(input)
  if not E.valid(t) then return true end
  local value=input:lower():gsub('%s',''):gsub('db$','')
  local number=tonumber(value)
  if value=='-inf' or value=='-infinity' then number=-90 end
  if not number then return false end
  single('Set Track Volume',function()E.control_gesture(t,'volume')(clamp(number,-90,12))end);return true
 end)
end
local function edit_pan(t)
 start_edit(string.format('%.0f',R.GetMediaTrackInfo_Value(t,'D_PAN')*100),'Pan',function(input)
  local raw=input:lower():gsub('%s','')
  local n=(raw=='c' or raw=='center') and 0 or tonumber((raw:gsub('[lr%%]','')))
  if not n then return false end
  if raw:find('l') then n=-math.abs(n)elseif raw:find('r') then n=math.abs(n)end
  if E.valid(t) then single('Set Track Pan',function()E.control_gesture(t,'pan')(clamp(n,-100,100)/100)end) end;return true
 end)
end
local function edit_track_name(t)
 if not E.valid(t) or t==R.GetMasterTrack(0) then return end
 start_edit(E.name(t),'Track Name',function(name)
  if E.valid(t) then single('Rename Track',function()R.GetSetMediaTrackInfo_String(t,'P_NAME',name,true)end) end;return true
 end)
end
local function edit_control(h)
 if h.doubleClick then h.doubleClick();return end
 local pan=h.label=='Pan' or h.label=='Balance'
 local initial=h.shown or h.options and h.options[math.floor(h.value-h.lo+.5)+1]
  or string.format('%.7g',pan and h.value*100 or h.unit=='kHz' and h.value/1000 or h.value)
 start_edit(initial,h.label,function(input)
  local raw=input:lower():gsub('%s',''):gsub('−','-')
  local n
  if h.parse then n=h.parse(raw)
  elseif h.options then
   for i,s in ipairs(h.options)do
    local label=tostring(s):lower():gsub('%s','')
    local k=tonumber(raw:match('^([%d.]+)k') or '')
    if raw==label or raw==label:gsub(':1$','') or raw==label:match('^([%d.]+)m?s$')
     or k and k*1000==tonumber(s) or raw=='off' and s==0 then n=h.lo+i-1;break end
   end
  elseif pan then
   n=(raw=='c' or raw=='center') and 0 or tonumber((raw:gsub('[lr%%]','')))
   if n then n=(raw:find('l') and -math.abs(n) or raw:find('r') and math.abs(n) or n)/100 end
  else
   n=tonumber((raw:gsub('db$',''):gsub(':1$',''):gsub('k?hz$',''):gsub('k$',''):gsub('s$','')))
   if h.lo==-90 and (raw=='-inf' or raw=='-∞') then n=-90 end
   if n and (raw:match('khz$') or raw:match('k$') or h.unit=='kHz' and not raw:match('hz$') and math.abs(n)<=h.hi/1000) then n=n*1000 end
  end
  if not n or n~=n then return false end
  if h.navigation then h.set(clamp(n,h.lo,h.hi))else single(h.label,function()h.set(clamp(n,h.lo,h.hi))end)end;return true
 end)
end
local function editor_key(key)
 if not editor then return false end
 local e=editor
 if key==27 then editor=nil;return true end
 if key==13 then commit_edit();return true end
 if key==1 then e.selected=true;return true end
 if key==1818584692 then e.caret=math.max(0,e.caret-1);e.selected=false
 elseif key==1919379572 then e.caret=math.min(#e.text,e.caret+1);e.selected=false
 elseif key==1752132965 then e.caret=0;e.selected=false
 elseif key==6647396 then e.caret=#e.text;e.selected=false
 elseif key==8 or key==6579564 then
  if e.selected then e.text='';e.caret=0
  elseif key==8 and e.caret>0 then local i=e.caret;while i>1 and e.text:byte(i)>=128 and e.text:byte(i)<192 do i=i-1 end;e.text=e.text:sub(1,i-1)..e.text:sub(e.caret+1);e.caret=i-1
  elseif key==6579564 then local i=e.caret+2;while i<=#e.text and e.text:byte(i)>=128 and e.text:byte(i)<192 do i=i+1 end;e.text=e.text:sub(1,e.caret)..e.text:sub(i) end
  e.selected=false
 elseif key>=32 and key<=0x10ffff then
  local ch=utf8.char(key)
  if e.selected then e.text='';e.caret=0 end
  e.text=e.text:sub(1,e.caret)..ch..e.text:sub(e.caret+1);e.caret=e.caret+#ch;e.selected=false;e.invalid=false
 end
 return true
end
local function draw_editor()
 if not editor then return end
 local e=editor
 for _,h in ipairs(hits) do if h.key==e.key then e.x=h.x;e.y=h.y;e.w=h.w;e.h=h.h;break end end
 local width=math.min(gfx.w,math.max(90,90*zoom))
 if e.w<width then e.x=clamp(e.x+(e.w-width)/2,0,gfx.w-width);e.w=width end
 local h=math.max(24*zoom,math.min(e.h,32*zoom));local y=e.y+(e.h-h)/2
 rect(e.x,y,e.w,h,{18,23,26});color(e.invalid and {230,75,65} or {165,180,188});gfx.rect(e.x,y,e.w,h,0)
 setfont(1,'Segoe UI',math.max(12,math.floor(18*zoom)))
 local prefix=gfx.measurestr(e.text:sub(1,e.caret));local offset=math.max(0,prefix-e.w+12*zoom)
 if e.selected then rect(e.x+3,y+3,e.w-6,h-6,{61,86,106}) end
 -- Clip using a temporary image so long track names stay inside the field.
 local dest=gfx.dest;gfx.setimgdim(5,math.max(1,math.floor(e.w-8)),math.max(1,math.floor(h-4)));gfx.dest=5
 rect(0,0,e.w,h,e.selected and {61,86,106} or {18,23,26});color(colors.ink);gfx.x=-offset;gfx.y=0;gfx.drawstr(e.text)
 if not e.selected and R.time_precise()%1<.6 then line(prefix-offset,1,prefix-offset,h-6,colors.ink) end
 gfx.dest=dest;gfx.blit(5,1,0,0,0,e.w-8,h-4,e.x+4,y+2,e.w-8,h-4)
end
-- Render small artwork at four times display resolution, then filter once.
local utilityIcons={
 Plugins={slot=3,paths={{6,2,6,6},{10,2,10,6},{4,6,12,6,12,8,11.7,9.5,10.8,10.8,9.5,11.7,8,12,6.5,11.7,5.2,10.8,4.3,9.5,4,8,4,6},{8,12,8,15}}},
 Polarity={slot=7,paths={{3,14,13,2}},rings={{8,8,4.7}}},
 Routing={slot=8,paths={{2,8,7,8,7,4,12,4},{7,8,7,12,12,12}},rings={{13,4,1.4},{13,12,1.4}}}
}
local monitorIcon=dofile(dir..'monitor_icon.lua')
local markAtlas=gfx.loadimg(9,dir..'monitor-sends.png')
local function button_mark(name,cx,cy,w,h,light,tint)
 if name=='Monitor' then return monitorIcon(cx,cy,math.min(h-2,w-4,40))end
 local height=math.max(1,math.floor(math.min(h-2,w*16/22-1,40)+.5))
 local sourceH=math.max(8,height)
 local sourceW=math.floor(sourceH*22/16+.5)
 local width=math.floor(height*22/16+.5)
 gfx.a=1;gfx.mode=0
 local atlas=markAtlas
 if light then
  atlas=tint and (tint.cacheBase+9) or 719
  if gfx.getimgdim(atlas)<=0 then
   local dest=gfx.dest
   gfx.loadimg(atlas,dir..'monitor-sends.png')
   local aw,ah=gfx.getimgdim(atlas)
   local c=tint or {255,255,255}
   gfx.dest=atlas;gfx.muladdrect(0,0,aw,ah,0,0,0,1,c[1]/255,c[2]/255,c[3]/255,0);gfx.dest=dest
  end
 end
 gfx.blit(atlas,1,0,name=='Sends' and 64 or 0,(sourceH-8)*40,sourceW,sourceH,
   math.floor(cx-width/2+.5),math.floor(cy-height/2+.5),width,height)
end
local function utility_icon(name,cx,cy,size,light,tint)
 if name=='Sends' then return button_mark(name,cx,cy,size*22/16+2,size+2,light,tint)end
 local art=utilityIcons[name]
 local slot=tint and (tint.cacheBase+art.slot) or light and (710+art.slot) or art.slot
 if gfx.getimgdim(slot)~=64 then
  local dest=gfx.dest
  gfx.setimgdim(slot,-1,-1);gfx.setimgdim(slot,64,64);gfx.dest=slot
  color(tint or (light and {255,255,255} or {35,40,38}))
  for _,path in ipairs(art.paths) do
   for i=1,#path-2,2 do
    local x,y,a,b=path[i]*4,path[i+1]*4,path[i+2]*4,path[i+3]*4
    local length=math.sqrt((a-x)^2+(b-y)^2)
    local dx,dy=(y-b)*3.2/length,(a-x)*3.2/length
    gfx.triangle(x+dx,y+dy,a+dx,b+dy,a-dx,b-dy,x-dx,y-dy)
    gfx.circle(x,y,3.2,1,1);gfx.circle(a,b,3.2,1,1)
   end
  end
  for _,ring in ipairs(art.rings or {}) do
   for offset=-2.5,2.5 do gfx.circle(ring[1]*4,ring[2]*4,ring[3]*4+offset,0,1) end
  end
  gfx.dest=dest
 end
 -- The plug's stems span y=2..15 and the routing forks span x=2..15.2.
 if name=='Plugins' then cy=cy-size/32 end
 if name=='Routing' then cx=cx-size*.6/16 end
 gfx.a=1;gfx.mode=0;gfx.blit(slot,1,0,0,0,64,64,math.floor(cx-size/2+.5),math.floor(cy-size/2+.5),size,size)
end
local lens=dofile(dir..'lenses.lua')(dir)
local function button(label,x,y,w,h,on,fn,key,plug,navigation,appearance)
 x=math.floor(x+.5);y=math.floor(y+.5);w=math.floor(w+.5);h=math.floor(h+.5)
 if label=='Rec' or label=='Solo' or label=='Mono' or label=='Cut' then
  lens(label=='Rec' and 'Rec4000' or label,x,y,w,h,on,label=='Solo' and R.GetMediaTrackInfo_Value(controlTrack,'B_SOLO_DEFEAT')~=0)
  hit({key=key,kind='button',click=fn,label=label,navigation=navigation},x,y,w,h)
  return
 end
 local red=on and appearance and appearance.red
 local green=on and appearance and appearance.green
 gradient(x,y,w,h,green and {181,235,180} or red and {222,167,159} or on and {255,231,188} or {184,186,181},green and {65,161,82} or red and {184,75,61} or on and {232,163,84} or {147,151,143})
 -- StageMix-style light concentrated at the center, fading into the shaded rim.
 if on then
  local glow=green and {166,255,168} or red and {255,99,65} or {255,239,199}
  local steps=16
  for i=1,steps do
   local f=i/steps
   color(glow,red and .055 or .08)
   gfx.rect(x+2*zoom+w*.30*f,y+2*zoom+h*.35*f,math.max(1,w-4*zoom-w*.60*f),math.max(1,h-4*zoom-h*.70*f),1)
  end
 end
 local rim=red and {241,194,182} or {210,213,205}
 line(x,y,x+w-1,y,rim);line(x,y,x,y+h-1,rim)
 rect(x,y+h-2,w,2,{40,44,40});rect(x+w-2,y,2,h,{40,44,40})
 line(x+1,y+1,x+w-3,y+1,rim)
 if on=='bypass' then E.bypassFace('4000',x,y,w,h)end
 local tx,tw=x,w
 if plug then
  local cx=label=='' and x+(w-2)/2 or x+14*zoom
  if plug=='send' then button_mark('Sends',cx,y+(h-2)/2,w,h-2)
  else utility_icon(plug=='phase' and 'Polarity' or 'Plugins',cx,y+(h-2)/2,math.min(16*zoom,h-3)) end
  tx=x+24*zoom;tw=w-28*zoom
 end
 local size=17*zoom
 if label~='' then text(label,tx,y,tw-2,size,appearance and appearance.red and {145,27,23} or {25,29,25},h-2)end
 hit({key=key,kind='button',click=fn,label=label,navigation=navigation},x,y,w,h)
end
local knobSprites,knobSlot={},32
-- Centered Stage50-style caps, with cached supersampling for smooth small knobs.
local function draw_knob(cx,cy,r,cap,fraction,scale,flat,markInk)
 local zoom=scale or zoom
 local key=string.format('%.3f:%.3f:%d:%d:%d',r,zoom,cap[1],cap[2],cap[3])
 if flat then key='flat:'..key end
 local sprite=knobSprites[key]
 if not sprite then
  if knobSlot>=288 then
   for slot=32,287 do gfx.setimgdim(slot,-1,-1) end
   knobSprites={};knobSlot=32
  end
  local ss=4;local pad=math.ceil(r+6*zoom);local size=pad*2+1
  local mid=(pad+.5)*ss;local rad=r*ss;local z=zoom*ss
  local dest=gfx.dest;local slot=knobSlot;knobSlot=knobSlot+1
  gfx.setimgdim(slot,size*ss,size*ss);gfx.dest=slot;gfx.mode=0
  if not flat then
  color({22,25,25},.6);gfx.circle(mid,mid+3.5*z,rad+z,1,1)
  color({61,67,65});gfx.circle(mid,mid+2.5*z,rad,1,1)
  color({117,124,119});gfx.circle(mid,mid+1.4*z,rad,1,1)
  end
  color({184,190,181});gfx.circle(mid,mid,rad,1,1)
  local rr=math.max(1,rad-1.6*z)
  -- Integer, filled pixel rows prevent the gaps produced by fractional lines.
  for row=math.floor(mid-rr),math.ceil(mid+rr)-1 do
   local yy=row+.5-mid
   if math.abs(yy)<rr then
    local dx=math.sqrt(rr*rr-yy*yy);local t=(yy+rr)/(2*rr)
    local c={};for n=1,3 do c[n]=clamp(cap[n]+16-38*t,0,255) end
    color(c);gfx.rect(mid-dx,row,dx*2,1,1)
   end
  end
  gfx.dest=dest;sprite={slot=slot,size=size,pad=pad};knobSprites[key]=sprite
 end
 gfx.mode=0;gfx.a=1
 gfx.blit(sprite.slot,1,0,0,0,sprite.size*4,sprite.size*4,math.floor(cx-sprite.pad),math.floor(cy-sprite.pad),sprite.size,sprite.size)
 -- The pointer moves independently. Dragging never evicts the face textures.
 local angle=math.rad(135+270*clamp(fraction,0,1))
 local ux,uy=math.cos(angle),math.sin(angle);local half=math.max(.75,1.1*zoom)
 local x1,y1=cx+ux*r*.16,cy+uy*r*.16
 local x2,y2=cx+ux*r*.83,cy+uy*r*.83
 -- Keep the gray Custom pointer legible on pale caps.
 if markInk and cap[1]>=145 and cap[2]>=145 then
  local edge=half+math.max(.7,.75*zoom)
  color({40,42,43});gfx.triangle(x1-uy*edge,y1+ux*edge,x2-uy*edge,y2+ux*edge,x2+uy*edge,y2-ux*edge,x1+uy*edge,y1-ux*edge)
 end
 color(markInk or {230,234,225});gfx.triangle(x1-uy*half,y1+ux*half,x2-uy*half,y2+ux*half,x2+uy*half,y2-ux*half,x1+uy*half,y1-ux*half)
end
local function normalize(v,lo,hi,log)return log and math.log(clamp(v,lo,hi)/lo)/math.log(hi/lo) or (v-lo)/(hi-lo)end
local function denormalize(v,lo,hi,log)return log and lo*(hi/lo)^v or lo+(hi-lo)*v end
-- The 4000 uses one cap diameter on both pages, buses, pans and sends.
-- Keep each original hit area, including the larger pan and level targets.
function panelCache.sslDial(x,y,cap,fraction,z)
 local r=16*z
 for i=0,10 do
  local a=math.rad(135+i*27)
  color(colors.muted);gfx.circle(x+math.cos(a)*(r+4*z),y+math.sin(a)*(r+4*z),1.15*z,1,1)
 end
 draw_knob(x,y,r,cap,fraction,z)
end
local function knob(key,label,x,y,r,cap,value,lo,hi,default,setter,unit,log,marks,scale,reverse,selectedMark)
 scale=scale or 1
 local fraction=normalize(value,lo,hi,log)
 if reverse then fraction=1-fraction end
 panelCache.sslDial(x,y,cap,fraction,zoom)
 if marks then
  for i,v in ipairs(marks) do local a=math.rad(135+(i-1)*270/(#marks-1));text(v,x+math.cos(a)*(r+13*zoom)-13*zoom,y+math.sin(a)*(r+13*zoom)-6*zoom,26*zoom,10*zoom,i==selectedMark and {255,218,86} or colors.muted) end
 end
 if unit then text(unit,x-25*zoom,y+r+7*zoom,50*zoom,10*zoom,colors.muted) end
 return hit({key=key,label=label,kind='knob',value=value,lo=lo,hi=hi,default=default,set=setter,log=log,unit=unit,scale=scale,reverse=reverse},x-r-6*zoom,y-r-6*zoom,2*r+12*zoom,2*r+12*zoom)
end
local function value_hit(h,x,y,w,height,options)
 if not h then return end
 h.options=options
 hit({key=h.key..'Value',kind='value',label=h.label,lo=h.lo,hi=h.hi,value=h.value,
  set=h.set,options=options},x,y,w,height)
end
local gainmarks={'−15','9','3','0','3','9','+15'}
function panelCache.modelKeys(t,right,cy,s,sy,bus)
 local selected=E.model(t)
 local width=math.floor((bus and 35 or 38)*s+.5)
 local gap=math.max(2,math.floor((bus and 8 or 10)*s+.5))
 if bus then
  local left=right-4*width-3*gap
  button('In',left,cy-31.5*sy,width,63*sy,E.enabled(t,'eq'),function()E.toggle(t,'eq')end,R.GetTrackGUID(t)..'eqIn')
 end
 local function draw(cx,model,key,ink)
  local on=selected==model
  button('',cx-width/2,cy-31.5*sy,width,63*sy,on,
   function()E.set_model(t,on and 3 or model)end,R.GetTrackGUID(t)..key)
  -- Cover fractional edge pixels so the small round insert stays smooth.
  local r=math.min(13*s,math.max(3.25,9*s))
  for py=math.floor(cy-r-1),math.ceil(cy+r) do
   for px=math.floor(cx-r-1),math.ceil(cx+r) do
    local dx,dy=px+.5-cx,py+.5-cy
    local coverage=clamp(r+.5-math.sqrt(dx*dx+dy*dy),0,1)
    if coverage>0 then color(ink,coverage);gfx.rect(px,py,1,1) end
   end
  end
end
 draw(right-width*2.5-2*gap,0,'eqBrown',{129,72,39})
 draw(right-width*1.5-gap,1,'eqBlack',{22,23,24})
 draw(right-width*.5,2,'eqPink',{221,121,166})
end
-- Share rounded endpoints between segments. Blend adjacent pixels along
-- the minor axis so diagonals remain continuous at fractional zoom.
function panelCache.rule(x,y,u,v,c)
 x,y,u,v=math.floor(x+.5),math.floor(y+.5),math.floor(u+.5),math.floor(v+.5)
 if x==u or y==v then
  color(c);gfx.rect(math.min(x,u),math.min(y,v),math.abs(u-x)+1,math.abs(v-y)+1,1);return
 end
 local steep=math.abs(v-y)>math.abs(u-x)
 if steep then x,y,u,v=y,x,v,u end
 if u<x then x,u,y,v=u,x,v,y end
 local slope=(v-y)/(u-x)
 for i=x,u do
  local pos=y+(i-x)*slope
  local j=math.floor(pos)
  local f=pos-j
  color(c,1-f);gfx.rect(steep and j or i,steep and i or j,1,1,1)
  if f>0 then color(c,f);gfx.rect(steep and j+1 or i,steep and i or j+1,1,1,1)end
 end
end
function panelCache.busKeys(t,x,y,w,h)
 local s,sy=w/346,h/1190
 text('EQ',x+10*s,y+699*sy,44*s,14*zoom,colors.muted)
 panelCache.rule(x+61*s,y+712*sy,x+138*s,y+712*sy,colors.muted)
 panelCache.modelKeys(t,math.floor(x+326*s+.5),y+711.5*sy,s,sy,true)
end
local function draw_eq(t,x,y,w,part,height)
 local line=panelCache.rule
 local s=w/346;local guid=R.GetTrackGUID(t)
 local sy=height and height/1190 or s
 local model=E.model(t);local range=E.range(t);local qmax=E.qmax(t)
 local lfColor=model==3 and {105,60,150} or model==2 and {171,108,137} or model==1 and {37,39,40} or colors.brown
 local gainmarks={tostring(-range),'9','3','0','3','9','+'..range}
 if part=='eq' then y=y-254*sy end
 local function eqknob(name,xx,yy,cap,kind,band,param,lo,hi,default,unit,log,marks)
  if kind=='eq' and model==3 then
   -- Keep the common bus coordinates and bind each band to UV's JSFX sliders.
   local p=({[0]={11,10},[1]={8,6,7},[2]={4,2,3},[3]={1,0}})[band][param+1]
   local spec=E.uv_binding(t,p)
   local v=panelCache.read(E.uv_read,t,p)*spec.scale
   local shelf=#spec.options>0
   if shelf then
    marks=spec.options
    name=band==3 and 'HF Shelf' or 'LF Shelf'
   elseif param==0 then
    marks=band==2 and {'.6','1','1.5','2.3','3.6','5.7','9'} or {'.1','.15','.22','.33','.5','.74','1.1'}
   elseif param==1 then
    local step=spec.hi//3
    marks={spec.lo,2*step,step,0,step,2*step,'+'..spec.hi}
   else
    marks=spec.scale==4 and {'10','6.7','4.5','3','2'} or {'2.5','1.7','1.1','.75','.5'}
   end
   local item=knob(guid..'uv4000_'..p,name,x+xx*s,y+yy*sy,31*s,cap,v,spec.lo,spec.hi,spec.default,
    spec.set,unit,spec.log,marks,1,param==2,shelf and math.floor(v+.5)+1 or nil)
   if item then
    item.eqHelp=true;item.eqReset=true
    if shelf then panelCache.uvShelf(item,p,name,spec.options,math.floor(v+.5)+1)end
   end
   return
  end
  if kind=='eq' and param==1 then
   local bandRange=E.range(t,band);lo=-bandRange;hi=bandRange
   marks={tostring(-bandRange),'9','3','0','3','9','+'..bandRange}
  end
  local v=panelCache.read(E.read,t,kind,band,param,default)
  local h=knob(guid..kind..band..param,name,x+xx*s,y+yy*sy,31*s,cap,v,lo,hi,default,function(new)if E.valid(t) then E.write(t,kind,band,param,new) end end,unit,log,marks,1,param==2)
  if h and h.key==guid..kind..band..param then
   h.eqHelp=true;h.eqReset=true
   -- The Pink range switches act on the mids. Keep the stored dial in base Hz.
   if model==2 and kind=='eq' and param==0 and (band==1 or band==2) and E.bell(t,band==1 and 0 or 3) then
    h.tooltip=true
    h.help=('%s  %.1f Hz  (%g Hz %s)'):format(name,band==1 and v/3 or v*3,v,band==1 and '÷3' or '×3')
   end
  end
 end
 local function eqbutton(label,xx,yy,ww,hh,on,fn,key)
  if model==3 and (key=='hfBell' or key=='lfBell') then
   local high=key=='hfBell'
   panelCache.uvFocus(t,high and 'uvHMF' or 'uvLMF',high and 5 or 9,high and 'HMF' or 'LMF',x+xx*s,y+yy*sy,ww*s,hh*s)
  else button(label,x+xx*s,y+yy*sy,ww*s,hh*s,on,fn,guid..key)end
 end
 if part~='eq' then
 eqknob('Low-Pass Filter',96,91,colors.gray,'filters',1,0,3000,20000,20000,'kHz',true,{'3','3.5','4','5','8','12','20'})
 eqknob('High-Pass Filter',247,154,colors.gray,'filters',0,0,20,350,20,'Hz',true,{'20','70','120','200','350'})
 -- Filter-response symbols: flat then falling LP, rising then flat HP.
 line(x+80*s,y+158*sy,x+101*s,y+158*sy,colors.muted)
 line(x+101*s,y+158*sy,x+112*s,y+170*sy,colors.muted)
 line(x+231*s,y+233*sy,x+242*s,y+221*sy,colors.muted)
 line(x+242*s,y+221*sy,x+263*s,y+221*sy,colors.muted)
 eqbutton('In',212,19,68,38,E.enabled(t,'filters'),function()E.toggle(t,'filters')end,'filtersIn')
 text('FILTERS',x+10*s,y+218*sy,110*s,13*zoom,colors.muted);line(x+8*s+1,y+254*sy,x+w-8*s-1,y+254*sy,colors.muted)
 end
 if part=='filters' then return end
 eqknob('HF Gain',96,322,colors.red,'eq',3,1,-range,range,0,'dB',false,gainmarks)
 eqknob('HF Frequency',246,397,colors.red,'eq',3,0,1500,16000,8000,'kHz',true,{'1.5','2','5','8','10','14','16'})
 eqbutton(model==2 and '×3' or 'Bell',212,278,68,40,E.bell(t,3),function()E.toggle_bell(t,3)end,'hfBell')
 text('HF',x+12*s,y+389*sy,40*s,11*zoom,colors.muted)
 line(x+18*s,y+420*sy,x+127*s,y+420*sy,colors.muted);line(x+127*s,y+420*sy,x+183*s,y+472*sy,colors.muted);line(x+183*s,y+472*sy,x+328*s,y+472*sy,colors.muted)
 eqknob('HMF Gain',96,491,colors.green,'eq',2,1,-range,range,0,'dB',false,gainmarks)
 eqknob('HMF Frequency',246,559,colors.green,'eq',2,0,600,7000,3000,'kHz',true,{'.6','.8','1.5','3','4.5','6','7'})
 eqknob('HMF Q',96,628,colors.green,'eq',2,2,.5,qmax,1.5,'Q',true,{tostring(qmax),'2','1.5','1','.5'})
 text('HMF',x+12*s,y+560*sy,55*s,11*zoom,colors.muted)
 panelCache.busKeys(t,x,y,w,1190*sy)
 eqknob('LMF Gain',96,789,colors.blue,'eq',1,1,-range,range,0,'dB',false,gainmarks)
 eqknob('LMF Frequency',246,858,colors.blue,'eq',1,0,200,2500,1000,'kHz',true,{'.2','.3','.8','1','1.5','2','2.5'})
 eqknob('LMF Q',96,926,colors.blue,'eq',1,2,.5,qmax,1.5,'Q',true,{tostring(qmax),'2','1.5','1','.5'})
 text('LMF',x+12*s,y+859*sy,55*s,11*zoom,colors.muted)
 line(x+18*s,y+1013*sy,x+127*s,y+1013*sy,colors.muted);line(x+127*s,y+1013*sy,x+183*s,y+961*sy,colors.muted);line(x+183*s,y+961*sy,x+328*s,y+961*sy,colors.muted)
 eqknob('LF Frequency',246,1027,lfColor,'eq',0,0,30,450,200,'Hz',true,{'30','50','100','200','300','400','450'})
 eqknob('LF Gain',96,1100,lfColor,'eq',0,1,-range,range,0,'dB',false,gainmarks)
 text('LF',x+12*s,y+1039*sy,40*s,11*zoom,colors.muted)
 eqbutton(model==2 and '÷3' or 'Bell',212,1116,68,40,E.bell(t,0),function()E.toggle_bell(t,0)end,'lfBell')
end
function panelCache.eq(t,x,y,w,height)
 local state={'4000',R.GetTrackGUID(t),zoom,w,height,E.model(t),E.enabled(t,'filters') or false,
  E.enabled(t,'eq') or false,E.bell(t,0) or false,E.bell(t,3) or false}
 local pad=math.ceil(12*zoom)
 panelCache.draw(t,x-pad,y-pad,w+2*pad,height+2*pad,state,function(a,b)
  draw_eq(t,a+pad,b+pad,w,nil,height)
 end)
end
local function draw_meter(t,channel,x,y,h)
 local peak=R.Track_GetPeakInfo(t,channel);local db=E.amp_db(peak)
 rect(x,y,7*zoom,h,{28,32,33})
 for i=0,23 do local threshold=-60+i*60/23
  if db>=threshold then rect(x,y+h-(i+1)*h/24,7*zoom,h/24-2,threshold>=-3 and {239,64,47} or threshold>=-12 and {239,195,52} or {62,184,87}) end
 end
end
local function routing_row(t,x,y,w)
 local guid=R.GetTrackGUID(t);local r=E.routing(t)
 local states={r.main,r.sends>0,r.receives>0,r.hardware>0}
 local caps={{82,171,101},{226,155,64},{85,158,219},{180,122,204}}
 local gap=5*zoom;local margin=12*zoom;local width=(w-2*margin-3*gap)/4
 for i=1,4 do local xx=x+margin+(i-1)*(width+gap)
  rect(xx,y,width,12*zoom,{17,20,21});rect(xx+zoom,y+zoom,width-2*zoom,10*zoom,states[i] and caps[i] or {70,75,75})
 end
 hit({key=guid..'routing',kind='routing',track=t,label='Open Routing',navigation=true},x,y,w,18*zoom)
end
local function choose_input(t)
 local choices=E.input_choices();local labels={};local current=R.GetMediaTrackInfo_Value(t,'I_RECINPUT')
 for _,v in ipairs(choices) do labels[#labels+1]=(current==v.value and '!' or '')..v.name:gsub('[|<>#!]',' ') end
 gfx.x=gfx.mouse_x;gfx.y=gfx.mouse_y;local n=gfx.showmenu(table.concat(labels,'|'))
 if choices[n] then single('Set Track Input',function()R.SetMediaTrackInfo_Value(t,'I_RECINPUT',choices[n].value)end) end
end
local function record_button(t,x,y,w,h)
 local on=R.GetMediaTrackInfo_Value(t,'I_RECARM')~=0 and R.GetMediaTrackInfo_Value(t,'I_RECMODE')~=2
 button('Rec',x,y,w,h,on,function()R.CSurf_OnRecArmChange(t,-1)end,R.GetTrackGUID(t)..'record',false,false,{red=true})
end
local function polarity_button(t,x,y,w,h)
 button('',x,y,w,h,R.GetMediaTrackInfo_Value(t,'B_PHASE')~=0,function()R.SetTrackUIPolarity(t,-1,3)end,R.GetTrackGUID(t)..'polarity','phase')
end
local function monitor_button(t,x,y,w,h)
 local mode=math.floor(R.GetMediaTrackInfo_Value(t,'I_RECMON'))
 local key=R.GetTrackGUID(t)..'monitor'
 button('',x,y,w,h,mode~=0,function()
  R.SetTrackUIInputMonitor(t,(mode+1)%3,3)
  R.TrackList_AdjustWindows(false)
 end,key,false,false,{green=mode==2})
 button_mark('Monitor',math.floor(x+.5)+(math.floor(w+.5)-2)/2,math.floor(y+.5)+(math.floor(h+.5)-2)/2,w,h-2)
 local item=hits[#hits]
 if item and item.key==key then item.label=({'Monitor: Off','Monitor: On','Monitor: Auto (Tape Style)'})[mode+1];item.tooltip=true end
end
local function select_track(t)
 local ctrl=(gfx.mouse_cap&4)~=0;local shift=(gfx.mouse_cap&8)~=0
 local master=R.GetMasterTrack(0)
 if shift and selectionAnchor and E.valid(selectionAnchor) and t~=master and selectionAnchor~=master then
  local a=R.GetMediaTrackInfo_Value(selectionAnchor,'IP_TRACKNUMBER')
  local b=R.GetMediaTrackInfo_Value(t,'IP_TRACKNUMBER')
  if not ctrl then R.SetOnlyTrackSelected(t) end
  for i=math.min(a,b),math.max(a,b) do R.CSurf_OnSelectedChange(R.GetTrack(0,i-1),1) end
 elseif ctrl then
  R.CSurf_OnSelectedChange(t,R.IsTrackSelected(t) and 0 or 1);selectionAnchor=t
 else
  R.SetOnlyTrackSelected(t);selectionAnchor=t
 end
 requestedTrack=R.IsTrackSelected(t) and t or nil
 R.TrackList_AdjustWindows(false);R.UpdateArrange()
end
local function input_selector(t,x,y,w,h,dark)
 local cx,cy=x+w-h*.45,y+h*.50
 local size=h*.15
 if dark then gfx.set(.18,.17,.14,1)else gfx.set(.91,.91,.87,1)end
 gfx.triangle(cx-size,cy-size*.45,cx+size,cy-size*.45,cx,cy+size*.65)
 hit({key=R.GetTrackGUID(t)..'input',kind='button',navigation=true,label='Select Input',
  click=function()choose_input(t)end},x+w-math.min(w,h),y,math.min(w,h),h)
end
-- Folding is a per-track Console view preference, independent of folder visibility.
local fold={}
function fold.active(t)return bank and bank.foldable[t]end
function fold.button(t,x,y,w,h,dark,closed)
 local guid=R.GetTrackGUID(t)
 local size=math.min(w*.70,h*.62)
 local cx,cy=math.floor(x+w/2+.5),math.floor(y+h/2+.5)
 local direction=closed and -1 or 1
 local half=math.max(2,math.floor(size*.39+.5))
 local step=math.max(2,math.floor(size*.24+.5))
 color(dark and {44,41,33} or {238,237,220})
 for i=-1,0 do
  local a=cx+direction*(2*i+1)*step
  local b=a+direction*step
  local start=a-direction*math.floor(step/2)
  local tip=b-direction*math.floor(step/2)
  gfx.line(start,cy-half,tip,cy,1)
  gfx.line(tip,cy,start,cy+half,1)
 end
 hit({key=guid..'foldSub',kind='button',navigation=true,tooltip=true,
  label=closed and 'Expand Sub-Master' or 'Collapse Sub-Master',click=function()
   R.SetExtState(section,'foldSub:'..guid,closed and '0' or '1',true)
   bank=nil
  end},x,y,w,h)
end
function fold.strip(t,x,y,w,h)
 local c=E.color(t)
 local dark=.2126*c[1]+.7152*c[2]+.0722*c[3]>=123
 local ink=dark and {44,41,33} or {238,237,220}
 local left,right=math.floor(x+.5),math.floor(x+w+.5)
 local width=right-left
 local buttonH=math.min(h*.30,width*40/36)
 rect(left,y,width,h,c)
 -- Rotate only the label. Keep the chevrons horizontal at the foot of the strip.
 local font=math.max(7,math.floor(math.min(width*.50,(h-buttonH)/7)))
 setfont(1,'Segoe UI Semibold',font)
 local tw,th=gfx.measurestr('Sub-Master')
 tw,th=math.ceil(tw)+4,math.ceil(th)+2
 local dest=gfx.dest
 local slot=789
 if not fold.image or fold.image.font~=font or fold.image.dark~=dark or fold.image.r~=c[1] or fold.image.g~=c[2] or fold.image.b~=c[3] then
  -- Rotate in a square scratch image, then crop the vertical label so
  -- the blit cannot clip letters or overwrite neighboring strips.
  gfx.setimgdim(slot,tw,tw);gfx.dest=slot
  rect(0,0,tw,tw,c);color(ink);gfx.x=0;gfx.y=0;gfx.drawstr('Sub-Master',5,tw,tw)
  gfx.setimgdim(slot+1,tw,tw);gfx.dest=slot+1
  gfx.a=1;gfx.blit(slot,1,-math.pi/2,0,0,tw,tw,0,0,tw,tw)
  gfx.dest=dest
  fold.image={font=font,dark=dark,r=c[1],g=c[2],b=c[3]}
 end
 local scale=math.min(1,(h-buttonH-4)/tw,width/th)
 local dw,dh=tw*scale,th*scale
 gfx.a=1;gfx.blit(slot+1,1,0,(tw-th)/2,0,th,tw,left+(width-dh)/2,y+(h-buttonH-dw)/2,dh,dw)
 hit({key=R.GetTrackGUID(t)..'select',kind='button',navigation=true,label='Select Track',
  click=function()select_track(t)end},left,y,width,h-buttonH)
 fold.button(t,left,y+h-buttonH,width,buttonH,dark,true)
 return h
end
local function folder_icon(t,x,y,w,h,darkInk,drawOnTape)
 local guid=R.GetTrackGUID(t);local closed=collapsed(guid)
 local size=math.min(w*.71,h*.65)
 local left=math.floor(x+(w-size)/2+.5);local top=math.floor(y+(h-size*.72)/2+.5)
 local tab=math.max(1,math.floor(size*.15+.5));local body=math.max(3,math.floor(size*.56+.5))
 local width=math.max(4,math.floor(size+.5));local tabW=math.floor(width*.43)
 color(darkInk and {44,41,33} or {238,237,220})
 if drawOnTape then
  drawOnTape(closed,left,top,size,size*76/96)
 elseif closed then
  gfx.rect(left,top,tabW,tab+1,1);gfx.rect(left,top+tab,width,body,1)
 else
  local pts={{0,tab+body},{0,0},{tabW,0},{tabW+tab,tab},{width,tab},{width,tab+body},{0,tab+body}}
  for i=2,#pts do gfx.line(left+pts[i-1][1],top+pts[i-1][2],left+pts[i][1],top+pts[i][2],1)end
 end
 hit({key=guid..'folder',kind='button',navigation=true,label=closed and 'Expand Folder' or 'Collapse Folder',click=function()
  R.SetExtState(section,'folder:'..guid,collapsed(guid) and '0' or '1',true)
  bank=nil
 end},x,y,w,h)
end
local function draw_name(t,x,y,w,c,scale,arrow)
 local zoom=scale or zoom
 local guid=R.GetTrackGUID(t);local armed=t~=R.GetMasterTrack(0) and R.GetMediaTrackInfo_Value(t,'I_RECARM')~=0 and R.GetMediaTrackInfo_Value(t,'I_RECMODE')~=2
 local folder=t~=R.GetMasterTrack(0) and R.GetMediaTrackInfo_Value(t,'I_FOLDERDEPTH')>0
 local inset=folder and (arrow and 12 or 27)*zoom or 4*zoom
 local tail=fold.active(t) and 27*zoom or 0
 local selected=R.IsTrackSelected(t)
 rect(x,y,w,34*zoom,selected and {67,104,125} or {32,36,39})
 text(armed and E.input_name(t) or E.name(t),x+inset,y+3*zoom,w-inset-tail-(armed and 25 or 4)*zoom,20*zoom,selected and {248,250,244} or colors.ink)
 rect(x,y+29*zoom,w,6*zoom,c)
 if selected then line(x,y,x+w,y,{169,208,225}) end
 hit({key=guid..'select',kind='button',navigation=true,label='Select Track',click=function()select_track(t)end,doubleClick=not armed and function()edit_track_name(t)end or nil},x,y,w-tail,35*zoom)
 if tail>0 then fold.button(t,x+w-tail,y,tail,28*zoom,false)end
 if armed then input_selector(t,x+inset,y,w-inset-tail,28*zoom,false)end
 if folder then folder_icon(t,x+2*zoom,y+3*zoom,inset-4*zoom,23*zoom,false,arrow)end
end
local function draw_compressor(t,x,y,w)
 local z=w/166;local guid=R.GetTrackGUID(t)
 rect(x+12*z,y+4*z,w-24*z,64*z,{16,18,19});color(colors.muted);gfx.rect(x+12*z,y+4*z,w-24*z,64*z,0)
 local gr=E.comp_enabled(t) and E.comp_read(t,22,0) or 0
 for i,v in ipairs({0,4,8,12,16,20}) do
  local a=math.rad(205+(i-1)*26);local cx=x+w/2;local cy=y+75*z
  line(cx+math.cos(a)*48*z,cy+math.sin(a)*48*z,cx+math.cos(a)*54*z,cy+math.sin(a)*54*z,colors.ink)
  text(v,cx+math.cos(a)*61*z-8*z,cy+math.sin(a)*61*z-5*z,16*z,8*zoom,colors.muted)
 end
 local a=math.rad(205+clamp(gr,0,20)/20*130)
 local cx,cy=x+w/2,y+75*z
 local dx,dy=math.cos(a)*51*z,math.sin(a)*51*z
 -- The pivot sits below the glass; draw only from its bottom interior edge.
 local start=(y+67*z-cy)/dy
 line(cx+dx*start,cy+dy*start,cx+dx,cy+dy,colors.ink)
 text('Compression',x+20*z,y+50*z,w-40*z,10*zoom)
 local specs={{'Threshold',16,0,-15,15,0,44,99,'dB'},{'Make-Up',17,0,0,15,0,122,99,'dB'},
 {'Attack',18,4,0,5,4,44,160,'ms'},{'Release',19,4,0,4,4,122,160,'s'},{'Ratio',20,1,0,2,1,44,221,''}}
 local steps={[18]={'0.1','0.3','1','3','10','30'},[19]={'0.1','0.3','0.6','1.2','Auto'},[20]={'2:1','4:1','10:1'}}
 for _,v in ipairs(specs) do
  local value=E.comp_read(t,v[2],v[3]);local p=v[2]
  local control=knob(guid..'comp'..p,v[1],x+v[7]*z,y+v[8]*z,15*z,p==17 and colors.pan or {190,185,156},value,v[4],v[5],v[6],function(n)E.comp_write(t,p,steps[p] and math.floor(n+.5) or n)end,nil,false)
  text(v[1],x+(v[7]-32)*z,y+(v[8]+20)*z,64*z,10*zoom)
  value_hit(control,x+(v[7]-28)*z,y+(v[8]+30)*z,56*z,15*z,steps[p])
  text(steps[p] and steps[p][math.floor(value+.5)+1] or string.format('%.1f',value),x+(v[7]-28)*z,y+(v[8]+33)*z,56*z,9*zoom,colors.muted)
 end
 button('In',x+105*z,y+210*z,34*z,24*z,E.comp_enabled(t),function()E.comp_toggle(t)end,guid..'compIn')
 line(x,y+267*z,x+w,y+267*z,colors.muted)
 return 275*z
end
-- One cached cream face is shared by both LUFS meters. Only needles redraw.
local loudnessFaceW,loudnessFaceH=0,0
local loudnessNeedles={}
local function loudness_angle(value)return -1.06+clamp((value+48)/48,0,1)*2.12 end
local function analog_loudness_face(x,y,w,h)
 local ss=2;local iw,ih=math.max(1,math.floor(w*ss)),math.max(1,math.floor(h*ss))
 if iw~=loudnessFaceW or ih~=loudnessFaceH then
  loudnessFaceW,loudnessFaceH=iw,ih
  local dest=gfx.dest;gfx.setimgdim(6,iw,ih);gfx.dest=6
  local z=zoom*ss
  rect(0,0,iw,ih,{14,16,15})
  gradient(z,z,iw-2*z,ih-2*z,{100,101,89},{45,47,42})
  rect(3*z,3*z,iw-6*z,ih-6*z,{103,94,64})
  gradient(5*z,5*z,iw-10*z,ih-10*z,{249,231,172},{207,182,112})
  local cx,cy=iw*.5,ih*1.08;local rx,ry=iw*.44,ih*.69
  local ink={68,60,40};local red={163,47,33}
  local function point(a,r)return cx+math.sin(a)*rx*r,cy-math.cos(a)*ry*r end
  for i=0,95 do
   local a=-1.06+2.12*i/96;local b=-1.06+2.12*(i+1)/96
   local x1,y1=point(a,1);local x2,y2=point(b,1);line(x1,y1,x2,y2,ink)
   if a>=loudness_angle(-9) then
    for r=.91,.98,.012 do local xx,yy=point(a,r);local xx2,yy2=point(b,r);line(xx,yy,xx2,yy2,red)end
   end
  end
  for value=-48,0,3 do
   local a=loudness_angle(value);local major=value%12==0 or value==-18 or value==-6
   local x1,y1=point(a,1.01);local x2,y2=point(a,major and 1.12 or 1.07)
   line(x1,y1,x2,y2,value>=-9 and red or ink)
  end
  for _,value in ipairs({-48,-36,-24,-12,0})do
   local xx,yy=point(loudness_angle(value),1.24)
   xx=clamp(xx,17*z,iw-17*z)
   text(tostring(value),xx-14*z,yy-5*z,28*z,math.max(9,9*zoom)*ss,ink)
  end
  text('LUFS',8*z,ih-25*z,40*z,math.max(9,10*zoom)*ss,ink)
  line(6*z,7*z,iw-7*z,7*z,{255,247,211})
  line(5*z,ih-5*z,iw-5*z,ih-5*z,{69,65,48})
  gfx.dest=dest
 end
 gfx.blit(6,1,0,0,0,iw,ih,x,y,w,h)
end
local function analog_loudness(key,value,x,y,w,h)
 analog_loudness_face(x,y,w,h)
 local now=R.time_precise();local target=clamp(value or -60,-48,0)
 local state=loudnessNeedles[key]
 if not state then state={value=target,time=now};loudnessNeedles[key]=state end
 state.value=state.value+(target-state.value)*(1-math.exp(-math.max(0,now-state.time)/.08));state.time=now
 local a=loudness_angle(state.value)
 local cx,cy=x+w*.5,y+h*1.08
 local tx,ty=cx+math.sin(a)*w*.44*.98,cy-math.cos(a)*h*.69*.98
 -- The pivot lies below the window: clip the needle at its inner bottom edge.
 local bottom=y+h-6*zoom;local fraction=(cy-bottom)/(cy-ty)
 local sx,sy=cx+(tx-cx)*fraction,bottom
 line(sx+zoom,sy,tx+zoom,ty,{169,151,105})
 line(sx,sy,tx,ty,{38,35,27})
 line(sx-.5*zoom,sy,tx-.5*zoom,ty,{38,35,27})
end
local function draw_loudness(t,x,y,w,h)
 local vals=E.meter_read();local z=zoom
 local function fmt(v)if not v then return '—' end;return v>-99 and string.format('%.1f',v) or '−∞' end
 local faceW=w-12*z;local faceH=faceW*.48;local stride=faceH+55*z
 for i,key in ipairs({'m','s'})do
  local yy=y+(i-1)*stride
  text(i==1 and 'Momentary' or 'Short-Term',x,yy+3*z,w,12*z)
  analog_loudness(R.GetTrackGUID(t)..key,vals and vals[key],x+6*z,yy+24*z,faceW,faceH)
  text(fmt(vals and vals[key]),x,yy+faceH+30*z,w,12*z,colors.muted)
 end
 local yy=y+math.max(2*stride+12*z,h-155*z)
 text('Integrated',x,yy,w,12*z);text(fmt(vals and vals.i),x,yy+20*z,w,18*z,colors.muted)
 text('Peak',x,yy+53*z,w,12*z);text(fmt(vals and vals.peak),x,yy+73*z,w,18*z,colors.muted)
--@windows
 button('Tape',x+w/2+4*z,yy+108*z,64*z,25*z,E.tapeIn,E.toggleTape,R.GetTrackGUID(t)..'viewTape',false,true)
 button('Reset',x+w/2-68*z,yy+108*z,64*z,25*z,false,function()E.meter_reset()end,'meterReset',false,true)
--@endwindows
--@portable  button('Reset',x+w/2-32*z,yy+108*z,64*z,25*z,false,function()E.meter_reset()end,'meterReset',false,true)
end

-- Common bottom rows for every 4000 strip; leave the scrollbar clear.
function panelCache.footer4000(z)
 return gfx.h-18-(67+35)*z
end
local function footer_row()
 return panelCache.footer4000(zoom)
end
local function draw_sub(t,x,cw)
 local w=cw-2*zoom;local guid=R.GetTrackGUID(t);local c=E.color(t);local y=headerH+10*zoom
 channels[#channels+1]={track=t,x=x,w=math.min(w,hitLimit-x)}
 rect(x,y,w,4*zoom,c);y=y+12*zoom
 routing_row(t,x,y,w);y=y+24*zoom
 local ew=w+8*zoom+2;local scale=ew/346
 y=y+draw_compressor(t,x,y,w)
 -- Visual grouping only: the separate Filters FX still precedes the compressor.
 panelCache.eq(t,x-4*zoom-1,y,ew,1190*scale)
 y=y+1190*scale+8*zoom
 line(x,y,x+w,y,colors.muted);y=y+14*zoom
 local yy=footer_row()
 local cutX=x+w-66*zoom
 local utilityX=cutX+5.5*zoom
 local recY=yy-66*zoom
 local stride=(recY-y)/4
 local db=E.amp_db(R.GetMediaTrackInfo_Value(t,'D_VOL'))
 knob(guid..'volume','Volume',x+60*zoom,y+36*zoom,22*zoom,colors.pan,db,-90,12,0,function(v)R.CSurf_OnVolumeChange(t,E.db_amp(v),false)end,nil,false)
 text('Level',x+28*zoom,y+65*zoom,64*zoom,12*zoom)
 hit({key=guid..'volumeText',kind='button',label='Edit Volume',navigation=true,click=function()end,doubleClick=function()edit_volume(t)end},x+28*zoom,y+81*zoom,64*zoom,17*zoom)
 text(db<=-90 and '−∞ dB' or string.format('%.1f dB',db),x+28*zoom,y+83*zoom,64*zoom,12*zoom,colors.muted)
 draw_meter(t,0,x+9*zoom,y,126*zoom);draw_meter(t,1,x+19*zoom,y,126*zoom)
 button('',utilityX,y,43*zoom,20*zoom,E.plugin_lamp(t),function()R.TrackFX_Show(t,0,1)end,guid..'plugins',true,true)
 button('',utilityX,y+1*stride,43*zoom,20*zoom,E.has_sends(t),function()E.toggleSends(t)end,guid..'sends','send',true)
 monitor_button(t,utilityX,y+2*stride,43*zoom,20*zoom)
 polarity_button(t,utilityX,y+3*stride,43*zoom,20*zoom)
 record_button(t,cutX,recY,54*zoom,54*zoom)
 local pan=R.GetMediaTrackInfo_Value(t,'D_PAN')
 local pcx,pcy=x+60*zoom,y+126*zoom
 local panHit=knob(guid..'pan','Pan',pcx,pcy,23*zoom,colors.pan,pan,-1,1,0,function(v)if E.valid(t)then R.CSurf_OnPanChange(t,v,false)end end,nil,false)
 if panHit then panHit.resetOnDoubleClick=true end
 text('L',pcx-35*zoom,pcy+19*zoom,14*zoom,11*zoom)
 text('R',pcx+21*zoom,pcy+19*zoom,14*zoom,11*zoom)
 text(string.format('%.0f',pan*100),pcx-27*zoom,pcy+32*zoom,54*zoom,16*zoom,colors.muted)
 hit({key=guid..'panText',kind='button',navigation=true,label='Edit Pan',click=function()end,doubleClick=function()edit_pan(t)end},pcx-27*zoom,pcy+30*zoom,54*zoom,24*zoom)
 button('Solo',x+12*zoom,yy,54*zoom,54*zoom,R.GetMediaTrackInfo_Value(t,'I_SOLO')>0,function()R.CSurf_OnSoloChange(t,-1)end,guid..'solo')
 button('Cut',x+w-66*zoom,yy,54*zoom,54*zoom,R.GetMediaTrackInfo_Value(t,'B_MUTE')==1,function()R.CSurf_OnMuteChange(t,-1)end,guid..'mute',false,false,{red=true})
 draw_name(t,x,yy+67*zoom,w,c);return yy+102*zoom
end
local dynamicsView={}
panelCache.ssl=dofile(dir..'ssl4000.lua')({E=E,R=R,cache=panelCache,setfont=setfont,color=color,
 colors=colors,line=panelCache.rule,rect=rect,gradient=gradient,hit=hit,knob=knob,value_hit=value_hit})
function panelCache.sslFader(fx,y,fh,dividerY,db,zoom,layer)
 -- Fit the cap below the divider; use its index line for both travel and scale.
 local aspect=hw/math.max(1,hh)
 local thumbH=math.min(fh*.32,76*zoom)
 local thumbW=thumbH*aspect
 local capTop=math.floor(dividerY+.5)+2
 local topCenter=math.max(y,capTop+thumbH/2)
 local capTravel=math.max(1,y+fh-topCenter)
 local function faderY(value)return topCenter+(12-clamp(value,-90,12))/102*capTravel end
 local fy=faderY(db)
 if layer~='live' then
  rect(fx-2*zoom,topCenter,5*zoom,capTravel,{18,21,18});line(fx+3*zoom,topCenter,fx+3*zoom,topCenter+capTravel,{133,138,130})
  for _,v in ipairs({12,0,-12,-24,-48,-90}) do local yy=faderY(v);line(fx-19*zoom,yy,fx-12*zoom,yy,colors.muted);text(v==-90 and '−∞' or tostring(v),fx-48*zoom,yy-6*zoom,25*zoom,10*zoom,colors.muted) end
 end
 if layer=='print' then return capTravel,thumbW,capTop,thumbH,dividerY end
 if handle>=0 then
  local ix,iy=math.floor(fx-thumbW/2+.5),math.floor(fy-thumbH/2+.5)
  local iw,ih=math.max(1,math.floor(thumbW+.5)),math.max(1,math.floor(thumbH+.5))
  -- Opaque undercoat also prevents transparent source pixels revealing the rail.
  rect(ix,iy,iw,ih,{151,153,151});gfx.mode=0;gfx.a=1
  -- Crop the source's baked-in perimeter, including its grey top/left lines.
  gfx.blit(0,1,0,1,2,hw-2,hh-4,ix,iy,iw,ih)
  local edge=math.max(1,math.floor(zoom+.5))
  rect(ix+iw,iy+edge,edge,ih,{0,0,0})
  rect(ix+edge,iy+ih,iw,edge,{0,0,0})
 end
 return capTravel,thumbW,capTop,thumbH,dividerY
end
-- Reproduce the input EQ and divider geometry even with no input strips visible.
function panelCache.master4000(fx,db,z,travel,layer,offsetY)
 local eqW=176*z
 local extra=math.min(120*z,travel*.25)
 local eqH=eqW/346*1190+extra
 local panelTop=headerH+46*z-(offsetY or 0)
 local divider=panelTop+eqH+3*z
 setfont(1,'Segoe UI',math.max(10,math.floor(10*z)))
 local lf=panelTop+29*z+1100*(eqH-29*z)/1190+31*eqW/346+7*z+gfx.texth
 local top=divider+math.max(0,divider-lf)
 return panelCache.sslFader(fx,top,panelTop+eqH+48*z+travel-extra-top,divider,db,z,layer)
end
local function draw_strip(t,x,cw,master,outputHardware)
 controlTrack=t
 local effect=not master and E.is_effect and E.is_effect(t)
 if not master and not effect and E.is_bus(t) then return draw_sub(t,x,cw) end
 local w=cw-2*zoom;local guid=R.GetTrackGUID(t);local c=E.color(t);local y=headerH+10*zoom-scrollY
 channels[#channels+1]={track=t,x=x,w=math.min(w,hitLimit-x)}
 rect(x,y,w,4*zoom,c);y=y+12*zoom
 routing_row(t,x,y,w);y=y+24*zoom
 local eqW=w+8*zoom+2
 local extra=math.min(120*zoom,faderTravel*.25)
 local eqH=eqW/346*1190+extra
 local panelTop=y
 local rowScale=eqW/346
 if not master then
  local showDyn=dynamicsView[guid]
  local tabH=24*zoom
  if not effect then button(showDyn and 'EQ' or 'Gain/Dyn',x+8*zoom,y,w-16*zoom,tabH,
    false,function()dynamicsView[guid]=not showDyn or nil end,guid..'panelView',false,true)end
  local panelY=y+tabH+5*zoom
  local panelH=eqH-(panelY-y)
  panelTop=panelY
  rowScale=panelH/1190
  if not effect then panelCache.ssl(t,x,panelY,w,panelH,showDyn)end
 end
 if master then
  draw_loudness(t,x,y,w,eqH)
  panelTop=y+29*zoom
  rowScale=(eqH-29*zoom)/1190
 end
 y=y+eqH+8*zoom
 local controlsY=y
 local inset=0
 local dividerY=y-5*zoom
 line(x+inset,dividerY,x+w-inset,dividerY,colors.muted)
 -- Mirror the actual LF dB text clearance below the unchanged divider.
 setfont(1,'Segoe UI',math.max(10,math.floor(10*zoom)))
 local lfLabelBottom=panelTop+1100*rowScale+31*eqW/346+7*zoom+gfx.texth
 local faderTop=dividerY+math.max(0,dividerY-lfLabelBottom)
 local faderBottom=controlsY+faderTravel-extra+40*zoom
 y=faderTop
 local rx=x+86*zoom;local rw=w-86*zoom
 local smallW,smallH=86*eqW/346,40*eqW/346
 local lowerShift=(w-((w-72*zoom)+54*zoom+12*zoom-1))/2
 local cutX=x+w-72*zoom+lowerShift
 local utilityX=cutX+(54*zoom-smallW)/2
 local footerY=footer_row()
 local recY=footerY-(68+23+15+54)*zoom
 local utilityStride=(recY-faderTop)/4
 button('',utilityX,y,smallW,smallH,E.plugin_lamp(t),function()R.TrackFX_Show(t,0,1)end,guid..'plugins',true,true)
 button('',utilityX,y+utilityStride,smallW,smallH,E.has_sends(t),function()E.toggleSends(t)end,guid..'sends','send',true)
 y=recY
 if not master then
  record_button(t,cutX,y,54*zoom,54*zoom)
  monitor_button(t,utilityX,faderTop+2*utilityStride,smallW,smallH)
  polarity_button(t,utilityX,faderTop+3*utilityStride,smallW,smallH)
 end
 y=faderTop
 local db=E.amp_db(R.GetMediaTrackInfo_Value(t,'D_VOL'));local fh=faderBottom-faderTop;local fx=x+49*zoom-1+lowerShift;local fy=y+(12-clamp(db,-90,12))/102*fh
 if outputHardware then
  outputHardware(t,'volume',fx-43*zoom,y,64*zoom,fh,zoom)
 else
 local capTravel,thumbW,capTop,thumbH=panelCache.sslFader(fx,y,fh,dividerY,db,zoom)
 hit({key=guid..'volume',label='Volume',kind='fader',value=db,lo=-90,hi=12,default=0,track=t,set=function(v)if E.valid(t) then R.CSurf_OnVolumeChange(t,E.db_amp(v),false)end end,travel=capTravel},fx-thumbW/2-4*zoom,capTop,thumbW+8*zoom,capTravel+thumbH)
 end
 draw_meter(t,0,fx+23*zoom,y,fh)
 local input=math.floor(R.GetMediaTrackInfo_Value(t,'I_RECINPUT'))
 if master or R.GetMediaTrackInfo_Value(t,'I_NCHAN')>=2 or (input>=0 and (input&4096)==0 and (input&1024)~=0) then
  draw_meter(t,1,fx+33*zoom,y,fh)
 end
 y=y+fh+43*zoom
 text(db<=-90 and '−∞ dB' or string.format('%.1f dB',db),x,y,80*zoom,14*zoom,colors.muted)
 hit({key=guid..'volumeText',kind='button',navigation=true,label='Edit Volume',click=function()end,doubleClick=function()edit_volume(t)end},x,y-3*zoom,80*zoom,23*zoom)
 y=footerY
 button(master and 'Mono' or 'Solo',x+12*zoom-1+lowerShift,y,54*zoom,54*zoom,master and R.GetToggleCommandState(40917)==1 or (not master and R.GetMediaTrackInfo_Value(t,'I_SOLO')>0),function()if master then R.Main_OnCommand(40917,0) else R.CSurf_OnSoloChange(t,-1) end end,guid..'solo')
 button('Cut',cutX,y,54*zoom,54*zoom,R.GetMediaTrackInfo_Value(t,'B_MUTE')==1,function()R.CSurf_OnMuteChange(t,-1)end,guid..'mute',false,false,{red=true})
 local pan=R.GetMediaTrackInfo_Value(t,'D_PAN');local pcx=cutX+27*zoom;local pcy=y-68*zoom
 if outputHardware then outputHardware(t,'pan',pcx-23*zoom,pcy-23*zoom,46*zoom,46*zoom,zoom)
 else
 knob(guid..'pan','Pan',pcx,pcy,23*zoom,colors.pan,pan,-1,1,0,function(v)if E.valid(t) then R.CSurf_OnPanChange(t,v,false) end end,nil,false)
 local panHit=hits[#hits]
 if panHit and panHit.key==guid..'pan' then panHit.resetOnDoubleClick=true end
 end
 text('L',pcx-35*zoom,pcy+19*zoom,14*zoom,11*zoom)
 text('R',pcx+21*zoom,pcy+19*zoom,14*zoom,11*zoom)
 text(string.format('%.0f',pan*100),cutX,y-27*zoom,54*zoom,16*zoom,colors.muted)
 hit({key=guid..'panText',kind='button',navigation=true,label='Edit Pan',click=function()end,doubleClick=function()edit_pan(t)end},cutX,y-29*zoom,54*zoom,24*zoom)
 y=y+67*zoom
 draw_name(t,x,y,w,c)
 return y+45*zoom
end
local function finish_drag()
 trackDrag=nil;routeDrag=nil
 if drag then if not drag.navigation then end_undo(drag.label) end;drag=nil end
end
function E.editSend(t,send,db)
    start_edit(db<=-90 and '-inf' or string.format('%.1f',db),'Send Level',function(input)
     local value=input:lower():gsub('%s',''):gsub('db$','')
     local n=(value=='-inf' or value=='-infinity' or value=='−∞') and -90 or tonumber(value)
     if not n then return false end
     single('Set Send Level',function()E.set_send(t,send,clamp(n,-90,12))end);return true
    end)
end
function E.toggleSends(t)
 local guid=R.GetTrackGUID(t)
 if sendPages[guid] then sendPages[guid]=nil else sendPages[guid]={first=1} end
 if bank then bank.geometry=nil;bank.rest=nil;bank.clean=false end
end
local function cancel_mode()
 if not modeJob then return end
 local job=modeJob;modeJob=nil
 R.Undo_BeginBlock2(job.project)
 local ok,err=xpcall(function()E.mode_rollback(job)end,debug.traceback)
 R.Undo_EndBlock2(job.project,'Roll Back Console Mode Switch',-1)
 routeNotice=ok and 'Mode Switch Cancelled — Previous Processing Restored' or 'Mode Rollback Failed'
 routeNoticeUntil=R.time_precise()+5
 if not ok then R.MB(err,'Console Mode',0)end
end
local function start_mode(target,targets)
 if modeJob or bulkJob then return end
 if R.GetPlayStateEx(project)&5~=0 then R.MB('Stop playback before switching Console modes.','Console Mode',0);return end
 finish_drag();editor=nil
 -- Only the channel menu supplies targets. Header buttons apply to the entire project.
 modeJob=E.mode_begin(target,project,targets and targets[1])
 if targets then modeJob.tracks=targets end
end
local function process_mode()
 if not modeJob then return end
 if modeJob.project~=project then cancel_mode();return end
 if R.GetPlayStateEx(project)&5~=0 then return end
 local job=modeJob
 R.Undo_BeginBlock2(job.project)
 local ok,done=xpcall(function()
  local finished=E.mode_step(job)
  if finished then
   E.mode_finish(job)
  end
  return finished
 end,debug.traceback)
 R.Undo_EndBlock2(job.project,'Switch Console Mode ('..math.min(job.index-1,#job.tracks)..'/'..#job.tracks..')',-1)
 if not ok then cancel_mode();R.MB(done,'Console Mode',0)
 elseif done then
  modeJob=nil;scrollX=0;previousSelection={}
  routeNotice='';routeNoticeUntil=0
 end
end
local function clean_unused()
 if R.GetPlayStateEx(project)&5~=0 then R.MB('Stop playback before cleanup.','Console Cleanup',0);return end
 -- Never open a modal dialog in the initiating mouse-down callback.
 local job={project=project,clean=true,phase='Scanning',completed=0,removed=0,
  total=R.CountTracks(project)+1,revision=R.GetProjectStateChangeCount(project),
  plan={project=project,count=0}}
 function job.step(j)
  if gfx.mouse_cap&1~=0 then return end
  assert(j.revision==R.GetProjectStateChangeCount(project),'Project changed. Run Clean again.')
  local plan=j.plan
  if j.phase=='Scanning' then
   E.end_frame()
   local deadline=R.time_precise()+.008
   repeat
    local n=j.completed
    local t=n==0 and R.GetMasterTrack(project) or R.GetTrack(project,n-1)
    E.scan_cleanup_track(plan,t)
    j.completed=n+1
   until j.completed==j.total or R.time_precise()>=deadline
   if j.completed==j.total then j.phase='Reviewing' end
   return
  end
  if j.phase=='Reviewing' then
   if plan.count==0 then
    bulkJob=nil;operation('Clean: no unused effects')
    R.MB('No unused Console effects found.','Console Cleanup',0);return
   end
   local prompt=('Remove %d Console effects across %d tracks?'):format(plan.count,#plan)
    ..'\n\nClean removes inactive modes and unselected Custom modules. Selected modules stay even when bypassed.'
    ..'\nRemoved effects lose their settings and automation. Other plugins stay in place.'
    ..'\n\nCancel stops after the current track. Use Undo once per cleaned track to restore effects.'
   operation('Clean confirmation')
   if R.MB(prompt,'Console Cleanup',4)~=6 then cancel_bulk();return end
   j.phase='Cleaning';j.completed=0;j.total=#plan
   return
  end
  -- Validate the current row immediately before deleting in descending FX order.
  -- Each undo block closes before returning control to REAPER.
  local row=plan[j.completed+1]
  operation(('Cleaning track %d of %d'):format(j.completed+1,j.total))
  R.Undo_BeginBlock2(project)
  local ok,n=pcall(E.cleanup,{project=project,count=#row,row})
  R.Undo_EndBlock2(project,'Clean Unused Console Effects',-1)
  bank=nil
  if not ok then error(n)end
  j.revision=R.GetProjectStateChangeCount(project)
  j.removed=j.removed+n;j.completed=j.completed+1
  if j.completed==j.total then
   bulkJob=nil;routeNotice=j.removed..' Console Effects Removed';routeNoticeUntil=R.time_precise()+4
   operation('Clean complete')
  end
 end
 operation('Clean scan')
 bulkJob=job
end
local function toggle_window()
 if not mixerWindow then return end
 maximized=not maximized
 R.JS_Window_Show(mixerWindow,maximized and 'SHOWMAXIMIZED' or 'RESTORE')
end
local loading={remaining=0,resume=0}
local function draw_header()
 -- Keep the texture visible through the compact custom title area.
 background(0,headerH)
 line(0,headerH-1,gfx.w,headerH-1,{16,19,21})
 if mixerWindow then hit({key='windowHeader',kind='windowHeader'},0,0,gfx.w-108*dpi,headerH)end
 -- Model selection lives in the custom window bar, without taking strip space.
 -- Register after the drag area so button clicks cannot start a window drag.
 local widths={Drums=68,['80']=52,['610']=42,Avalon=48,API=52,['4000']=52,['A-Range']=76,Abbey=56,ATB=48,ISA=42}
 local cleanW=62*dpi
 local cleanX=gfx.w-(mixerWindow and 108 or 36)*dpi-6*dpi-cleanW
 local scale=math.min(dpi,math.max(1,cleanX-12*dpi)/578)
 local bx=6*dpi
 local active=E.mode_bar_view(project)
 for _,target in ipairs(E.track_views) do
  local bw=widths[target]*scale
  local selected=active==target
  rect(bx,3*dpi,bw,headerH-6*dpi,selected and {121,151,167} or {64,71,76})
  line(bx,3*dpi,bx+bw,3*dpi,selected and {190,218,228} or {105,114,119})
  text(E.mode_label(target),bx,3*dpi,bw,math.min(14*dpi,18*scale),selected and {20,27,31} or colors.ink,headerH-6*dpi)
  hit({key='modelSelect:'..target,kind='button',navigation=true,label=E.mode_label(target),
   click=function()start_mode(target)end},bx,3*dpi,bw,headerH-6*dpi)
  bx=bx+bw+4*scale
 end
 local over=gfx.mouse_x>=cleanX and gfx.mouse_x<cleanX+cleanW and gfx.mouse_y>=3*dpi and gfx.mouse_y<headerH-3*dpi
 rect(cleanX,3*dpi,cleanW,headerH-6*dpi,over and {86,104,113} or {64,71,76})
 line(cleanX,3*dpi,cleanX+cleanW,3*dpi,{105,114,119})
 text('Clean',cleanX,3*dpi,cleanW,14*dpi,colors.ink,headerH-6*dpi)
 hit({key='cleanUnused',kind='button',navigation=true,label='Clean',click=clean_unused},
  cleanX,3*dpi,cleanW,headerH-6*dpi)
 if loading and loading.remaining>0 then
  local n=loading.remaining
  local caption=(loading.paused and 'FX Loading Paused' or 'Loading FX')..'  ·  '..n..(n==1 and ' Track Left' or ' Tracks Left')
  local room=cleanX-6*dpi-bx
  local w=math.min(room,285*dpi)
  local x,y=bx,0
  if room<235*dpi then
   w=math.min(285*dpi,gfx.w);x=(gfx.w-w)/2;y=gfx.h-headerH-16
   loading.overlay=true
  end
  rect(x,y+2*dpi,w,headerH-4*dpi,{25,30,34})
  text(caption,x,y+5*dpi,w,14*dpi,loading.paused and {252,207,128} or {155,231,177})
 end
 local labels={'−','□','X'}
 local actions={function()if mixerWindow then R.JS_Window_Show(mixerWindow,'SHOWMINIMIZED')end end,toggle_window,function()finish_drag();cancel_mode();cancel_bulk();R.SetExtState(section,'close','1',false)end}
 for i=mixerWindow and 1 or 3,3 do
  local xx=gfx.w-(4-i)*36*dpi
  text(labels[i],xx,0,36*dpi,18*dpi,colors.muted,headerH)
  hit({key='windowControl'..i,kind='button',navigation=true,label=labels[i],click=actions[i]},xx,0,36*dpi,headerH)
 end
end
local function draw_bulk_progress()
 if modeJob then
  local w=math.min(520*dpi,gfx.w-24);local x=(gfx.w-w)/2;local y=(gfx.h-90*dpi)/2
  hits={};hover=nil
  hit({key='modeBlock',kind='button',navigation=true,click=function()end},0,0,gfx.w,gfx.h)
  rect(x,y,w,90*dpi,{26,32,36})
  text(R.GetPlayStateEx(project)&5~=0 and 'Paused — Stop Playback To Continue' or string.format('Switching To %s: %d / %d',E.mode_label(modeJob.target),modeJob.index-1,#modeJob.tracks),x+10*dpi,y+12*dpi,w-20*dpi,16*dpi)
  button('Cancel',x+w/2-45*dpi,y+48*dpi,90*dpi,26*dpi,false,cancel_mode,'cancelMode',false,true)
  return
 end
 if not bulkJob then
  if R.time_precise()<routeNoticeUntil then
   local w=math.min(520*dpi,gfx.w-24);local x=(gfx.w-w)/2
   rect(x,headerH+8*dpi,w,30*dpi,{26,32,36})
   text(routeNotice,x+8*dpi,headerH+14*dpi,w-16*dpi,15*dpi)
  end
  return
 end
 local w=math.min(520*dpi,gfx.w-24);local h=82*dpi
 local x=(gfx.w-w)/2;local y=math.max(headerH,(gfx.h-h)/2)
 hits={};hover=nil
 hit({key='bulkBlock',kind='button',navigation=true,click=function()end},0,0,gfx.w,gfx.h)
 rect(x,y,w,h,{26,32,36})
 local title=R.GetPlayStateEx(bulkJob.project)&5~=0 and 'Paused — Stop Playback To Continue' or bulkJob.clean and string.format('%s: %d / %d Tracks',bulkJob.phase,bulkJob.completed,bulkJob.total)
  or string.format('Updating Processing: %d / %d Tracks',bulkJob.completed,#bulkJob.targets)
 text(title,x+12*dpi,y+12*dpi,w-24*dpi,17*dpi)
 button('Cancel',x+w/2-45*dpi,y+43*dpi,90*dpi,28*dpi,false,cancel_bulk,'cancelBulk',false,true)
end
local function track_context_menu(t)
 if not R.IsTrackSelected(t) then R.SetOnlyTrackSelected(t);selectionAnchor=t end
 local master=t==R.GetMasterTrack(0)
 local x,y=gfx.clienttoscreen(gfx.mouse_x,gfx.mouse_y)
 local result
 local targets=E.control_targets(t)
 local busOption=not master
 -- Older bridges use the portable menu so every layout is available.
 local effectOption=busOption and not E.custom_sub(t)
 local native=R.Console_ShowNarrowMenu
 local choices=native and E.native_views or E.track_views
 if native then
  result=Native.track_menu(t,x,y,not master and E.is_bus(t),effectOption)
 else
  local entries={'Track Menu...'}
  local effect=effectOption and E.is_effect(t)
  if busOption then entries[#entries+1]=(E.is_bus(t) and not effect and '!' or '')..'Bus' end
  if effectOption then entries[#entries+1]=(effect and '!' or '')..'Effect' end
  local firstMode=#entries+1
  entries[#entries+1]='>Mode'
  local active=E.view(project,t)
  for _,mode in ipairs(E.track_views)do
   entries[#entries+1]=(mode==active and '!' or '')..E.mode_label(mode)
  end
  entries[#entries]='<'..entries[#entries]
  entries[#entries+1]=(E.narrow(t) and '!' or '')..'Narrow Fader'
  local narrowChoice=firstMode+#E.track_views
  gfx.x,gfx.y=gfx.mouse_x,gfx.mouse_y
  local choice=gfx.showmenu(table.concat(entries,'|'))
  if choice==0 then return end
  if choice==1 then
   R.SetCursorContext(0,nil)
   R.ShowPopupMenu('track_panel',math.floor(x),math.floor(y),R.GetMainHwnd(),t,0,0)
   return
  end
  if choice==narrowChoice then result=13
  elseif choice>=firstMode then result=choice-firstMode+2
  elseif effectOption and choice==3 then result=12
  elseif busOption and choice==2 then result=1 end
 end
 if result==13 and E.valid(t) then
  single('Toggle Narrow Fader',function()E.toggle_narrow(t,targets)end)
  if bank then bank.geometry=nil end
  requestedTrack=t
 elseif result==12 and effectOption and E.valid(t) then
  single('Toggle Effect Mode',function()E.toggle_effect(t,targets)end)
 elseif result==1 and busOption and E.valid(t) then
  single('Toggle Bus Mode',function()E.toggle_bus(t,targets)end)
 elseif type(result)=='number' and choices[result-1] and E.valid(t) then
  start_mode(choices[result-1],targets)
 end
end
-- Keep a multi-selection intact until we know whether this is a click or a move.
local function is_pinned(t)
 return (bank and bank.pinnedSet[t]) or E.is_sub(t)
end
local function press_track(t)
 if (gfx.mouse_cap&12)~=0 or t==R.GetMasterTrack(0) or is_pinned(t) then select_track(t);return end
 local group=R.IsTrackSelected(t) and R.CountSelectedTracks(0)>1
 if not group then select_track(t) end
 local selected={}
 for i=0,R.CountSelectedTracks(0)-1 do
  local tr=R.GetSelectedTrack(0,i)
  selected[tr]=true
 end
 trackDrag={track=t,x=gfx.mouse_x,y=gfx.mouse_y,group=group,selected=selected,count=R.CountSelectedTracks(0)}
end
local function move_tracks(d,down)
 local x,y=gfx.mouse_x,gfx.mouse_y
 if not down then trackDrag=nil end
 if not E.valid(d.track) or not R.IsTrackSelected(d.track) or R.CountSelectedTracks(0)~=d.count then trackDrag=nil;return end
 for i=0,d.count-1 do
  local t=R.GetSelectedTrack(0,i)
  if not d.selected[t] then trackDrag=nil;return end
 end
 if not d.moved and math.abs(x-d.x)+math.abs(y-d.y)<math.max(5,6*zoom) then
  if not down then
   if d.group then select_track(d.track) else centerOnRelease=d.track end
  end
  return
 end
 d.moved=true;lastKey=''
 if x<0 or x>=viewW or y<headerH or y>=gfx.h-16 then return end
 local edge=math.min(viewW/4,28*dpi)
 if down and (x<edge or x>viewW-edge) then
  scrollX=scrollX+(x<edge and -1 or 1)*14*dpi
 end
 local target,after,marker
 for _,ch in ipairs(channels) do
  if ch.x<viewW and x>=ch.x then
   target=ch.track;after=x>=ch.x+ch.w/2
   marker=ch.x+(after and ch.w or 0)
  end
 end
 if not target and channels[1] and channels[1].x<viewW then target=channels[1].track;marker=channels[1].x end
 if not target then return end
 local index=Native.drop_index(target,after,d.selected,is_pinned)
 if not index then return end
 if down then
  rect(clamp(marker-2*dpi,0,math.max(0,viewW-4*dpi)),headerH,4*dpi,gfx.h-headerH-16,{104,236,202})
 else
  single('Reorder Tracks',function()
   if R.ReorderSelectedTracks(index,0) then
    R.TrackList_AdjustWindows(false);R.UpdateArrange()
    requestedTrack=d.track;selectionAnchor=d.track
   end
  end)
 end
end
-- Captured controls already have a target. Apply their movement before
-- reading display values, leaving new presses to the current hit map.
local function update_drag()
 local cap=gfx.mouse_cap;local down=(cap&1)==1
 if drag and down then
  local h=drag.item;local dx=gfx.mouse_x-drag.startX;local dy=drag.startY-gfx.mouse_y
  if h.kind=='pad' then
   if dx~=drag.lastX or dy~=drag.lastY then
    if h.relative then h.move(dx/h.w,-dy/h.h)
    else h.move((gfx.mouse_x-h.x)/h.w,(gfx.mouse_y-h.y)/h.h)end
    drag.lastX,drag.lastY=dx,dy
    drag.moved=true
   end
   return
  end
  -- Up and right add; down and left subtract, even when the gesture turns.
  -- Summing the axes is continuous through diagonal movement and detents.
  local knobMotion=dx+dy
  local delta=h.horizontal and dx/h.travel or h.kind=='scrollX' and dx/h.travel or h.kind=='scrollY' and -dy/h.travel or h.kind=='fader' and dy/h.travel or knobMotion/((h.dragSteps and math.max(32,math.min(440,h.dragSteps*16)) or 440)*zoom)
  -- Reversed dial artwork must not reverse the numeric drag direction.
  if h.reverse and h.kind~='knob' then delta=-delta end
  if (cap&8)==8 then delta=delta*.15 end
  if h.incremental then
   -- Accumulate unrounded motion so fine drags survive parameter quantization.
   local pixels=(drag.prevY or drag.startY)-gfx.mouse_y
   drag.prevY=gfx.mouse_y
   if pixels~=0 then
    drag.pendingReset=false;drag.moved=true
    local f=drag.fraction or normalize(drag.startValue,h.lo,h.hi,h.log)
    drag.fraction=clamp(f+pixels/h.travel*((cap&8)==8 and .15 or 1),0,1)
    if drag.fraction~=f then h.set(denormalize(drag.fraction,h.lo,h.hi,h.log))end
   end
   return
  end
  if math.abs(dx)+math.abs(dy)>3*zoom then drag.moved=true end
  if (not h.resetOnClick and math.abs(dx)+math.abs(dy)>1) or drag.moved then
   if h.kind=='fader' or h.kind=='knob' then drag.pendingReset=false;drag.moved=true end
   drag.fraction=clamp((h.toFraction and h.toFraction(drag.startValue) or normalize(drag.startValue,h.lo,h.hi,h.log))+delta,0,1)
   if drag.lastFraction~=drag.fraction then
    h.set(h.fromFraction and h.fromFraction(drag.fraction) or denormalize(drag.fraction,h.lo,h.hi,h.log))
    drag.lastFraction=drag.fraction
   end
  end
 elseif drag then
  if drag.pendingReset and not drag.moved then drag.item.set(drag.item.default or 0);lastKey='';lastClick=0
  elseif drag.moved then lastKey='';lastClick=0 end
  if drag.item.resetOnClick and not drag.moved then drag.item.set(drag.item.default) end
  finish_drag()
 end
end
local function interact()
 local cap=gfx.mouse_cap;local down=(cap&1)==1;local was=(previousCap&1)==1
 if not down or not was then pressedKey=nil end
 hover=nil
 for i=#hits,1,-1 do
  local h=hits[i]
  local dx,dy=gfx.mouse_x-h.x,gfx.mouse_y-h.y
  if dx>=0 and dx<h.w and dy>=0 and dy<h.h and
    (not h.round or (dx/h.w-.5)^2+(dy/h.h-.5)^2<=.25) then hover=h;break end
 end
 -- Resolve module gestures before knobs, In buttons and track selection.
 local shortcut=down and not was and (cap&24)~=0 and not (hover and (hover.split or hover.pluginsTrack))
 if (shortcut or ((cap&2)==2 and (previousCap&2)==0))
    and gfx.mouse_x>=0 and gfx.mouse_x<gfx.w and gfx.mouse_y>=headerH and gfx.mouse_y<gfx.h
    and not (hover and hover.kind=='scrollX') then
  if not modeJob and not bulkJob and not editor then
   for _,ch in ipairs(channels)do
    if not ch.folded and (not ch.narrow or ch.narrowEffect) and ch.mode=='Drums' and ch.track~=R.GetMasterTrack(project) and gfx.mouse_x>=ch.x and gfx.mouse_x<ch.x+ch.w then
     local u,v=(gfx.mouse_x-ch.x)/ch.z,(gfx.mouse_y-headerH)/ch.z
     local section
     if ch.narrowEffect then
      if gfx.mouse_y<ch.effectBottom then section='effect' end
     else section=E.channelSection(ch.track,u,v,shortcut) end
     if section then
      if shortcut then
       lastKey,lastClick='',0
       E.custom_shortcut(ch.track,section,(cap&16)~=0)
      else E.custom_menu(ch.track,section) end
      previousCap=cap
      return
     end
    end
   end
  end
 end
 if down and not was and not hover and not editor
   and gfx.mouse_y>=headerH and gfx.mouse_y<gfx.h and gfx.mouse_x>=0 and gfx.mouse_x<gfx.w then
  local track
  for _,ch in ipairs(channels) do
   -- Match the rounded pixel boundaries used by draw_gap at fractional zoom.
   if gfx.mouse_x>=math.floor(ch.x+.5) and gfx.mouse_x<math.floor(ch.x+ch.w+.5) then
    track=ch.track;break
   end
  end
  if track then press_track(track)
  else
   selectionAnchor,requestedTrack,centerOnRelease=nil,nil,nil
   lastKey,lastClick='',0
   local count=R.CountSelectedTracks2(0,true)
   for i=count-1,0,-1 do R.CSurf_OnSelectedChange(R.GetSelectedTrack2(0,i,true),0) end
   if count>0 then R.TrackList_AdjustWindows(false);R.UpdateArrange() end
  end
 end
 if down and not was and hover then
  local h=hover
  if editor then
   if editor.key==h.key then previousCap=cap;return end
   if not commit_edit() then previousCap=cap;return end
  end
  if h.kind=='windowHeader' then
   local now=R.time_precise()
   if lastKey==h.key and now-lastClick<.5 then toggle_window();windowDrag=nil
   else local mx,my=R.GetMousePosition();local _,lx,ly=R.JS_Window_GetRect(mixerWindow);windowDrag={mx=mx,my=my,x=lx,y=ly} end
   lastKey=h.key;lastClick=now
  elseif h.kind=='routing' then
   pressedKey=h.key
   routeDrag={track=h.track,x=gfx.mouse_x,y=gfx.mouse_y,moved=false,split=h.split,shift=cap&8~=0,
    remove=h.split and h.split.index and cap&28==16}
  elseif h.kind=='value' then
   local now=R.time_precise()
   if lastKey==h.key and now-lastClick<.5 then edit_control(h);lastKey='';lastClick=0
   else lastKey=h.key;lastClick=now end
  elseif h.kind=='button' then
   local now=R.time_precise()
   if not h.recordLocked then pressedKey=h.key end
   if h.doubleClick and (cap&12)==0 and lastKey==h.key and now-lastClick<.5 then
    h.doubleClick();lastKey='';lastClick=0
   else
    if h.recordLocked then
     -- Monitor Only has a context menu but no left-click action or undo step.
    elseif h.pluginsTrack and cap&8~=0 then
     local t=h.pluginsTrack
     if not modeJob and not bulkJob and E.valid(t) then
      local targets,enable=E.plugin_toggle_targets(t)
      if #targets>0 then
       local label=(enable and 'Enable' or 'Disable')..(#targets>1 and ' FX Chains' or ' FX Chain')
       single(label,function()
        for _,track in ipairs(targets)do E.set_plugins_enabled(track,enable)end
       end)
      end
     end
    elseif h.pluginsTrack then
     pendingPlugins={project=project,track=h.pluginsTrack,guid=R.GetTrackGUID(h.pluginsTrack)}
    elseif h.selectTrack then press_track(h.selectTrack) elseif h.navigation then h.click()
    else
     local before=local_edit(h)
     single(h.label,h.click)
     finish_local_edit(before,h)
    end
    lastKey=h.key;lastClick=now
   end
  elseif h.kind=='pad' then
   begin_undo(h.label)
   if h.select then h.select()end
   drag={item=h,label=h.label,startY=gfx.mouse_y,startX=gfx.mouse_x,lastX=0,lastY=0}
   if not h.relative then h.move((gfx.mouse_x-h.x)/h.w,(gfx.mouse_y-h.y)/h.h)end
   lastKey='';lastClick=0
  elseif h.kind=='scrollX' or h.kind=='scrollY' then
   local value=h.value
   if h.kind=='scrollX' and h.thumbW then
    if gfx.mouse_x<h.thumbX or gfx.mouse_x>h.thumbX+h.thumbW then
     value=clamp((gfx.mouse_x-h.x-h.thumbW/2)/h.travel,0,1)*h.hi;h.set(value)
    end
   end
   drag={item=h,navigation=true,startY=gfx.mouse_y,startX=gfx.mouse_x,startValue=value}
  else
   local now=R.time_precise()
   local second=not h.resetOnClick and h.key==lastKey and now-lastClick<.5
   if second and h.kind~='fader' and (h.kind~='knob' or (cap&4)~=0) then
    edit_control(h)
   else
    -- Reset only on a stationary release so either press can start a drag.
    if not h.navigation then begin_undo(h.label)end
    drag={item=h,navigation=h.navigation,label=h.label,startY=gfx.mouse_y,startX=gfx.mouse_x,startValue=h.value,pendingReset=second}
   end
   lastClick=now;lastKey=h.key
  end
 end
 if trackDrag then move_tracks(trackDrag,down) end
 if windowDrag then
  if not down then windowDrag=nil
  else
   local mx,my=R.GetMousePosition();local d=windowDrag
   if math.abs(mx-d.mx)+math.abs(my-d.my)>3 then
    if maximized then
     R.JS_Window_Show(mixerWindow,'RESTORE');maximized=false
     local _,lx,ly,rr=R.JS_Window_GetRect(mixerWindow)
     d.x=mx-(rr-lx)/2;d.y=my-headerH/2;d.mx=mx;d.my=my
    end
    R.JS_Window_Move(mixerWindow,math.floor(d.x+mx-d.mx),math.floor(d.y+my-d.my))
   end
  end
 end
 if routeDrag then
  local rd=routeDrag
  if math.abs(gfx.mouse_x-rd.x)+math.abs(gfx.mouse_y-rd.y)>6*zoom then rd.moved=true end
  local target=nil
  if gfx.mouse_y>=(rd.split and headerH or 0) and gfx.mouse_y<gfx.h-12 and gfx.mouse_x>=0 and gfx.mouse_x<gfx.w then
   for _,channel in ipairs(channels) do if gfx.mouse_x>=channel.x and gfx.mouse_x<channel.x+channel.w then target=channel;break end end
  end
  local add=rd.shift or cap&8~=0
  if rd.remove then
   -- Commit only a click on the same send. Alt-drag cancels removal.
   if not down then
    routeDrag=nil
    local row=hover and hover.split
    if not rd.moved and row and hover.track==rd.track and row.index==rd.split.index
       and row.dest==rd.split.dest and row.band==rd.split.band then
     local ok,message=E.split_check(rd.track,nil,rd.split,false,true)
     if ok then
      single('Remove Splitter Send',function()
       ok,message=E.split_route(rd.track,nil,rd.split,false,true)
      end)
     end
     routeNotice=message;routeNoticeUntil=R.time_precise()+2.5
    end
   end
  elseif down and rd.moved then
   local ok,message=false,'Drop On A Channel'
   if target then
    if rd.split then ok,message=E.split_check(rd.track,target.track,rd.split,add,false)
    else ok,message=E.route_check(rd.track,target.track) end
   end
   local tint=ok and {91,210,130} or {220,141,90}
   line(rd.x,rd.y,gfx.mouse_x,gfx.mouse_y,tint)
   if target then color(tint);gfx.rect(target.x,2,target.w,gfx.h-16,0) end
   rect(gfx.mouse_x-120*zoom,math.max(0,gfx.mouse_y-30*zoom),240*zoom,24*zoom,{20,24,27})
   text(message,gfx.mouse_x-116*zoom,math.max(0,gfx.mouse_y-26*zoom),232*zoom,11*zoom,tint)
  elseif not down then
   routeDrag=nil
   if not rd.moved then E.open_routing(rd.track)
   elseif target and rd.split then
    local ok,message=E.split_check(rd.track,target.track,rd.split,add,false)
    if ok then
     single('Route Splitter Band',function()
      ok,message=E.split_route(rd.track,target.track,rd.split,add,false)
     end)
    end
    routeNotice=message;routeNoticeUntil=R.time_precise()+2.5
   elseif target then
    local ok,message=E.route_check(rd.track,target.track)
    if ok then single('Create Mixer Send',function()ok,message=E.create_route(rd.track,target.track)end) end
    routeNotice=message;routeNoticeUntil=R.time_precise()+2.5
   end
  end
 end
 if (cap&2)==2 and (previousCap&2)==0 then
  if hover and hover.recordTrack and not modeJob and not bulkJob and not editor then
   E.record.menu(hover.recordTrack,single)
  elseif hover and hover.soloTrack and not modeJob and not bulkJob then
   local t=hover.soloTrack
   gfx.x=gfx.mouse_x;gfx.y=gfx.mouse_y
   if gfx.showmenu((hover.defeated and '!' or '')..'Solo Defeated')==1 then
    single('Toggle Solo Defeat',function()E.control_button(t,'soloDefeat')end)
   end
  elseif hover and hover.pluginsTrack and not modeJob and not bulkJob then
   local t=hover.pluginsTrack
   local enable=not E.plugins_enabled(t)
   local title=enable and 'Enable FX Chain' or 'Disable FX Chain'
   gfx.x=gfx.mouse_x;gfx.y=gfx.mouse_y
   if gfx.showmenu(title)==1 then single(title,function()E.set_plugins_enabled(t,enable)end)end
  elseif hover and (hover.kind=='knob' or hover.kind=='fader') then
   edit_control(hover)
  elseif not modeJob and not bulkJob then
   local track
   if gfx.mouse_y>=headerH then
    for _,ch in ipairs(channels)do
     if gfx.mouse_x>=ch.x and gfx.mouse_x<ch.x+ch.w then track=ch.track;break end
    end
   end
   if track then track_context_menu(track) end
  end
 end
 local wheelStep=(cap&8)~=0 and viewW*.9 or (170*zoom-2)*2
 if gfx.mouse_wheel~=0 then
  if (cap&4)==4 and hover and (hover.kind=='knob' or hover.kind=='fader') then
   local h=hover
   local function adjust()h.set(denormalize(clamp(normalize(h.value,h.lo,h.hi,h.log)+gfx.mouse_wheel/120*.004,0,1),h.lo,h.hi,h.log))end
   if h.navigation then adjust()else single(h.label,adjust)end
  else
   scrollX=scrollX-gfx.mouse_wheel/120*wheelStep
  end
  gfx.mouse_wheel=0
 end
 if gfx.mouse_hwheel~=0 then scrollX=scrollX-gfx.mouse_hwheel/120*wheelStep;gfx.mouse_hwheel=0 end
 previousCap=cap
end
dofile(dir..'plugin_bypass.lua')(E,utility_icon)
local render80=dofile(dir..'ui80.lua')({outputArt=panelCache,customCaps=function(fn)E.custom80cap=fn end,cache=panelCache,R=R,E=E,utility_icon=utility_icon,text=text,gradient=gradient,hit=hit,meter=draw_meter,analog=analog_loudness,draw_name=draw_name,
 edit=start_edit,edit_volume=edit_volume,edit_pan=edit_pan,
 change=function(t,key,value)single('Set '..key,function()E.control_gesture(t,key)(value)end)end,
 close=function()finish_drag();cancel_mode();cancel_bulk();R.SetExtState(section,'close','1',false)end,
 sends=E.toggleSends})
local classics=dofile(dir..'classic_ui.lua')({fold=fold,cache=panelCache,setfont=setfont,R=R,E=E,utility_icon=utility_icon,held=panelCache.held,drag_fraction=function(key)return drag and drag.item.key==key and drag.fraction end,text=text,hit=hit,select=select_track,folder_icon=folder_icon,input_selector=input_selector,rename=edit_track_name,
 edit=start_edit,edit_volume=edit_volume,edit_pan=edit_pan,
 change=function(t,key,v)single('Set Value',function()E.control_gesture(t,key)(v)end)end,
 sends=E.toggleSends},dir)
local function native_strip(file)return dofile(dir..file)({art=classics.art,edit_volume=edit_volume,edit_pan=edit_pan,fold=fold,held=panelCache.held,choose_input=choose_input,tape=classics.tape_strip,ink_folder=classics.ink_folder,cache=panelCache,E=E,R=R,setfont=setfont,hit=hit,text=text,icon=utility_icon,
 monitor=monitorIcon,select=select_track,rename=edit_track_name,folder=folder_icon,input=input_selector,
 sends=E.toggleSends,
 sendsOpen=E.has_sends,
 routing=function(t)return routeDrag and routeDrag.track==t end},dir)end
classics.art.stripe=draw_name
classics.art.caps=dofile(dir..'atb_caps.lua')
classics.art.stripOutput=native_strip('strip_output.lua')
classics.narrow=native_strip('narrow.lua')
classics.narrow.effect=native_strip('narrow_effect.lua')
classics.narrow.master=native_strip('narrow_master.lua')
classics.art.sslDial=panelCache.sslDial
classics.art.sslPan=colors.pan
classics.art.sslReadout=colors.muted
classics.art.sslLabel=colors.ink
classics.narrow.sendView=dofile(dir..'send_view.lua')(E,classics.art,draw_knob,dir)
classics.atb=native_strip('atb_ui.lua')
classics.avalon=native_strip('avalon_ui.lua')
classics.abbey=native_strip('abbey_ui.lua')
classics.drums=dofile(dir..'drums_ui.lua')({
 switchView=function()
  if bank then bank.geometry=nil;bank.rest=nil;bank.clean=false end
 end,fold=fold,art=classics.art,ssl=draw_knob,lens=lens,
 signal=function()bank.quiet=false end,
 poll=function()
  if not bank.stopped then return true end
  if bank.polls<=0 then return false end
  bank.polls=bank.polls-1
  return true
 end,
 display=function(t,x,w)
  local pointer=gfx.mouse_x>=x and gfx.mouse_x<x+w
  local editing=editor or (drag and drag.item.track==t)
  local urgent=bank.edited==t or editor or (editing and drag.item.kind=='knob')
    or (pointer and not drag and (gfx.mouse_cap~=0 or gfx.mouse_wheel~=0 and gfx.mouse_cap&4~=0))
  return bank.epoch,bank.now,pointer or editing,urgent,
    bank.retain and x+w<=bank.retain,bank.stopped,drag or bank.scrolling
 end,E=E,R=R,setfont=setfont,hit=hit,icon=utility_icon,
 monitor=monitorIcon,select=select_track,rename=edit_track_name,folder=folder_icon,input=input_selector,
 sends=E.toggleSends,
 sendsOpen=E.has_sends,
 routing=function(t)return routeDrag and routeDrag.track==t end},dir)
-- Mixer order, pinning and family dimensions are independent of scroll and meters.
local function track_bank(focus)
 local revision=R.GetProjectStateChangeCount(project)
 local count=R.CountTracks(project)
 local grouping=R.GetToggleCommandState(40081)
 if bank and bank.project==project and bank.count==count and bank.grouping==grouping and not focus then
  if bank.revision==revision then return bank end
 end
 local allTracks={}
 local all,master=E.tracks(collapsed,allTracks)
 -- Pin visible folder members without giving them Sub-Master processing.
 local pinned,ordinary,pinnedSet={},{},{}
 local groups,roots={},{}
 local atbBuses={}
 local folded={}
 local hasFolder=false
 for _,t in ipairs(all)do
  if E.is_sub(t) then
   groups[t]={}
   if R.GetExtState(section,'foldSub:'..R.GetTrackGUID(t))=='1' then folded[t]=true end
   if R.GetMediaTrackInfo_Value(t,'I_FOLDERDEPTH')>0 then hasFolder=true end
  end
 end
 for _,t in ipairs(all)do
  local root=groups[t] and t
  local hidden=false
  local parent=hasFolder and R.GetParentTrack(t)
  while parent do
   if folded[parent] then hidden=true end
   if groups[parent] then root=parent end
   parent=R.GetParentTrack(parent)
  end
  if root then
   pinnedSet[t]=true
   if root==t then roots[#roots+1]=t
   elseif not hidden then
    local members=groups[root]
    members[#members+1]=t
   end
  elseif E.is_bus(t) and E.track_mode(t)=='ATB' then
   -- Only the bus strip moves. E.tracks already filtered closed folders.
   atbBuses[t]=true
  else ordinary[#ordinary+1]=t end
 end
 -- Append buses to the scrolling tracks in project order, even with folders grouped left.
 local effects={}
 for _,t in ipairs(allTracks)do
  if atbBuses[t] then
   local target=E.is_effect(t) and effects or ordinary
   target[#target+1]=t
  end
 end
 for _,t in ipairs(effects)do ordinary[#ordinary+1]=t end
 -- Preserve the existing right-to-left order of separate Sub-Masters.
 for i=#roots,1,-1 do
  local root=roots[i]
  pinned[#pinned+1]=root
  local members=groups[root]
  if grouping==1 then
   -- REAPER's folders-left setting can move nested folders ahead of siblings.
   table.sort(members,function(a,b)
    return R.GetMediaTrackInfo_Value(a,'IP_TRACKNUMBER')<R.GetMediaTrackInfo_Value(b,'IP_TRACKNUMBER')
   end)
  end
  for _,child in ipairs(members)do pinned[#pinned+1]=child end
 end
 bank={epoch={},allTracks=allTracks,project=project,revision=revision,count=count,grouping=grouping,
       tracks=ordinary,pinned=pinned,pinnedSet=pinnedSet,foldable=groups,folded=folded,master=master}
 return bank
end
local function resume_frame(fn)
 local ok,err=xpcall(fn,debug.traceback)
 if not ok then finish_drag();R.MB(err,'Console',0);gfx.quit()end
end
local function open_pending_plugins()
 local request=pendingPlugins
 if not request or gfx.mouse_cap&1~=0 then return false end
 pendingPlugins=nil
 local t=request.track
 if request.project~=project or not E.valid(t) or R.GetTrackGUID(t)~=request.guid then return false end
 -- Open the chain in its own UI turn, without simultaneous staging or meter reads.
 operation('Opening Plugins')
 R.TrackFX_Show(t,0,1)
 operation('Plugins returned')
 return true
end
-- Poll visible meters even during an idle frame so monitored input can wake
-- the mixer before the normal idle timeout. Only poll a known project bank.
function panelCache.silent()
 for _,ch in ipairs(channels)do
  if not ch.folded and (R.Track_GetPeakInfo(ch.track,0)>0 or R.Track_GetPeakInfo(ch.track,1)>0) then return false end
 end
 return true
end
local function frame()
 if R.GetExtState(section,'close')=='1' then cancel_mode();gfx.quit();return end
 R.SetExtState(section,'heartbeat',tostring(R.time_precise()),false)
 local current=R.EnumProjects(-1,'')
 if current~=project then cancel_mode();cancel_bulk();E.meter_reset();finish_drag();project=current;centerOnRelease=nil;scrollX=0;scrollY=0;sendPages={};panelCache.normalSends=nil;editor=nil;selectionAnchor=nil;previousSelection={};nativeSelection={};requestedTrack=nil end
 if bulkJob or modeJob then
  if bank then bank.clean=false;bank.rest=nil end
  -- Keep the last channel image while loading. Polling every displayed JSFX
  -- between insertions adds expensive host synchronizations to the batch.
  draw_bulk_progress();interact();gfx.update()
  local key=gfx.getchar()
  local close=(gfx.mouse_cap&4)==4 and (key==13 or key==77 or key==109)
  if key<0 or close then cancel_mode();cancel_bulk();gfx.quit();return end
  if key==27 then if modeJob then cancel_mode()else cancel_bulk()end elseif key==32 then R.Main_OnCommand(40044,0)end
  if modeJob then process_mode()else process_bulk()end
  R.defer(function()local ok,err=xpcall(frame,debug.traceback);if not ok then cancel_mode();cancel_bulk();R.MB(err,'Console',0);gfx.quit()end end)
  return
 end
 if open_pending_plugins() then
  previousCap=gfx.mouse_cap
  R.defer(function()resume_frame(frame)end)
  return
 end
--@windows
 if E.maintainTape and not drag and not editor and not trackDrag and not routeDrag and gfx.mouse_cap==0 and previousCap==0 then
  if bank and bank.project==project and bank.revision==R.GetProjectStateChangeCount(project)then
   E.maintainTape(project,bank.allTracks)
  end
 end
--@endwindows
 -- While stopped, keep servicing input on every defer. Reuse the last
 -- image for at most 100 ms only when all visible meters were silent.
 local rest=bank and bank.rest
 if rest and bank.project==current and gfx.mouse_cap==0 and previousCap==0
    and gfx.mouse_wheel==0 and gfx.mouse_hwheel==0 and not drag and not editor
    and gfx.mouse_x==rest.x and gfx.mouse_y==rest.y and gfx.w==rest.w and gfx.h==rest.h
    and R.time_precise()<rest.untilTime and R.GetPlayStateEx(project)==0
    and R.GetProjectStateChangeCount(project)==bank.revision
    and R.CountTracks(project)==bank.count and Native.selection_matches(nativeSelection)
    and not requestedTrack and not centerOnRelease and not windowDrag
    and not routeDrag and not trackDrag and not pendingPlugins and not loading.overlay
    and math.max(1,gfx.ext_retina or 1)==dpi and panelCache.silent() then
  gfx.update()
  local key=gfx.getchar()
  if key<0 then return end
  if key==0 and gfx.mouse_cap==0 and gfx.mouse_wheel==0 and gfx.mouse_hwheel==0
     and gfx.mouse_x==rest.x and gfx.mouse_y==rest.y then
   R.defer(function()resume_frame(frame)end);return
  end
  if key~=0 then rest.key=key end
 end
 -- A single native insertion can take hundreds of milliseconds. Read
 -- input before scheduling it, including the first wheel tick or key.
 local key=rest and rest.key or gfx.getchar()
 if key<0 then return end
 local stamp=R.time_precise()
 if loading.project~=project or key~=0 or gfx.mouse_wheel~=0 or gfx.mouse_hwheel~=0
    or gfx.mouse_cap~=0 or previousCap~=0 or drag or editor or trackDrag or routeDrag or windowDrag
    or gfx.mouse_x~=loading.x or gfx.mouse_y~=loading.y or gfx.w~=loading.w or gfx.h~=loading.h then
  loading.resume=stamp+1.5
 end
 loading.project,loading.x,loading.y,loading.w,loading.h=project,gfx.mouse_x,gfx.mouse_y,gfx.w,gfx.h
 loading.paused=stamp<loading.resume or R.GetPlayStateEx(project)&5~=0
 loading.overlay=false
 do
  local staged,prior,currentRevision=E.sync_classic_tracks(project,loading.paused)
  loading.remaining=E.pending_tracks(project)
  if staged and bank and bank.project==project and bank.revision==prior then
   bank.revision=currentRevision
   bank.edited=staged
  end
 end
 -- External selections must reveal channels hidden by Console's folder collapse.
 local focus
 local previousNative=nativeSelection
 nativeSelection,focus=Native.follow_selection(previousNative,requestedTrack,section)
 -- A deselection may have no new focus to invalidate the old outline.
 if bank and (previousNative.count~=nativeSelection.count or previousNative.master~=nativeSelection.master) then
  bank.clean=false
 end
 if focus and not requestedTrack then selectionAnchor=focus end
 requestedTrack=nil
 local monitorDpi=math.max(1,gfx.ext_retina or 1)
 if monitorDpi~=dpi then
  finish_drag();zoomFactor=1;dpi=monitorDpi
 end
 -- Apply plain wheel input before drawing so scrolling never waits for
 -- another defer cycle. Ctrl-wheel still needs the current hit target.
 if gfx.mouse_cap&4==0 and (gfx.mouse_wheel~=0 or gfx.mouse_hwheel~=0) then
  local step=gfx.mouse_cap&8~=0 and viewW*.9 or (170*zoom-2)*2
  scrollX=scrollX-(gfx.mouse_wheel+gfx.mouse_hwheel)/120*step
  gfx.mouse_wheel=0;gfx.mouse_hwheel=0
 end
 local moving=drag and drag.item
 local before=moving and local_edit(moving)
 if drag then update_drag()end
 finish_local_edit(before,moving)
 E.begin_frame()
 local layoutBank=track_bank(focus)
 layoutBank.now=R.time_precise()
 local tracks,pinned,master=layoutBank.tracks,layoutBank.pinned,layoutBank.master
 headerH=27*dpi
 -- Temporarily park open Sends pages and preserve normal channel layouts.
--@windows
 local tapeMode=E.tapeView()
 E.tapeIn=not tapeMode and E.masterTapeIn(master) or false
 if tapeMode and not panelCache.normalSends then
  panelCache.normalSends=sendPages
  sendPages={}
 elseif not tapeMode and panelCache.normalSends then
  sendPages=panelCache.normalSends
  panelCache.normalSends=nil
 end
--@endwindows
--@portable  local tapeMode=false
 local fixedHeight=46+176/346*1190+8+40+43+27+62+45
 local available=math.max(100,gfx.h-24-headerH)
 -- Preserve the previous eight-send layout scale; give its freed space to throw.
 local geometry=layoutBank.geometry
 if not geometry or geometry.tapeMode~=tapeMode or geometry.w~=gfx.w or geometry.h~=gfx.h or geometry.dpi~=dpi or geometry.factor~=zoomFactor then
  local hasSub=#pinned>0;for _,t in ipairs(tracks) do if E.is_bus(t) then hasSub=true;break end end
  zoom=math.min(zoomFactor*dpi,available/math.max(fixedHeight+152+180,hasSub and (46+176/346*1190+275+344) or 0))
  faderTravel=math.max(1,available-fixedHeight*zoom)
  -- Each strip retains its own family dimensions in a mixed-mode console.
  local baseZoom=zoom
  local layouts={}
  local ehrinOnly=true
  -- Spacer colors follow the strip to their right. Drums is the saved Custom mode ID.
  local spacerColors={Drums={0,0,0}}
  local defaultSpacer={10,12,14}
  -- Edge colours belong to the console, independent of role or width.
  local edges={
   ['80']={{89,99,106},{18,24,28},{44,48,52}},
   ['4000']={false,{10,12,14}},
   ATB={{147,148,147},{16,16,18}},
   ISA={{138,159,195},{27,39,61}},
   Abbey={{57,54,52},{57,54,52}},
   ['A-Range']={{48,40,48},{48,40,48}},
   ['610']={{101,115,94},{101,115,94}},
   Drums={{96,99,101},{96,99,101}}
  }
  local function strip_layout(t)
   local mode=tapeMode and 'Drums' or E.view(project,t)
   if mode~='Drums' then ehrinOnly=false end
   local effect=E.is_effect and E.is_effect(t)
   local panel=mode=='Drums' and {w=tapeMode and (E.tapeSpan(t,t==master)) or E.drum_width(t,t==master),h=1000} or mode=='Abbey' and {w=t==master and 720 or effect and 660 or 1200,h=t==master and 2960 or 3400} or mode=='ATB' and {w=(gfx.h-headerH-16)*math.min(1,zoomFactor)<864 and 154 or 140,h=1440} or mode=='Avalon' and {w=400,h=2172} or E.classics[mode] and classics.layout(mode)
   local z=panel and math.max(1,gfx.h-headerH-16)/panel.h*math.min(1,zoomFactor)
    or mode=='80' and math.min(zoomFactor*dpi,(gfx.h-16-headerH)/940) or baseZoom
   local units=panel and panel.w or mode=='80' and not effect and (E.is_bus(t) or t==master) and 190 or mode=='80' and 140 or 170
   local d={mode=mode,panel=panel,z=z,w=units*z-(mode=='4000' and 2 or 0)}
   if (E.sendPage and E.sendPage(t)) or (not tapeMode and E.narrow and E.narrow(t)) then
    d.narrow=true
    ehrinOnly=false
    d.narrowMaster=t==master and not E.sendPage(t)
    d.inputScale=mode=='Abbey' and t==master and z*2960/3400 or z
    local layout=d.narrowMaster and classics.narrow.master or classics.narrow
    d.z,d.w=layout.size(mode,gfx.h-headerH-16,zoomFactor*dpi,d.inputScale)
    d.narrowEffect=mode=='Drums' and effect and not E.sendPage(t)
    if d.narrowEffect then d.w=56*d.z end
    if E.sendPage(t) then d.w=math.max(d.w,94*d.z) end
   end
   if layoutBank.folded and layoutBank.folded[t] then
    d.folded=true
    d.w=math.max(24*dpi,36*math.min(zoomFactor*dpi,(gfx.h-headerH-16)/1000))
   end
   d.gap=t~=master and R.GetMediaTrackInfo_Value(t,'I_SPACER')==1 and 12*baseZoom or 0
   d.gapColor=spacerColors[mode] or defaultSpacer
   d.edges=edges[mode]
   if mode=='Drums' and not d.narrow then d.edges=nil end
   layouts[t]=d;return d
  end
  for _,t in ipairs(tracks)do strip_layout(t)end
  local bankW=0;for _,t in ipairs(pinned)do local d=strip_layout(t);bankW=bankW+d.gap+d.w end
  local masterW=strip_layout(master).w
  local reserve=math.max(170*baseZoom,1)
  local shrink=math.min(1,gfx.w/math.max(1,bankW+masterW+reserve+4*baseZoom))
  for _,d in pairs(layouts)do
   d.z=d.z*shrink;d.w=d.w*shrink;d.gap=d.gap*shrink
   if d.edges then
    local z=d.inputScale and d.inputScale*shrink or d.z
    local h=gfx.h-16-headerH
    local n=math.max(1,math.floor(z+.5))
    if d.mode=='Drums' then
     n=1;h=math.floor(997*z+.5)
    elseif d.mode=='Abbey' then
     -- The original Abbey artwork includes seven pixels of trim per side.
     n=math.ceil(7*h/3400*math.min(1,zoomFactor)*shrink)
    elseif d.mode=='610' or d.mode=='4000' then
     n=math.max(1,math.floor(2*z+.5))
    elseif d.mode=='80' then
     n=1;d.recess=math.max(1,math.floor(2*z+.5))
    end
    d.edgeWidth=n;d.edgeHeight=h
   end
  end
  bankW=bankW*shrink;masterW=masterW*shrink;zoom=baseZoom*shrink
  local widths,positions={},{};contentW=0
  for i,t in ipairs(tracks)do
   positions[i]=contentW+layouts[t].gap
   widths[i]=layouts[t].w
   contentW=positions[i]+widths[i]
  end
  geometry={tapeMode=tapeMode,shrink=shrink,ehrinOnly=ehrinOnly,w=gfx.w,h=gfx.h,dpi=dpi,factor=zoomFactor,layouts=layouts,baseZoom=baseZoom,
    bankW=bankW,masterW=masterW,zoom=zoom,widths=widths,positions=positions,contentW=contentW}
  layoutBank.geometry=geometry
 end
 local layouts,baseZoom,bankW,masterW=geometry.layouts,geometry.baseZoom,geometry.bankW,geometry.masterW
 local widths,positions,frameZoom=geometry.widths,geometry.positions,geometry.zoom
 zoom=frameZoom;contentW=geometry.contentW
 -- Narrow controls have their own scale. Align every Custom outline to the full nameplate.
 local function customHeight(layout)
  local scale=layout.inputScale and layout.inputScale*geometry.shrink or layout.z
  return math.floor(headerH+997*scale+.5)-headerH
 end
 local function draw_channel(t,x,w,isMaster,previous,nextTrack)
  local d=layouts[t];zoom=d.z;faderTravel=math.max(1,available-fixedHeight*zoom)
  controlTrack=t;controlGUID=nil
  if d.folded then
   local h=d.mode=='Drums' and customHeight(d) or gfx.h-headerH-16
   channels[#channels+1]={track=t,x=x,w=math.min(w,hitLimit-x),mode=d.mode,folded=true,z=zoom,panel=d.panel}
   rect(x,headerH,w,gfx.h-headerH,{10,12,14})
   fold.strip(t,x,headerH,w,h)
   zoom=frameZoom;faderTravel=math.max(1,available-fixedHeight*zoom)
   return h
  end
  if d.narrow then
   channels[#channels+1]={track=t,x=x,w=math.min(w,hitLimit-x),mode=d.mode,z=zoom,narrow=true,narrowEffect=d.narrowEffect,
    effectBottom=d.narrowEffect and headerH+530*d.inputScale*geometry.shrink}
   local bottom=gfx.h-16
   if d.mode=='Drums' then bottom=headerH+(bottom-headerH)*math.min(1,zoomFactor)*geometry.shrink end
   if d.narrowEffect then
    classics.narrow.effect(t,x,headerH,w,bottom-headerH,zoom,d.inputScale*geometry.shrink,previous,nextTrack)
   elseif d.narrowMaster then
    classics.narrow.master.draw(d.mode,t,x,headerH,w,bottom-headerH,d.inputScale*geometry.shrink,math.max(1,available-fixedHeight*frameZoom))
   else
    classics.narrow.draw(d.mode,t,x,headerH,w,bottom-headerH,zoom,isMaster,frameZoom,d.inputScale*geometry.shrink,math.max(1,available-fixedHeight*frameZoom),previous,nextTrack)
   end
   zoom=frameZoom;faderTravel=math.max(1,available-fixedHeight*zoom)
   return bottom
  end
  if d.panel or d.mode=='80' then
   channels[#channels+1]={track=t,x=x,w=math.min(w,hitLimit-x),mode=d.mode,z=zoom,panel=d.panel}
  end
  local height
  if d.mode=='Drums' then
   -- Each strip owns one edge on each side. Blend only edges touching a spacer.
   local neighbor=layouts[nextTrack]
   if not isMaster and hitLimit==viewW and math.floor(x+w+.5)==viewW and pinned[1] then
    neighbor=layouts[pinned[1]]
   end
   local leftEdge=d.gap>0 and d.gapColor
   local rightEdge=neighbor and neighbor.gap>0 and neighbor.gapColor
   height=classics.drums(t,x,headerH,zoom,isMaster,leftEdge,rightEdge,tapeMode)
  elseif d.mode=='Abbey' then
   height=classics.abbey(t,x,headerH,zoom,isMaster,previous,nextTrack)
  elseif d.mode=='ATB' then
   height=classics.atb(t,x,headerH,zoom,isMaster,d.panel.w)
  elseif d.mode=='Avalon' then
   height=classics.avalon(t,x,headerH,zoom,isMaster)
  elseif d.panel then
   if isMaster then height=classics.master(d.mode,t,x,headerH,zoom)
   else height=classics.draw(d.mode,t,x,headerH,zoom,previous,nextTrack)end
  elseif d.mode=='80' then height=render80(t,x,headerH,w-2*zoom,zoom,isMaster,gfx.h-16-headerH)
  else height=draw_strip(t,x,w,isMaster)end
  zoom=frameZoom;faderTravel=math.max(1,available-fixedHeight*zoom)
  return height
 end
 local masterX=gfx.w-masterW
 -- All seams lie inside the strip bounds, including the fixed bank.
 viewW=math.max(0,math.floor(masterX-bankW+.5))
 -- Follow native/control-surface selections without fighting manual scrolling.
 local follow
 local target=focus or centerOnRelease
 centerOnRelease=nil
 -- Native.follow_selection reports new selections, including same-size swaps.
 -- Rebuild the GUID set only on changes or a new track bank.
 if target or layoutBank.selection~=previousSelection or layoutBank.selectedCount~=nativeSelection.count then
  local selectedNow={}
  for i,t in ipairs(tracks) do
   if nativeSelection[t] then
    local guid=R.GetTrackGUID(t);selectedNow[guid]=true
    if t==target or (not target and not previousSelection[guid]) then follow=i end
   end
  end
  previousSelection=selectedNow
  layoutBank.selection,layoutBank.selectedCount=selectedNow,nativeSelection.count
 end
 -- Keep the drop targets still until a name-strip click becomes a
 -- selection or a reorder. The master and pinned bank are outside viewW.
 if follow and not trackDrag then
  scrollX=positions[follow]+(widths[follow]-viewW)/2
 end
 scrollX=clamp(scrollX,0,math.max(0,contentW-viewW));scrollY=0
 -- The strips are opaque. Preserve unchanged pixels only for a stable
 -- Ehrin layout with no floating controls from the previous frame.
 local retained=geometry.ehrinOnly and layoutBank.clean and layoutBank.lastGeometry==geometry
    and layoutBank.lastScroll==scrollX and not editor and not routeDrag and not trackDrag
 layoutBank.scrolling=layoutBank.lastScroll~=scrollX
 layoutBank.lastGeometry,layoutBank.lastScroll=geometry,scrollX
 layoutBank.retain=retained and viewW or nil
 layoutBank.stopped=geometry.ehrinOnly and R.GetPlayStateEx(project)==0
 -- Spread background reads after an idle interval. The pointer and
 -- changed chains bypass this budget so a press always sees current values.
 layoutBank.polls=math.max(2,math.ceil(gfx.w/(140*layouts[master].z)/5))
 layoutBank.quiet=layoutBank.stopped
 layoutBank.clean=false
 hits={};channels={};hitLimit=viewW
 if geometry.ehrinOnly then
  gfx.clear=-1
  -- Every channel is opaque. Only clear uncovered margins on a scroll.
  if not retained then
   local bottom=headerH+math.floor(1000*layouts[master].z+.5)
   if bottom<gfx.h then rect(0,bottom,gfx.w,gfx.h-bottom,{10,12,14})end
  end
 else gfx.clear=0;background() end
 -- The visible range is contiguous even with mixed strip widths.
 local first,last=1,#tracks+1
 while first<last do
  local mid=(first+last)//2
  if positions[mid]-scrollX+widths[mid]<0 then first=mid+1 else last=mid end
 end
 -- Clear the gap even when the following strip is just outside the viewport.
 local function draw_gap(x,layout,limit)
  local gap=layout.gap
  if gap<=0 then return end
  local left=math.max(0,math.floor(x-gap+.5))
  local right=math.min(math.floor(limit+.5),math.floor(x+.5))
  if right<=left then return end
  -- Match the rounded Custom nameplate edge, including at fractional zoom.
  local bottom=not layout.narrow and layout.mode=='Drums' and math.floor(headerH+997*layout.z+.5) or gfx.h
  rect(left,headerH,right-left,bottom-headerH,layout.gapColor)
  -- Clear pixels left by the previous strip when scrolling a retained frame.
  if bottom<gfx.h then rect(left,bottom,right-left,gfx.h-bottom,{10,12,14})end
 end
 for i=first,#tracks do
  local x=positions[i]-scrollX
  draw_gap(x,layouts[tracks[i]],viewW)
  if x>=viewW then break end
  contentH=draw_channel(tracks[i],x,widths[i],false,tracks[i-1],tracks[i+1])
 end
 local emptyStart=math.max(0,math.floor(contentW-scrollX+.5))
 if emptyStart<viewW then rect(emptyStart,headerH,viewW-emptyStart,gfx.h-headerH,{10,12,14}) end
 -- Erase any partial channel drawing at the fixed master boundary.
 if not geometry.ehrinOnly then background(viewW)end
 hitLimit=gfx.w
 local bx=masterX-bankW
 for i,t in ipairs(pinned)do
  bx=bx+layouts[t].gap
  draw_gap(bx,layouts[t],gfx.w)
  local ww=layouts[t].w
  draw_channel(t,bx,ww,false,pinned[i-1],pinned[i+1])
  bx=bx+ww
 end
 contentH=draw_channel(master,masterX,masterW,true)
 controlTrack=nil
 layoutBank.edited=nil
 draw_header()
 for _,ch in ipairs(channels)do if not ch.folded and not ch.narrow and (ch.mode=='610' or ch.mode=='Abbey') then
  local z=ch.z;local left=math.max(0,ch.x+2*z);local right=math.min(gfx.w,ch.x+ch.w-2*z)
  if right>left then rect(left,headerH+2*z,right-left,(ch.mode=='Abbey' and 9 or 3)*z,E.color(ch.track))end
 end end
 -- Paint shared edges after adjacent cached panels and before selection.
 -- Use the layout width, since ch.w can be clipped or omit the 4000 gutter.
 -- The 737 has its own metal frame and the 2448 uses its native divider.
 if not geometry.ehrinOnly then
  local function edge(a,b,h,ink,limit)
   a=math.max(0,a);b=math.min(limit,b)
   if b>a then color(ink);gfx.rect(a,headerH,b-a,h,1)end
  end
  for i,ch in ipairs(channels)do
   local d=layouts[ch.track]
   if d.edges and not ch.folded then
    local n,h=d.edgeWidth,d.edgeHeight
    local l,r=math.floor(ch.x+.5),math.floor(ch.x+d.w+.5)
    local limit=l<viewW and viewW or gfx.w
    local left,right=d.edges[1],d.edges[2]
    if d.mode=='Drums' then
     if d.gap>0 then left=d.gapColor end
     local nextStrip=channels[i+1] and layouts[channels[i+1].track]
     if nextStrip and nextStrip.gap>0 then right=nextStrip.gapColor end
    elseif d.recess then
     edge(r-d.recess,r,h,d.edges[3],limit)
     r=r-d.recess
    end
    if left then edge(l,l+n,h,left,limit)end
    edge(r-n,r,h,right,limit)
   end
  end
 end
 -- A clear strip outline follows REAPER selection in both Console modes.
 for _,ch in ipairs(channels) do
  if R.IsTrackSelected(ch.track) then
   local outlineH=(ch.folded or ch.narrow) and gfx.h-headerH-18 or ch.mode=='610' and (ch.panel.h-26)*ch.z-2 or gfx.h-headerH-3
   color(ch.mode=='Drums' and {174,8,16} or {169,208,225})
   if ch.mode=='Drums' then
    local left,right=math.floor(ch.x+.5),math.floor(ch.x+ch.w+.5)
    local h=customHeight(layouts[ch.track])
    for inset=1,2 do
     gfx.rect(left+inset,headerH+inset,math.max(0,right-left-2*inset),math.max(0,h-2*inset),0)
    end
   else
    gfx.rect(ch.x+1,headerH+1,math.max(0,ch.w-2),outlineH,0)
   end
  end
 end
 if contentW>viewW then
  local thumbW=math.min(viewW,math.max(28*dpi,viewW/contentW*viewW))
  local travel=math.max(1,viewW-thumbW);local thumbX=scrollX/(contentW-viewW)*travel
  hits[#hits+1]={kind='scrollX',key='scrollX',x=0,y=gfx.h-16,w=viewW,h=16,value=scrollX,lo=0,hi=contentW-viewW,travel=travel,thumbX=thumbX,thumbW=thumbW,default=0,set=function(v)scrollX=v end}
  rect(0,gfx.h-13,viewW,13,{28,31,33})
  rect(thumbX,gfx.h-12,thumbW,11,{115,121,123})
 end
 local overlay=editor or routeDrag or trackDrag
 draw_bulk_progress()
 E.end_frame() -- Never reuse display lookups across edits or external changes.
 interact()
 if not trackDrag and hover and (hover.eqHelp or hover.tooltip) and not editor then
  local value=hover.value
  local label=hover.tooltip and (hover.help or hover.label) or hover.label..': '..string.format('%.2f',hover.unit=='kHz' and value/1000 or value)..(hover.unit and ' '..hover.unit or '')
  local size=math.max(12,math.floor(13*zoom))
  setfont(1,'Segoe UI',size)
  local tw=math.min(gfx.w-16,gfx.measurestr(label)+16)
  local th=gfx.texth+10
  local tx=clamp(gfx.mouse_x+12,8,math.max(8,gfx.w-tw-8))
  local ty=clamp(gfx.mouse_y+20,headerH,math.max(headerH,gfx.h-th-8))
  rect(tx,ty,tw,th,{23,27,29});text(label,tx+8,ty+5,tw-16,size,colors.ink)
 end
 draw_editor()
 layoutBank.clean=geometry.ehrinOnly and not loading.overlay and not overlay and not (editor or routeDrag or trackDrag or bulkJob or modeJob
   or (hover and (hover.eqHelp or hover.tooltip)))
 layoutBank.rest=nil
 -- All modes may reuse a complete, stationary frame. Only Custom supports
 -- partial strip retention, so leave the separate 'clean' test above intact.
 local idle=not (loading.overlay or overlay or editor or routeDrag or trackDrag or bulkJob or modeJob
    or drag or windowDrag or pendingPlugins or layoutBank.edited or requestedTrack or centerOnRelease)
    and key==0 and gfx.mouse_cap==0 and R.GetPlayStateEx(project)==0
 if not idle or R.GetProjectStateChangeCount(project)~=layoutBank.revision
    or R.CountTracks(project)~=layoutBank.count or not panelCache.silent() then
  layoutBank.silentSince=nil
 elseif not layoutBank.silentSince then
  layoutBank.silentSince=layoutBank.now
 end
 if layoutBank.silentSince and (geometry.ehrinOnly and layoutBank.quiet or layoutBank.now-layoutBank.silentSince>1.5)
    and not layoutBank.scrolling and not (rest and rest.key) then
  gfx.clear=-1
  layoutBank.rest={x=gfx.mouse_x,y=gfx.mouse_y,w=gfx.w,h=gfx.h,
    untilTime=layoutBank.now+.10}
 end
 gfx.update()
 local ctrlM=(gfx.mouse_cap&4)==4 and (key==13 or key==77 or key==109)
 if key==27 and bulkJob then cancel_bulk();key=0 end
 if editor and key>=0 and not ctrlM then editor_key(key);key=0 end
 if key==27 and (routeDrag or trackDrag) then trackDrag=nil;routeDrag=nil;previousCap=gfx.mouse_cap;key=0 end
 if key==27 then finish_drag();key=0 end
 if key>=0 and not ctrlM then
  if bulkJob then if key==32 then R.Main_OnCommand(40044,0)end;key=0;if not bulkJob.clean then process_bulk()end end
  if key>0 and Native.key(key,gfx.mouse_cap) then key=0 end
  if key==32 then R.Main_OnCommand(40044,0) end
  if key==1919379572 then scrollX=scrollX+170*zoom end
  if key==1818584692 then scrollX=scrollX-170*zoom end
  if key==1885828464 then scrollX=scrollX-viewW*.9 end -- Page Up
  if key==1885824110 then scrollX=scrollX+viewW*.9 end -- Page Down
  if key==1752132965 then scrollX=0 end -- Home
  if key==6647396 then scrollX=math.max(0,contentW-viewW) end -- End
  R.defer(function()resume_frame(frame)end)
 end
end
R.atexit(function()
 cancel_mode();cancel_bulk()
 R.SetExtState(section,'heartbeat','-100',false)
 finish_drag();local d,_,_,w,h=gfx.dock(-1,0,0,0,0)
 R.SetExtState(section,'scale',tostring(zoomFactor),true);R.SetExtState(section,'dock',tostring(d),true)
 if w and w>0 then R.SetExtState(section,'width',tostring(w),true);R.SetExtState(section,'height',tostring(h),true) end
 if actionID and actionID>0 then R.SetToggleCommandState(actionSection,actionID,0);R.RefreshToolbar2(actionSection,actionID) end
 gfx.quit()
end)
frame()
