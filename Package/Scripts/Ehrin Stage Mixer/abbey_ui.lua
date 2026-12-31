-- Abbey D120 with separate master and channel faceplates.
return function(A,dir)
 local E,R=A.E,A.R
 local lens=dofile(dir..'lenses.lua')(dir)
 local panInk,levelInk={.13*255,.125*255,.145*255},{255,.88*255,.59*255}
 if A.art then A.art.abbeyPanInk=panInk;A.art.abbeyLevelInk=levelInk end
 local parts=657
 local function masterScale(x,y,z)
   local cx,cy=0,0
   local labels={[0]='A',[2]='30°',[4]='15°',[7]='C',[10]='15°',[12]='30°',[14]='B'}
   local function legend(s,u,v,size)
    A.setfont(1,'Arial Narrow',math.max(7,math.floor(size*z+.5)),string.byte('b'))
    gfx.x,gfx.y=x+u*z-gfx.measurestr(s)/2,y+v*z-gfx.texth/2
    gfx.drawstr(s)
   end
   gfx.set(panInk[1]/255,panInk[2]/255,panInk[3]/255,1)
   for i=0,14 do
    local a=math.rad(-130+260*i/14)
    local dx,dy=math.sin(a),-math.cos(a)
    local outer=labels[i] and 134 or 124
    for j=-1,1 do
     gfx.line(x+(cx+110*dx+j*dy)*z,y+(cy+110*dy-j*dx)*z,
      x+(cx+outer*dx+j*dy)*z,y+(cy+outer*dy-j*dx)*z,1)
    end
    if labels[i] then legend(labels[i],cx+158*dx,cy+158*dy,31)end
   end
   legend('PAN',cx,cy+181,43)
 end
 local function panFace(x,y,z,master,f)
  local r=(master and 168 or 190)*z
  gfx.a=1;gfx.mode=0
  gfx.blit(parts,1,math.rad(-130+260*f),400,0,200,200,x-r,y-r,2*r,2*r)
 end
 if A.art then
  function A.art.abbeySendPan(x,y,z,f)
   if gfx.getimgdim(parts)~=1000 then assert(gfx.loadimg(parts,dir..'classic/Abbey-parts.png')>=0)end
   local unit=380*z/60
   gfx.set(57/255,50/255,44/255,1)
   for i=-5,5 do
    local a=math.rad(i*27)
    gfx.circle(x+26*unit*math.sin(a),y-26*unit*math.cos(a),1.15*unit,1,1)
   end
   panFace(x,y,z,false,f)
  end
  function A.art.abbeyPan(x,y,z,master,f)
   if gfx.getimgdim(parts)~=1000 then assert(gfx.loadimg(parts,dir..'classic/Abbey-parts.png')>=0)end
   if master then masterScale(x,y,z)
   else
    -- The channel scale crosses the join between the two panel images.
    if gfx.getimgdim(656)~=1200 then assert(gfx.loadimg(656,dir..'classic/Abbey-panels.png')>=0)end
    gfx.mode=0;gfx.a=1
    gfx.blit(656,1,0,570,1580,414,120,x-207*z,y-200*z,414*z,120*z)
    gfx.blit(658,1,0,570,0,414,220,x-207*z,y-80*z,414*z,220*z)
   end
   panFace(x,y,z,master,f)
  end
 end
 local levels={-90,-40,-30,-20,-15,-10,-5,0,5,12}
 local function interpolate(n,a,b)
  if n<=a[1] then return b[1] end
  for i=2,#a do
   if n<=a[i] then return b[i-1]+(n-a[i-1])*(b[i]-b[i-1])/(a[i]-a[i-1]) end
  end
  return b[#b]
 end
 local marks={0,104,208,312,416,520,624,728,832,936}
 local vuLevels={-20,-10,-7,-5,-3,-2,-1,0,1,2,3}
 local vuScale={0,1,2,3,4,5,6,7,8,9,10}
 local recovery={'100 ms','250 ms','500 ms','1 s','2 s','5 s'}
 local needles=setmetatable({},{__mode='k'})
 local pivot,arcY=305,.78
 local effectKeys={plugins=0,polarity=1,sends=2,solo=3,routing=4,mute=5,monitor=6,record=7}
 return function(t,x,y,z,master,previousTrack,nextTrack)
  local effect=not master and E.is_effect and E.is_effect(t)
  local origin=x
  -- The right section starts at 540 on the original 1200-unit artwork.
  if effect then x=x-540*z end
  local panel,lower=master and 659 or 656,master and 660 or 658
  local width=master and 720 or 1200
  local half=master and 1480 or 1700
  local stem=master and 'Abbey-master' or 'Abbey-panels'
  local bottom=master and 'Abbey-master-lower' or 'Abbey-lower'
  if gfx.getimgdim(panel)~=width then
   assert(gfx.loadimg(panel,dir..'classic/'..stem..'.png')>=0,'Missing Abbey panel')
   assert(gfx.loadimg(lower,dir..'classic/'..bottom..'.png')>=0,'Missing Abbey fader panel')
  end
  if gfx.getimgdim(parts)~=1000 then
   assert(gfx.loadimg(parts,dir..'classic/Abbey-parts.png')>=0,'Missing Abbey controls')
  end
  local guid=R.GetTrackGUID(t)
  local function val(k)return R.GetMediaTrackInfo_Value(t,k)end
  local function hit(k,item,l,u,w,h)
   item.key=guid..k;item.track=t
   A.hit(item,x+l*z,y+u*z,w*z,h*z)
  end
  local function blit(slot,sx,sy,w,h,l,u,angle)
   gfx.blit(slot,1,angle or 0,sx,sy,w,h,x+l*z,y+u*z,w*z,h*z)
  end
  gfx.a=1;gfx.mode=0
  if effect then
   -- Share the static face across effect tracks. The needle remains live.
   local face=947
   if gfx.getimgdim(face)~=660 then assert(gfx.loadimg(face,dir..'classic/Abbey-effect.png')>=0,'Missing Abbey effect plate')end
   local seam=math.floor(1700*z+.5)
   gfx.blit(face,1,0,0,0,660,1700,origin,y,660*z,seam)
   gfx.blit(lower,1,0,540,0,660,1700,origin,y+seam,660*z,math.ceil(3400*z)-seam)
  else
   blit(panel,0,0,width,half,0,0)
   blit(lower,0,0,width,half,0,half)
  end
  local function toggle(n,cy,names)
   local key='abbey_'..n
   local b=E.control_binding(t,key)
   local v=math.floor(b.get()+.5)
   local face=n==0 and (v==0 and 2 or 0) or v
   lens('Switch',x+28*z,y+(cy-148)*z,200*z,296*z,face)
   hit(key,{kind='button',tooltip=true,label=names[v+1],click=function()E.control_button(t,key)end},24,cy-149,336,298)
   return v
  end
  local function knob(n,title,cx,cy,cap,first,last)
   local key=n and 'abbey_'..n or 'pan'
   local b=E.control_binding(t,key)
   local v=b.get()
   local f=(v-b.lo)/(b.hi-b.lo)
   local radius=master and 168 or 190
   if not n then panFace(x+cx*z,y+cy*z,z,master,f)
   else gfx.blit(parts,1,math.rad(first+f*(last-first)),cap*200,0,200,200,x+(cx-radius)*z,y+(cy-radius)*z,2*radius*z,2*radius*z) end
   hit(key,{kind='knob',label=title,lo=b.lo,hi=b.hi,value=v,default=b.default or 0,
    options=n==5 and recovery or nil,set=b.set,eqReset=n~=nil,resetOnDoubleClick=n==nil,tooltip=true,
    help=title..'  '..(n==5 and recovery[math.floor(v+.5)] or string.format('%.1f',v)),
    dragSteps=n==5 and 6 or (n==6 or n==7) and 11 or nil},master and 25 or cx<540 and 10 or 550,cy-198,master and 376 or cx<540 and 520 or 640,388)
  end
  if master then
   local values=E.meter_read() or {}
   -- Two moving coils and an independent vertical integrated loudness gauge.
   for i,key in ipairs({'m','s'})do
    local pivot=339+(i-1)*408
    local f=math.max(0,math.min(1,((values[key] or -48)+48)/48))
    local a=math.rad(-54+108*f)
    local dx,dy=math.sin(a),-math.cos(a)
    gfx.set(.15,.10,.08,1)
    for offset=-1,1 do
     gfx.line(x+(360+offset+29*dx)*z,y+(pivot+29*dy)*z,
      x+(360+offset+289*dx)*z,y+(pivot+289*dy)*z,1)
    end
   end
   -- Offset the integrated meter to clear the reset key above the rail.
    local function move(slot,top,sy,h)
     local u=math.floor(y+top*z)
     local b=math.ceil(y+(top+h)*z)
     gfx.blit(slot,1,0,588,sy,99,h,math.floor(x+426*z),u,math.ceil(180*z),b-u)
     gfx.blit(slot,1,0,133,sy,457,h,x+24*z,u,421*z,b-u)
    end
    move(panel,817,817,663)
    move(lower,1480,0,258)
   local meterX=x-112*z
   local position=887-14.5*math.max(-48,math.min(0,values.i or -48))
   gfx.set(.14,.09,.055,.52)
   gfx.rect(meterX+173*z,y+(position+6)*z,151*z,9*z,1)
   gfx.set(.23,.13,.075,1)
   gfx.rect(meterX+173*z,y+(position-5)*z,151*z,10*z,1)
   gfx.set(1,.9,.62,1)
   gfx.rect(meterX+174*z,y+(position-4)*z,150*z,2*z,1)
   -- Center the pan scale over the two columns of master switches.
   local cx,cy=213,1940
   masterScale(x+cx*z,y+cy*z,z)
   knob(nil,'Pan',cx,cy,2,-130,130)
  else
   if effect then
    local peak=math.max(R.Track_GetPeakInfo(t,0),R.Track_GetPeakInfo(t,1))
    local target=interpolate(E.amp_db(peak)+18,vuLevels,vuScale)
    local now=R.time_precise()
    local state=needles[t] or {}
    local old=state.single or target
    state.single=target+(old-target)*math.exp(-(now-(state.time or now))/(target>old and .065 or .22))
    state.time=now;needles[t]=state
    local a=math.rad(-48+9.6*state.single)
    local dx,dy=math.sin(a),-math.cos(a)
    gfx.set(.16,.13,.12,1)
    for i=-1,1 do
     gfx.line(origin+(330+28*dx+i)*z,y+(pivot+28*dy*arcY)*z,origin+(330+269*dx+i)*z,y+(pivot+269*dy*arcY)*z,1)
    end
   else
   local mono=toggle(0,960,{'Stereo','Mono'})==1
   local left,right=E.abbey_peaks(t)
   if mono then left=math.max(left,right);right=left end
   local now=R.time_precise()
   local state=needles[t] or {time=now}
   if mono then state[2]=state[1] end
   for i,peak in ipairs({left,right})do
    -- 0 VU corresponds to -18 dBFS on both mirrored scales.
    local target=interpolate(E.amp_db(peak)+18,vuLevels,vuScale)
    local old=state[i] or target
    state[i]=target+(old-target)*math.exp(-(now-state.time)/(target>old and .065 or .22))
    local a=math.rad(-41+8.2*state[i])
    local cx=i==1 and 96 or 1104
    local dx,dy=(i==1 and 1 or -1)*math.cos(a),-math.sin(a)
    gfx.set(.13,.09,.07,1)
    for offset=-1,1 do
     gfx.line(x+(cx+43*dx)*z,y+(378+offset+43*dy)*z,x+(cx+417*dx)*z,y+(378+offset+417*dy)*z,1)
    end
   end
   state.time=now;needles[t]=state
   knob(1,'Spread (dB)',232,1380,2,-100,100/3)
   knob(2,'Input Gain (dB)',201,1780,0,-135,135)
   toggle(3,2160,{'Dynamics Out','Compressor','Limiter'})
   knob(4,'Hold',201,2580,3,-130,130)
   knob(5,'Recovery',175,2980,0,0,80)
   knob(6,'Treble (dB)',777,980,1,-75,75)
   knob(7,'Bass (dB)',777,1380,1,-75,75)
   end
   knob(nil,'Pan',777,1780,2,-130,130)
  end
  local function button(key,title,index,on,action)
   local size=master and 188 or 180
   local left=(master and 25 or 561)+index%2*size
   local top=(master and 2183 or 2617)+math.floor(index/2)*size
   if effect then
    local pos=effectKeys[key]
    left,top=561+pos%2*180,2437+math.floor(pos/2)*180
   elseif index>=6 then left,top,size=366,index==6 and 884 or 2084,152 end
   local face=({routing='Route',monitor=on==2 and 'MonAuto' or 'Mon',record='Rec4000'})[key] or title
   lens(face,x+left*z,y+top*z,size*z,size*z,on,key=='solo' and val('B_SOLO_DEFEAT')~=0)
   if on=='bypass' then E.bypassFace('Abbey',x+left*z,y+top*z,size*z,size*z)end
   hit(key,{label=title,tooltip=true,kind=key=='routing' and 'routing' or 'button',navigation=action~=nil,
    click=action or function()E.control_button(t,key)end},left,top,size,size)
  end
  button('routing','Routing',master and 0 or 2,A.routing(t),function()E.open_routing(t)end)
  button('sends','Sends',master and 1 or 0,A.sendsOpen(t),function()A.sends(t)end)
  button('plugins','FX',master and 2 or 7,E.plugin_lamp(t),function()R.TrackFX_Show(t,0,1)end)
  if master then
   button('mono','Mono',3,R.GetToggleCommandState(40917)==1,function()R.Main_OnCommand(40917,0)end)
   lens('Reset',x+458*z,y+1528*z,188*z,188*z,false)
   hit('RESET',{label='Reset',kind='button',navigation=true,click=E.meter_reset},458,1528,188,188)
--@windows
   local left,top=25,2559
   lens('Pre',x+left*z,y+top*z,188*z,188*z,E.tapeIn)
   A.setfont(1,'Arial Narrow',math.floor(61*z+.5),98)
   gfx.set(.15,.15,.14,1)
   E.center_caption('TAPE',x+(left+94)*z,y+(top+94)*z)
   hit('viewTape',{label='Tape',kind='button',navigation=true,click=E.toggleTape},left,top,188,188)
--@endwindows
   button('mute','Cut',5,val('B_MUTE')~=0,function()R.CSurf_OnMuteChange(t,-1)end)
  else
   local mon=math.floor(val('I_RECMON'))
   button('monitor','Monitor: '..({'Off','On','Auto (Tape Style)'})[mon+1],4,mon~=0 and mon)
   button('polarity','Polarity',6,val('B_PHASE')~=0)
   button('solo','Solo',1,val('I_SOLO')~=0)
   button('mute','Cut',3,val('B_MUTE')~=0)
   button('record','Record Arm',5,val('I_RECARM')~=0 and val('I_RECMODE')~=2)
  end
  local vol=E.control_binding(t,'volume')
  local v=vol.get()
  local travel=marks[#marks]
  local function fraction(db)return interpolate(db,levels,marks)/travel end
  local function db(f)return interpolate(f*travel,marks,levels)end
  -- The two plate heights fit the same window. Match vertical geometry in screen pixels.
  local fit=master and 2960/3400 or 1
  local cy=(3050-travel*fraction(v))*fit
  -- Leave the entire value to the left of the cap's inner edge.
  local center=master and 510 or 1010
  local rh=34*fit
  -- Keep the engraved outline visible on both sides of the scale.
  gfx.set(.12,.115,.115,1)
  gfx.rect(x+(center-38)*z,y+(cy-rh)*z,98*z,2*rh*z,1)
  local read=v<=-89.95 and '−∞' or math.abs(v)<.05 and '0' or string.format('%+.1f',v)
  local fontSize=math.max(6,math.floor(39*fit*z+.5))
  A.setfont(1,'Arial',fontSize)
  while fontSize>6 and gfx.measurestr(read)>96*z do
   fontSize=fontSize-1;A.setfont(1,'Arial',fontSize)
  end
  gfx.set(levelInk[1]/255,levelInk[2]/255,levelInk[3]/255,1)
  gfx.x,gfx.y=x+(center-38)*z,y+(cy-rh)*z
  gfx.drawstr(read,5,x+(center+60)*z,y+(cy+rh)*z)
  local capH=203*fit
  gfx.blit(parts,1,0,800,(master or E.is_bus(t)) and 120 or 0,158,120,x+(master and 403 or 903)*z,y+(cy-capH/2)*z,267*z,capH*z)
  hit('volume',{kind='fader',label='Volume',value=v,lo=vol.lo,hi=vol.hi,default=0,set=vol.set,
   travel=travel*fit*z,toFraction=fraction,fromFraction=db},master and 432 or 932,2005*fit,258,1160*fit)
  local armed=not master and val('I_RECARM')~=0 and val('I_RECMODE')~=2
  local folder=not master and val('I_FOLDERDEPTH')>0
  local unit=master and 6 or 7.6
  local scale=z*unit
  local tapeTop=master and 2805 or 3205
  local top=y+tapeTop*z
  local name=master and 'Master' or armed and E.input_name(t) or E.name(t)
  if effect then x,width=origin,660 end
  local tail,inset,foldWidth=A.tape(t,name,x,top,width*z,scale,armed,folder,previousTrack,nextTrack,true,2*half*z)
  local left=inset*unit
  hit('select',{kind='button',navigation=true,label=master and 'Select Master' or 'Select Track',
   click=function()A.select(t)end,doubleClick=not master and not armed and function()A.rename(t)end or nil},left,tapeTop,width-left-(foldWidth or 0)*unit,25*unit)
  if armed then A.input(t,x+left*z,top+8*scale,(width-left)*z-tail*scale,9*scale,true)end
  return 2*half*z
 end
end
