-- @description Console
-- @version 6.48
-- Dockable analog mixer; no TCP, track layout, routing, or theme preference writes.
local R=reaper
if R.set_action_options then R.set_action_options(1) end -- Re-running the action toggles it off without a prompt.
local dir=debug.getinfo(1,'S').source:sub(2):match('^(.*[/\\])')
local E=dofile(dir..'engine.lua')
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
if R.GetToggleCommandState(40078)==1 then R.Main_OnCommand(40078,0) end -- Hide the stock mixer.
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
local lastClick,lastKey=0,''
local project=R.EnumProjects(-1,'')
local popup=nil
local channels,routeDrag={},nil
local selectionAnchor,previousSelection,centerOnRelease=nil,{},nil
local controlTrack=nil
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
local function text(str,x,y,w,size,c)
 setfont(1,'Segoe UI',math.max(10,math.floor(size or 12)));color(c or colors.ink)
 str=tostring(str);local tw=gfx.measurestr(str)
 local shortened=false
 while tw>w and #str>3 do str=str:sub(1,-2);tw=gfx.measurestr(str..'…');shortened=true end
 if shortened then str=str..'…' end
 gfx.x=x+math.max(0,(w-tw)/2);gfx.y=y;gfx.drawstr(str)
end
local function gradient(x,y,w,h,top,bottom)
 gfx.gradrect(x,y,w,h,top[1]/255,top[2]/255,top[3]/255,1,0,0,0,0,(bottom[1]-top[1])/255/h,(bottom[2]-top[2])/255/h,(bottom[3]-top[3])/255/h,0)
end
local textureW,textureH=0,0
local function background()
 if textureW~=gfx.w or textureH~=gfx.h then
  textureW,textureH=gfx.w,gfx.h;gfx.setimgdim(1,gfx.w,gfx.h);gfx.dest=1
  rect(0,0,gfx.w,gfx.h,{44,48,52})
  local seed=1729
  for y=0,gfx.h-1,2 do for x=0,gfx.w-1,2 do
   seed=(seed*16807)%2147483647;local n=(seed%9)-4
   rect(x,y,1,1,{44+n,48+n,52+n})
  end end
  gfx.dest=-1
 end
 gfx.x=0;gfx.y=0;gfx.blit(1,1,0)
