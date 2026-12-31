-- Custom Sub-Masters use two standard-width columns with a shared output.
return function(A,dir)
 dir=dir or debug.getinfo(1,'S').source:sub(2):match('^(.*[/\\])')
 local skin=dofile(dir..'custom_skin.lua')(A,dir)
 skin.studio=dofile(dir..'studio_modules.lua')
 skin.returns=dofile(dir..'return_panel.lua')
 skin.clickRange=dofile(dir..'click_range.lua')
 skin.effect=dofile(dir..'effect_panel.lua')
 skin.mastering=dofile(dir..'mastering_ui.lua')
 skin.dynamic901=dofile(dir..'dynamic901.lua')
 local curve=dofile(dir..'bus_curve.lua')
 local custom=dofile(dir..'custom_ui.lua')
--@windows
 local tapeUI=dofile(dir..'tape_ui.lua')(dir,A.R,A.E.nativeFX)
--@endwindows
 local R,E=A.R,A.E
 local function showMatrix()
  if R.GetToggleCommandState(40251)~=1 then R.Main_OnCommand(40251,0) end
  if not (R.JS_Window_Find and R.DockIsChildOfDock and R.JS_Window_OnCommand
    and R.JS_Window_GetRect and R.JS_Window_Move and R.JS_Window_SetForeground) then return end
  local title=R.LocalizeString and R.LocalizeString('Routing Matrix','DLG_182') or 'Routing Matrix'
  local attempts,undocking=0,false
  local function place()
   attempts=attempts+1
   local window=R.JS_Window_Find(title,true)
   if window and R.DockIsChildOfDock(window)<0 then
    local ok,l,t,r,b=R.JS_Window_GetRect(window)
    if ok then
     local x,y=gfx.clienttoscreen(gfx.w/2,gfx.h/2)
     local w,h=math.abs(r-l),math.abs(b-t)
     if R.JS_Window_Resize and (w>gfx.w or h>gfx.h) then
      w,h=math.min(w,gfx.w),math.min(h,gfx.h)
      R.JS_Window_Resize(window,w,h)
     end
     R.JS_Window_Move(window,math.floor(x-w/2),math.floor(y-h/2))
    end
    R.JS_Window_SetForeground(window)
    return
   end
   if window and not undocking then
    -- Send the Dock toggle to the matrix alone. Its handle can change.
    undocking=true
    R.JS_Window_OnCommand(window,40269)
   end
   if attempts<8 then R.defer(place) end
  end
  R.defer(place)
 end
--@windows
 E.maintainTape=tapeUI.maintain
 E.tapeWidth=tapeUI.width
 -- One project-wide display choice, independent of track FX and bypass.
 local viewKey='P_EXT:EhrinStageMixer.globalTapeView'
 function E.tapeView()
  local _,v=R.GetSetMediaTrackInfo_String(R.GetMasterTrack(0),viewKey,'',false)
  return v=='1'
 end
 function E.channelSection(t,u,v,shortcut)
  if not E.tapeView() then return E.custom_section(t,u,v,shortcut)end
 end
 local function changeView()
  local active=E.tapeView()
  R.GetSetMediaTrackInfo_String(R.GetMasterTrack(0),viewKey,active and '' or '1',true)
  if A.switchView then A.switchView()end
 end
 E.toggleTape=changeView
 -- Match the global In key. Independent and excluded tracks never drive it.
 function E.masterTapeIn(master)
  return tapeUI.configured() and tapeUI.controller(master).enabled or false
 end
 function E.tapeSpan(t,master)
  if master then return 566+tapeUI.vintage.leftTrim end
  local width=tapeUI.width(t)
  return width~=tapeUI.excludedWidth and 200 or width
 end
