-- Output geometry is measured in the input strip's native units. The
-- control bank may compact independently, but the rail and plate never do.
return function(A,dir)
 local E,R,art,g=A.E,A.R,A.art,gfx
 local metal=dofile(dir..'metal737.lua')
 local function round(v)return math.floor(v+.5)end
 local function color(c,a)g.set(c[1]/255,c[2]/255,c[3]/255,a or 1)end
 local function rect(x,y,w,h,c)
  color(c);g.rect(round(x),round(y),round(x+w)-round(x),math.max(1,round(y+h)-round(y)),1)
 end
 local function text(s,x,y,w,h,size,ink,font,bold)
  A.setfont(1,font or 'Segoe UI',math.max(7,round(size)),bold and 98 or 0)
  if g.measurestr(s)>w then
   while #s>0 and g.measurestr(s..'…')>w do s=s:sub(1,(utf8.offset(s,-1) or 1)-1)end
   s=s..'…'
  end
  color(ink);g.x=x;g.y=y;g.drawstr(s,5,x+w,y+h)
 end
 local dark,light={30,28,25},{232,232,223}
 -- Look up the full-width renderer's ink at draw time so the narrow,
 -- Sends and master strips share the same level and pan colours.
 local pan737,bus737={28,24,23},{238,238,240}
 local function outputInk(mode,pan,bus)
  if mode=='Drums' then return art.customInk end
  if mode=='80' then return pan and A.cache.panInk80 or A.cache.levelInk80 end
  if mode=='4000' then return art.sslReadout end
  if mode=='ATB' then return art.atbInk end
  if mode=='Abbey' then return pan and art.abbeyPanInk or art.abbeyLevelInk end
  if mode=='Avalon' then return bus and bus737 or pan737 end
  if mode=='A-Range' then return dark end
  return art.readoutInk
 end
 local function load(slot,name,width)
  if g.getimgdim(slot)~=width then assert(g.loadimg(slot,dir..'classic/'..name..'.png')>=0,name)end
 end
 local function roundPlate(l,u,r,b,rad,c)
  color(c)
  for j=u,b-1 do
   local dy=math.max(0,rad-.5-math.min(j-u,b-1-j))
   local pad=round(rad-math.sqrt(rad*rad-dy*dy))
   g.rect(l+pad,j,r-l-2*pad,1,1)
  end
 end
 local function face737(t,master)
  return not master and E.is_bus(t) and 711 or 708
 end
 -- Narrow, Sends and narrow master use the live full-width hardware.
 local function legend610(pan,cx,cy,z)
  -- Keep the original type while removing the texture around each word.
  local slot=944
  if g.getimgdim(slot)~=160 then
   local dest=g.dest
   g.setimgdim(slot,160,88);g.dest=slot
   art.finish(240,1750,160,88,0,0,160,88)
   g.muladdrect(0,0,160,88,1.10,1.10,1.10,1,-.218,-.218,-.20,0)
   g.dest=dest
  end
  g.mode=1;g.a=1
  g.blit(slot,1,0,0,pan and 44 or 0,160,44,cx-20*z,cy-5.5*z,40*z,11*z)
  g.mode=0
 end
 local function panFace(mode,t,cx,cy,z,master,binding,balance)
  local f=math.max(0,math.min(1,(balance+1)/2))
  g.mode=0;g.a=1
  if mode=='Drums' then art.customPan(cx,cy,z,balance);return 16*z
  elseif mode=='ATB' then art.atbPan(cx,cy,z,balance);return 23*z
  elseif mode=='80' then E.custom80cap(cx,cy,15*z,f,'blue',z,nil,true);return 15*z
  elseif mode=='4000' then
   art.sslDial(cx,cy,art.sslPan,f,z)
   for _,side in ipairs({-1,1})do
    A.text(side<0 and 'L' or 'R',cx+(28*side-7)*z,cy+19*z,14*z,11*z)
   end
   return 21*z
  elseif mode=='Abbey' then
   art.abbeyPan(cx,cy,z,false,f)
   return 190*z
  elseif mode=='Avalon' then
   -- The legends and radial ticks are printed on the metal, under the live cap.
   local slot=master and 709 or face737(t,false)
   if master then load(709,'Avalon-master',375)end
   local sy=2172/2036
   local row=(master and 1256 or 1416)/sy
   local top=master and 1071 or 1255
   g.blit(slot,1,0,112,top,151,row+40-top,cx-75.5*400/375*z,cy+(top-row)*sy*z,151*400/375*z,(row+40-top)*sy*z)
   art.pan737(cx,cy,33*z,balance*math.rad(125))
   return 33*z
  end
  return art.classicPan(mode,false,false,cx,cy,z,binding,f)
 end
 local function plate(mode,t,x,y,w,h,z,master,hit,prev,nextTrack,arrow,narrowEffect)
  local c=E.color(t)
  if mode=='API' then art.api.divider(x,y,z,h/z)end
  local function chevron(left,top,width,height)
   if not arrow then return nil end
   return function(closed)
    local u,v=round(left+width/2),round(top+height/2)
    local r=math.max(2,math.min(4,round(width*.22)))
    if mode=='Drums' then r=math.max(3,math.min(6,round(width*.26))) end
    local d=closed and 1 or -1
    g.line(u-d*r/2,v-r,u+d*r/2,v,1);g.line(u+d*r/2,v,u-d*r/2,v+r,1)
   end
  end
  local folder=not master and R.GetMediaTrackInfo_Value(t,'I_FOLDERDEPTH')>0
  local label=master and 'Master' or E.name(t)
  local ink,darkInk=dark,true
  local l,u,bw,bh,size,font=x,y,w,0,14*z
  local lead=folder and math.min(math.max(8,14*z),w*.25) or 0
  local tail=A.fold.active(t) and math.min(math.max(8,16*z),w*.25) or 0
  -- Custom reserves the full height beside the name, before any Sub-Master fold button.
  local rightFolder=0
  if folder and mode=='Drums' then
   lead=0
   rightFolder=math.min(math.max(15,21*z),w*.36)
   if arrow and label=='Sub-Master' and tail>0 then
    rightFolder=math.max(9,14*z)
    tail=math.max(9,13*z)
   end
  end
  if mode=='80' or mode=='4000' then
   art.stripe(t,x,y+h-(mode=='80' and 36*z or 2+35*z),w,c,z,chevron(x+2*z,y+h-(mode=='80' and 36*z or 2+35*z),8*z,29*z))
   return
  elseif mode=='610' or mode=='Abbey' then
   local large=mode=='Abbey'
   local unit=large and 7.6*z or z
   u=y+(large and 3205 or 518)*z;bh=25*unit
   if not large then
    if not master and not (E.sendPage and E.sendPage(t)) then
     local top=round(y+509*z)
     art.finish(0,1742,440,1,round(x),top,round(x+w)-round(x),round(y+h)-top)
    else rect(x,u-9*z,w,35*z,{101,115,94})end
   end
   art.tape(t,label,x,u,w,bh,tail,lead,nil,false,false,large)
  elseif mode=='Drums' then
   u=math.floor(y+957*z);bh=math.floor(40*z)
   size=16*z
   ink,darkInk=outputInk(mode),false
   if master then label='MASTER'end
  elseif mode=='Avalon' then
   u=y+1932*2172/2036*z;bh=68*2172/2036*z
   local pw=math.min(w-38*z,293*400/375*z)
   art.avalonPlate(face737(t,master),x+w/2,u+bh/2,z,c,pw,bh)
   l=x+(w-pw)/2+pw*.125;bw=pw*.75
   art.name737(label,l+lead,y+2061*z,math.max(1,bw-lead-tail),72*z,z)
   u=y+2071*z;bh=50*z
  elseif mode=='ATB' then
   local function plateRow(a,b,d,e,r,col)
    roundPlate(round(x+a*z),round(y+b*z),round(x+w-d*z),round(y+e*z),round(r*z),col)
   end
   plateRow(5,1388,5,1436,7,{16,16,17});plateRow(7,1389,7,1432,6,c)
   g.set(1,1,1,.34);g.line(x+15*z,y+1390*z,x+w-16*z,y+1390*z);g.a=1
   u=y+1389*z;bh=43*z;l=x+7*z;bw=w-14*z
   ink,darkInk=art.nameInk(c)
   size=math.max(10,20*z);font='Segoe UI Semibold'
   if master then label='MASTER'end
  else
   local L=art.layouts[mode..'-input']
   local a,b,ww,hh=table.unpack(L.name)
   l=x+a*z;u=y+b*z;bw=w-(L.w-ww)*z;bh=hh*z
   if mode=='API' or mode=='ISA' then ink,darkInk=art.api.nameplate(t,l,u,bw,bh);if mode=='ISA' then size=hh*z*.76 end
   else
    rect(l,u,bw,bh,{219,217,199})
    if mode=='A-Range' then rect(l,u+bh-3*z,bw,3*z,c)else size=hh*z*.76;ink={37,38,36} end
   end
  end
  local nameWidth=math.max(1,bw-lead-tail-rightFolder)
  if mode~='610' and mode~='Abbey' and mode~='Avalon' then
   local first,second
   -- Both narrow Custom renderers request arrows, including ordinary tracks
   -- without folder controls. Split multiword names before fitting the font.
   local narrow=mode=='Drums' and arrow and not master
   if narrow or folder and mode=='Drums' and bh>=18 then
    font=font or 'Arial'
    size=narrowEffect and not folder and math.max(9,math.min(12*z,w*.20))
     or math.max(9,math.min(13*z,bh*.42))
    A.setfont(1,font,round(size),98)
    if bh>=18 and (narrow or g.measurestr(label)>nameWidth-5) then
     local best=g.measurestr(label)
     -- Keep the fold arrows clear without truncating the Sub-Master name.
     if narrow and label=='Sub-Master' and best>nameWidth-3 then
      first,second='Sub-','Master'
      best=math.max(g.measurestr(first),g.measurestr(second))
     end
     for i,j in label:gmatch('()%s+()')do
      local a,b=label:sub(1,i-1),label:sub(j)
      local width=math.max(g.measurestr(a),g.measurestr(b))
      if width<best then first,second,best=a,b,width end
     end
     if first then
      size=math.max(8,math.min(size,size*(nameWidth-3)/math.max(1,best)))
      if label=='Sub-Master' then
       size=round(size)
       while size>7 do
        A.setfont(1,font,size,98)
        if g.measurestr(second)<=nameWidth-1 then break end
        size=size-1
       end
      end
     end
    end
   end
   if narrowEffect and not first then
    size=math.max(9,math.min(size,size*math.max(1,nameWidth-3)/math.max(1,g.measurestr(label))))
   end
   if first then
    local line=math.min(bh/2,round(size)+2)
    text(first,l+lead,u+bh/2-line,nameWidth,line,size,ink,font,true)
    text(second,l+lead,u+bh/2,nameWidth,line,size,ink,font,true)
   else text(label,l+lead,u,nameWidth,bh,size,ink,font,narrowEffect)end
  end
  hit('select','button','Select Track',l+lead,u,nameWidth,bh,{navigation=true,click=function()A.select(t)end,
   doubleClick=not master and function()A.rename(t)end or nil})
  if folder then
   local left=rightFolder>0 and l+nameWidth or l
   local width=lead+rightFolder
   A.folder(t,left,u,width,bh,darkInk,chevron(left,u,width,bh))
  end
  if tail>0 then A.fold.button(t,l+bw-tail,u,tail,bh,darkInk)end
 end
 local function background(mode,t,x,y,w,h,z,master)
  if mode=='Drums' then
   local c=E.color(t)
   local function shade(r,g,b,amount)
    return (r+(c[1]-r)*amount)/255,(g+(c[2]-g)*amount)/255,(b+(c[3]-b)*amount)/255
   end
   local r,green,b=shade(47,46,46,.152)
   local br,bg,bb=shade(25,25,26,.096)
   local er,eg,eb=shade(92,88,83,.32)
   local l,u=round(x),round(y)
   local pw,ph=round(x+w)-l,round(y+h)-u
   g.mode=0
   g.set(9/255,9/255,10/255,1);g.rect(l,u,pw,ph,1)
   -- Match the Custom fader and name panels, including their top highlights.
   local function panel(start,finish)
    local first=math.floor(y+start*h/1000)
    local height=start==2 and math.floor(y+finish*h/1000)-first or math.floor((finish-start)*h/1000)
    g.gradrect(l,first,pw,height,r,green,b,1,0,0,0,0,(br-r)/height,(bg-green)/height,(bb-b)/height,0)
    g.set(er,eg,eb,1);g.rect(l,first,pw,math.max(1,math.floor(h/1000)),1)
   end
   panel(2,615);panel(621,952);panel(956,997)
  elseif mode=='Abbey' then
   load(658,'Abbey-lower',1200)
   -- Sample the input's plain metal and use its engraved seam at the native scale.
   rect(x,y,w,h,{194,191,184})
   local seam=round(y+1957*z)
   g.mode=0;g.a=1
   g.blit(658,1,0,1140,257,40,10,round(x),seam,round(x+w)-round(x),math.max(2,round(10*z)))
   rect(x,y+3197*z,w,h-3197*z,{38,36,36})
  elseif mode=='80' then
   local top=round(y+690*z)
   local size=y+h-top
   g.gradrect(round(x),top,round(x+w)-round(x),size,195/255,199/255,201/255,1,0,0,0,0,-33/(255*size),-30/(255*size),-28/(255*size),0)
  elseif mode=='A-Range' then
   rect(x,y+449*z,w,h-449*z,{164,159,152})
   rect(x,y+449*z,w,1,{38,33,35})
  elseif mode=='ISA' then rect(x,y+490*z,w,h-490*z,{63,81,125})
  elseif mode=='API' then rect(x,y+373*z,w,h-373*z,{36,39,49})
  elseif mode=='610' then
   local green={101,115,94}
   local border=math.max(1,round(2*z))
   local last=y+510*z
   rect(x,y,w,last-y,green)
   rect(x+border,y+border,w-2*border,last-y-2*border,{32,32,29})
  elseif mode=='Avalon' then
   local slot=face737(t,master)
   load(slot,slot==711 and 'Avalon-bus' or 'Avalon-input',375)
   local l,r=round(x),round(x+w)
   g.mode=0;g.a=1
   if slot==711 then
    -- Stretch the bus metal once so no repeating seams run across the strip.
    g.blit(slot,1,0,18,1240,339,9,l,round(y),r-l,round(y+h)-round(y))
   else
    for j=round(y),round(y+h)-1,13 do
     g.blit(slot,1,0,18,1240,339,9,l,j,r-l,math.min(13,round(y+h)-j))
    end
   end
   -- Both pan dividers use the same metal finish as the full-width strip.
   local sy=2172*z/2036
   for _,row in ipairs({1252,1418})do
    g.blit(slot,1,0,18,row,339,1,l,round(y+row*sy),r-l,math.max(1,round(2*z)))
   end
  elseif mode=='ATB' then
   rect(x,y+(958-art.atbLift)*z,w,h-(958-art.atbLift)*z,{40,40,42})
   art.atbFinish(round(x),round(y+(958-art.atbLift)*z),round(x+w),round(y+h)-round(y+(958-art.atbLift)*z),round(x+w/2)-round(40*z),z)
   for _,v in ipairs({958,1060})do rect(x+3*z,y+(v-art.atbLift)*z,w-6*z,1,{135,134,131})end
  end
 end
 local function fader(mode,t,x,y,w,h,z,master,hit,sslTravel,layer,offsetY,capScale)
  local cx=x+w/2
  local printOnly=layer=='print'
  local vol=not printOnly and E.control_binding(t,'volume')
  local db=vol and vol.get() or 0;local curve=art.curve(mode);local level=curve[1](db)
  local top,travel,pad,vy,valueX
  local ink,size=outputInk(mode,false),math.max(9,12*h/1037)
  local red=not printOnly and not master and (E.is_bus(t) or E.is_effect(t))
  local function scale(marks,offset,span,fs,c)
   for _,v in ipairs(marks)do
    local yy=top+travel*(1-curve[1](v))
    text(v==-90 and '∞' or tostring(v),cx+offset*z,yy-fs*z*.55,span*z,fs*z*1.1,math.max(8,round(fs*z)),c,'Segoe UI Semibold')
   end
  end
  if mode=='Drums' then
   top,travel,pad,vy=y+644*z,267*z,22*z,y+938*z
   local fx=cx+11*z
   if layer~='live' and layer~='effect' then
    rect(fx-3*z,top-6*z,6*z,travel+12*z,{9,9,10});rect(fx+3*z,top-6*z,z,travel+12*z,ink)
    local marks={12,6,0,-6,-12,-18,-24,-36,-48,-90}
    for _,v in ipairs(marks)do
     local yy=top+travel*(1-curve[1](v))
     rect(fx-19*z,yy,6*z,z,ink);rect(fx+14*z,yy,5*z,z,ink)
    end
    scale(marks,-33,24,12,ink)
   end
   if printOnly then return end
   if layer=='effect' then
    art.customFader(cx+11*capScale,top+travel*(1-level),capScale,false,false,true,t)
   else art.customFader(fx,top+travel*(1-level),z,master,E.is_bus(t),not master and E.is_effect(t),t)end
   size=layer=='effect' and math.min(14*z,w*.22) or 14*z
  elseif mode=='610' then
   local small=not master and not (E.sendPage and E.sendPage(t))
   local d=(small and 55 or 64)*z
   top,travel,pad=y+(small and 417 or 419)*z,d,0
   if not small and layer~='live' then legend610(false,cx,top-11*z,z)end
   if printOnly then return end
   art.dial610(cx-d/2,top,d,z,vol,level)
   vy=top+d+12*z;size=10*z
  elseif mode=='Avalon' then
   top,travel,pad=y+1574*z,426*z,55*z
   -- The printed scale starts at source column 70. Crop only the blank
   -- margin and keep both the scale and cap inside the metal bezel.
   local sx=400*z/375
   local fx=math.max(cx, x+18*z+(187.5-62)*sx)
   if layer~='live' then
    local slot=face737(t,master)
    local sy=2172*z/2036
    local dx=fx-(187.5-62)*sx
    g.a=1;g.blit(slot,1,0,62,1429,167.5,499,dx,y+1429*sy,167.5*sx,499*sy)
   end
   if printOnly then return end
   local u=top+travel*(1-level)-pad
   g.set(0,0,0,.3);g.rect(fx-30*z,u+4*z,67*z,110*z,1)
   metal.fader(fx-33*z,u,z)
  elseif mode=='80' then
   top,travel,pad=y+719*z,h-791*z,18*z
   A.cache.level80(cx+15*z-138*.46*z,top,138*z,travel,db,z,layer)
   vy=y+h-48*z
  elseif mode=='API' then
   local height=art.api.faderHeight*z
   top,pad=y+(art.api.faderTop+20)*z,19*z
   travel=art.api.fader(cx-35*z,top-20*z,70*z,height,db,layer)
   vy=y+583*z;size=9*z
  elseif mode=='4000' then
   local capTop,capH,capW,divider
   travel,capW,capTop,capH,divider=A.cache.master4000(cx+14*z,db,z,sslTravel,layer,offsetY)
   -- Use the unrounded input divider, before the cap snaps to pixels.
   if layer~='live' then color(art.sslReadout);g.line(x,divider,x+w,divider)end
   if printOnly then return end
   pad=capH/2;top=capTop+pad
   vy=top+travel+50*z;size=math.max(10,14*z)
  elseif mode=='A-Range' or mode=='ISA' then
   local stem=mode..'-input';local isa=mode=='ISA'
   for _,c in ipairs(art.layouts[stem].controls)do
    if c.cap then
     local dims=isa and art.isaFader or c.box
     local height,start=dims[4],dims[2]
     if not isa then height,start=art.rangeHeight(start,height)end
     local railX=cx+(isa and -8 or 7)*z
     local offset=isa and dims[3]/2 or c.motion[1]+14
     pad=(isa and 17*117/108 or 94.5/4)*z
     top=y+(start+5)*z+pad
     travel=art.rangeFader(stem,c,railX-offset*z,y+start*z,dims[3]*z,height*z,db,z,true,layer)
     size=10*z
     if isa then vy=y+722*z
     else
      -- Preserve the normal panel's readout offset from the rail at every width.
      valueX=railX+(c.read[1]-dims[1]-offset)*z
      vy=y+(c.read[2]+5)*z
     end
     break
    end
   end
  elseif mode=='Abbey' then
   local left=cx-122*z
   if layer~='live' then
    load(658,'Abbey-lower',1200);load(657,'Abbey-parts',1000)
    g.a=1;g.mode=0;g.blit(658,1,0,930,287,244,1210,left,y+1987*z,244*z,1210*z)
   end
   if printOnly then return end
   top,travel,pad=y+2114*z,936*z,101.5*z
   local cy=top+travel*(1-level)
   local read=db<=-89.95 and '−∞' or math.abs(db)<.05 and '0' or string.format('%+.1f',db)
   local fs=math.max(6,round(39*z))
   A.setfont(1,'Arial',fs)
   while fs>6 and g.measurestr(read)>left-x-2 do fs=fs-1;A.setfont(1,'Arial',fs)end
   color(dark);g.x=x;g.y=cy-34*z;g.drawstr(read,5,left,cy+34*z)
   g.a=1;g.blit(657,1,0,800,red and 120 or 0,158,120,left-27*z,cy-pad,267*z,203*z)
  elseif mode=='ATB' then
   pad=art.caps.faderHeight*z/2;top,travel=y+(1060-art.atbLift)*z+pad,art.atbTravel*z
   local fx=cx-8*z
   if layer~='live' then
    rect(fx-4*z,top-4*z,9*z,travel+8*z,{16,16,18})
    rect(fx-z,top-2*z,3*z,travel+4*z,{3,3,5})
    for j,v in ipairs({17,50,77,104,140,162,184,202,224,241})do
     local yy=top+v*travel/241
     rect(fx-30*z,yy,22*z,(j==2 and 4 or 1.6)*z,light)
     rect(fx+8*z,yy,16*z,(j==2 and 4 or 1.6)*z,light)
     text(({'+5','0','5','10','15','20','25','30','40','∞'})[j],fx+24*z,yy-9*z,26*z,18*z,14*z,ink,'Arial',true)
    end
   end
   if printOnly then return end
   art.caps.fader(master,red,fx-art.caps.knobDiameter*z/2,top+travel*(1-level)-pad,z)
   vy=y+1373*z;size=14*z
  end
  if printOnly then return end
  local upper=top-pad
  hit('volume',mode=='610' and 'knob' or 'fader','Volume',x,upper,w,travel+2*pad,
   {value=db,lo=-90,hi=12,default=0,set=vol.set,travel=travel,toFraction=curve[1],fromFraction=curve[2],doubleClick=function()A.edit_volume(t)end})
  if vy then
   if mode=='A-Range' then art.rangeDisplay(db,valueX,vy-5*z,z)
   elseif mode=='API' then
    local s=db<=-90 and '−∞' or string.format('%.1f',db)
    A.setfont(1,'Segoe UI',math.max(7,round(size)))
    color(ink);g.x=x+w-4*z-g.measurestr(s);g.y=vy-size*.6;g.drawstr(s,4,x+w-4*z,vy+size*.6)
   elseif mode=='610' or mode=='ISA' then
    art.readout(db<=-90 and '-inf' or string.format('%.1f',db),x,vy-5.5*z,w,11*z)
   else text(db<=-90 and '−∞' or string.format((mode=='80' or mode=='Drums') and '%+.1f dB' or '%.1f dB',db),x,vy-size*.6,w,size*1.2,size,ink,mode=='ATB' and 'Arial' or nil,mode=='ATB')end
   hit('volumeText','button','Edit Volume',valueX or x,vy-size*.65,valueX and 26*z or w,size*1.3,{navigation=true,click=function()end,doubleClick=function()A.edit_volume(t)end})
  end
 end
 -- Draw the frame last, after the meter, switches, level and nameplate.
 local function frame(mode,t,x,y,w,h,z,master,source)
  local l,r,u,b=round(x),round(x+w),round(y),round(y+h)
  if mode=='610' or mode=='Abbey' or mode=='4000' then
   local inset=math.max(1,round(2*z))
   local height=math.max(2,round((mode=='Abbey' and 9 or mode=='610' and 3 or 4)*z))
   rect(l+inset,u+inset,r-l-2*inset,height,E.color(t))
  end
  if mode=='610' then
   local n=math.max(1,round(2*z))
   local bottom=round(y+510*z)
   color({101,115,94})
   g.rect(l,u,r-l,n,1);g.rect(l,bottom-n,r-l,n,1)
   g.rect(l,u,n,bottom-u,1);g.rect(r-n,u,n,bottom-u,1)
  elseif mode=='Avalon' then
   -- Preserve all four original corners at input scale. Stretch only
   -- the plain horizontal runs between them to fit the strip width.
   local slot=source or face737(t,master)
   local side=math.max(2,round(16*z))
   local cap=math.max(2,round(14*z))
   g.mode=0;g.a=1
   for k=0,1 do
    local sy=k*(2036-13)
    local dy=k==0 and u or b-cap
    g.blit(slot,1,0,0,sy,15,13,l,dy,side,cap)
    g.blit(slot,1,0,15,sy,345,13,l+side,dy,r-l-2*side,cap)
    g.blit(slot,1,0,360,sy,15,13,r-side,dy,side,cap)
    g.blit(slot,1,0,k*360,13,15,2010,k==0 and l or r-side,u+cap,side,b-u-2*cap)
   end
  end
 end
 -- Build a shared native-size face. Preserve subpixel alignment when the
 -- layout alternates between adjacent pixel widths. No bindings in this layer.
 local function bake(mode,t,x,y,w,h,z,master,travel,base)
  local left,top=round(x),round(y)
  local dx,dy=x-left,y-top
  local iw,ih=round(x+w)-left,round(y+h)-top
  local tint=mode=='Drums' and E.color(t)
  local bus=mode=='Avalon' and not master and E.is_bus(t)
  local state={w,h,z,travel or 0,round(dx*1e6),round(dy*1e6),mode=='610' and E.sendPage and E.sendPage(t)~=nil or false}
  if tint then for i=1,3 do state[#state+1]=tint[i]end end
  local id='rail:'..mode..(master and ':master' or bus and ':bus' or '')..':'..iw..':'..state[5]
  if tint then id=id..':'..table.concat(tint,',',1,3)end
  local function paint(l,u)
   local a,b=l+dx,u+dy
   base(a,b)
   if not master then background(mode,t,a,b,w,h,z,master)end
   fader(mode,t,a,b,w,h,z,master,nil,travel,'print',top-u)
  end
  if A.cache and A.cache.draw then A.cache.draw(id,left,top,iw,ih,state,paint)
  else paint(left,top)end
 end
 local function abbeyGrid(y,z)
  -- Align the last six rows on the master with the channel bank.
  return round(y+1518*z),math.max(1,round(150*z))
 end
 return {bake=bake,legend610=legend610,abbeyGrid=abbeyGrid,panFace=panFace,frame=frame,plate=plate,background=background,fader=fader,ink=outputInk}
end
