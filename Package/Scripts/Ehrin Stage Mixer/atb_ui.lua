-- Compact ATB. Cache the printed panel and caps, then draw live controls over it.
return function(A,dir)
 local R,E=A.R,A.E
  local function color(c,a,l)
   l=l or 1;gfx.set((c>>16)*l/255,((c>>8)&255)*l/255,(c&255)*l/255,a or 1)
  end
  local function capFace(x,y,r,c)
   for j=-math.ceil(r),math.ceil(r) do
    for k=-math.ceil(r),math.ceil(r) do
     local u,v=k/r,j/r
     local d=math.sqrt(u*u+v*v)
     if d<1+.5/r then
      local slope=(.35*u+v)
      local light=.93+.21*slope-.06*(1-d)
      if d>.71 then light=1-.32*slope end
      color(c,math.min(1,.5+r*(1-d)),light)
      gfx.rect(x+k,y+j,1,1)
     end
    end
   end
  end
 local colors={0xc3c7bb,0xc3c7bb,0xc3c7bb,0xc3c7bb,0xd4d6c5,0x8f304b,0x953345,0xc8c7b9}
 local function atbKey(i,x,y,z,down,defeat)
   color(0x080808,.56);gfx.circle(x+z,y+2*z,9*z,1,1)
   capFace(x,y,10*z,defeat and 0xff5346 or i==3 and not down and 0x949798 or colors[i])
   -- Defeat is a steady red indication. Neither a changing Solo value
   -- nor the held mouse button should shade the defeated cap.
   down=down and not defeat or false
   if down then
    color(0,.47);gfx.circle(x,y,10*z,1,1)
    color(0x090909,.48);gfx.line(x-6*z,y-6*z,x+6*z,y-6*z,1)
    color(0xece9dc,.24);gfx.line(x-4*z,y+7*z,x+4*z,y+7*z,1)
   end
   gfx.a=1
   return down
 end
 local paper=0xece9dc
 if A.art then
  A.art.atbKey=atbKey
  A.art.atbInk={paper>>16,(paper>>8)&255,paper&255}
 end
 local slot=710
 local caps=dofile(dir..'atb_caps.lua')
 -- The physical scale ends at +5. Keep REAPER's full +12 dB travel above it.
 local levels={12,5,0,-5,-10,-15,-20,-25,-30,-40,-90}
 local lift=48
 local separator=1060-lift
 local topCenter=separator+caps.faderHeight/2
 local scale={0,17,50,77,104,140,162,184,202,224,241} -- offsets below +12 dB
 local travel=scale[#scale]+lift
 if A.art then A.art.atbLift=lift;A.art.atbTravel=travel end
 for i,v in ipairs(scale)do scale[i]=v*travel/241 end
 local function interpolate(v,from,to)
  for i=2,#from do
   if from[1]>from[#from] and v>=from[i] or from[1]<from[#from] and v<=from[i] then
    local f=math.max(0,(v-from[i-1])/(from[i]-from[i-1]))
    return to[i-1]+f*(to[i]-to[i-1])
   end
  end
  return to[#to]
 end
 local function fraction(v)return 1-interpolate(v,levels,scale)/travel end
 local function db(f)return interpolate((1-f)*travel,scale,levels)end
 -- Store only the ATB display order. REAPER send indices can change.
 local slotKey='P_EXT:EhrinStageMixer.atbSends'
 local function sendSlots(t)
  local sends=E.sends(t)
  local _,saved=R.GetSetMediaTrackInfo_String(t,slotKey,'',false)
  local counts,byId,slots,ids,used={},{},{},{},{}
  for _,send in ipairs(sends)do
   local id=send.guid
   counts[id]=(counts[id] or 0)+1
   send.atbId=id..':'..counts[id]
   byId[send.atbId]=send
  end
  for id in (saved or ''):gmatch('[^|]+')do
   ids[#ids+1]=id
   slots[#ids]=byId[id]
   used[id]=true
  end
  -- Unfilled slots follow the remaining sends. Missing saved sends stay blank.
  local nextSend=1
  for i=1,4 do
   if not ids[i] or ids[i]=='-' then
    while sends[nextSend] and used[sends[nextSend].atbId] do nextSend=nextSend+1 end
    slots[i]=sends[nextSend]
    ids[i]=slots[i] and slots[i].atbId or '-'
    nextSend=nextSend+1
   end
  end
  local function choose(i)
   local menu={}
   for j,send in ipairs(sends)do
    menu[j]=(send==slots[i] and '!' or '')..(send.index+1)..' · '..send.name:gsub('[|<>#!]',' ')
   end
   menu[#menu+1]='Reset A1–A4 Assignments'
   menu[#menu+1]='Open Routing'
   gfx.x,gfx.y=gfx.mouse_x,gfx.mouse_y
   local n=gfx.showmenu(table.concat(menu,'|'))
   if n==#menu then return E.open_routing(t) end
   local value=''
   if sends[n] then
    local id=sends[n].atbId
    for j=1,4 do if ids[j]==id then ids[j]=ids[i] end end
    ids[i]=id
    value=table.concat(ids,'|')
   elseif n~=#menu-1 then return end
   if value~=saved then
    R.GetSetMediaTrackInfo_String(t,slotKey,value,true)
    R.MarkProjectDirty(0)
   end
  end
  return slots,choose
 end
 -- Cache the fitted name and contrast choice independently of the live meters.
 local plateInset,nameTop,nameHeight=7,1389,43
 local charcoal,gray={41,43,45},{182,185,187}
 local names=setmetatable({},{__mode='k'})
 local bold=string.byte('b')
 local function linear(v)
  v=v/255
  return v<=.04045 and v/12.92 or ((v+.055)/1.055)^2.4
 end
 -- Custom and ATB nameplates share these foregrounds and luminance cutoff.
 local function nameInk(c)
  local dark=.2126*linear(c[1])+.7152*linear(c[2])+.0722*linear(c[3])>=.17
  return dark and charcoal or gray,dark
 end
 if A.art then A.art.nameInk=nameInk end
 local function truncate(name,available)
  local shown=name
  if gfx.measurestr(shown)>available then
   local lo,hi=0,utf8.len(name) or 0
   while lo<hi do
    local mid=(lo+hi+1)//2
    local part=name:sub(1,utf8.offset(name,mid+1)-1)..'…'
    if gfx.measurestr(part)<=available then lo=mid else hi=mid-1 end
   end
   shown=name:sub(1,utf8.offset(name,lo+1)-1)..'…'
  end
  return shown
 end
 local function fitName(t,name,c,width,z)
  local n=names[t]
  if n and n.name==name and n.width==width and n.z==z and
   n.r==c[1] and n.g==c[2] and n.b==c[3] then return n end
  local ink,dark=nameInk(c)
  local size=math.max(8,math.floor(21*z+.5))
  local available=width*z+1e-6
  A.setfont(1,'Segoe UI Semibold',size)
  local measured=gfx.measurestr(name)
  if measured>available then
   size=math.max(8,math.floor(size*available/measured))
   A.setfont(1,'Segoe UI Semibold',size)
  end
  local shown=truncate(name,available)
  n={name=name,width=width,z=z,r=c[1],g=c[2],b=c[3],dark=dark,ink=ink,size=size,shown=shown}
  names[t]=n
  return n
 end
 -- These images contain no track values, callbacks or control state.
 local faces={channel={},bus={},effect={},master={}}
 local needles=setmetatable({},{__mode='k'})
 local function rnd(x)return math.floor(x+.5)end
 local black=0x424243
 local function knobShadow(x,y,z)
  gfx.set(0,0,0,.14)
  for i=6,1,-1 do gfx.circle(x,y,(caps.knobDiameter/2+i)*z,1,1)end
  gfx.a=1
 end
 if A.art then A.art.atbShadow=knobShadow end
 local function hardware(px,py,z,W)
  local function line(x,y,u,v,c,a)
   color(c,a);gfx.line(px(x),py(y),px(u),py(v),1)
  end
  local function rect(x,y,w,h,c,a)
   color(c,a);gfx.rect(px(x),py(y),math.max(1,px(x+w)-px(x)),math.max(1,py(y+h)-py(y)),1)
  end
  local function disk(x,y,r,c,l,a)
   color(c,a,l);gfx.circle(px(x),py(y),r*z,1,1)
  end
  local rule=0xb4b3a9
  local function txt(x,y,s,h,c)
   A.setfont(1,'Arial',math.max(math.min(9,rnd(19*z)),rnd((h or 15)*z)),98)
   color(c or paper);local w,t=gfx.measurestr(s)
   gfx.x=math.min(px(W)-rnd(3*z)-rnd(w),px(x)-rnd(w/2));gfx.y=py(y)-rnd(t/2);gfx.drawstr(s)
  end
  local function knob(x,y,c,label)
   local r=caps.knobDiameter/2
   knobShadow(px(x+2),py(y+5),z)
   if label~=false then
    for i=-5,5 do
     local t=i*.49;local u,v=math.sin(t),-math.cos(t)
     line(x+u*(r+6),y+v*(r+6),x+u*(r+(i==0 and 12 or 8)),y+v*(r+(i==0 and 12 or 8)),paper,.88)
    end
   end
   disk(x,y,r+1,0x0e0e0e);disk(x,y,r,c,.45);disk(x,y-2,r-1,c,1.3)
   disk(x,y-1,r-2,c,.92)
   for j=1,80 do
    local t=j*math.pi/40
    color(c,1,1+.075*math.cos(2*t+1)-.09*math.sin(t))
    gfx.triangle(px(x),py(y-1),px(x+(r-3)*math.cos(t)),py(y-1+(r-3)*math.sin(t)),px(x+(r-3)*math.cos(t+.09)),py(y-1+(r-3)*math.sin(t+.09)))
   end
   if label then txt(x,y+r+17,label=='ATTACK' and z<.6 and 'ATK' or label=='RELEASE' and z<.6 and 'REL' or label,14)end
  end
  local function pointer(cx,cy,a)
   local u,v=math.sin(a),-math.cos(a)
   for j=-1,1 do
    local dx,dy=j*v*.95,j*u*.95
    line(cx+dx+3*u,cy-dy+3*v,cx+dx+18*u,cy-dy+18*v,paper)
   end
  end
  local function panFace()
   knob(40,1011,black,false)
   for n=-5,5 do local a=n*.46;rect(39+29*math.sin(a),1010-29*math.cos(a),1.8,1.8,paper)end
   txt(40,971,'C',14);txt(14,1037,'L',14);txt(65,1037,'R',14)
   txt(40,1049,'PAN',13)
  end
  return line,rect,disk,txt,knob,pointer,panFace,rule
 end
 local function finish(left,top,right,h,origin,z)
  for j=left,right-1 do
   color(0xffffff,.018+.012*math.cos((j-origin)*.021/z));gfx.rect(j,top,1,h)
  end
 end
 local function panHardware(cx,cy,z)
   -- Round in panel coordinates, exactly as the cached full strip does.
   local left,top=rnd(cx)-rnd(40*z),rnd(cy)-rnd(1011*z)
   local function px(u)return left+rnd(u*z)end
   local function py(v)return top+rnd(v*z)end
   local _,_,_,_,_,pointer,panFace=hardware(px,py,z,80)
   return pointer,panFace
 end
 if A.art then
  A.art.atbFinish=finish
  function A.art.atbPan(cx,cy,z,balance)
   local pointer,panFace=panHardware(cx,cy,z)
   panFace()
   pointer(40,1011,balance*math.rad(128))
  end
 end
 return function(t,x,y,z,master,layoutWidth)
  if gfx.getimgdim(slot)~=1100 then
   assert(gfx.loadimg(slot,dir..'classic/ATB.png')>=0,'Missing ATB.png')
  end
  local effect=not master and E.is_effect and E.is_effect(t) or false
  local bus=not master and not effect and E.is_bus(t)
  local guid=R.GetTrackGUID(t)
  local function value(k)return R.GetMediaTrackInfo_Value(t,k)end
  local shift=0
  local function hit(key,item,left,top,w,h)
   item.key=guid..key;item.track=t
   A.hit(item,x+left*z,y+(top-shift)*z,w*z,h*z)
  end
  local W=layoutWidth or (z<.6 and 154 or 140)
  local extra=W-140
  local X,Y=x,y
  local function px(x)return rnd(X+x*z)end
  local function py(y)return rnd(Y+(y-shift)*z)end
  local line,rect,disk,txt,knob,pointer,panFace,rule=hardware(px,py,z,W)
  -- Draw after the cached face so routing changes and renames appear immediately.
  local function sendLabel(i,cy,send)
   local s=send and send.name
   if not s or s=='' then return txt(107+extra,cy+20,'AUX '..i,13)end
   local l,r=px(63),px(W-4)
   local size=math.max(8,rnd(14*z))
   A.setfont(1,'Arial',size,98)
   local measured=gfx.measurestr(s)
   if measured>r-l and size>8 then
    A.setfont(1,'Arial',math.max(8,math.floor(size*(r-l)/measured)),98)
   end
   s=truncate(s,r-l)
   color(paper)
   gfx.x,gfx.y=l,py(cy+10)
   gfx.drawstr(s,5,r,py(cy+30))
  end
  local function sep(y)line(3,y,W-3,y,rule,.85)end
  local red,white,blue,green=0x953345,0xc8c7b9,0x364977,0x217860
  local axis=119+extra
  local function key(x,y,c)
   disk(x+1,y+2,9,0x080808,1,.56)
   capFace(px(x),py(y),10*z,c)
  end
  local function side(y,s,c)
   key(axis,y,c);txt(85+extra*.5,y,s,s=='Ø' and 21 or 15)
  end
  local function vu(y,master)
   gfx.a=1
   if master then
    gfx.blit(710,1,0,565,35,245,195,px(4),py(y+19),px(W-4)-px(4),77*z)
   else gfx.blit(710,1,0,25,0,225,140,px(2),py(y),px(W-2)-px(2),96*z) end
  end
  local function paint(l,top)
   X,Y=l,top
   gfx.mode=0
   rect(0,0,W,1440,0x28282a)
   finish(px(0),py(0),px(W),rnd(1440*z),X,z)
   if master then
    for k,v in ipairs{'MOMENTARY','SHORT-TERM'}do
     local y=(k-1)*290
     vu(y,true);txt(W/2,y+184,v..' LUFS',14)
    end
    sep(560)
    txt(W/2,596,'INTEGRATED',15);txt(W/2,690,'TRUE PEAK',15)
--@windows
    txt(W*.27,804,'RESET',16);key(W*.27,834,white);txt(W*.73,804,'TAPE',16);key(W*.73,834,white)
--@endwindows
--@portable     txt(W*.5,804,'RESET',16);key(W*.5,834,white)
   else
    vu(0,false)
    shift=lift
    if not effect then
     knob(40,203,0xe57291,'TRIM')
     side(169,'PRE IN',red);side(206,'LINE',white)
    end
    side(effect and 171 or 244,'Ø',white)
    if effect then sep(201)end
    if not effect then
     line(3,272,69,272,rule);line(69,272,99,302,rule);line(99,302,W-3,302,rule)
     local function pushIcon(x,y,h)
      line(x-12,y,x-7,y,paper);line(x-7,y,x-7,y-h,paper)
      line(x-7,y-h,x+7,y-h,paper);line(x+7,y-h,x+7,y,paper)
      line(x+7,y,x+12,y,paper)
     end
     for k=1,6 do
      local y=314+(k-1)*72
      local sweep=k==2 or k==4
      knob(40,y,black,false)
      for n=-5,5 do
       local a=n*.46
       if n~=0 then
        color(paper,.9)
        local d=math.max(1,rnd(z*1.7))
        gfx.rect(px(40+math.sin(a)*26)-d//2,py(y-math.cos(a)*26)-d//2,d,d,1)
       end
      end
      if sweep then
       txt(40,y-29,k==2 and '6k' or '600',13)
       txt(18,y+28,k==2 and '1k' or '100',13)
       txt(z<.6 and 54 or 57,y+29,k==2 and '15k' or '1.5k',13)
       local x=z<.6 and 86 or 81
       line(x-9,y,x,y,paper);line(x,y,x,y+18,paper)
       txt(x+3,y+29,k==2 and 'HI' or 'LO',13);txt(x+3,y+43,'MID',13)
       line(x,y+54,x,y+72,paper);line(x-9,y+72,x,y+72,paper)
      else
       txt(40,y-29,'0',13);txt(12,y-20,'−',14);txt(64,y-20,'+',14)
       txt(18,y+29,'15',13);txt(63,y+29,'15',13)
      end
     end
     pushIcon(86,319,4);txt(axis,317,'12K',13)
     key(axis,340,blue)
     pushIcon(86,368,8);txt(axis,364,'8K',13)
     pushIcon(axis,510,4);txt(axis,521,'120Hz',13)
     key(axis,543,blue)
     txt(axis,565,'60Hz',13);pushIcon(axis,582,8)
     txt(axis,602,'80Hz',13)
     line(axis-15,622,axis-8,614,paper);line(axis-8,614,axis+14,614,paper)
     key(axis,636,blue)
     key(axis,670,blue)
     line(axis,681,axis,689,paper)
     disk(axis,693,6,0x371016)
     disk(axis,693,5,0x661c29);disk(axis-1,691,1.6,0xb4676e)
     txt(axis,709,'EQ IN',13)
     sep(723)
     if bus then
      txt(53,740,'1176',18)
      for j=0,3 do
       knob(28+j%2*(52+extra*.53),786+math.floor(j/2)*98,black,({'INPUT','OUTPUT','ATTACK','RELEASE'})[j+1])
      end
      txt(axis,748,'IN',14);key(axis,772,white)
      txt(axis,836,'GR',14)
      key(axis,909,blue)
     else
      for j=1,4 do
       local y=754+(j-1)*58
       knob(40,y,0x389656,false)
       for n=-5,5 do local a=n*.49;rect(40+25*math.sin(a),y-25*math.cos(a),1.6,1.6,paper)end
       line(71,y,axis-15,y,paper)
       txt(axis,y-19,'+',19);key(axis,y,green)

      end
     end
    end
   end
   shift=lift
   sep(958)
   panFace()
   txt(axis,971,master and 'MONO' or 'SOLO',14)
   txt(94+extra,1047,'MUTE',13)
   disk(axis,1052,4.6,0x85868a);disk(axis-1,1051,2,0xccccbe)
   shift=0
   sep(separator)
   rect(31,topCenter-4,9,travel+8,0x101012);rect(34,topCenter-2,3,travel+4,0x030305)
   disk(35,separator+15,7,0x171719);line(31,separator+15,39,separator+15,rule,.5);line(35,separator+11,35,separator+19,rule,.5)
   for j,s in ipairs{'+5','0','5','10','15','20','25','30','40','∞'}do
    local y=topCenter+scale[j+1]
    rect(5,y,22,j==2 and 4 or 1.6,paper);rect(43,y,16,j==2 and 4 or 1.6,paper)
    txt(72,y,s,14)
   end
   txt(axis,1075,'+10',13)
   disk(axis,1090,5.6,0x4c2020);disk(axis-1,1088,2,0x823737)
   disk(axis,1105,5.6,0x183d2e);disk(axis-1,1103,2,0x37654a)
   txt(axis,1120,'-20',13)
   for k,s in ipairs({'REC','MON','ROUTE','SENDS','FX'})do
    if k>2 or not master then
     local y=1160+(k-1)*45
     txt(axis,y-19,s,13);key(axis,y,k==1 and red or 0xc3c7bb)
    end
   end
  end
  if A.cache then
   local face=master and faces.master or bus and faces.bus or effect and faces.effect or faces.channel
   -- Leave the plate out of the image so a 2160p strip fits a 2048px slot.
   A.cache.draw(face,x,y,W*z,1440*z<=2048 and 1440*z or 1388*z,{W,z},paint)
  else paint(x,y)end
  X,Y=x,y
  -- The static artwork uses unpressed caps. Shade the face and upper edge
  -- for either a latched state or a momentary mouse press.
  local function button(id,label,cy,on,click,cx,left,top,w,h)
   cx=cx or axis
   local down=on or A.held and A.held(guid..id) or false
   -- A cached cap rounds the strip origin and the local center separately.
   -- Draw each output key once, at its live center, just like a narrow strip.
   if id=='solo' or id=='mono' or id=='mute' then
    down=atbKey(id=='mute' and 6 or 5,px(cx),py(cy),z,down,id=='solo' and value('B_SOLO_DEFEAT')~=0)
--@windows
   elseif id=='viewTape' and down then
    disk(cx,cy,14,0xffb02c,1,.23)
    disk(cx,cy,10,0xffaf2a,1,1)
    disk(cx,cy-1,8,0xffdf77,1,1)
    disk(cx-2,cy-4,4,0xfff6cf,1,.76)
--@endwindows
   elseif id=='plugins' and not down then
    capFace(px(cx),py(cy),10*z,0x949798)
   elseif on=='bypass' then
    capFace(px(cx),py(cy),10*z,red)
   elseif down then
    disk(cx,cy,10,0x000000,1,.47)
    line(cx-6,cy-6,cx+6,cy-6,0x090909,.48)
    line(cx-4,cy+7,cx+4,cy+7,paper,.24)
   end
   local utility=cy>=1160
   hit(id,{
    kind=id=='routing' and 'routing' or 'button',tooltip=true,label=label,pressed=down,
    navigation=click~=nil,click=click or function()E.control_button(t,id)end},
    left or axis-26,top or cy-(utility and 27 or 16),w or W-axis+25,h or (utility and 43 or 32))
  end
  local function dial(id,name,cx,cy,b,w,h,unit,help)
   local v=b.get()
   local f=b.log and math.log(v/b.lo)/math.log(b.hi/b.lo) or (v-b.lo)/(b.hi-b.lo)
   pointer(cx,cy,math.rad(256*math.max(0,math.min(1,f))-128))
   hit(id,{kind='knob',label=name,tooltip=true,help=help,eqHelp=id:match('^atb_')~=nil,
    unit=unit,lo=b.lo,hi=b.hi,log=b.log,value=v,default=b.default or 0,set=b.set,resetOnDoubleClick=true},
    cx-w/2,cy-h/2,w,h)
  end
  local function needle(top,a)
   local b=W/2
   local ratio=master and 77/89 or 96/112
   local origin=master and 19 or 0
   line(b+30*math.tan(a),top+origin+(99-origin)*ratio,b+74*math.sin(a),top+origin+(141-99*math.cos(a)-origin)*ratio,0x291812)
  end
  shift=master and 0 or lift
  if master then
   local m=E.meter_read() or {}
   local function fmt(v)return not v and '—' or v<=-99 and '-inf' or string.format('%.1f',v)end
   for i,k in ipairs{'m','s'}do
    local v=m[k]
    local top=(i-1)*290
    needle(top,math.rad(1.6*(math.max(-48,math.min(0,v or -48))+24)))
    txt(W/2,top+224,fmt(v),35)
   end
   txt(W/2,634,fmt(m.i),27);txt(W/2,728,fmt(m.peak),27)
--@windows
   button('RESET','Reset',834,false,function()E.meter_reset()end,W*.27,1,787,W*.5-1,67)
   button('viewTape','Tape',834,E.tapeIn,E.toggleTape,W*.73,W*.5,787,W*.5-1,67)
--@endwindows
--@portable    button('RESET','Reset',834,false,function()E.meter_reset()end,W*.5,W*.25,787,W*.5-1,67)
  elseif not effect then
   local function switch(n,label,cy,inverted)
    local selected=E.atb_binding(t,n).get()>.5
    local down=selected~=(inverted==true)
    button('atb_'..n,label,cy,down)
    return selected
   end
   switch(0,'Saturation In',169)
   -- Line is physically down for parameter 0, released for Mic (1).
   local mic=switch(1,'Line / Mic',206,true)
   local gain=mic and 3 or 2
   dial('atb_'..gain,mic and 'Mic Gain' or 'Line Gain',40,203,E.atb_binding(t,gain),76,82,'dB')
   -- The two shelf selectors have opposite parameter order in the shared JSFX.
   switch(6,'12 / 8 kHz',340,true)
   switch(12,'60 / 120 Hz',543)
   switch(13,'80 Hz High Pass',636)
   if switch(4,'EQ In',670) then
    disk(axis,693,10,0xff2414,1,.1);disk(axis,693,5,0xe51916)
    disk(axis,693,3.3,0xff472d);disk(axis-1,691,1.6,0xffb899)
   end
   local bands={'High Shelf','High Mid Frequency','High Mid','Low Mid Frequency','Low Mid','Low Shelf'}
   for k,n in ipairs{5,8,7,10,9,11}do
    local b=E.atb_binding(t,n)
    dial('atb_'..n,bands[k],40,314+(k-1)*72,b,78,70,b.log and 'Hz' or 'dB')
   end
   if bus then
    local f=E.atb_comp_find(t)
    local on=f>=0 and R.TrackFX_GetEnabled(t,f)
    local function param(i,default)
     if f<0 then return default end
     return (R.TrackFX_GetParam(t,f,i))
    end
    button('busIn','1176 In',772,on,function()E.atb_comp_set(t,nil,not on)end,axis,105+extra,730,34,68)
    local ratio=math.floor(param(4,0)+.5)
    local ratioName=({'4:1','8:1','12:1','20:1','All'})[ratio+1] or '—'
    txt(axis,883,ratioName,14)
    button('busRatio','1176 Ratio '..ratioName,909,false,function()E.atb_comp_set(t,4,(ratio+1)%5)end,axis,105+extra,870,34,65)
    for j,spec in ipairs{{'Input',-24,36,0},{'Output',-48,24,0},{'Attack',1,7,3},{'Release',1,7,5}}do
     local p=j-1
     local v=param(p,spec[4])
     local help=p==2 and ('1176 Attack  %.0f µs'):format(800*40^((1-v)/6)) or
      p==3 and ('1176 Release  %.0f ms'):format(1100*22^((1-v)/6)) or nil
     dial('bus1176_'..p,'1176 '..spec[1],28+p%2*(52+extra*.53),786+(p//2)*98,
      {lo=spec[2],hi=spec[3],default=spec[4],get=function()return v end,set=function(a)E.atb_comp_set(t,p,a)end},
      49,76,p<2 and 'dB' or '',help)
    end
    local live=on and value('I_FXEN')~=0 and not R.TrackFX_GetOffline(t,f)
    txt(axis,854,live and string.format('%.1f',param(5,0)) or '—',14)
   else
    local sends,choose=sendSlots(t)
    for i=1,4 do
     local send=sends[i]
     local cy=754+(i-1)*58
     sendLabel(i,cy,send)
     button('assign'..i,'Assign A'..i..(send and ' · '..send.name or ''),cy,false,function()choose(i)end,axis,83,cy-28,W-84,56)
     if send then
      dial('aux'..i,'Send '..i..' · '..send.name,40,cy,
       {lo=-90,hi=12,default=-90,get=function()return E.send_db(t,send)end,set=function(v)E.set_send(t,send,v)end},78,56,'dB')
     else
      pointer(40,cy,math.rad(-128))
      hit('aux'..i,{kind='routing',label='Add Send',navigation=true,click=function()E.open_routing(t)end},1,cy-28,78,56)
     end
    end
   end
  end
  if master then
   shift=lift
   button('mono','Mono',993,R.GetToggleCommandState(40917)==1,function()R.Main_OnCommand(40917,0)end)
   button('mute','Mute',1031,value('B_MUTE')~=0,function()R.CSurf_OnMuteChange(t,-1)end)
  else
   button('polarity','Polarity',effect and 171 or 244,value('B_PHASE')~=0)
   button('solo','Solo',993,value('I_SOLO')~=0)
   button('mute','Mute',1031,value('B_MUTE')~=0)
   shift=0
   button('record','Record Arm',1160,value('I_RECARM')~=0 and value('I_RECMODE')~=2)
   local mon=math.floor(value('I_RECMON'))
   button('monitor','Monitor: '..({'Off','On','Auto (Tape Style)'})[mon+1],1205,mon~=0)
   if mon==2 then txt(axis-20,1205,'A',12)end
  end
  shift=0
  if value('B_MUTE')~=0 then disk(axis,1052-lift,5,0xff4137)end
  button('routing','Routing',1250,A.routing(t),function()E.open_routing(t)end)
  button('sends','Sends',1295,A.sendsOpen(t),function()A.sends(t)end)
  button('plugins','FX',1340,E.plugin_lamp(t),function()R.TrackFX_Show(t,0,1)end)
  local pan=E.control_binding(t,'pan')
  local balance=pan.get()
  local panPointer=panHardware(rnd(X)+rnd(40*z),rnd(Y)+rnd((1011-lift)*z),z)
  panPointer(40,1011,balance*math.rad(128))
  hit('pan',{kind='knob',label='Pan',lo=-1,hi=1,value=balance,default=0,set=pan.set,resetOnDoubleClick=true},1,960-lift,78,96)
  local vol=E.control_binding(t,'volume')
  local v=vol.get()
  local capTop=separator+travel*(1-fraction(v))
  caps.fader(master,bus or effect,px(35-caps.knobDiameter/2),Y+capTop*z,z)
  -- At minimum the cap extends beside the readout. Keep its full height draggable.
  local low=capTop+caps.faderHeight>1355
  hit('volume',{kind='fader',label='Volume',value=v,lo=vol.lo,hi=vol.hi,set=vol.set,
   default=0,travel=travel*z,toFraction=fraction,fromFraction=db},1,separator,low and 57 or 86,(low and 1375 or 1355)-separator)
  hit('volumeText',{kind='value',label='Volume',value=v,lo=vol.lo,hi=vol.hi,set=vol.set},low and 58 or 1,1355,low and W-59 or W-2,29)
  txt(96,1369,v<=-90 and '-inf' or string.format('%.1f dB',v),14)
  if A.cache and 1440*z>2048 and 1388*z<=2048 then
   rect(0,1388,W,52,0x28282a)
  end
  local function plate(x,y,w,h,r,c)
   local a,b,d,e=px(x),px(x+w),py(y),py(y+h)
   local rad=rnd(r*z)
   color(c)
   -- Only the curved ends need scanlines.
   gfx.rect(a,d+rad,b-a,e-d-2*rad,1)
   for j=d,d+rad-1 do
    local v=math.max(0,rad-math.min(j-d,e-1-j)-.5)
    local inset=rnd(rad-math.sqrt(rad*rad-v*v))
    gfx.rect(a+inset,j,b-a-2*inset,1,1)
    gfx.rect(a+inset,e-1-(j-d),b-a-2*inset,1,1)
   end
  end
  plate(5,1388,W-10,48,7,0x101011)
  local c=E.color(t)
  plate(7,1389,W-14,43,6,math.floor(c[1])*65536+math.floor(c[2])*256+math.floor(c[3]))
  line(15,1390,W-16,1390,0xffffff,.34)
  local folder=not master and value('I_FOLDERDEPTH')>0
  local armed=not master and not bus and value('I_RECARM')~=0 and value('I_RECMODE')~=2
  local name=master and 'MASTER' or armed and E.input_name(t) or E.name(t)
  local left=plateInset+(folder and 27 or 4)
  local foldWidth=A.fold and A.fold.active(t) and 30 or 0
  local width=W-plateInset-left-4-foldWidth
  local n=fitName(t,name,c,width,z)
  if foldWidth>0 then A.fold.button(t,x+(W-plateInset-foldWidth)*z,y+nameTop*z,foldWidth*z,nameHeight*z,n.dark)end
  if folder then A.folder(t,x+(plateInset+2)*z,y+nameTop*z,24*z,nameHeight*z,n.dark)end
  A.setfont(1,'Segoe UI Semibold',n.size)
  local ink=n.ink
  gfx.set(ink[1]/255,ink[2]/255,ink[3]/255,1)
  gfx.x,gfx.y=x+left*z,y+nameTop*z
  gfx.drawstr(n.shown,5,x+(left+width)*z,y+(nameTop+nameHeight)*z)
  hit('select',{kind='button',navigation=true,label=master and 'Select Master' or 'Select Track',
   tooltip=n.shown~=name,help=name,click=function()A.select(t)end,
   doubleClick=not master and not armed and function()A.rename(t)end or nil},left,nameTop,width,nameHeight)
  local peak=-90
  for ch=0,1 do
   local level=E.amp_db(R.Track_GetPeakInfo(t,ch))
   peak=math.max(peak,level)
  end
  if peak>=-20 then disk(axis,1105,5.6,0x31c674)end
  if peak>=10 then disk(axis,1090,5.6,0xff3527)end
  if master then return 1440*z end
  local target=math.max(-1,math.min(1,peak<-10 and -.5+(peak+10)/20 or peak<0 and .5+peak/10 or .5+peak/6))
  local now=R.time_precise()
  local s=needles[t] or {v=target,time=now};needles[t]=s
  s.v=target+(s.v-target)*math.exp(-(now-s.time)/(target>s.v and .065 or .22));s.time=now
  needle(0,.624*s.v)
  return 1440*z
 end
end