--@endwindows
--@portable  function E.channelSection(t,u,v,shortcut)return E.custom_section(t,u,v,shortcut)end
 local ink=skin.ink
 local separator={96,99,101}
 local charcoal={41,43,45}
 local amber={255,191,82}
 -- Share the source thresholds and positions between the panel and live lamps.
 skin.compactorColors={{118,226,196},{255,186,112},{238,141,129}}
 skin.grSteps={}
 local function meterScale(name,levels,start,pitch)
  local steps={}
  for i,db in ipairs(levels)do steps[i]={db=db,x=start+(i-1)*pitch}end
  skin.grSteps[name]=steps
 end
 meterScale('Stressor',{1,2,3,4,5,6,7,8,9,10,12,14,17,20,23,26},149,-9)
 meterScale('130',{1,2,3,4,6,10,15,20},34,16.5)
 meterScale('4000',{3,6,10,14,20},46,24)
 -- Unlit glass, lit rim, core and reflection.
 local greenLamp={{24,60,35},{30,164,56},{93,255,95},{212,255,203}}
 local yellowLamp={{77,60,19},{224,145,9},{255,224,46},{255,253,177}}
 local redLamp={{78,26,25},{186,27,17},{255,57,33},{255,196,151}}
 local amberLamp={{85,67,50},{215,123,24},{247,165,56},{255,230,163}}
 local glint={122,117,110}
 -- Separate sprite slots for the three states retain Console's shared icon artwork.
 local litInk=skin.litInk
 local autoInk={83,243,122,cacheBase=740}
 local redInk={255,80,67,cacheBase=715}
 local ratioInk={
  ['1:1']=redInk,['2:1']=autoInk,['3:1']=autoInk,['4:1']=autoInk,
  ['6:1']=litInk,['10:1']={255,145,35},['20:1']=redInk,Nuke={65,236,255}
 }
 local black={9,9,10}
 local function clamp(v)return math.max(0,math.min(1,v))end
 local function db(v)return ('%+.1f'):format(v)end
 local function color(c)gfx.set(c[1]/255,c[2]/255,c[3]/255,1)end
 local function fraction(v)return clamp((v+90)/102)^2 end
 local function fromFraction(f)return 102*math.sqrt(f)-90 end
 local function ticks(v)return math.floor(v+.5)end
 -- One transparent image per knob style. Draw only the moving pointer
 -- and readout per control. Slots 752-759 are separate from the icon atlases.
 local faces={}
 local meterImages={}
 local function cap(r,lightCap,white)
  local slot=white and 752 or lightCap and 759 or 740+r
  if faces[slot] then return faces[slot]end
  local scale=3
  local mid=(r+8)*scale
  local dest=gfx.dest
  gfx.setimgdim(slot,-1,-1);gfx.setimgdim(slot,mid*2,mid*2)
  gfx.dest=slot;gfx.mode=0
  for k=0,12 do
   local a=(k/12-.5)*4.62
   local dx,dy=math.sin(a)*scale,-math.cos(a)*scale
   local outer=r+(k%3==0 and 6 or 4)
   color(ink)
   for j=-1,1 do
    local x,y=mid+j*dy/scale,mid-j*dx/scale
    gfx.line(x+dx*(r+2),y+dy*(r+2),x+dx*outer,y+dy*outer,1)
   end
  end
  local function layer(offset,radius,c)
   color(c);gfx.circle(mid,mid+offset*scale,radius*scale,1,1)
  end
  if lightCap then
   layer(.6,r+.7,{146,143,133})
   layer(-.5,r,white and {230,230,230} or ink)
   layer(0,r-1,{153,156,158})
   layer(-.5,r-1.6,white and {255,255,255} or ink)
   layer(0,r*.55,{34,34,38})
   layer(0,r*.44,{143,146,148})
   layer(.5,r*.40,white and {255,255,255} or ink)
   for k=0,20 do
    local a=(k/20-.5)*4.62
    local dx,dy=math.sin(a)*scale,-math.cos(a)*scale
    local inner=r-(k%2==0 and 3.6 or 2.4)
    color(charcoal)
    for j=-1,1 do
     local x,y=mid+j*dy/scale,mid-j*dx/scale
     gfx.line(x+dx*inner,y+dy*inner,x+dx*(r-1),y+dy*(r-1),1)
    end
   end
  else
   layer(0,r,{156,151,142})
   layer(.8,r-.8,{19,19,20});layer(-1,r-2,{91,88,84})
   layer(0,r-3,{42,42,43});layer(-1,r-4,{57,56,55})
  end
  gfx.dest=dest
  faces[slot]={slot=slot,size=mid*2}
  return faces[slot]
 end
  local function pointer(x,y,z,cx,cy,start,r,angle,col)
   local dx,dy=math.sin(angle),-math.cos(angle)
   local a,b=x+(cx+dx*start)*z,y+(cy+dy*start)*z
   local c,d=x+(cx+dx*r)*z,y+(cy+dy*r)*z
   local u,offset=dy*1.45*z,dx*1.45*z
   color(col)
   gfx.triangle(a-u,b+offset,a+u,b-offset,c+u,d-offset,c-u,d+offset)
  end
 local function keyFace(rect,grad,a,b,w,h)
   rect(a,b,w,h,black)
   grad(a+1.5,b+1.5,w-3,h-3,{58,58,59},{20,20,21})
   rect(a+2,b+2,w-4,1,{100,100,101})
 end
 if A.art then
  A.art.customInk=ink
  A.art.customLitInk=litInk
  A.art.effectParser=skin.parser
  function A.art.customKey(key,label,x,y,z,on,disabled,defeat)
   local left,top=math.floor(x+.5),math.floor(y+.5)
   local right,bottom=math.floor(x+56*z+.5),math.floor(y+28*z+.5)
   local function fill(a,b,w,h,c)
    local l,t=math.floor(x+a*z+.5),math.floor(y+b*z+.5)
    color(c);gfx.rect(l,t,math.floor(x+(a+w)*z+.5)-l,math.max(1,math.floor(y+(b+h)*z+.5)-t),1)
   end
   local function gradient(a,b,w,h,c,d)
    local l,t=math.floor(x+a*z+.5),math.floor(y+b*z+.5)
    local height=math.max(1,math.floor(y+(b+h)*z+.5)-t)
    local n=height*255
    gfx.gradrect(l,t,math.floor(x+(a+w)*z+.5)-l,height,c[1]/255,c[2]/255,c[3]/255,1,0,0,0,0,
     (d[1]-c[1])/n,(d[2]-c[2])/n,(d[3]-c[3])/n,0)
   end
   keyFace(fill,gradient,0,0,56,28)
   local cx,cy=(left+right)/2,(top+bottom)/2
   local fg=(defeat or on=='bypass') and redInk or on and (key=='mute' and redInk or litInk) or ink
   if key=='monitor' then A.monitor(cx,cy,18*z,on==2 and autoInk or on==1 and litInk or {150,151,151})
   elseif key=='record' then
    color({13,14,15});gfx.circle(cx,cy,9*z,1,1)
    color(disabled and {93,93,93} or on and {255,63,48} or {154,47,40});gfx.circle(cx,cy,7*z,1,1)
    if on and not disabled then color({255,126,104});gfx.circle(cx-z,cy-2*z,3*z,1,1)end
   elseif key=='pre' or key=='solo' or key=='mute' then
    A.setfont(1,'Segoe UI',math.max(8,math.floor(18*z+.5)),98)
    color(fg);E.center_caption(key=='pre' and 'Pre' or key=='solo' and 'S' or 'M',cx,cy)
   else A.icon(label,cx,cy,math.min(40,18*z),true,fg)end
  end
  A.art.sendCap=cap
  local charcoalTracks={Click=true,Sum=true,Analog=true,Digital=true,Returns=true}
  function A.art.customFader(cx,cy,z,master,bus,effect,t)
   local left,upper=cx-12.5*z,cy-22*z
   if A.art.caps then
    local charcoalInk=not master and charcoalTracks[E.name(t)] and ink
    A.art.caps.fader(master,bus,left,upper,z*.65,25*z,44*z,effect,true,charcoalInk)
   else
    local w,h=gfx.getimgdim(0)
    gfx.mode=0;gfx.a=1;gfx.blit(0,1,0,0,0,w,h,left,upper,25*z,44*z)
   end
  end
  function A.art.customPan(cx,cy,z,balance,pointerColor)
   local d=cap(16,false)
   gfx.mode=0;gfx.a=1
   gfx.blit(d.slot,1,0,0,0,d.size,d.size,cx-24*z,cy-24*z,48*z,48*z)
   pointer(cx,cy,z,0,0,16*.18,16,balance*2.31,pointerColor or ink)
  end
 end
 -- Slots 800–863 hold recently visible track backgrounds. Only UI templates
 -- live here. The parent wraps callbacks and clips hit areas on every frame.
 local offset={gain=0,filters=64,comp=128,eq=192,eqA=256,compB=320,compC=384,tape=448,effect=512}
 local panels,byGuid,clock={},{},0
 local function acquire(guid)
  clock=clock+1
  local existing=byGuid[guid]
  if existing then existing.age=clock;return existing end
  local oldest=1
  for i,entry in ipairs(panels)do
   if entry.age<panels[oldest].age then oldest=i end
  end
  local i=#panels<64 and #panels+1 or oldest
  if panels[i] then byGuid[panels[i].guid]=nil end
  panels[i]={guid=guid,slot=799+i,age=clock}
  byGuid[guid]=panels[i]
  return panels[i]
 end
 return function(t,x,y,z,master,leftEdge,rightEdge,showTape)
  local recording,bank
  local dx,dy=0,0
  local span,sub,bus
--@windows
  if showTape==nil then showTape=E.tapeView()end
  local tape=showTape
  local guid=R.GetTrackGUID(t)
  local tapeState=tape and (master and tapeUI.controller(t) or tapeUI.state(guid,t))
  local excluded=tape and tapeState.excluded
  if tape then span,sub,bus=E.tapeSpan(t,master),false,false
  else span,sub,bus=E.drum_width(t,master) end
--@endwindows
--@portable   local tape,excluded=false,false
--@portable   local guid=R.GetTrackGUID(t)
--@portable   span,sub,bus=E.drum_width(t,master)
  local outputX=sub and 164 or 0
  local center=master and span/2 or outputX+108
  local left,right=ticks(x),ticks(x+span*z)
  if master then x=left end
  local entry=(not master or A.display) and acquire(guid)
  local epoch,now,interactive,urgent,retain,stopped,busy
  if A.display then epoch,now,interactive,urgent,retain,stopped,busy=A.display(t,x,span*z)end
  -- During a gesture untouched silent strips need no new hits. Keep
  -- checking both input peaks and volume so grouped faders and live
  -- inputs wake immediately, even with the transport stopped.
  local l=E.amp_db(R.Track_GetPeakInfo(t,0))
  local r=E.amp_db(R.Track_GetPeakInfo(t,1))
  local silent=l<=-60 and r<=-60
  -- Keep repainting the VU during its return to rest after transport stop.
--@windows
  if tape and not master and not excluded and (tapeState.needle or 0)>0 then silent=false end
--@endwindows
  if A.signal and not silent then A.signal()end
--@windows
  if entry and not master and retain and stopped and busy and silent and entry.silent and entry.state and entry.tape==tape and (not tape or entry.tapeRevision==tapeState.revision)
