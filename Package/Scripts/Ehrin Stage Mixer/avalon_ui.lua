-- The 737 runs on inputs and buses. The master retains its native controls.
return function(A,dir)
 local E,R=A.E,A.R

 -- Coordinates use the original 400-unit faceplate.
 local knobs={
  {1,'Gain',106,281,0},{6,'High Pass',294,281,7},
  {7,'Threshold',106,515,5},{8,'Ratio',294,515,3},
  {9,'Attack',106,641,2.5},{10,'Release',294,641,7.5},
  {27,'Treble Frequency',86,872,2,3},{26,'Treble Gain',314,872,5},
  {25,'High Mid Frequency',86,1004,5},{22,'High Mid Gain',314,1004,5},
  {21,'Low Mid Frequency',86,1136,5},{18,'Low Mid Gain',314,1136,5},
  {17,'Bass Frequency',86,1268,1,3},{16,'Bass Gain',314,1268,5}
 }
 local metal=dofile(dir..'metal737.lua')
 local switches={
  {5,'Filter In',242,334,105,34},{15,'Compressor In',288,390,59,34},
  {11,'EQ Before Compressor',54,708,128,40},{28,'Mids To Sidechain',218,708,128,40},
  {29,'EQ In',288,768,59,34},{23,'High Mid Q',164,982,72,31},
  {24,'High Mid x10',159,1018,82,31},{19,'Low Mid Q',164,1114,72,31},
  {20,'Low Mid x10',159,1150,82,31}
 }
 local captions={[5]='Filter In',[15]='In',[11]='EQ>Comp',[28]='SC<Mids',[29]='In',
  [23]='Hi Q',[24]='×10',[19]='Hi Q',[20]='×10'}
 -- Cover the printed legend inside the bezel, then typeset at display resolution.
 local function legend(label,x,y,w,h,z,on)
  local l,t=math.floor(x+3*z+.5),math.floor(y+3*z+.5)
  local r,b=math.floor(x+w-3*z+.5),math.floor(y+h-3*z+.5)
  local height=math.max(1,b-t)
  if on then
   gfx.gradrect(l,t,r-l,height,1,.22,.13,1,0,0,0,0,-.26/height,-.20/height,-.11/height,0)
  else
   gfx.gradrect(l,t,r-l,height,.48,.09,.07,1,0,0,0,0,-.23/height,-.07/height,-.05/height,0)
  end
  local size=math.max(8,math.floor(h*.81+.5))
  repeat
   A.setfont(1,'Segoe UI',size,98)
   local tw,th=gfx.measurestr(label)
   if size<=7 or (tw<=r-l-2 and (th or size)<=height+2) then break end
   size=size-1
  until false
  gfx.set(1,1,1,1)
  gfx.x,gfx.y=l,t
  E.center_caption(label,(l+r)/2,(t+b)/2)
 end
 local frequencies={[17]={'15 Hz','30 Hz','60 Hz','150 Hz'},[27]={'10 kHz','15 kHz','20 kHz','32 kHz'}}
 local function processing(t,x,y,z,guid,fx,mask)
  if fx<0 then
   -- Cover the printed placeholder caps even before the processor is loaded.
   for _,k in ipairs(knobs)do
    local angle=math.rad((k[5]/(k[6] or 10)*2-1)*(k[6] and 94 or 134))
    metal.knob(x+k[3]*z,y+k[4]*z,33*z,angle)
   end
   return
  end
  local function change(p,v)
   if E.view(0,t)~='Avalon' then return end
   local index=E.response_find(t)
   if index<0 then return end
   E.response_write(t,p,v)
  end
  local reduction=E.response_read(t,13)>.5
  A.hit({key=guid..'response_13',kind='button',track=t,tooltip=true,
   label=reduction and 'Show Output Level' or 'Show Gain Reduction',
   click=function()change(13,reduction and 0 or 1)end},x+15*z,y+15*z,370*z,155*z)
  for _,k in ipairs(knobs)do
   local p,cx,cy,limit=k[1],x+k[3]*z,y+k[4]*z,k[6] or 10
   local v=E.response_read(t,p)
   local angle=math.rad((v/limit*2-1)*(k[6] and 94 or 134))
   metal.knob(cx,cy,33*z,angle)
   local shown=frequencies[p] and frequencies[p][math.floor(v+.5)+1] or ('%.2f / 10'):format(v)
   A.hit({key=guid..'response_'..p,kind='knob',label=k[2],track=t,lo=0,hi=limit,
    tooltip=true,help=k[2]..'  '..shown,
    default=k[5],value=v,resetOnDoubleClick=true,
    set=function(n)change(p,k[6] and math.floor(n+.5) or n)end},
    cx-38*z,cy-38*z,76*z,76*z)
  end
  for _,k in ipairs(switches)do
   local p,bx,by,w,h=k[1],x+k[3]*z,y+k[4]*z,k[5]*z,k[6]*z
   local on=mask&(1<<p)~=0
   A.hit({key=guid..'response_'..p,kind='button',label=k[2],track=t,tooltip=true,
    click=function()change(p,on and 0 or 1)end},bx,by,w,h)
  end
 end
 local needles=setmetatable({},{__mode='k'})
 -- Faceplate coordinates in the original 400 x 2172 design.
 local levels={-90,-40,-30,-20,-15,-10,-6,-3,0,3,6,10,12}
 local marks={2000,1974,1950,1926,1902,1878,1852,1826,1798,1772,1746,1720,1698}
 local scaleTravel=marks[1]-marks[#marks]
 local travel=scaleTravel+124
 local fractions={}
 for i,y in ipairs(marks)do fractions[i]=(marks[1]-y)/scaleTravel end
 local function interpolate(n,a,b)
  if n<=a[1] then return b[1] end
  for i=2,#a do
   if n<=a[i] then return b[i-1]+(n-a[i-1])*(b[i]-b[i-1])/(a[i]-a[i-1]) end
  end
  return b[#b]
 end
 local function fraction(db)return interpolate(db,levels,fractions)end
 local function decibels(f)return interpolate(f,fractions,levels)end
 local vu={-48,-20,-10,-7,-5,-3,-1,0,1,2,3,5}
 local sweep={0,.08,.20,.30,.39,.49,.59,.68,.76,.85,.94,1}
 local function meter(t,x,y,z,fx)
  local peak=math.max(R.Track_GetPeakInfo(t,0),R.Track_GetPeakInfo(t,1))
  local target=interpolate(E.amp_db(peak),vu,sweep)
  if fx>=0 and E.response_read(t,13)>.5 then
   local active=R.GetMediaTrackInfo_Value(t,'I_FXEN')~=0 and R.TrackFX_GetEnabled(t,fx)
    and not R.TrackFX_GetOffline(t,fx) and R.GetPlayState()&5~=0
   target=interpolate(active and -E.response_read(t,32) or 0,vu,sweep)
  end
  local now=R.time_precise()
  local s=needles[t]
  if not s then s={n=target,time=now};needles[t]=s end
  local tau=target>s.n and .065 or .22
  s.n=target+(s.n-target)*math.exp(-(now-s.time)/tau);s.time=now
  local a=2*s.n-1
  gfx.set(.12,.09,.07,1)
  gfx.line(x+200*z,y+177*z,x+(200+137*a)*z,y+(60+34*a*a)*z,1)
 end
 local native={{'record','Rec','I_RECARM'},{'solo','Solo','I_SOLO'},{'mute','Mute','B_MUTE'}}
 local utilities={'Plugins','Sends','Routing','Monitor','Polarity'}
 -- Use the source panel's pixel coordinates. Paint each row once so
 -- the translucent tint never overlaps itself or touches either rivet.
 local function tintPlate(x,y,z,c,sx,sy)
  sx,sy=sx or 400*z/375,sy or 2172*z/2036
  local function edge(u)return math.floor(x+u*sx+.5)end
  local function span(left,right,row)
   if right>left then gfx.rect(left,row,right-left,1,1)end
  end
  gfx.set(c[1]/255,c[2]/255,c[3]/255,.42)
  for row=math.floor(y+1932*sy+.5),math.floor(y+2000*sy+.5)-1 do
   local dy=math.abs((row+.5-y)/sy-1966)
   local corner=math.max(0,dy-26)
   local inset=8-math.sqrt(math.max(0,64-corner*corner))
   local left,right=edge(41+inset),edge(334-inset)
   if dy<12 then
    local r=math.sqrt(144-dy*dy)
    span(left,edge(62.5-r),row)
    span(edge(62.5+r),edge(312.5-r),row)
    span(edge(312.5+r),right,row)
   else
    span(left,right,row)
   end
  end
 end
 if A.art then
  A.art.pan737=metal.knob
  A.art.legend737=legend
  -- The crop includes the shadow below the plate. Use the current faceplate.
  function A.art.avalonPlate(slot,cx,cy,z,c,width,height)
   local w,h=math.floor((width or 54*z)+.5),math.floor((height or 16*z)+.5)
   local x,y=math.floor(cx-w/2+.5),math.floor(cy-h/2+.5)
   local sx,sy=w/293,h/68
   gfx.a=1;gfx.mode=0
   gfx.blit(slot,1,0,41,1932,293,76,x,y,w,h+8*sy)
   tintPlate(x-41*sx,y-1932*sy,z,c,sx,sy)
   gfx.a=1
  end
 end
 local function nameplate(label,x,y,w,h,z)
  A.setfont(1,'Segoe Print',math.max(10,math.floor(46*z+.5)))
  if gfx.measurestr(label)>w then
   local last=#label
   repeat
    last=(utf8.offset(label,-1,last+1) or 1)-1
   until last==0 or gfx.measurestr(label:sub(1,last)..'…')<=w
   label=label:sub(1,last)..'…'
  end
  gfx.set(.10,.085,.07,1)
  gfx.x,gfx.y=x,y
  gfx.drawstr(label,5,x+w,y+h)
 end
 if A.art then A.art.name737=nameplate end
 local monitorColors={
  [0]={.31,.075,.065,.16,.025,.025},
  [1]={1,.19,.14,.64,.025,.02},
  [2]={.16,.82,.32,.02,.40,.12}
 }
 local masterUtilities={'Plugins','Sends','Routing'}
 local function loudness(x,y,z)
  -- Read one snapshot from Console's Cockos monitoring FX for all four displays.
  local values=E.meter_read() or {}
  local function needle(v,top)
   local a=math.max(-1,math.min(1,1+(v or -48)/24))
   gfx.set(.12,.09,.07,1)
   gfx.line(x+200*z,y+(top+155)*z,x+(200+137*a)*z,y+(top+38+34*a*a)*z,1)
  end
  needle(values.m,26)
  needle(values.s,347)
  local function display(v,left)
   local label=not v and '—' or v<=-99 and '-inf' or string.format('%.1f',v)
   A.text(label,x+left*z,y+786*z,148*z,45*z,{255,185,74})
  end
  display(values.i,37);display(values.peak,215)
 end
 return function(t,x,y,z,master)
  local effect=not master and E.is_effect and E.is_effect(t) or false
  local bus=not master and not effect and E.is_bus(t)
  local slot=master and 709 or bus and 711 or 708
  local pixels=375
  local width=400
  if gfx.getimgdim(slot)~=pixels then
   local asset=master and 'Avalon-master.png' or bus and 'Avalon-bus.png' or 'Avalon-input.png'
   assert(gfx.loadimg(slot,dir..'classic/'..asset)>=0,'Missing '..asset)
  end
  local function value(key)return R.GetMediaTrackInfo_Value(t,key)end
  local sendsOpen=A.sendsOpen(t) or false
  local tint=E.color(t)
  local fx=not master and not effect and E.response_find(t) or -1
  local mask=0
  if fx>=0 then
   for _,k in ipairs(switches)do
    if E.response_read(t,k[1])>.5 then mask=mask|(1<<k[1]) end
   end
  end
  local function paint(x,y)
   gfx.a=1;gfx.mode=0
   gfx.blit(slot,1,0,0,0,pixels,2036,x,y,width*z,2172*z)
   if tint then tintPlate(x,y,z,tint)end
   local guid=R.GetTrackGUID(t)
   local function button(key,label,left,top,w,h,on)
    local bx,by,bw,bh=x+left*z,y+top*z,w*z,h*z
    if key=='record' or key=='solo' or key=='mute' or key=='mono' or key=='RESET' or key=='viewTape' then
     if key=='record' and value('I_RECMODE')==2 then on=false end
     legend(label,bx,by,bw,bh,z,on or key=='solo' and value('B_SOLO_DEFEAT')~=0)
    elseif on then
     gfx.set(1,.14,.06,.53);gfx.rect(bx+4*z,by+4*z,bw-8*z,bh-8*z,1)
     gfx.set(1,.85,.71,1);gfx.rect(bx+8*z,by+6*z,bw-16*z,math.max(1,3*z),1)
    end
    local item={key=guid..key,label=label,kind='button',track=t,tooltip=true,
     click=function()E.control_button(t,key)end}
    return item,bx,by,bw,bh
   end
   if master then
    local function action(key,label,left,top,w,h,on,click)
     local item,bx,by,bw,bh=button(key,label,left,top,w,h,on)
     item.navigation=true;item.click=click
     A.hit(item,bx,by,bw,bh)
    end
    -- Reuse the original Mono and Mute bezels on the meter row.
     gfx.mode=0;gfx.a=1
     gfx.blit(slot,1,0,93,868,190,39,x+99.2*z,y+971*z,202.67*z,46*z)
     gfx.blit(slot,1,0,93,988,190,40,x+99.2*z,y+1012.6*z,202.67*z,42.67*z)
--@windows
     for _,left in ipairs({44,216}) do
      gfx.blit(slot,1,0,left*375/400-2,1297,135.25,70,x+(left-2.13)*z,y+973*z,144.27*z,74.67*z)
     end
     action('RESET','Reset',44,976,140,67,false,E.meter_reset)
     action('viewTape','Tape',216,976,140,67,E.tapeIn,E.toggleTape)
--@endwindows
--@portable      gfx.blit(slot,1,0,44*375/400-2,1297,135.25,70,x+127.87*z,y+973*z,144.27*z,74.67*z)
--@portable      action('RESET','Reset',130,976,140,67,false,E.meter_reset)
    action('mono','Mono',44,1386,140,67,R.GetToggleCommandState(40917)==1,
     function()R.Main_OnCommand(40917,0)end)
    action('mute','Mute',216,1386,140,67,value('B_MUTE')~=0,
     function()R.CSurf_OnMuteChange(t,-1)end)
   else
    if effect then
     -- Blend the two unlettered strips of brushed metal below the VU and above pan.
     local scale=2172*z/2036
     local top,bottom=math.floor(175*scale+.5),math.floor(1251*scale+.5)
     local step=math.max(1,math.floor(9*scale+.5))
     for row=top,bottom-1,step do
      local h=math.min(step,bottom-row)
      gfx.blit(slot,1,0,0,1240,pixels,9,x,y+row,width*z,h)
      gfx.a=math.max(0,1-(row-top)/(scale*400))^2
      gfx.blit(slot,1,0,0,175,pixels,7,x,y+row,width*z,h)
      gfx.a=1
     end
    else
     for _,k in ipairs(switches)do
      legend(captions[k[1]],x+k[3]*z,y+k[4]*z,k[5]*z,k[6]*z,z,mask&(1<<k[1])~=0)
    end
    end
    -- Extend the four baked buttons upward by one row using the same unlit bezel.
    gfx.blit(slot,1,0,253,1666,87,65,x+270*z,y+1708*z,87*width*z/pixels,65*2172*z/2036)
    for i,spec in ipairs(native)do
     A.hit(button(spec[1],spec[2],47+(i-1)*114,1460,83,41,value(spec[3])~=0))
    end
   end
   local monitoring=not master and math.floor(value('I_RECMON')) or 0
   for i,label in ipairs(master and masterUtilities or utilities)do
    local key=label:lower()
    local on=(key=='plugins' and E.plugin_lamp(t)) or (key=='routing' and A.routing(t))
      or (key=='sends' and sendsOpen) or (key=='polarity' and value('B_PHASE')~=0)
    local item,bx,by,bw,bh=button(key,label,274,(master and 1852 or 1712)+(i-1)*70,84,60,on)
    local cx,cy=bx+bw/2,by+bh/2
    if key=='monitor' then
     local c=monitorColors[monitoring]
     local h=bh-6*z
     gfx.gradrect(bx+3*z,by+3*z,bw-6*z,h,c[1],c[2],c[3],1,0,0,0,0,
      (c[4]-c[1])/h,(c[5]-c[2])/h,(c[6]-c[3])/h,0)
     A.monitor(cx,cy,40*z,{255,255,255})
     item.label='Monitor: '..({'Off','On','Auto (Tape Style)'})[monitoring+1]
    elseif key=='plugins' and not on then E.emptyPluginFace('Avalon',bx,by,bw,bh)
    elseif on=='bypass' then E.bypassFace('Avalon',bx,by,bw,bh)
    else A.icon(label,cx,cy,35*z,true)end
    if key=='plugins' then
     item.navigation=true;item.click=function()R.TrackFX_Show(t,0,1)end
    elseif key=='routing' then
     item.navigation=true;item.kind='routing';item.click=function()E.open_routing(t)end
    elseif key=='sends' then
     item.navigation=true;item.click=function()A.sends(t)end
    end
    A.hit(item,bx,by,bw,bh)
   end
   -- Keep the fader center and travel aligned across all Avalon strips.

   local pan=E.control_binding(t,'pan')
   local balance=pan.get()
   local angle=balance*math.rad(125)
   local px,py=x+200*z,y+(master and 1256 or 1416)*z
   local radius=31
   metal.knob(px,py,33*z,angle)
   A.hit({key=guid..'pan',kind='knob',label='Pan',track=t,lo=-1,hi=1,value=balance,
    default=0,set=pan.set,resetOnDoubleClick=true},px-(radius+12)*z,py-(radius+12)*z,(radius+12)*2*z,(radius+12)*2*z)
  end
  if A.cache then
   local state={'737',R.GetTrackGUID(t),z,slot,mask,effect,E.plugin_lamp(t) or false,
    A.routing(t) or false,sendsOpen,value('B_PHASE'),value('I_SOLO'),value('B_SOLO_DEFEAT'),value('I_RECARM'),value('I_RECMODE'),value('I_RECMON'),
    value('B_MUTE'),value('D_PAN'),master and R.GetToggleCommandState(40917) or 0}
   if master then state[#state+1]=E.tapeIn or false end
   if tint then state[#state+1]=tint[1];state[#state+1]=tint[2];state[#state+1]=tint[3]end
   A.cache.draw(t,x,y,width*z,2172*z,state,paint)
  else paint(x,y)end
  -- The cached panel rounds its width up. Align the bezel to both actual
  -- layout boundaries, just as on the narrow and Sends variants.
  if A.art and A.art.stripOutput then
   A.art.stripOutput.frame('Avalon',t,x,y,width*z,2172*z,z,master,slot)
  end
  local guid=R.GetTrackGUID(t)
  if master then loudness(x,y,z)
  else
   meter(t,x,y,z,fx)
   if not effect then processing(t,x,y,z,guid,fx,mask)end
  end
  local vol=E.control_binding(t,'volume')
  local db=vol.get()
  local cy=y+(marks[1]-fraction(db)*travel)*z
  gfx.set(0,0,0,.3);gfx.rect(x+170*z,cy-51*z,67*z,110*z,1)
  metal.fader(x+167*z,cy-55*z,z)
  A.hit({key=guid..'volume',kind='fader',label='Volume',track=t,value=db,lo=vol.lo,hi=vol.hi,
   default=0,set=vol.set,travel=travel*z,toFraction=fraction,fromFraction=decibels},
   x+140*z,y+(marks[1]-travel-55)*z,120*z,(travel+110)*z)
  if master then
   nameplate('Master',x+80*z,y+2061*z,240*z,72*z,z)
   A.hit({key=guid..'select',kind='button',navigation=true,label='Select Master',
    click=function()A.select(t)end},x+44*z,y+2061*z,312*z,72*z)
   return 2172*z
  end
  local folder=value('I_FOLDERDEPTH')>0
  local armed=value('I_RECARM')~=0 and value('I_RECMODE')~=2
  local nx,ny,nw,nh=x+80*z,y+2071*z,240*z,50*z
  if folder then A.folder(t,nx,ny,40*z,nh,true);nx=nx+40*z;nw=nw-40*z end
  if A.fold and A.fold.active(t) then
   nw=nw-44*z
   A.fold.button(t,nx+nw,ny,44*z,nh,true)
  end
  nameplate(armed and E.input_name(t) or E.name(t),nx,y+2061*z,nw-(armed and 42*z or 0),72*z,z)
  A.hit({key=guid..'select',kind='button',navigation=true,label='Select Track',
   click=function()A.select(t)end,doubleClick=not armed and function()A.rename(t)end or nil},nx,ny,nw,nh)
  if armed then A.input(t,nx,ny,nw,42*z,true)end
  return 2172*z
 end
end