end
local function hit(item,x,y,w,h)
 if y+h<0 or y>gfx.h-12 or x+w<0 or x>=hitLimit then return end
 w=math.min(w,hitLimit-x)
 if controlTrack and item.key then
  local t=controlTrack;local guid=R.GetTrackGUID(t)
  if item.key:sub(1,#guid)==guid then
   local key=item.key:sub(#guid+1)
   if key=='select' then item.selectTrack=t end
   if key:lower()=='plugins' then item.pluginsTrack=t end
   if item.set and (key=='volume' or key=='pan' or key:match('^eq%d%d$') or key:match('^filters%d%d$') or key:match('^comp%d+$') or key:match('^dyn_%d+$') or key:match('^n80_%d+$') or key:match('^classic_%d_%d+$')) then
    local setter=nil
    item.set=function(value)
     if not setter then setter=E.control_gesture(t,key,queue_group)end
     if setter then setter(value)end
    end
   elseif item.kind=='button' and not item.navigation and t~=R.GetMasterTrack(0) then
    if key=='solo' then
     item.soloTrack=t
     item.defeated=R.GetMediaTrackInfo_Value(t,'B_SOLO_DEFEAT')~=0
     item.tooltip=true
     item.help=item.defeated and 'Solo Defeated (Right-Click To Disable)' or 'Solo (Right-Click For Solo Defeat)'
     -- All six modes draw their normal Solo face before registering the button.
     if item.defeated then
      local left,top=math.floor(x+.5),math.floor(y+.5)
      gfx.muladdrect(left,top,math.floor(x+w+.5)-left,math.floor(y+h+.5)-top,1.45,.24,.26)
     end
    end
    local click=item.click
    local deferred=key=='eqIn' or key=='filtersIn' or key=='eqModel' or key=='hfBell' or key=='lfBell' or key=='compIn' or key:match('^n80toggle_%d+$')
    item.bulk=deferred
    item.click=function()if not E.control_button(t,key,deferred and queue_group or nil)then click()end end
   end
  end
 end
 item.x=x;item.y=y;item.w=w;item.h=h;hits[#hits+1]=item
end
local function begin_undo(label)
 R.Undo_BeginBlock2(project)
end
local function end_undo(label)
 if R.ValidatePtr(project,'ReaProject*') then R.Undo_EndBlock2(project,label or 'Console Adjustment',-1) end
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
 routeNotice=string.format('Stopped After %d Of %d Tracks',bulkJob.completed,#bulkJob.targets)
 routeNoticeUntil=R.time_precise()+5;bulkJob=nil
end
local function process_bulk()
 local job=bulkJob;if not job then return end
 if job.project~=project or not R.ValidatePtr(job.project,'ReaProject*')then cancel_bulk();return end
 if R.GetPlayStateEx(job.project)&5~=0 then return end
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
  local n=tonumber(input);if not n then return false end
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
 start_edit(string.format('%.3f',h.value),h.label,function(input)
  local n=tonumber(input);if not n then return false end
  single(h.label,function()h.set(clamp(n,h.lo,h.hi))end);return true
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
local function button_mark(name,cx,cy,w,h)
 if name=='Monitor' then return monitorIcon(cx,cy,math.min(h-2,w-4,40))end
 local height=math.max(1,math.floor(math.min(h-2,w*16/22-1,40)+.5))
 local sourceH=math.max(8,height)
 local sourceW=math.floor(sourceH*22/16+.5)
 local width=math.floor(height*22/16+.5)
 gfx.a=1;gfx.mode=0
 gfx.blit(markAtlas,1,0,name=='Sends' and 64 or 0,(sourceH-8)*40,sourceW,sourceH,
   math.floor(cx-width/2+.5),math.floor(cy-height/2+.5),width,height)
end
local function utility_icon(name,cx,cy,size)
 if name=='Sends' then return button_mark(name,cx,cy,size*22/16+2,size+2)end
 local art=utilityIcons[name]
 if gfx.getimgdim(art.slot)~=64 then
  local dest=gfx.dest
  gfx.setimgdim(art.slot,-1,-1);gfx.setimgdim(art.slot,64,64);gfx.dest=art.slot
  color({35,40,38})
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
 gfx.a=1;gfx.mode=0;gfx.blit(art.slot,1,0,0,0,64,64,cx-size/2,cy-size/2,size,size)
end
local function button(label,x,y,w,h,on,fn,key,plug,navigation,appearance)
 x=math.floor(x+.5);y=math.floor(y+.5);w=math.floor(w+.5);h=math.floor(h+.5)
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
 local tx,tw=x,w
 if plug then
  local cx=label=='' and x+w/2 or x+14*zoom
  if plug=='send' then button_mark('Sends',cx,y+h/2,w,h)
  else utility_icon(plug=='phase' and 'Polarity' or 'Plugins',cx,y+h/2,math.min(16*zoom,h-2*zoom)) end
  tx=x+24*zoom;tw=w-28*zoom
 end
 local size=17*zoom
 setfont(1,'Segoe UI',math.max(10,math.floor(size)))
 local ty=appearance and appearance.textTop and y+appearance.textTop or y+(h-gfx.texth)/2
 text(label,tx,ty,tw,size,appearance and appearance.red and {145,27,23} or {25,29,25})
 hit({key=key,kind='button',click=fn,label=label,navigation=navigation},x,y,w,h)
end
local knobSprites,knobSlot={},32
-- Centered Stage50-style caps, with cached supersampling for smooth small knobs.
local function draw_knob(cx,cy,r,cap,fraction)
 local key=string.format('%.3f:%.3f:%d:%d:%d:%d',r,zoom,cap[1],cap[2],cap[3],math.floor(clamp(fraction,0,1)*1024+.5))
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
  color({22,25,25},.6);gfx.circle(mid,mid+3.5*z,rad+z,1,1)
  color({61,67,65});gfx.circle(mid,mid+2.5*z,rad,1,1)
  color({117,124,119});gfx.circle(mid,mid+1.4*z,rad,1,1)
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
  local angle=math.rad(135+270*clamp(fraction,0,1))
  local ux,uy=math.cos(angle),math.sin(angle);local half=math.max(1,1.1*z)
  local x1,y1=mid+ux*rad*.16,mid+uy*rad*.16
  local x2,y2=mid+ux*rad*.83,mid+uy*rad*.83
  color({230,234,225});gfx.triangle(x1-uy*half,y1+ux*half,x2-uy*half,y2+ux*half,x2+uy*half,y2-ux*half,x1+uy*half,y1-ux*half)
  gfx.dest=dest;sprite={slot=slot,size=size,pad=pad};knobSprites[key]=sprite
 end
 gfx.mode=0;gfx.a=1
 gfx.blit(sprite.slot,1,0,0,0,sprite.size*4,sprite.size*4,math.floor(cx-sprite.pad),math.floor(cy-sprite.pad),sprite.size,sprite.size)
end
local function normalize(v,lo,hi,log)return log and math.log(clamp(v,lo,hi)/lo)/math.log(hi/lo) or (v-lo)/(hi-lo)end
local function denormalize(v,lo,hi,log)return log and lo*(hi/lo)^v or lo+(hi-lo)*v end
local function knob(key,label,x,y,r,cap,value,lo,hi,default,setter,unit,log,marks,scale,reverse)
 scale=scale or 1
 local fraction=normalize(value,lo,hi,log)
 if reverse then fraction=1-fraction end
 for i=0,10 do local a=math.rad(135+i*27);color(colors.muted);gfx.circle(x+math.cos(a)*(r+4*zoom),y+math.sin(a)*(r+4*zoom),1.15*zoom,1,1) end
 draw_knob(x,y,r,cap,fraction)
 if marks then
  for i,v in ipairs(marks) do local a=math.rad(135+(i-1)*270/(#marks-1));text(v,x+math.cos(a)*(r+13*zoom)-13*zoom,y+math.sin(a)*(r+13*zoom)-6*zoom,26*zoom,10*zoom,colors.muted) end
 end
 if unit then text(unit,x-25*zoom,y+r+7*zoom,50*zoom,10*zoom,colors.muted) end
 hit({key=key,label=label,kind='knob',value=value,lo=lo,hi=hi,default=default,set=setter,log=log,unit=unit,scale=scale,reverse=reverse},x-r-6*zoom,y-r-6*zoom,2*r+12*zoom,2*r+12*zoom)
end
local gainmarks={'−15','9','3','0','3','9','+15'}
local function draw_eq(t,x,y,w,part,height)
 local s=w/346;local guid=R.GetTrackGUID(t)
 local sy=height and height/1190 or s
 local model=E.model(t);local range=E.range(t);local qmax=E.qmax(t)
 local lfColor=model==2 and {171,108,137} or model==1 and {37,39,40} or colors.brown
 local gainmarks={tostring(-range),'9','3','0','3','9','+'..range}
 if part=='eq' then y=y-254*sy end
 local function eqknob(name,xx,yy,cap,kind,band,param,lo,hi,default,unit,log,marks)
  if kind=='eq' and param==1 then
   local bandRange=E.range(t,band);lo=-bandRange;hi=bandRange
   marks={tostring(-bandRange),'9','3','0','3','9','+'..bandRange}
  end
  local v=E.read(t,kind,band,param,default)
  knob(guid..kind..band..param,name,x+xx*s,y+yy*sy,31*s,cap,v,lo,hi,default,function(new)if E.valid(t) then E.write(t,kind,band,param,new) end end,unit,log,marks,1,param==2)
  local h=hits[#hits]
  if h and h.key==guid..kind..band..param then h.eqHelp=true;h.eqReset=true end
 end
 local function eqbutton(label,xx,yy,ww,hh,on,fn,key)button(label,x+xx*s,y+yy*sy,ww*s,hh*s,on,fn,guid..key)end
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
 text('EQ',x+10*s,y+699*sy,44*s,14*zoom,colors.muted);line(x+61*s,y+712*sy,x+196*s,y+712*sy,colors.muted)
 eqbutton('In',200,680,38,63,E.enabled(t,'eq'),function()E.toggle(t,'eq')end,'eqIn')
 if model~=2 then
  eqbutton('',248,680,38,63,model==1,function()E.set_model(t,model==1 and 0 or 1)end,'eqModel')
  -- Cover fractional edge pixels so the small round insert stays smooth.
  local cx,cy=x+267*s,y+680*sy+31.5*s
  local r=math.min(13*s,math.max(3.25,9*s))
  for py=math.floor(cy-r-1),math.ceil(cy+r) do
   for px=math.floor(cx-r-1),math.ceil(cx+r) do
    local dx,dy=px+.5-cx,py+.5-cy
    local coverage=clamp(r+.5-math.sqrt(dx*dx+dy*dy),0,1)
    if coverage>0 then color({22,23,24},coverage);gfx.rect(px,py,1,1) end
   end
  end
 end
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
 local on=R.GetMediaTrackInfo_Value(t,'I_RECARM')~=0
 button('Rec',x,y,w,h,on,function()R.CSurf_OnRecArmChange(t,-1)end,R.GetTrackGUID(t)..'record',false,false,{red=true})
end
local function polarity_button(t,x,y,w,h)
 button('',x,y,w,h,R.GetMediaTrackInfo_Value(t,'B_PHASE')~=0,function()R.SetMediaTrackInfo_Value(t,'B_PHASE',R.GetMediaTrackInfo_Value(t,'B_PHASE')==0 and 1 or 0)end,R.GetTrackGUID(t)..'polarity','phase')
end
local function monitor_button(t,x,y,w,h)
 local mode=math.floor(R.GetMediaTrackInfo_Value(t,'I_RECMON'))
 local key=R.GetTrackGUID(t)..'monitor'
 button('',x,y,w,h,mode~=0,function()
  R.SetMediaTrackInfo_Value(t,'I_RECMON',(mode+1)%3)
  R.TrackList_AdjustWindows(false)
 end,key,false,false,{green=mode==2})
 button_mark('Monitor',x+w/2,y+h/2,w,h)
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
 end},x,y,w,h)
end
local function draw_name(t,x,y,w,c)
 local guid=R.GetTrackGUID(t);local armed=t~=R.GetMasterTrack(0) and R.GetMediaTrackInfo_Value(t,'I_RECARM')~=0
 local folder=t~=R.GetMasterTrack(0) and R.GetMediaTrackInfo_Value(t,'I_FOLDERDEPTH')>0
 local inset=folder and 27*zoom or 4*zoom
 local selected=R.IsTrackSelected(t)
 rect(x,y,w,34*zoom,selected and {67,104,125} or {32,36,39})
 text(armed and E.input_name(t) or E.name(t),x+inset,y+3*zoom,w-inset-(armed and 25 or 4)*zoom,20*zoom,selected and {248,250,244} or colors.ink)
 rect(x,y+29*zoom,w,6*zoom,c)
 if selected then line(x,y,x+w,y,{169,208,225}) end
 hit({key=guid..'select',kind='button',navigation=true,label='Select Track',click=function()select_track(t)end,doubleClick=not armed and function()edit_track_name(t)end or nil},x,y,w,35*zoom)
 if armed then input_selector(t,x+inset,y,w-inset,28*zoom,false)end
 if folder then folder_icon(t,x+2*zoom,y+3*zoom,22*zoom,23*zoom,false)end
end
local function draw_compressor(t,x,y,w)
 local z=w/166;local guid=R.GetTrackGUID(t)
 rect(x+12*z,y+4*z,w-24*z,64*z,{16,18,19});color(colors.muted);gfx.rect(x+12*z,y+4*z,w-24*z,64*z,0)
 local gr=E.comp_enabled(t) and E.comp_read(t,22,0) or 0
 for i,v in ipairs({0,4,8,12,16,20}) do
  local a=math.rad(205+(i-1)*26);local cx=x+w/2;local cy=y+75*z
  line(cx+math.cos(a)*48*z,cy+math.sin(a)*48*z,cx+math.cos(a)*54*z,cy+math.sin(a)*54*z,colors.ink)
  text(v,cx+math.cos(a)*61*z-8*z,cy+math.sin(a)*61*z-5*z,16*z,8*zoom)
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
  knob(guid..'comp'..p,v[1],x+v[7]*z,y+v[8]*z,15*z,p==17 and colors.pan or {190,185,156},value,v[4],v[5],v[6],function(n)E.comp_write(t,p,steps[p] and math.floor(n+.5) or n)end,nil,false)
  text(v[1],x+(v[7]-32)*z,y+(v[8]+20)*z,64*z,10*zoom)
  text(steps[p] and steps[p][math.floor(value+.5)+1] or string.format('%.1f',value),x+(v[7]-28)*z,y+(v[8]+33)*z,56*z,9*zoom)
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
  text(fmt(vals and vals[key]),x,yy+faceH+30*z,w,12*z)
 end
 local yy=y+math.max(2*stride+12*z,h-155*z)
 text('Integrated',x,yy,w,12*z);text(fmt(vals and vals.i),x,yy+20*z,w,18*z)
 text('Peak',x,yy+53*z,w,12*z);text(fmt(vals and vals.peak),x,yy+73*z,w,18*z)
 button('Reset',x+w/2-32*z,yy+108*z,64*z,25*z,false,function()E.meter_reset()end,'meterReset',false,true)
end

-- Common bottom rows for every 4000 strip; leave the scrollbar clear.
local function footer_row()
 return gfx.h-18-(67+35)*zoom
end
local function draw_sub(t,x,cw)
 local w=cw-2*zoom;local guid=R.GetTrackGUID(t);local c=E.color(t);local y=headerH+10*zoom
 channels[#channels+1]={track=t,x=x,w=math.min(w,hitLimit-x)}
 rect(x-2*zoom,0,2*zoom,gfx.h,{10,12,14});rect(x,y,w,4*zoom,c);y=y+12*zoom
 routing_row(t,x,y,w);y=y+24*zoom
 local ew=w+8*zoom+2;local scale=ew/346
 y=y+draw_compressor(t,x,y,w)
 -- Visual grouping only: the separate Filters FX still precedes the compressor.
 draw_eq(t,x-4*zoom-1,y,ew,'filters');y=y+254*scale
 draw_eq(t,x-4*zoom-1,y,ew,'eq');y=y+936*scale+8*zoom
 line(x,y,x+w,y,colors.muted);y=y+14*zoom
 local yy=footer_row()
 local cutX=x+w-66*zoom
 local recY=yy-66*zoom
 local stride=(recY-y)/4
 local db=E.amp_db(R.GetMediaTrackInfo_Value(t,'D_VOL'))
 knob(guid..'volume','Volume',x+60*zoom,y+36*zoom,22*zoom,colors.pan,db,-90,12,0,function(v)R.CSurf_OnVolumeChange(t,E.db_amp(v),false)end,nil,false)
 text('Level',x+28*zoom,y+65*zoom,64*zoom,12*zoom)
 text(db<=-90 and '−∞ dB' or string.format('%.1f dB',db),x+28*zoom,y+83*zoom,64*zoom,12*zoom)
 draw_meter(t,0,x+9*zoom,y,126*zoom);draw_meter(t,1,x+19*zoom,y,126*zoom)
 button('',cutX,y,43*zoom,20*zoom,E.plugins_enabled(t),function()R.TrackFX_Show(t,0,1)end,guid..'plugins',true,true)
 button('',cutX,y+1*stride,43*zoom,20*zoom,false,function()popup={track=t,guid=guid,page=0,x=gfx.mouse_x,y=gfx.mouse_y}end,guid..'sends','send',true)
 monitor_button(t,cutX,y+2*stride,43*zoom,20*zoom)
 polarity_button(t,cutX,y+3*stride,43*zoom,20*zoom)
 record_button(t,cutX,recY,54*zoom,54*zoom)
 knob(guid..'pan','Balance',x+60*zoom,y+126*zoom,15*zoom,colors.pan,R.GetMediaTrackInfo_Value(t,'D_PAN'),-1,1,0,function(v)R.CSurf_OnPanChange(t,v,false)end,nil,false)
 button('Solo',x+12*zoom,yy,54*zoom,54*zoom,R.GetMediaTrackInfo_Value(t,'I_SOLO')>0,function()R.CSurf_OnSoloChange(t,-1)end,guid..'solo')
 button('Cut',x+w-66*zoom,yy,54*zoom,54*zoom,R.GetMediaTrackInfo_Value(t,'B_MUTE')==1,function()R.CSurf_OnMuteChange(t,-1)end,guid..'mute',false,false,{red=true})
 draw_name(t,x,yy+67*zoom,w,c);return yy+102*zoom
end
local dynamicsView={}
local dynWidth=150
local function draw_dynamics(t,x,y,h)
 local z=zoom
 local w=dynWidth*z
 local guid=R.GetTrackGUID(t)
 local gray,green={157,157,152},{48,105,70}
 local ink=colors.muted -- #A6ACAC, shared with Filters and EQ labels.
 rect(x,y,w,h,{45,48,50})
 local gain=E.input4000_read(t)
 text('Gain',x+8*z,y+7*z,w-16*z,14*z,ink)
 knob(guid..'input4000','Gain',x+48*z,y+55*z,18*z,colors.red,
   gain,0,36,0,function(v)E.input4000_write(t,v)end,'dB',false)
 text(string.format('%.1f dB',gain),x+9*z,y+81*z,78*z,12*z,ink)
 button('In',x+96*z,y+44*z,42*z,24*z,E.input4000_enabled(t),
   function()E.input4000_enable(t,not E.input4000_enabled(t))end,guid..'input4000In')
 line(x+9*z,y+110*z,x+w-9*z,y+110*z,colors.muted)
 y=y+120*z;h=h-120*z
 local font=math.min(12*z,h*.025)
 local radius=math.min(17*z,h*.035)
 local switchHeight=math.min(22*z,h*.045)
 local function caption(str,cx,cy,width)
  text(str,x+(cx-width/2)*z,y+cy*h,width*z,font,ink)
 end
 local function dial(p,label,cx,cy,cap,reverse)
  local spec=E.dyn_specs[p]
  local value=E.dyn_read(t,p)
  knob(guid..'dyn_'..p,label,x+cx*z,y+cy*h,radius,cap,value,spec[1],spec[2],spec[3],
    function(v)E.dyn_write(t,p,v)end,nil,spec[4],nil,1,reverse)
  local display
  if p==1 then display=value>=20.095 and 'LIMIT' or string.format('%.1f:1',value)
  elseif p==3 or p==7 then display=string.format('%.2f s',value)
  else display=string.format('%.1f dB',value) end
  caption(label,cx,cy-0.067,78)
  caption(display,cx,cy+0.041,78)
 end
 local function switch(p,label,cx,cy)
  local on=E.dyn_read(t,p)>.5
  button(label,x+(cx-25)*z,y+cy*h,50*z,switchHeight,on,
    function()E.dyn_write(t,p,on and 0 or 1)end,guid..'dyntoggle_'..p)
 end
 caption('COMPRESSOR',75,0.015,140)
 dial(1,'Ratio',40,0.15,gray)
 switch(4,'Fast',111,0.13)
 dial(2,'Threshold',109,0.26,gray,true)
 dial(3,'Release',40,0.37,gray)
 switch(0,'Dyn In',42,0.475)
 switch(12,'EQ Pre',109,0.475)
 line(x+9*z,y+h*.54,x+w-9*z,y+h*.54,colors.muted)
 caption('GATE / EXP',75,.55,140)
 dial(5,'Threshold',109,.69,green)
 dial(6,'Range',40,.69,green)
 dial(7,'Release',40,.87,green)
 local cg,gg=E.dyn_read(t,10),E.dyn_read(t,11)
 for i,v in ipairs({20,14,10,6,3}) do
  local yy=y+(.776+(i-1)*.031)*h
  color(cg>=v and {247,165,56} or {85,67,50});gfx.circle(x+86*z,yy,4*z,1,1)
  color(gg>=v and {80,202,102} or {49,76,54});gfx.circle(x+131*z,yy,4*z,1,1)
  text(v,x+94*z,yy-6*z,29*z,11*z,ink)
 end
 switch(8,'EXP',42,.95)
 switch(9,'Fast',109,.95)
end
local function draw_strip(t,x,cw,master,outputHardware)
 controlTrack=t
 if not master and E.is_bus(t) then return draw_sub(t,x,cw) end
 local w=cw-2*zoom;local guid=R.GetTrackGUID(t);local c=E.color(t);local y=headerH+10*zoom-scrollY
 channels[#channels+1]={track=t,x=x,w=math.min(w,hitLimit-x)}
 rect(x-2*zoom,0,2*zoom,gfx.h,{10,12,14})
 rect(x,y,w,4*zoom,c);y=y+12*zoom
 routing_row(t,x,y,w);y=y+24*zoom
 local eqW=w+8*zoom+2
 local extra=master and 0 or math.min(120*zoom,faderTravel*.25)
 local eqH=eqW/346*1190+extra
 local panelTop=y
 local rowScale=eqW/346
 if not master then
  local showDyn=dynamicsView[guid]
  local tabH=24*zoom
  button(showDyn and 'EQ' or 'Gain/Dyn',x+8*zoom,y,w-16*zoom,tabH,
    false,function()dynamicsView[guid]=not showDyn or nil end,guid..'panelView',false,true)
  local panelY=y+tabH+5*zoom
  local panelH=eqH-(panelY-y)
  panelTop=panelY
  rowScale=panelH/1190
  if showDyn then
   draw_dynamics(t,x+(w-dynWidth*zoom)/2,panelY,panelH)
  else
   draw_eq(t,x+(w-eqW)/2,panelY,eqW,nil,panelH)
  end
 end
 if master then draw_loudness(t,x,y,w,eqH) end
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
 local footerY=footer_row()
 local recY=footerY-(68+23+15+54)*zoom
 local utilityStride=(recY-faderTop)/4
 button('',cutX,y,smallW,smallH,E.plugins_enabled(t),function()R.TrackFX_Show(t,0,1)end,guid..'plugins',true,true)
 button('',cutX,y+utilityStride,smallW,smallH,false,function()popup={track=t,guid=guid,page=0,x=gfx.mouse_x,y=gfx.mouse_y}end,guid..'sends','send',true)
 y=recY
 if not master then
  record_button(t,cutX,y,54*zoom,54*zoom)
  monitor_button(t,cutX,faderTop+2*utilityStride,smallW,smallH)
  polarity_button(t,cutX,faderTop+3*utilityStride,smallW,smallH)
 end
 y=faderTop
 local db=E.amp_db(R.GetMediaTrackInfo_Value(t,'D_VOL'));local fh=faderBottom-faderTop;local fx=x+49*zoom-1+lowerShift;local fy=y+(12-clamp(db,-90,12))/102*fh
 if outputHardware then
  outputHardware(t,'volume',fx-43*zoom,y,64*zoom,fh,zoom)
 else
 -- Fit the cap below the divider; use its index line for both travel and scale.
 local aspect=hw/math.max(1,hh)
 local thumbH=math.min(fh*.32,76*zoom)
 local thumbW=thumbH*aspect
 local capTop=math.floor(dividerY+.5)+2
 local topCenter=math.max(y,capTop+thumbH/2)
 local capTravel=math.max(1,y+fh-topCenter)
 local function faderY(value)return topCenter+(12-clamp(value,-90,12))/102*capTravel end
 fy=faderY(db)
 rect(fx-2*zoom,topCenter,5*zoom,capTravel,{18,21,18});line(fx+3*zoom,topCenter,fx+3*zoom,topCenter+capTravel,{133,138,130})
 for _,v in ipairs({12,0,-12,-24,-48,-90}) do local yy=faderY(v);line(fx-19*zoom,yy,fx-12*zoom,yy,colors.muted);text(v==-90 and '−∞' or tostring(v),fx-48*zoom,yy-6*zoom,25*zoom,10*zoom,colors.muted) end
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
 hit({key=guid..'volume',label='Volume',kind='fader',value=db,lo=-90,hi=12,default=0,track=t,set=function(v)if E.valid(t) then R.CSurf_OnVolumeChange(t,E.db_amp(v),false)end end,travel=capTravel},fx-thumbW/2-4*zoom,capTop,thumbW+8*zoom,capTravel+thumbH)
 end
 draw_meter(t,0,fx+23*zoom,y,fh)
 local input=math.floor(R.GetMediaTrackInfo_Value(t,'I_RECINPUT'))
 if master or R.GetMediaTrackInfo_Value(t,'I_NCHAN')>=2 or (input>=0 and (input&4096)==0 and (input&1024)~=0) then
  draw_meter(t,1,fx+33*zoom,y,fh)
 end
 y=y+fh+43*zoom
 text(db<=-90 and '−∞ dB' or string.format('%.1f dB',db),x,y,80*zoom,14*zoom,colors.ink)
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
 text(string.format('%.0f',pan*100),cutX,y-27*zoom,54*zoom,16*zoom)
 hit({key=guid..'panText',kind='button',navigation=true,label='Edit Pan',click=function()end,doubleClick=function()edit_pan(t)end},cutX,y-29*zoom,54*zoom,24*zoom)
 y=y+67*zoom
 draw_name(t,x,y,w,c)
 return y+45*zoom
end
local function finish_drag()
 trackDrag=nil;routeDrag=nil
 if drag then if not drag.navigation then end_undo(drag.label) end;drag=nil end
end
local function draw_sends_popup()
 if not popup then return end
 if not E.valid(popup.track) or R.GetTrackGUID(popup.track)~=popup.guid then finish_drag();popup=nil;return end
 local sends=E.sends(popup.track)
 local perPage=8;local pages=math.max(1,math.ceil(#sends/perPage))
 popup.page=clamp(popup.page,0,pages-1)
 local rows=math.max(1,math.ceil(math.min(perPage,#sends)/2))
 local baseH=70+rows*82+(pages>1 and 34 or 0)
 zoom=math.min(dpi,(gfx.w-24)/500,(gfx.h-24)/baseH)
 local pw,ph=500*zoom,baseH*zoom
 local px=clamp(popup.x-pw/2,12,math.max(12,gfx.w-pw-12))
 local py=clamp(popup.y-ph,12,math.max(12,gfx.h-ph-12))
 -- Modal hit list prevents clicks reaching knobs behind the popup.
 hits={};hover=nil
 hit({key='dismissSends',kind='button',navigation=true,label='Close Sends',click=function()finish_drag();popup=nil end},0,0,gfx.w,gfx.h)
 hit({key='sendsPanel',kind='button',navigation=true,label='Sends',click=function()end},px,py,pw,ph)
 rect(px+5,py+6,pw,ph,{17,20,22});rect(px,py,pw,ph,{44,48,52})
 line(px,py,px+pw,py,{160,165,165})
 text(E.name(popup.track)..' — Sends',px+12*zoom,py+14*zoom,pw-100*zoom,16*zoom)
 button('Close',px+pw-76*zoom,py+10*zoom,64*zoom,26*zoom,false,function()finish_drag();popup=nil end,'closeSends',false,true)
 if #sends==0 then text('No Sends',px,py+74*zoom,pw,14*zoom,colors.muted) end
 local track=popup.track
 for slot=1,perPage do
  local send=sends[popup.page*perPage+slot]
  if send then
   local col=(slot-1)%2;local row=math.floor((slot-1)/2)
   local xx=px+(12+col*244)*zoom;local yy=py+(58+row*82)*zoom
   local db=E.send_db(track,send)
   text(send.name,xx,yy,232*zoom,18*zoom)
   knob('popupSend'..send.index..send.guid,'Send: '..send.name,xx+38*zoom,yy+43*zoom,22*zoom,send.color,db,-90,12,-90,function(v)E.set_send(track,send,v)end,nil,false)
   local sendKnob=hits[#hits];sendKnob.resetOnClick=true
   text(db<=-90 and '−∞ dB' or string.format('%.1f dB',db),xx+78*zoom,yy+35*zoom,140*zoom,14*zoom)
   hit({key=sendKnob.key..'value',kind='button',navigation=true,label='Edit Send Level',click=function()
    start_edit(db<=-90 and '-inf' or string.format('%.1f',db),'Send Level',function(input)
     local value=input:lower():gsub('%s',''):gsub('db$','')
     local n=(value=='-inf' or value=='-infinity' or value=='−∞') and -90 or tonumber(value)
     if not n then return false end
     single('Set Send Level',function()E.set_send(track,send,clamp(n,-90,12))end);return true
    end)
   end},xx+78*zoom,yy+31*zoom,140*zoom,26*zoom)
  end
 end
 if pages>1 then
  local yy=py+ph-34*zoom
  button('Previous',px+12*zoom,yy,90*zoom,25*zoom,false,function()finish_drag();popup.page=math.max(0,popup.page-1)end,'prevSends',false,true)
  text((popup.page+1)..' / '..pages,px+110*zoom,yy+4*zoom,pw-220*zoom,12*zoom)
  button('Next',px+pw-102*zoom,yy,90*zoom,25*zoom,false,function()finish_drag();popup.page=math.min(pages-1,popup.page+1)end,'nextSends',false,true)
 end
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
local function start_mode(target,track)
 if modeJob or bulkJob then return end
 if R.GetPlayStateEx(project)&5~=0 then R.MB('Stop playback before switching Console modes.','Console Mode',0);return end
 finish_drag();popup=nil;editor=nil
 modeJob=E.mode_begin(target,project,track)
end
local function process_mode()
 if not modeJob then return end
 if modeJob.project~=project then cancel_mode();return end
 if R.GetPlayStateEx(project)&5~=0 then return end
 local job=modeJob
 R.Undo_BeginBlock2(job.project)
 local ok,done=xpcall(function()
  local finished=E.mode_step(job)
  if finished then E.mode_finish(job)end
  return finished
 end,debug.traceback)
 R.Undo_EndBlock2(job.project,'Switch Console Mode ('..math.min(job.index-1,#job.tracks)..'/'..#job.tracks..')',-1)
 if not ok then cancel_mode();R.MB(done,'Console Mode',0)
 elseif done then
  modeJob=nil;scrollX=0;previousSelection={}
  routeNotice='';routeNoticeUntil=0
 end
end
local function context_menu()
 gfx.x=gfx.mouse_x;gfx.y=gfx.mouse_y
 local choice=gfx.showmenu(((gfx.dock(-1)&1)==1 and 'Undock' or 'Dock')..'|Zoom In|Zoom Out|Reset Zoom|Open Track Routing|Convert Sub-Master Tracks|Set Recommended Processing Quality')

 if choice==1 then local d=gfx.dock(-1);gfx.dock((d&1)==1 and 0 or 1)
 elseif choice==2 then zoomFactor=math.min(1.5,zoomFactor+.1);zoom=zoomFactor*dpi
 elseif choice==3 then zoomFactor=math.max(.7,zoomFactor-.1);zoom=zoomFactor*dpi
 elseif choice==4 then zoomFactor=1;zoom=dpi
 elseif choice==5 then R.Main_OnCommand(40293,0)
 elseif choice==6 then single('Convert Sub-Master Tracks',function()local n=E.convert_project();routeNotice=n..' Sub-Master Tracks Converted';routeNoticeUntil=R.time_precise()+3 end)
 elseif choice==7 then local n=E.upgrade_quality(true);routeNotice=n..' Effects Updated';routeNoticeUntil=R.time_precise()+3
 end
end
local function toggle_window()
 if not mixerWindow then return end
 maximized=not maximized
 R.JS_Window_Show(mixerWindow,maximized and 'SHOWMAXIMIZED' or 'RESTORE')
end
local function draw_header()
 -- Keep the texture visible through the compact custom title area.
 gfx.blit(1,1,0,0,0,gfx.w,headerH,0,0,gfx.w,headerH)
 line(0,headerH-1,gfx.w,headerH-1,{16,19,21})
 if mixerWindow then hit({key='windowHeader',kind='windowHeader'},0,0,gfx.w-108*dpi,headerH)end
 -- Model selection lives in the custom window bar, without taking strip space.
 -- Register after the drag area so button clicks cannot start a window drag.
 local models={{'4000',52},{'80',42},{'610',42},{'API',52},{'A-Range',76},{'ISA',42}}
 local scale=math.min(dpi,math.max(1,gfx.w-108*dpi-12*dpi)/326)
 local bx=6*dpi
 for _,entry in ipairs(models) do
  local target=entry[1];local bw=entry[2]*scale
  local selected=E.mode(project)==target
  rect(bx,3*dpi,bw,headerH-6*dpi,selected and {121,151,167} or {64,71,76})
  line(bx,3*dpi,bx+bw,3*dpi,selected and {190,218,228} or {105,114,119})
  text(E.mode_label(target),bx,5*dpi,bw,math.min(14*dpi,18*scale),selected and {20,27,31} or colors.ink)
  hit({key='modelSelect:'..target,kind='button',navigation=true,label=E.mode_label(target),
   click=function()start_mode(target)end},bx,3*dpi,bw,headerH-6*dpi)
  bx=bx+bw+4*scale
 end
 local labels={'−','□','X'}
 local actions={function()if mixerWindow then R.JS_Window_Show(mixerWindow,'SHOWMINIMIZED')end end,toggle_window,function()finish_drag();cancel_mode();cancel_bulk();R.SetExtState(section,'close','1',false)end}
 for i=mixerWindow and 1 or 3,3 do
  local xx=gfx.w-(4-i)*36*dpi
  text(labels[i],xx,2*dpi,36*dpi,18*dpi,colors.muted)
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
 local title=R.GetPlayStateEx(bulkJob.project)&5~=0 and 'Paused — Stop Playback To Continue' or string.format('Updating Processing: %d / %d Tracks',bulkJob.completed,#bulkJob.targets)
 text(title,x+12*dpi,y+12*dpi,w-24*dpi,17*dpi)
 button('Cancel',x+w/2-45*dpi,y+43*dpi,90*dpi,28*dpi,false,cancel_bulk,'cancelBulk',false,true)
end
local function track_context_menu(t)
 if not R.IsTrackSelected(t) then R.SetOnlyTrackSelected(t);selectionAnchor=t end
 local master=t==R.GetMasterTrack(0)
 local x,y=gfx.clienttoscreen(gfx.mouse_x,gfx.mouse_y)
 local result
 if R.Console_ShowTrackMenu then
  result=Native.track_menu(t,x,y,not master and E.is_bus(t))
 else
  local entries={'Track menu...'}
  if not master then entries[#entries+1]=(E.is_bus(t) and '!' or '')..'Bus' end
  entries[#entries+1]='>Mode'
  local active=E.track_mode(t)
  for _,mode in ipairs(E.mode_order)do
   entries[#entries+1]=(mode==active and '!' or '')..E.mode_label(mode)
  end
  gfx.x,gfx.y=gfx.mouse_x,gfx.mouse_y
  local choice=gfx.showmenu(table.concat(entries,'|'))
  if choice==0 then return end
  if choice==1 then
   R.SetCursorContext(0,nil)
   R.ShowPopupMenu('track_panel',math.floor(x),math.floor(y),R.GetMainHwnd(),t,0,0)
   return
  end
  result=master and choice or choice-1
 end
 if result==1 and not master and E.valid(t) then
  single('Toggle Bus Mode',function()E.toggle_bus(t)end)
 elseif type(result)=='number' and E.mode_order[result-1] and E.valid(t) then
  start_mode(E.mode_order[result-1],t)
 end
end
-- Keep a multi-selection intact until we know whether this is a click or a move.
local function press_track(t)
 if (gfx.mouse_cap&12)~=0 or t==R.GetMasterTrack(0) or E.is_sub(t) then select_track(t);return end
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
 local index=Native.drop_index(target,after,d.selected,E.is_sub)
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
  -- Up and right add; down and left subtract, even when the gesture turns.
  -- Summing the axes is continuous through diagonal movement and detents.
  local knobMotion=dx+dy
  local delta=h.horizontal and dx/h.travel or h.kind=='scrollX' and dx/h.travel or h.kind=='scrollY' and -dy/h.travel or h.kind=='fader' and dy/h.travel or knobMotion/((h.dragSteps and math.max(32,math.min(440,h.dragSteps*16)) or 440)*zoom)
  -- Reversed dial artwork must not reverse the numeric drag direction.
  if h.reverse and h.kind~='knob' then delta=-delta end
  if (cap&8)==8 then delta=delta*.15 end
  if math.abs(dx)+math.abs(dy)>3*zoom then drag.moved=true end
  if (not h.resetOnClick and math.abs(dx)+math.abs(dy)>1) or drag.moved then
   if h.kind=='fader' then drag.pendingReset=false;drag.moved=true end
   drag.fraction=clamp((h.toFraction and h.toFraction(drag.startValue) or normalize(drag.startValue,h.lo,h.hi,h.log))+delta,0,1)
   h.set(h.fromFraction and h.fromFraction(drag.fraction) or denormalize(drag.fraction,h.lo,h.hi,h.log))
  end
 elseif drag then
  if drag.pendingReset and not drag.moved then drag.item.set(0);lastKey='';lastClick=0
  elseif drag.moved then lastKey='';lastClick=0 end
  if drag.item.resetOnClick and not drag.moved then drag.item.set(drag.item.default) end
  finish_drag()
 end
end
local function interact()
 local cap=gfx.mouse_cap;local down=(cap&1)==1;local was=(previousCap&1)==1
 hover=nil
 for i=#hits,1,-1 do local h=hits[i];if gfx.mouse_x>=h.x and gfx.mouse_x<h.x+h.w and gfx.mouse_y>=h.y and gfx.mouse_y<h.y+h.h then hover=h;break end end
 if down and not was and not hover and not editor and not popup then
  for _,ch in ipairs(channels) do
   if gfx.mouse_y>=headerH and gfx.mouse_x>=ch.x and gfx.mouse_x<ch.x+ch.w then press_track(ch.track);break end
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
  elseif h.kind=='routing' then routeDrag={track=h.track,x=gfx.mouse_x,y=gfx.mouse_y,moved=false}
  elseif h.kind=='button' then
   local now=R.time_precise()
   if h.doubleClick and (cap&12)==0 and lastKey==h.key and now-lastClick<.5 then
    h.doubleClick();lastKey='';lastClick=0
   else
    if h.selectTrack then press_track(h.selectTrack) elseif h.navigation then h.click() else single(h.label,h.click) end
    lastKey=h.key;lastClick=now
   end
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
   if h.kind=='fader' then
    -- Always allow the second press to drag; reset only on a stationary release.
    begin_undo(h.label)
    drag={item=h,label=h.label,startY=gfx.mouse_y,startX=gfx.mouse_x,startValue=h.value,
     pendingReset=h.key==lastKey and now-lastClick<.5}
   elseif not h.resetOnClick and h.key==lastKey and now-lastClick<.5 then
    if h.eqReset then single('Reset '..h.label,function()h.set(h.default)end)
    elseif h.resetOnDoubleClick then single('Center Track Pan',function()h.set(0)end)
    else edit_control(h) end
   else begin_undo(h.label);drag={item=h,label=h.label,startY=gfx.mouse_y,startX=gfx.mouse_x,startValue=h.value} end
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
  if gfx.mouse_y>=0 and gfx.mouse_y<gfx.h-12 then
   for _,channel in ipairs(channels) do if gfx.mouse_x>=channel.x and gfx.mouse_x<channel.x+channel.w then target=channel;break end end
  end
  if down and rd.moved then
   local ok,message=false,'Drop On A Channel'
   if target then ok,message=E.route_check(rd.track,target.track) end
   local tint=ok and {91,210,130} or {220,141,90}
   line(rd.x,rd.y,gfx.mouse_x,gfx.mouse_y,tint)
   if target then color(tint);gfx.rect(target.x,2,target.w,gfx.h-16,0) end
   rect(gfx.mouse_x-120*zoom,math.max(0,gfx.mouse_y-30*zoom),240*zoom,24*zoom,{20,24,27})
   text(message,gfx.mouse_x-116*zoom,math.max(0,gfx.mouse_y-26*zoom),232*zoom,11*zoom,tint)
  elseif not down then
   routeDrag=nil
   if not rd.moved then E.open_routing(rd.track)
   elseif target then
    local ok,message=E.route_check(rd.track,target.track)
    if ok then single('Create Mixer Send',function()ok,message=E.create_route(rd.track,target.track)end) end
    routeNotice=message;routeNoticeUntil=R.time_precise()+2.5
   end
  end
 end
 if (cap&2)==2 and (previousCap&2)==0 then
  if hover and hover.soloTrack and not popup and not modeJob and not bulkJob then
   local t=hover.soloTrack
   gfx.x=gfx.mouse_x;gfx.y=gfx.mouse_y
   if gfx.showmenu((hover.defeated and '!' or '')..'Solo Defeated')==1 then
    single('Toggle Solo Defeat',function()E.control_button(t,'soloDefeat')end)
   end
  elseif hover and hover.pluginsTrack and not popup and not modeJob and not bulkJob then
   local t=hover.pluginsTrack
   local enable=not E.plugins_enabled(t)
   local title=enable and 'Enable All Plugins' or 'Disable All Plugins'
   gfx.x=gfx.mouse_x;gfx.y=gfx.mouse_y
   if gfx.showmenu(title)==1 then single(title,function()E.set_plugins_enabled(t,enable)end)end
  elseif hover and (hover.kind=='knob' or hover.kind=='fader') then
   edit_control(hover)
  elseif not popup and not modeJob and not bulkJob then
   local track
   if gfx.mouse_y>=headerH then
    for _,ch in ipairs(channels)do
     if gfx.mouse_x>=ch.x and gfx.mouse_x<ch.x+ch.w then track=ch.track;break end
    end
   end
   if track then track_context_menu(track)
   elseif not hover or hover.kind=='windowHeader' then context_menu() end
  end
 end
 local wheelStep=(cap&8)~=0 and viewW*.9 or (170*zoom-2)*2
 if gfx.mouse_wheel~=0 then
  if (cap&4)==4 and hover and (hover.kind=='knob' or hover.kind=='fader') then
   local h=hover;single(h.label,function()h.set(denormalize(clamp(normalize(h.value,h.lo,h.hi,h.log)+gfx.mouse_wheel/120*.004,0,1),h.lo,h.hi,h.log))end)
  elseif not popup then
   scrollX=scrollX-gfx.mouse_wheel/120*wheelStep
  end
  gfx.mouse_wheel=0
 end
 if gfx.mouse_hwheel~=0 then if not popup then scrollX=scrollX-gfx.mouse_hwheel/120*wheelStep end;gfx.mouse_hwheel=0 end
 previousCap=cap
end
local render80=dofile(dir..'ui80.lua')({R=R,E=E,utility_icon=utility_icon,text=text,gradient=gradient,hit=hit,meter=draw_meter,analog=analog_loudness,draw_name=draw_name,
 edit=start_edit,edit_volume=edit_volume,edit_pan=edit_pan,
 change=function(t,key,value)single('Set '..key,function()E.control_gesture(t,key)(value)end)end,
 close=function()finish_drag();cancel_mode();cancel_bulk();R.SetExtState(section,'close','1',false)end,
 sends=function(t)popup={track=t,guid=R.GetTrackGUID(t),page=0,x=gfx.mouse_x,y=gfx.mouse_y}end})
local classics=dofile(dir..'classic_ui.lua')({setfont=setfont,R=R,E=E,utility_icon=utility_icon,held=function(key)return (gfx.mouse_cap&1)~=0 and ((routeDrag and routeDrag.track and key:lower()==(R.GetTrackGUID(routeDrag.track)..'routing'):lower()) or lastKey==key)end,drag_fraction=function(key)return drag and drag.item.key==key and drag.fraction end,text=text,hit=hit,select=select_track,folder_icon=folder_icon,input_selector=input_selector,rename=edit_track_name,
 edit=start_edit,edit_volume=edit_volume,edit_pan=edit_pan,
 change=function(t,key,v)single('Set Value',function()E.control_gesture(t,key)(v)end)end,
 sends=function(t)popup={track=t,guid=R.GetTrackGUID(t),page=0,x=gfx.mouse_x,y=gfx.mouse_y}end},dir)
local function frame()
 if R.GetExtState(section,'close')=='1' then cancel_mode();gfx.quit();return end
 R.SetExtState(section,'heartbeat',tostring(R.time_precise()),false)
 local current=R.EnumProjects(-1,'')
 if current~=project then cancel_mode();cancel_bulk();E.meter_reset();finish_drag();project=current;centerOnRelease=nil;scrollX=0;scrollY=0;popup=nil;editor=nil;selectionAnchor=nil;previousSelection={};nativeSelection={};requestedTrack=nil end
 if bulkJob or modeJob then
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
 E.sync_classic_tracks(project)
 -- External selections must reveal channels hidden by Console's folder collapse.
 local focus
 nativeSelection,focus=Native.follow_selection(nativeSelection,requestedTrack,section)
 if focus and not requestedTrack then selectionAnchor=focus end
 requestedTrack=nil
 local tracks,master=E.tracks(collapsed)
 local pinned,ordinary={},{}
 for _,t in ipairs(tracks)do
  if E.is_sub(t) then table.insert(pinned,1,t)else ordinary[#ordinary+1]=t end
 end
 tracks=ordinary
 -- Fit the entire strip every frame, including every send. Remaining height
 -- becomes fader travel; resizing never introduces a vertical scrollbar.
 local monitorDpi=math.max(1,gfx.ext_retina or 1)
 if monitorDpi~=dpi then
  finish_drag();zoomFactor=1;dpi=monitorDpi
 end
 if drag then update_drag()end
 E.begin_frame()
 headerH=27*dpi
 local fixedHeight=46+176/346*1190+8+40+43+27+62+45
 local available=math.max(100,gfx.h-24-headerH)
 -- Preserve the previous eight-send layout scale; give its freed space to throw.
 local hasSub=#pinned>0;for _,t in ipairs(tracks) do if E.is_bus(t) then hasSub=true;break end end
 zoom=math.min(zoomFactor*dpi,available/math.max(fixedHeight+152+180,hasSub and (46+176/346*1190+275+344) or 0))
 faderTravel=math.max(1,available-fixedHeight*zoom)
 -- Each strip retains its own family dimensions in a mixed-mode console.
 local baseZoom=zoom
 local layouts={}
 local function strip_layout(t)
  local mode=E.track_mode(t,project)
  local panel=E.classics[mode] and classics.layout(mode)
  local z=panel and math.max(1,gfx.h-headerH-16)/panel.h*math.min(1,zoomFactor)
   or mode=='80' and math.min(zoomFactor*dpi,(gfx.h-16-headerH)/940) or baseZoom
  local units=panel and panel.w or mode=='80' and (E.is_bus(t) or t==master) and 190 or mode=='80' and 140 or 170
  local d={mode=mode,panel=panel,z=z,w=units*z-(mode=='4000' and 2 or 0)}
  layouts[t]=d;return d
 end
 for _,t in ipairs(tracks)do strip_layout(t)end
 local bankW=0;for _,t in ipairs(pinned)do bankW=bankW+strip_layout(t).w end
 local masterW=strip_layout(master).w
 local reserve=math.max(170*baseZoom,1)
 local shrink=math.min(1,gfx.w/math.max(1,bankW+masterW+reserve+4*baseZoom))
 for _,d in pairs(layouts)do d.z=d.z*shrink;d.w=d.w*shrink end
 bankW=bankW*shrink;masterW=masterW*shrink;zoom=baseZoom*shrink
 local frameZoom=zoom
 local widths,positions={},{};contentW=0
 for i,t in ipairs(tracks)do positions[i]=contentW;widths[i]=layouts[t].w;contentW=contentW+widths[i]end
 local function draw_channel(t,x,w,isMaster,previous,nextTrack)
  local d=layouts[t];zoom=d.z;faderTravel=math.max(1,available-fixedHeight*zoom)
  controlTrack=t
  if d.panel or d.mode=='80' then
   channels[#channels+1]={track=t,x=x,w=math.min(w,hitLimit-x),mode=d.mode,z=zoom,panel=d.panel}
  end
  local height
  if d.panel then
   if isMaster then height=classics.master(d.mode,t,x,headerH,zoom)
   else height=classics.draw(d.mode,t,x,headerH,zoom,previous,nextTrack)end
  elseif d.mode=='80' then height=render80(t,x,headerH,w-2*zoom,zoom,isMaster,gfx.h-16-headerH)
  else height=draw_strip(t,x,w,isMaster)end
  zoom=frameZoom;faderTravel=math.max(1,available-fixedHeight*zoom)
  return height
 end
 local masterX=gfx.w-masterW
 viewW=math.max(0,masterX-bankW-2*zoom)
 -- Follow native/control-surface selections without fighting manual scrolling.
 local selectedNow,follow={},nil
 local target=focus or centerOnRelease
 centerOnRelease=nil
 for i,t in ipairs(tracks) do
  if R.IsTrackSelected(t) then
   local guid=R.GetTrackGUID(t);selectedNow[guid]=true
   if t==target or (not target and not previousSelection[guid]) then follow=i end
  end
 end
 previousSelection=selectedNow
 -- Keep the drop targets still until a name-strip click becomes a
 -- selection or a reorder. The master and pinned bank are outside viewW.
 if follow and not trackDrag then
  scrollX=2*zoom+positions[follow]+(widths[follow]-viewW)/2
 end
 scrollX=clamp(scrollX,0,math.max(0,contentW-viewW));scrollY=0
 hits={};channels={};background();hitLimit=viewW
 for i,t in ipairs(tracks)do
  local x=2*zoom+positions[i]-scrollX;local ww=widths[i]
  if x+ww>=0 and x<viewW then
   contentH=draw_channel(t,x,ww,false,tracks[i-1],tracks[i+1])
  end
 end
 local emptyStart=math.max(0,contentW-scrollX)
 if emptyStart<viewW then rect(emptyStart,headerH,viewW-emptyStart,gfx.h-headerH,{10,12,14}) end
 -- Erase any partial channel drawing at the fixed master boundary.
 gfx.blit(1,1,0,viewW,0,gfx.w-viewW,gfx.h,viewW,0,gfx.w-viewW,gfx.h)
 hitLimit=gfx.w
 local bx=viewW+2*zoom
 for i,t in ipairs(pinned)do
  local ww=layouts[t].w
  draw_channel(t,bx,ww,false,pinned[i-1],pinned[i+1])
  bx=bx+ww
 end
 contentH=draw_channel(master,masterX,masterW,true)
 controlTrack=nil
 if contentW>viewW then
  local thumbW=math.min(viewW,math.max(28*dpi,viewW/contentW*viewW))
  local travel=math.max(1,viewW-thumbW);local thumbX=scrollX/(contentW-viewW)*travel
  hits[#hits+1]={kind='scrollX',key='scrollX',x=0,y=gfx.h-16,w=viewW,h=16,value=scrollX,lo=0,hi=contentW-viewW,travel=travel,thumbX=thumbX,thumbW=thumbW,default=0,set=function(v)scrollX=v end}
  rect(0,gfx.h-13,viewW,13,{28,31,33});rect(thumbX,gfx.h-12,thumbW,11,{115,121,123})
 end
 draw_header()
 for _,ch in ipairs(channels)do if ch.mode=='610' then
  local z=ch.z;local left=math.max(0,ch.x+2*z);local right=math.min(gfx.w,ch.x+ch.w-2*z)
  if right>left then rect(left,headerH+2*z,right-left,3*z,E.color(ch.track))end
 end end
 -- A clear strip outline follows REAPER selection in both Console modes.
 for _,ch in ipairs(channels) do
  if R.IsTrackSelected(ch.track) then
   local outlineH=ch.mode=='610' and (ch.panel.h-26)*ch.z-2 or gfx.h-headerH-3
   color({169,208,225});gfx.rect(ch.x+1,headerH+1,math.max(0,ch.w-2),outlineH,0)
  end
 end
 draw_sends_popup()
 draw_bulk_progress()
 E.end_frame() -- Never reuse display lookups across edits or external changes.
 interact()
 if not trackDrag and hover and (hover.eqHelp or hover.tooltip) and not editor and not popup then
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
 gfx.update()
 local key=gfx.getchar()
 local ctrlM=(gfx.mouse_cap&4)==4 and (key==13 or key==77 or key==109)
 if key==27 and bulkJob then cancel_bulk();key=0 end
 if editor and key>=0 and not ctrlM then editor_key(key);key=0 end
 if key==27 and (routeDrag or trackDrag) then trackDrag=nil;routeDrag=nil;previousCap=gfx.mouse_cap;key=0 end
 if key==27 and popup then finish_drag();popup=nil;key=0 end
 if key==27 then finish_drag();key=0 end
 if key>=0 and not ctrlM then
  if bulkJob then if key==32 then R.Main_OnCommand(40044,0)end;key=0;process_bulk()end
  if not popup and key>0 and Native.key(key,gfx.mouse_cap) then key=0 end
  if key==32 then R.Main_OnCommand(40044,0) end
  if not popup and key==1919379572 then scrollX=scrollX+170*zoom end
  if not popup and key==1818584692 then scrollX=scrollX-170*zoom end
  if not popup and key==1885828464 then scrollX=scrollX-viewW*.9 end -- Page Up
  if not popup and key==1885824110 then scrollX=scrollX+viewW*.9 end -- Page Down
  if not popup and key==1752132965 then scrollX=0 end -- Home
  if not popup and key==6647396 then scrollX=math.max(0,contentW-viewW) end -- End
  R.defer(function()local ok,err=xpcall(frame,debug.traceback);if not ok then finish_drag();R.MB(err,'Console',0);gfx.quit() end end)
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