--@endwindows
--@portable   if entry and not master and retain and stopped and busy and silent and entry.silent and entry.state
     and not interactive and not urgent and not entry.marked and not entry.armed
     and entry.x==x and entry.track==t and entry.epoch==epoch and now<entry.poll+.30
     and not R.IsTrackSelected(t) and entry.volume==E.amp_db(R.GetMediaTrackInfo_Value(t,'D_VOL')) then
   return 1000*z
  end
  local fx=not tape and not entry and not master and E.drum_fx(t) or {models={}}
  local inspect=true
  if entry and not master and not tape then
   -- Only display reads use cached positions. Edits resolve the FX again.
   local changed=not epoch or epoch~=entry.epoch or entry.track~=t
   local count=R.TrackFX_GetCount(t)
   if changed or now>=entry.rescan or count~=entry.count then
    local previous=entry.fx
    entry.fx=E.drum_fx(t)
    -- The curve is checked against a fresh band signature below.
    if previous and entry.fx.busEQ then entry.fx.bands=previous.bands end
    entry.count=count
    entry.epoch,entry.track=epoch,t
    entry.rescan=(now or 0)+1+entry.slot%13*.03
    changed=true
   end
   fx=entry.fx
   -- Spread automation checks over frames. Meters, pan, faders, active
   -- gestures and the initial press always read live values.
   inspect=changed or urgent or (now>=entry.poll and (not busy or now>=entry.poll+.30)
     and (not A.poll or A.poll() or now>=entry.poll+.65))
   if inspect then entry.poll=(now or 0)+.10+entry.slot%5*.012 end
  end
  local function value(k)return R.GetMediaTrackInfo_Value(t,k)end
  local function rect(a,b,w,h,c)
   color(c);gfx.rect(x+a*z,y+b*z,w*z,math.max(1,h*z),1)
  end
  local function grad(a,b,w,h,top,bot)
   local d=h*z*255
   gfx.gradrect(x+a*z,y+b*z,w*z,h*z,top[1]/255,top[2]/255,top[3]/255,1,0,0,0,0,
    (bot[1]-top[1])/d,(bot[2]-top[2])/d,(bot[3]-top[3])/d,0)
  end
  local function line(a,b,c,d,col)
   color(col);gfx.line(x+a*z,y+b*z,x+c*z,y+d*z,1)
  end
  local function disc(a,b,r,col)
   color(col);gfx.circle(x+a*z,y+b*z,r*z,1,1)
  end
  local function lamp(cx,cy,r,palette,on)
   disc(cx,cy,r+.55,black)
   disc(cx,cy,r,on and palette[2] or palette[1])
   if on then disc(cx,cy,r*.77,palette[3])end
   disc(cx-r*.28,cy-r*.36,r*.28,on and palette[4] or glint)
  end
  local function text(str,cx,cy,w,size,c,bold,button)
   str=tostring(str)
   local n=math.max(8,ticks(size*z))
   local face=bold and 'Segoe UI' or 'Segoe UI Semibold'
   local flags=bold and string.byte('b') or 0
   A.setfont(1,face,n,flags)
   -- Keep button strokes heavy. Try the condensed face before reducing height.
   local width=gfx.measurestr(str)
   if bold and width>w*z then
    face='Arial Narrow'
    A.setfont(1,face,n,flags)
    width=gfx.measurestr(str)
   end
   if width>w*z then
    n=math.max(8,math.floor(n*w*z/width))
    A.setfont(1,face,n,flags)
    if not bold and gfx.measurestr(str)>w*z and w<=50 then A.setfont(1,'Arial Narrow',n)end
    while bold and n>6 and gfx.measurestr(str)>w*z do
     n=n-1
     A.setfont(1,face,n,flags)
    end
    while not bold and #str>1 and gfx.measurestr(str)>w*z do str=str:sub(1,(utf8.offset(str,-1) or 2)-1) end
   end
   color(c or ink)
   if button then return E.center_caption(str,x+cx*z,y+cy*z)end
   gfx.x=x+(cx-w/2)*z;gfx.y=y+cy*z-n
   gfx.drawstr(str,5,x+(cx+w/2)*z,y+cy*z+n)
  end
  local function hit(item,a,b,w,h)
   item.track=t;item.key=guid..(bank or "")..item.key
   if recording then
    table.insert(recording.hits,{item,a+dx,b+dy,w,h})
   else
    A.hit(item,x+a*z,y+b*z,w*z,h*z)
   end
  end
  local plate=E.color(t)
  local function linear(v)
   v=v/255
   return v<=.04045 and v/12.92 or ((v+.055)/1.055)^2.4
  end
  local darkInk=tape and .2126*linear(plate[1])+.7152*linear(plate[2])+.0722*linear(plate[3])>=.17
  local function tint(base,amount)
   local out={}
   for i=1,3 do out[i]=base[i]*(1-amount)+plate[i]*amount end
   return out
  end
  local panelTop=tint({47,46,46},.152)
  local panelBottom=tint({25,25,26},.096)
  local edge=tint({92,88,83},.32)
  local function panel(top,bottom,width)
   local span=width or 164
   rect(0,top,span,bottom-top,black)
   grad(0,top+2,span,bottom-top-4,panelTop,panelBottom)
   rect(0,top+2,span,1,edge)
  end
  local recordDisabled=not tape and not master and value('I_RECMODE')==2
  local function button(key,label,a,b,w,h,on,click,caption,nav,shape)
   keyFace(rect,grad,a,b,w,h)
   local fg=(on=='bypass' or key=='solo' and value('B_SOLO_DEFEAT')~=0) and redInk or on and (key=='mute' and redInk or litInk) or ink
   if on and key:match('custom_comp_Stressor5') then fg=ratioInk[label] or litInk end
   if on and key=='record' and not recordDisabled then fg=redInk end
   if on and key=='monitor' and label=='Auto Monitor' then fg=autoInk end
   if shape then
    -- The illuminated shelf rises toward the selected end of the spectrum.
    local cx,cy=a+w/2,b+h/2
    local function curve(u)
     return 4-8/(1+math.exp(shape=='high' and -u or u))
    end
    for i=-8,7 do
     local y1,y2=curve(i),curve(i+1)
     for j=-.5,.5,.5 do line(cx+i,cy+y1+j,cx+i+1,cy+y2+j,fg)end
    end
   elseif caption~='' then
    text(caption or label,a+w/2,b+h/2,w-3,math.min(h-4,master and 18 or 15),fg,true,true)
   end
   if caption=='' and not master then
    local cx,cy=a+w/2,b+h/2
    if key=='monitor' then A.monitor(x+cx*z,y+cy*z,18*z,fg)
    elseif key=='record' then
     disc(cx,cy,9,{13,14,15});disc(cx,cy,7,recordDisabled and {93,93,93} or on and {255,63,48} or {154,47,40})
     if on and not recordDisabled then disc(cx-1,cy-2,3,{255,126,104})end
    elseif key=='solo' or key=='mute' then
     text(key=='solo' and 'S' or 'M',cx,cy,w-4,18,fg,true,true)
    else A.icon(label,x+cx*z,y+cy*z,math.min(40,18*z),true,fg)end
   end
   hit({key=key,label=label,kind=key=='routing' and not master and 'routing' or 'button',tooltip=true,
    navigation=nav,click=click or function()E.control_button(t,key)end},a,b,w,h)
  end
  -- Compare all candidate templates and repaint from one parameter snapshot.
  -- Each unit has a distinct range so the lookup needs no string allocation.
  local samples
  local function sample(unit,p,index)
   if not samples then samples={} end
   local key=offset[unit]+p
   local v=samples[key]
   if v==nil then v=R.TrackFX_GetParam(t,index,p);samples[key]=v end
   return v
  end
  local function read(unit,p,default)
   unit=bank or unit
   local index=fx[unit]
   if not recording then return index and R.TrackFX_GetParam(t,index,p) or default or 0 end
   local key=offset[unit]+p
   local v=recording.values[key]
   if v==nil then
    v=index and sample(unit,p,index) or default or 0
    recording.values[key]=v
    recording.params[#recording.params+1]={unit,p,index,v}
   end
   return v
  end
  local function face(cx,cy,r,lightCap,white)
   local art=cap(r,lightCap,white)
   local half=(r+8)*z
   gfx.a=1;gfx.mode=0
   gfx.blit(art.slot,1,0,0,0,art.size,art.size,x+cx*z-half,y+cy*z-half,2*half,2*half)
  end
  local function dial(unit,p,label,cx,cy,r,lo,hi,default,fmt,log,stops,w,model,kind,sideX)
   local pan=unit=='pan'
   local key=pan and 'pan' or 'custom_'..unit..'_'..p
   local v=pan and value('D_PAN') or read(unit,p,default)
   local f=clamp(log and math.log(math.max(lo,v)/lo)/math.log(hi/lo) or (v-lo)/(hi-lo))
   if model and model.splitter then f=E.split_fraction(v) end
   local stressorReturn=bank=='effect' and model and model.name=='Stressor'
   local lightCap=unit=='comp' or stressorReturn
   -- Full-size returns show the selected value below the cap instead of a ring of labels.
   local detents=stops
   if bank=='effect' then stops=nil end
   local hide=stops or model and unit=='eq' and
    (model.name=='550' or model.name=='610-A' or model.name=='Abbey'
     or model.name=='1073' and kind=='Freq')
   local show=fmt and not hide
   -- Expand selectors into their unused readout row. Keep the top of
   -- the scale and the control caption fixed, even on narrow modules.
   local extra=stops and hide and (w<40 and 2 or w<54 and 3 or 5) or 0
   local markRadius=stops and math.min(r+3,w*.5-6) or r
   local capRadius=stops and math.max(9,markRadius-(#stops==16 and 10 or markRadius>=29 and 9 or 7)) or r
   if extra>0 then
    cy=cy+extra
    -- Leave a gutter for the numbers beside the widest part of the cap.
    capRadius=math.min(capRadius+extra,w*.5-(w<40 and 8.5 or 11))
    markRadius=markRadius+extra
   end
   if model and model.name=='G-Bus' and stops then
    capRadius=14;markRadius=24
   end
   -- UV and BAX reserve space for the detent labels in the panel layout.
   if model and (model.name=='UV' or model.name=='BAX') then capRadius=r end
   if pan and A.art then A.art.customPan(x+cx*z,y+cy*z,z,v)
   elseif not skin.knob(model,p+1,x+cx*z,y+cy*z,capRadius*z,z,f,stops) then
    face(cx,cy,r,lightCap,stressorReturn)
    local angle=(f-.5)*4.62
    pointer(x,y,z,cx,cy,r*(lightCap and .49 or .18),r,angle,lightCap and black or ink)
   end
   w=w or (unit=='comp' and 34 or 2*r+14)
   local marks=stops and {}
   if stops then
    local last=#stops-1
    local selected=math.floor(f*last+.5)
    for i,s in ipairs(stops)do
     local step=i-1
     local angle=skin.angle(model,step/last)
     local dx,dy=math.sin(angle),-math.cos(angle)
     local fg=step==selected and litInk or ink
     local tip=capRadius+2
     line(cx+dx*tip,cy+dy*tip,cx+dx*(tip+1.7),cy+dy*(tip+1.7),fg)
     local lx,ly=dx*markRadius,dy*markRadius
     -- Fan long frequency labels away from the crown, leaving the tick on axis.
     if last<=7 and math.abs(dx)>.05 then
      lx=lx+(dx>0 and 1 or -1)*math.min(3,(1-math.abs(dx))*8)
     end
     if extra>0 then
      local limit=w*.5-(w<40 and 4 or 6)
      lx=math.max(-limit,math.min(limit,lx))
     end
     local width=math.min(w-2*math.abs(lx)-1,last>=10 and 12 or 20)
     if model and model.name=='BAX' then
      -- Leave space beside the cap for the long kHz detents.
      local side=math.min(step,last-step)+1
      lx=(step<4 and -1 or 1)*({21,30,28,12})[side]
      ly=({22,6,-14,-26})[side]
      width=side==2 and 20 or 23
     elseif last==15 then
      -- Spread the text without moving the 2254's 18-degree ticks.
      local side=math.min(step,last-step)+1
      lx=(step<8 and -1 or 1)*({20,29,32,32,29,23,14,5})[side]
      ly=({21,14,5,-4,-13,-21,-27,-29})[side]
      width=side<6 and 14 or 10
     end
     local size=last==15 and 8 or markRadius>=25 and 11 or 9
     text(s,cx+lx,cy+ly,math.max(6,width),size,fg,true)
     marks[i]={cx+lx,cy+ly,math.max(6,math.min(width,#s*size*.65+2)),size}
    end
   end
   local compact=model and model.studio
   if stressorReturn then text(label,cx,cy-r-20,w,18,{245,245,245},true)
   elseif label~='' then text(label,cx,cy-extra-r-(compact and 10 or 13),w,compact and 11 or 13)end
   local gap=unit=='gain' and model and model.name=='Color' and 12 or unit=='tape' and 13 or model and model.name=='550' and 8 or stops and 12 or model and (model.name=='2254' or model.name=='1073') and 12 or 10
   local shown=fmt and fmt(v)
   local silky=sideX and model and model.name=='Silky'
   local valueX,valueY=sideX or cx,silky and cy or sideX and cy+7 or cy+r+gap
   if silky then text(shown,valueX,valueY,w,11,ink,true)
   elseif sideX then
    text(compact and shown or ('%.0f%%'):format(v),valueX,valueY,w,compact and 10 or 11,ink,true)
   elseif show then text(shown,valueX,valueY,w,compact and 11 or unit=='tape' and 12 or 13,ink)end
   if pan or fx[bank or unit] then
    local control={key=key,kind='knob',label=pan and 'Pan' or label~='' and label or kind or unit..' '..p,
     value=v,lo=lo,hi=hi,default=default,log=log,dragSteps=detents and #detents-1 or nil,
     tooltip=model~=nil,help=model and (model.name=='EQP-1A' and 'Pul-Q' or model.name)..' • '..(kind or label)..' • '..shown..
      (detents and ('    '..table.concat(detents,'  ·  ')) or ('    '..fmt(lo)..' … '..fmt(hi))) or nil,
     eqReset=not pan,resetOnDoubleClick=pan,set=function(n)
      if model then E.custom_write(t,model,p+1,n) else E.control_binding(t,key).set(n)end
     end}
    if model then
     control.shown=shown
     if model.splitter then control.toFraction=E.split_fraction;control.fromFraction=E.split_hz end
     control.parse=skin.parser(model,p+1,kind,fmt,v,detents)
    end
    if silky then
     hit(control,cx-r,cy-r,2*r,2*r)
    elseif extra>0 then
     local radius=model.name=='G-Bus' and capRadius+5 or math.min(w/2,r+extra+3)
     hit(control,cx-radius,cy-radius,2*radius,2*radius)
    else
     local hitRadius=unit=='comp' and r+3 or r+5
     local bottom=show and math.min(5,gap-7) or 5
     hit(control,cx-hitRadius,cy-r-5,2*hitRadius,2*r+5+bottom)
    end
    local function readout(id,a,b,width,height)
     hit({key=key..id,kind='value',label=control.label,value=v,shown=control.shown,parse=control.parse,
      lo=lo,hi=hi,set=control.set},a-width/2,b-height/2,width,height)
    end
    if show then readout('Value',valueX,valueY,w,14)
    elseif marks then
     for i,m in ipairs(marks)do readout('Mark'..i,table.unpack(m))end
    end
   end
  end
  local function meter(a,b,w,h,level,segments)
   rect(a-2,b-2,w+4,h+4,black)
   -- Each meter uses a dark and a fully lit column. Reuse those pixels
   -- instead of drawing every LED on every visible track on every frame.
   local slot=sub and 762 or 760
   local mw,mh=ticks(w*z),ticks(h*z)
   local function column(px,py,lit)
    for i=1,segments do
     local f=i/segments
     color(i>lit and {30,35,27} or f>.97 and {247,68,39} or f>.87 and amber or {108,228,58})
     gfx.rect(px,py+ticks(mh*(1-f)),mw,math.max(1,ticks((h/segments-1.5)*z)),1)
    end
   end
   local art=meterImages[slot]
   if not art or art.z~=z or art.w~=mw or art.h~=mh then
    gfx.setimgdim(slot,mw*2,mh)
    local width,height=gfx.getimgdim(slot)
    art={z=z,w=mw,h=mh,ready=width==mw*2 and height==mh}
    meterImages[slot]=art
    if art.ready then
     local dest=gfx.dest
     gfx.dest=slot
     color(black);gfx.rect(0,0,mw*2,mh,1)
     column(0,0,0);column(mw,0,segments)
     gfx.dest=dest
    end
   end
   local px,py=ticks(x+a*z),ticks(y+b*z)
   local lit=math.floor(level*segments)
   if not art.ready then column(px,py,lit);return end
   local cut=ticks(mh*(1-lit/segments))
   if cut>0 then gfx.blit(slot,1,0,0,0,mw,cut,px,py,mw,cut)end
   if cut<mh then gfx.blit(slot,1,0,mw,cut,mw,mh-cut,px,py+cut,mw,mh-cut)end
  end
  local top,travel=644,267
  local momentaryTop,shortTop=16,164
  local function fy(n)return top+travel*(1-fraction(n))end
  local armed=not tape and not master and value('I_RECARM')~=0 and not recordDisabled
  local name=master and 'MASTER' or armed and E.input_name(t) or E.name(t)
  local folder=not master and value('I_FOLDERDEPTH')>0
  local mon,plugins,routing,sendsOpen
  if not tape then
   mon,plugins,routing,sendsOpen=value('I_RECMON'),E.plugin_lamp(t),A.routing(t),A.sendsOpen(t)
  end
  local foldWidth=A.fold and A.fold.active(t) and (excluded and 24 or 38) or 0
  local function nameplate()
   if tape and master then return end
   if not tape then panel(954,999,span)end
   local a=excluded and (folder and 24 or 4) or folder and 34 or 9
   local nw=span-a-foldWidth-(excluded and 4 or armed and 36 or 9)
--@windows
   if tape then
    tapeUI.vintage.letter(name,x+(a+nw/2)*z,y+976*z,nw*z,z,A.setfont)
   else text(name,a+nw/2,977,nw,20,ink)end
--@endwindows
--@portable    text(name,a+nw/2,977,nw,20,ink)
   hit({key='select',kind='button',navigation=true,label='Select Track',click=function()A.select(t)end,
    doubleClick=not master and not armed and function()A.rename(t)end or nil},a,957,nw,40)
  end
  local function masterOutputs()
   if not E.valid(t) or t~=R.GetMasterTrack(0) then return end
   showMatrix()
  end
  if bus and fx.busEQ and (inspect or not fx.bands) then
   fx.bands=curve.read(R,t,fx.busEQ,fx.bands,fx.models.busEQ.editor)
  end
  local effect=not tape and not master and E.is_effect(t)
  local pre=not tape and not master and not sub and E.custom_pre(t,fx,effect and 'busEQ' or 'eq')
  local eqTop=effect and not pre and 517 or 0
  local effectTop=effect and not pre and 0 or 102
  -- EQ is 282 units high and the compressor is 235. Move live meters with the panel.
  local compOffset=pre and 282 or 0
--@windows
  local function tapeSwitch(b)
    button('viewTape','Tape',6,b,152,28,E.tapeIn,changeView,'',true)
    local icon=E.tapeIn and litInk or ink
    for _,cx in ipairs({73,91})do
     disc(cx,b+12.4,7.5,icon)
     disc(cx,b+12.4,1.1,black)
     disc(cx,b+8.2,1.8,black)
     disc(cx-3.64,b+14.5,1.8,black)
     disc(cx+3.64,b+14.5,1.8,black)
    end
    line(67,b+17.0,73,b+22.0,icon)
    line(97,b+17.0,91,b+22.0,icon)
    rect(73,b+21.0,18,1.6,icon)
    rect(79,b+18.0,6,3,icon)
  end
--@endwindows
  local bypassed
  local function needsTint(k)
   if not fx[k] then return false end
   if entry then return bypassed and bypassed[k] end
   return not R.TrackFX_GetEnabled(t,fx[k])
  end
  local function shade(x1,y1,x2,y2)
   local l,r=ticks(x+x1*z),ticks(x+x2*z)
   local top,bottom=ticks(y+y1*z),ticks(y+y2*z)
   gfx.set(0,0,0,.56)
   gfx.rect(l,top,r-l,bottom-top,1)
   gfx.a=1
  end
  -- Shade the exposed header margins before drawing the labels and buttons.
  local function inputPanel(top,bottom,width)
   panel(top,bottom,width)
   if needsTint('gain') then shade(110,top,164,top+22) end
   if needsTint('filters') then shade(0,top,110,top+22) end
  end
  local function dimmedPanel(top,bottom,width)
   panel(top,bottom,width)
   shade(0,top,width or 164,top+22)
  end
  local function paint()
   rect(0,0,span,1000,black)
--@windows
   if tape then
    -- Offset the chassis and its cached targets together. The strip
    -- itself still starts at the outer edge of the wood.
    local origin=x
    dx=master and tapeUI.vintage.leftTrim or 0
    x=origin+dx*z
    tapeUI.draw(tapeState,x,y,z,rect,text,hit,grad,line,disc,changeView,plate,A.setfont)
    x,dx=origin,0
    nameplate()
    return
   end
--@endwindows
   if master then
    for i,label in ipairs({'Momentary','Short-Term'})do
     local a=i==1 and momentaryTop or shortTop
     panel(a-16,a+132)
     skin.mastering.loudnessFace(a,rect,grad,line,text)
     text(label,82,a+95,150,16,ink,true)
    end
    panel(296,444)
    for i,label in ipairs({'Integrated','True Peak'})do
     local cx=i==1 and 44 or 120
     text(label,cx,327,73,13,ink,true)
     rect(cx-35,350,70,51,edge)
     rect(cx-34,351,68,49,black)
     grad(cx-32,353,64,45,{8,9,10},{24,25,26})
     text(i==1 and 'LUFS' or 'dBTP',cx,421,68,12,ink,true)
    end
    panel(444,top-131)
    button('meterReset','Reset',6,449,72,28,false,E.meter_reset,nil,true)
    button('output','Outputs',81,449,77,28,false,masterOutputs,nil,true)
--@windows
    tapeSwitch(480)
--@endwindows
   else
    local actions={
     sub=sub,pre=pre,effect=effect,
     shiftInput=function(delta)
      x,dx=x+delta*z,dx+delta
     end,
     thumbnail=function(k,band,a,b)
      curve.thumbnail(R,function(i)return read(k,i,0)end,band,a,b,rect,line,text,disc)
     end,
     curve=function(f,on)curve.draw(fx.bands,on,rect,line,text,false,disc)end,
     plugins=function()R.TrackFX_Show(t,0,1)end,routing=function()E.open_routing(t)end,sends=function()A.sends(t)end
    }
    local function section(k,base,u,v)
     dx,dy=u or 0,v or 0
     x,y=x+dx*z,y+dy*z
     local view=fx
     if k=='effect' then bank=k
     elseif k and k~=base then
      bank=k
      view={[base]=fx[k],models={[base]=fx.models[k]}}
     end
     -- Deferred numeric formatting must read the originating bank, even after painting.
     local reader=bank and function(_,p,default)return read(k,p,default)end or read
     local background=panel
     if k=='subInput' then background=inputPanel
     elseif sub and k~='output' and needsTint(k) then background=dimmedPanel end
     custom(E,R,t,view,reader,background,rect,text,button,dial,hit,value,actions,
       nameplate,ink,black,mon,plugins,routing,sendsOpen,armed,skin,grad,line,z,disc,base,
       function(cx,cy,r,f,yellow)skin.isa(x+cx*z,y+cy*z,r*z,f,yellow)end,
       function(cx,cy,r,a,col)
        color(col)
        skin.stripe(x+cx*z,y+cy*z,r*z,a,.26,.97,.76/r)
       end,function()skin.face737(x,y,z)end,
       function(cx,cy,r)return x+cx*z,y+cy*z,r*z end)
     x,y=x-dx*z,y-dy*z
     dx,dy,bank=0,0,nil
    end
    if sub then
     section('busEQ','busEQ',0,0)
     section('comp','comp',0,0)
     section('eqA','eq',0,0)
     section('subInput','subInput',0,619)
     section('compB','comp',0,617)
     section('tape','tape',164,0)
     section('eq','eq',164,-235)
     section('compC','comp',164,282)
     section('output','output',164,0)
     nameplate()
    elseif effect then
     section('input','input',0,eqTop)
     section('effect','effect',0,effectTop-102)
     if fx.effect and fx.models.effect.splitter then E.split_face(effectTop,text,line,x,y,z)end
     section('output','output')
     nameplate()
    elseif pre then
     section('input','input')
     section('eq','eq',0,-235)
     section('comp','comp',0,compOffset)
     section('output','output')
     nameplate()
    else section()end
   end
   if master then
    panel(top-131,top-25)
    local actions={plugins=function()R.TrackFX_Show(t,0,1)end,routing=function()E.open_routing(t)end,sends=function()A.sends(t)end}
    for i,label in ipairs({'Routing','Sends','Plugins'})do
     local key=label:lower()
     local a=3+(i-1)*54
     local on=key=='plugins' and plugins or key=='routing' and routing or key=='sends' and sendsOpen
     button(key,label,a,top-123,52,32,on,actions[key],'',true)
     local size=key=='routing' and 19*z or math.min(40,18*z)
     A.icon(label,x+(a+26)*z,y+(top-107)*z,size,true,on=='bypass' and redInk or on and litInk or ink)
    end
    button('mono','Mono',5,top-74,48,31,R.GetToggleCommandState(40917)==1,function()R.Main_OnCommand(40917,0)end,nil,true)
    button('mute','Mute',111,top-74,48,31,value('B_MUTE')~=0,function()R.CSurf_OnMuteChange(t,-1)end,nil,true)
    dial('pan',0,'Pan',center,top-54,16,-1,1,0)
    panel(top-25,954)
   end
   rect(center-3,top-6,6,travel+12,black)
   rect(center+3,top-6,1,travel+12,ink)
   for _,n in ipairs({12,6,0,-6,-12,-18,-24,-36,-48,-90})do
    local cy=fy(n)
    text(n==-90 and '∞' or n,center-(master and 38 or 32),cy,24,12,ink)
    rect(center-19,cy,6,1,ink);rect(center+14,cy,5,1,ink)
   end
   if master then text('dB',center-38,top-15,30,12,ink);nameplate()end
  end
  -- Fit the backing image within REAPER's image limit even at 4K.
  local raster=math.min(z,2.048)
  local iw,ih=math.ceil(span*raster),math.ceil(1000*raster)
  if entry then
   local slot=entry.slot
   local w,h=gfx.getimgdim(slot)
   if w~=iw or h~=ih then
    gfx.setimgdim(slot,iw,ih)
    w,h=gfx.getimgdim(slot)
    entry.state=nil
    if w~=iw or h~=ih then entry=nil end
   end
  end
  local volume=not tape and E.control_binding(t,'volume')
  local v=volume and volume.get()

  local skip=false
  if entry then
--@windows
   -- Tape only paints the deck and nameplate. Mixer automation must
   -- not invalidate its raster or force a new set of control callbacks.
   local state
   entry.tape=tape
   if tape then
    entry.tapeRevision=tapeState.revision
    state={t,z,tapeState,plate[1],plate[2],plate[3],entry.tapeRevision,name,folder,foldWidth,span}
   else
    state={t,z,bus,plate[1],plate[2],plate[3],armed,name,folder,mon,plugins or false,
     routing or false,sendsOpen or false,value('B_PHASE'),value('B_MUTE'),value('I_SOLO'),value('B_SOLO_DEFEAT'),value('D_PAN'),master and R.GetToggleCommandState(40917)==1 or false,master or false}
    state[#state+1]=showTape
    if master then state[#state+1]=E.tapeIn or false end
   end
--@endwindows
--@portable    local state={t,z,bus,plate[1],plate[2],plate[3],armed,name,folder,mon,plugins or false,
--@portable     routing or false,sendsOpen or false,value('B_PHASE'),value('B_MUTE'),value('I_SOLO'),value('B_SOLO_DEFEAT'),value('D_PAN'),master and R.GetToggleCommandState(40917)==1 or false,master or false}
   if not tape and not master then
    state[#state+1]=recordDisabled
    state[#state+1]=fx.sc or false
    state[#state+1]=sub
    state[#state+1]=pre
    state[#state+1]=effect
    if effect and fx.models.effect then
     local model=fx.models.effect.name
     if model=='ADT' then state[#state+1]=skin.returns.voice(t)
     elseif model=='Duck Delay' then state[#state+1]=skin.returns.tempo(R) end
    end
    state[#state+1]=skin.filterPage[t] or false
    local pages=skin.modulePages[t]
    state[#state+1]=pages and pages.transformer or 1
    if sub then state[#state+1]=pages and pages.satExciter or 1 end
    state[#state+1]=pages and pages.sine or 1
    state[#state+1]=pages and pages.eq or 1
    state[#state+1]=pages and pages.eqA or 1
    for _,k in ipairs({'eq','eqA'})do
     if fx.models[k] and fx.models[k].name=='901 II' then
      state[#state+1]=skin.dynamic901.state(t,k).page
     end
    end
    state[#state+1]=skin.mastering.page(t,effect and fx.models.effect or fx.models.comp)
    if effect and fx.models.effect and fx.models.effect.sampler then state[#state+1]=E.click_file(t,fx.effect)end
    if bus then state[#state+1]=fx.bands and fx.bands.signature or '' end
    if sub then
     state[#state+1]=skin.mastering.page(t,fx.models.compB)
     state[#state+1]=skin.mastering.page(t,fx.models.compC)
    end
    for _,k in ipairs({'busEQ','gain','filters','comp','eq','eqA','compB','compC','tape','effect'})do
     state[#state+1]=fx.models[k] or false
     state[#state+1]=fx[k] or -1
     local enabled=fx[k] and R.TrackFX_GetEnabled(t,fx[k]) or false
     state[#state+1]=enabled
     if fx[k] and not enabled then
      bypassed=bypassed or {}
      bypassed[k]=true
     end
    end
   end
   local requireHits=not A.display or interactive or value('B_SOLO_DEFEAT')~=0
   local function matches(src,template)
    if not src.state or #src.state~=#state then return false end
    for i,v in ipairs(state)do
     if v~=src.state[i] and not (template and (i==1 or i==8)) then return false end
    end
    if not template and not inspect then return true end
    for _,p in ipairs(src.params)do
     if fx[p[1]]~=p[3] or (p[3] and sample(p[1],p[2],p[3])~=p[4]) then return false end
    end
    return true
   end
   local same=not (entry.pixelsOnly and requireHits) and matches(entry,false)
   if not same then
    -- Newly revealed strips often share the same settings and color.
    -- Copy only matching artwork, never callbacks or track bindings.
    local template
    if not tape and not master and not requireHits and not armed then
     for _,src in ipairs(panels)do
      if src~=entry and matches(src,true) then template=src;break end
     end
    end
    local dest,ox,oy=gfx.dest,x,y
    entry.hits,entry.params,entry.values={},{},{}
    recording,gfx.dest,x,y=entry,entry.slot,0,0
    local displayScale=z;z=raster
    entry.pixelsOnly=template~=nil
    if template then
     gfx.mode=2;gfx.a=1
     gfx.blit(template.slot,1,0,0,0,iw,ih,0,0,iw,ih)
     gfx.mode=0
     entry.params=template.params
     nameplate()
    else
     paint()
    end
    z=displayScale
    recording,gfx.dest,x,y=nil,dest,ox,oy
    entry.state=state
    entry.values=nil
   end
   -- A retained strip still registers live hit targets. Never retain a
   -- selection outline.
   local marked=A.display and (R.IsTrackSelected(t) or value('B_SOLO_DEFEAT')~=0)
   skip=not master and not bus and retain
     and not (fx.models and fx.models.comp and fx.models.comp.name=='Compactor') and stopped and silent and entry.silent and same and (not inspect or not fx.comp or not R.TrackFX_GetEnabled(t,fx.comp))
     and not marked and not entry.marked and not armed and entry.volume==v and entry.x==x
   entry.armed=armed
   entry.silent,entry.volume,entry.x,entry.marked=silent,v,x,marked
   if not skip then
    gfx.a=1;gfx.mode=2
    -- The cached raster rounds up. Crop its extra pixel so a retained
    -- neighbor never loses its left border when only this strip repaints.
    local dw,dh=right-left,ticks(y+1000*z)-ticks(y)
    gfx.blit(entry.slot,1,0,0,0,raster==z and dw or iw,raster==z and dh or ih,left,ticks(y),dw,dh)
    gfx.mode=0
   end
   -- Keep the Solo Defeat target available away from the pointer.
   if requireHits then
    local solo=guid..'solo'
    for _,h in ipairs(entry.hits)do
     if not A.display or interactive or h[1].key==solo then
      local item={}
      for k,v in pairs(h[1])do item[k]=v end
      A.hit(item,x+h[2]*z,y+h[3]*z,h[4]*z,h[5]*z)
     end
    end
   end
  else
   paint()
  end
  if not tape then
   hit({key='volume',kind='fader',label='Volume',value=v,lo=-90,hi=12,set=volume.set,default=0,
   travel=travel*z,toFraction=fraction,fromFraction=fromFraction},center-26,top-23,52,travel+48)
  hit({key='volumeText',kind='value',label='Volume',value=v,lo=-90,hi=12,set=volume.set},
   master and center+22 or outputX+72,929,master and 54 or 84,18)
  end
  if skip then return 1000*z end
--@windows
  if tape then
   local origin=x
   if master then x=origin+tapeUI.vintage.leftTrim*z end
   tapeUI.live(tapeState,line,rect,text,l,r)
   x=origin
  end
--@endwindows
  if not tape then
   if effect and fx.effect and fx.models.effect.units then
    skin.returns.live(t,R,fx.models.effect,fx.effect,effectTop,line,now or (R.time_precise and R.time_precise() or 0))
   end
   if effect and fx.effect and fx.models.effect.splitter then
    E.split_panel(t,fx.effect,effectTop,rect,text,line,hit,function(a,b,on)
     A.art.customKey('pre','Pre',x+a*z,y+b*z,36*z/56,on)
    end)
   end
   local inputX,inputY=x,y
   if sub then x,y=x-54*z,y+619*z end
   if not master and fx.filters and fx.models.filters.name=='Stereo Width' then
    local active=value('I_FXEN')~=0 and R.TrackFX_GetEnabled(t,fx.filters) and not R.TrackFX_GetOffline(t,fx.filters)
    skin.studio.filters(t,fx.models.filters,read,active,rect,line,disc,text)
   end
   if not master and fx.filters and fx.models.filters.name=='Gate/Exp' then
    local live=value('I_FXEN')~=0 and R.TrackFX_GetEnabled(t,fx.filters) and not R.TrackFX_GetOffline(t,fx.filters)
    local reduction=live and read('filters',11) or 0
    rect(56,78,106,3,black)
    if reduction>0 then rect(56,78,106*clamp(reduction/40),3,{94,210,122})end
   end
   x,y=inputX,inputY
   if master then
    local m=E.meter_read() or {}
    -- A stopped audio engine can leave the last short-window values latched.
    -- Keep integrated loudness and peak history until Reset.
    local idle=l<=-90 and r<=-90 and R.GetPlayStateEx(0)&5==0
    skin.mastering.loudnessNeedle(momentaryTop,not idle and m.m,rect,line)
    skin.mastering.loudnessNeedle(shortTop,not idle and m.s,rect,line)
    local function display(n,cx,floor)
     text(n and n>floor and ('%.1f'):format(n) or '—',cx,376,62,21,ink,true)
    end
    display(m.i,44,-100)
    display(m.peak,120,-150)
   else
    local function dynamics(k,u,v)
    local d=fx.models[k]
    if not fx[k] or (not d.studio and d.meter<=0) then return end
    local ox,oy=x,y
    x,y=x+u*z,y+v*z
    bank=k~='comp' and k or nil
    local live=value('I_FXEN')~=0 and R.TrackFX_GetEnabled(t,fx[k]) and not R.TrackFX_GetOffline(t,fx[k])
    if d.studio then
     skin.studio.dynamics(d,read,live,k=='effect',rect,line,disc,text)
     x,y,bank=ox,oy,nil
     return
    end
    local gr=live and read('comp',d.meter-1) or 0
    if d.name=='Compactor' then
     local large=k=='effect'
     local travel=large and 400 or 145
     local readout=large and 590 or 326
     -- Only the fixed scales live in the cached panel. Read caps and hits together.
     local w,h=gfx.getimgdim(0)
     for i,mx in ipairs({49,107,155})do
      local amount=live and read('comp',i+2) or 0
      local col=skin.compactorColors[i]
      rect(mx-2,148,10,large and 421 or 166,black)
      for j=0,23 do
       rect(mx,150+(i==1 and 23-j or j)*(large and 17.4 or 6.8),6,large and 15 or 5.3,
        amount>=2*j+1 and col or {43,48,49})
      end
      local p=d.params[i]
      local val=read('comp',i-1)
      local cx=21+(i-1)*59
      local cy=158+travel*(p.hi-val)/(p.hi-p.lo)
      gfx.mode=0;gfx.a=1
      gfx.blit(0,1,0,0,0,w,h,x+(cx-10)*z,y+(cy-13)*z,20*z,26*z)
      local shown=('%+.1f'):format(val):gsub('%.0$',''):gsub('^%+0$','0')
      text(shown,cx,readout,42,12,ink,true)
      local key='custom_comp_'..(i-1)
      local label=({'Low','High','Limit'})[i]
      local function setValue(a)E.custom_write(t,d,i,a)end
      hit({key=key,kind='fader',label=label,tooltip=true,help=label..'  '..shown..(i==3 and ' dBFS' or ' dB'),
       value=val,lo=p.lo,hi=p.hi,default=p.default,set=setValue,travel=travel*z,incremental=true,
       resetOnDoubleClick=true},cx-20,144,40,travel+28)
      hit({key=key..'Value',kind='value',label=label,value=val,shown=shown,
       lo=p.lo,hi=p.hi,set=setValue},cx-20,readout-8,40,16)
     end
    elseif d.mastering then
     skin.mastering.live(t,d,live,read,rect,line,text,now or (R.time_precise and R.time_precise() or 0))
    elseif d.name=='160' then
     local mode=math.floor(read('comp',3,2)+.5)
     local db=mode==2 and -gr or live and read('comp',5+mode,-40) or -40
     skin.meter160(t,d,db,live and read('comp',7) or 0,live,x,y,z,now or (R.time_precise and R.time_precise() or 0))
    elseif skin.analog(d) then
     skin.needle(t,d,gr,x,y,z,now or (R.time_precise and R.time_precise() or 0))
    else
     -- The 4000 exposes gate reduction separately on slider 12.
     local gate=d.name=='4000' and live and read('comp',11) or 0
     for i,step in ipairs(skin.grSteps[d.name])do
      local db=step.db
      if d.name=='4000' then
       lamp(step.x,131,3.5,amberLamp,gr>=db)
       lamp(step.x,151,3.5,greenLamp,gate>=db)
      elseif d.name=='130' then
       lamp(step.x,134,4.3,db>=15 and redLamp or db>=6 and yellowLamp or greenLamp,gr>=db)
      else
       lamp(step.x,141,3.25,i<=6 and greenLamp or i<=10 and yellowLamp or redLamp,gr>=db)
      end
     end
    end
    if d.name=='Stressor' then
     lamp(11,k=='effect' and 608 or 326,4,yellowLamp,live and read('comp',9)>.5)
     lamp(88,k=='effect' and 608 or 326,4,redLamp,live and read('comp',10)>.5)
    end
    x,y,bank=ox,oy,nil
    end
    if effect and fx.models.effect and fx.models.effect.slot=='comp' then dynamics('effect',0,effectTop-102)
    else dynamics('comp',0,compOffset)end
    if sub then
     dynamics('compB',0,617)
     dynamics('compC',164,282)
    end
    -- Draw the moving response over the static strip, independently of the FX editor.
    local function graph(k,u,v)
     if fx[k] and fx.models[k].name=='Smooth' then
      local live=value('I_FXEN')~=0 and R.TrackFX_GetEnabled(t,fx[k]) and not R.TrackFX_GetOffline(t,fx[k])
      rect(u+5,v+363,154,58,{17,22,25})
      for i=1,5 do rect(u+5+i*26,v+363,1,58,{46,56,60})end
      for i=1,3 do rect(u+5,v+363+i*14,154,1,{46,56,60})end
      local prev
      for i=0,47 do
       local db=live and sample(k,12+i,fx[k]) or 0
       local px,py=u+7+i*150/47,v+367+math.min(12,db)*4
       if prev then line(px-150/47,prev,px,py,{86,214,188})end
       prev=py
      end
      return
     end
     if not fx[k] or fx.models[k].name~='901 II' then return end
     local live=value('I_FXEN')~=0 and R.TrackFX_GetEnabled(t,fx[k]) and not R.TrackFX_GetOffline(t,fx[k])
     skin.dynamic901.draw(skin.dynamic901.state(t,k),function(p)
      if p>=41 then return R.TrackFX_GetParam(t,fx[k],p)end
      return sample(k,p,fx[k])
     end,
      live,u+5,v+362,rect,line,disc,text)
    end
    graph('eq',outputX,(sub or pre) and -235 or 0)
    if sub then graph('eqA',0,0)end
   end
   -- Only individual bypass dims the finished controls. Leave the hit targets active.
   if not master then
    local function dim(k,x1,y1,x2,y2)
     if needsTint(k) then shade(x1,y1+22,x2,y2) end
    end
    if sub then
     dim('busEQ',0,0,164,102)
     dim('comp',0,102,164,337)
     dim('eqA',0,337,164,619)
     dim('filters',0,619,110,719)
     dim('gain',110,619,164,719)
     dim('compB',0,719,164,954)
     dim('tape',164,0,328,102)
     dim('eq',164,102,328,384)
     dim('compC',164,384,328,619)
    elseif effect then
     dim('busEQ',0,eqTop,164,eqTop+102)
     dim('effect',0,effectTop,164,effectTop+517)
    else
     if bus then dim('busEQ',0,0,164,102)
     else
      dim('gain',0,0,54,102)
      dim('filters',54,0,164,102)
     end
     dim('comp',0,102+compOffset,164,337+compOffset)
     dim('eq',0,pre and 102 or 337,164,pre and 384 or 619)
    end
    gfx.a=1
   end
  -- Match the seam even when an effect or bus panel has a fractional origin.
  local seam=math.floor(y+615*z)
  color(black)
  gfx.rect(ticks(x+outputX*z),seam,right-ticks(x+outputX*z),math.floor(y+621*z)-seam,1)
  local w,h=gfx.getimgdim(0)
  if A.art then A.art.customFader(x+center*z,y+fy(v)*z,z,master,bus or sub,effect,t)
  else gfx.a=1;gfx.blit(0,1,0,0,0,w,h,x+(center-12.5)*z,y+(fy(v)-22)*z,25*z,44*z)end
  meter(master and center+37 or outputX+131,top-2,10,travel+6,clamp(1+l/60),50)
  meter(master and center+51 or outputX+145,top-2,10,travel+6,clamp(1+r/60),50)
  text(db(v)..(master and '' or ' dB'),master and center+49 or outputX+114,938,master and 54 or 84,14,ink)
  end
  if folder then A.folder(t,x+(excluded and 2 or 8)*z,y+959*z,(excluded and 21 or 24)*z,36*z,darkInk)end
  if armed and not excluded then A.input(t,x+6*z,y+960*z,(span-13-foldWidth)*z,34*z,darkInk)end
  if foldWidth>0 then A.fold.button(t,x+(span-foldWidth-1)*z,y+957*z,foldWidth*z,40*z,darkInk)end
  -- Tape has its own beveled edges.
  if tape then return 1000*z end
  -- Round shared edges, not widths. Each strip owns one device pixel on
  -- either side of a seam, even while scrolling at fractional zoom.
  local upper,bottom=ticks(y),ticks(y+997*z)
  color(leftEdge or separator)
  gfx.rect(left,upper,1,bottom-upper,1)
  color(rightEdge or separator)
  gfx.rect(right-1,upper,1,bottom-upper,1)
  return 1000*z
 end
end
