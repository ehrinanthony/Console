-- Dedicated channel Sends view. Draw the native faces once per visible
-- value/color and reuse them while the meter changes.
return function(E,art,ssl,dir)
local ink={233,234,228}
local function color(c,a)gfx.set(c[1]/255,c[2]/255,c[3]/255,a or 1)end
local function clamp(v,l,h)return math.min(h,math.max(l,v))end
local atb=dofile(dir..'atb_caps.lua')

local abbey=657
local function frame(stem,x,y,size,f)
 for _,c in ipairs(art.layouts[stem..'-input'].controls)do
  if c.name=='Pan' then
   local img=c.frames[1+math.floor(f*16+.5)]
   art.sprite(stem..'-input',img,x-size/2,y-size/2,size,size*img[5]/img[4])
   return
  end
 end
end
local function stroke(x,y,a,r0,r1,w,c)
 local u,v=math.sin(a),-math.cos(a)
 local X,Y,U,V=x+r0*u,y+r0*v,x+r1*u,y+r1*v
 local dx,dy=-w*v/2,w*u/2
 color(c);gfx.triangle(X+dx,Y+dy,U+dx,V+dy,U-dx,V-dy,X-dx,Y-dy)
end
local function ticks(x,y,c)
 for i=-5,5 do local a=math.rad(i*27);color(c);gfx.circle(x+26*math.sin(a),y-26*math.cos(a),1.15,1,1)end
end
-- Destination-coloured sends use the three-grip gain cap on plum.
local function rangeSend(x,y,f,z)
 for _,control in ipairs(art.layouts['A-Range-input'].controls)do
  if control.name=='Input gain' then
   local img=control.frames[1+math.floor(f*16+.5)]
   art.sprite('A-Range-input',{img[1],img[2]+8,img[3]+10,144,136},
    math.floor(x-20*z+.5),math.floor(y-20*z+.5),42*z,39*z)
   return
  end
 end
end
local function draw(m,x,y,c,f)
 local a=(f-.5)*math.pi*1.5
 if m==1 then
  local d=art.sendCap(21,false)
  gfx.a=1;gfx.blit(d.slot,1,0,0,0,d.size,d.size,x-29,y-29,58,58)
  stroke(x,y,a,5,20,3,c);return
 elseif m==6 then
  ticks(x,y,{162,168,168});ssl(x,y,22,c,f,1);return
 elseif m==2 then frame('610',x,y-1,62,f)
 elseif m==5 then art.api.knob('Pan',x-33,y-33,66,66,f)
 elseif m==7 then rangeSend(x,y,f,1)
 elseif m==8 then
  if gfx.getimgdim(abbey)~=1000 then assert(gfx.loadimg(abbey,dir..'classic/Abbey-parts.png')>=0)end
  ticks(x,y,{57,50,44});gfx.a=1;gfx.blit(abbey,1,a,400,0,200,200,x-30,y-30,60,60)
 elseif m==9 then
  ticks(x,y,{210,206,194});atb.gain(x,y,22)
 elseif m==10 then frame('ISA',x,y-1,62,f)
 end
 for dy=-33,33 do for dx=-33,33 do
  local radius=math.sqrt((dx+.5)^2+(dy+.5)^2)
  gfx.x=x+dx;gfx.y=y+dy
  local r,g,b=gfx.getpixel()
  local tint,shade,alpha=false,0,1
  if m==2 and radius<17 and math.min(r,g,b)>.45 then
   tint=true;alpha=clamp((r-.45)/.4,0,1)
  elseif m==5 and radius<17.9 then
   tint=true;shade=(g-.11)*1.3;alpha=clamp(18-radius,0,1)
  elseif m==7 and dx*dx+dy*dy<169 and r>.36 and g>.33 and b>.28 and r>b then
   tint=true;alpha=clamp((r-.36)/.52,0,1)
  elseif m==8 and r>g+.04 then
   tint=true;shade=(r-.88)*.77;alpha=clamp((r-g)/.22,0,1)
  elseif m==9 and radius<22 then tint=true;shade=(r-.735)*1.95
  elseif m==10 and radius<19 and r>g+.045 then tint=true;shade=r-.7 end
  if m==10 and radius>23 then
   color({63,81,125},clamp((radius-23)/6,0,1));gfx.rect(x+dx,y+dy,1,1,1)
  elseif tint then
   gfx.set(clamp(c[1]/255+shade,0,1),clamp(c[2]/255+shade,0,1),clamp(c[3]/255+shade,0,1),alpha)
   gfx.rect(x+dx,y+dy,1,1,1)
  end
 end end
 if m==9 then stroke(x,y,a,6,21,3,{32,31,28});stroke(x,y,a,6,21,1.6,ink)end
 gfx.a=1
end

local modes={Drums=1,['610']=2,Avalon=3,['80']=4,API=5,['4000']=6,['A-Range']=7,Abbey=8,ATB=9,ISA=10}
local uppercasePre={['610']=true,API=true,Abbey=true,ATB=true,ISA=true}
local arrowsByMode={
 ['610']={227,217,185},Avalon={211,49,42},['80']={223,216,190},
 API={196,196,188},['4000']={182,185,184},['A-Range']={228,219,197},
 Abbey={210,210,206},ISA={231,231,225}
}
local sprites,owners,nextSlot={},{},960
-- Read the engraved scale and shadow relative to the plain metal on each
-- scanline. Keep that metal transparent, including on the darker bus.
local function backing737(bus)
 local slot=bus and 942 or 941
 if gfx.getimgdim(slot)==83 then return slot end
 local dest=gfx.dest
 gfx.setimgdim(slot,83,81)
 for j=0,80 do
  gfx.dest=bus and 711 or 708
  gfx.x,gfx.y=141,1286+j
  local _,left=gfx.getpixel()
  gfx.x,gfx.y=234,1286+j
  local _,right=gfx.getpixel()
  for i=0,82 do
   if (i-41)^2+(j-41)^2>29^2 then
    gfx.x,gfx.y=146+i,1286+j
    local _,sample=gfx.getpixel()
    local base=left+(right-left)*(i+5)/93
    local delta=sample-base
    if math.abs(delta)>.025 then
     local c=delta>0 and 1 or 0
     gfx.dest=slot
     gfx.set(c,c,c,clamp(delta/(c-base),0,1))
     gfx.rect(i,j,1,1,1)
     gfx.dest=bus and 711 or 708
    end
   end
  end
 end
 gfx.a=1;gfx.dest=dest
 return slot
end
local function knob(mode,c,f,x,y,side)
 -- Leave 1012-1016 reserved for the Custom and 80 fader caps.
 local m=modes[mode]
 local key=table.concat({m,c[1],c[2],c[3],math.floor(f*4096+.5)},':')
 local slot=sprites[key]
 if not slot or gfx.getimgdim(slot)~=68 then
  slot=nextSlot
  nextSlot=slot==1023 and 960 or slot+1
  if nextSlot==1012 then nextSlot=1017 end
  if owners[slot] then sprites[owners[slot]]=nil end
  owners[slot]=key
  local dest=gfx.dest
  gfx.setimgdim(slot,-1,-1);gfx.setimgdim(slot,68,68)
  gfx.dest=slot;gfx.mode=0;gfx.a=1
  draw(m,34,34,c,f)
  gfx.dest=dest;sprites[key]=slot
 end
 gfx.mode=0;gfx.a=1
 local left,top=math.floor(x-side/2+.5),math.floor(y-side/2+.5)
 local cx,cy=left+side/2,top+side/2
 if m==9 then
  local z=side*44/(68*atb.knobDiameter)
  art.atbShadow(math.floor(cx+2*z+.5),math.floor(cy+5*z+.5),z)
 end
 gfx.blit(slot,1,0,0,0,68,68,left,top,side,side)
end
return function(mode,t,page,x,y,w,bottom,z,hit,label,atbScale,sslZoom,inputScale,compact,preKey,abbey)
 local sends=E.sends(t)
 local cx=x+w/2
 local arrows=bottom-60*z
 local n=clamp(math.floor((arrows-y)/(47*z)),1,compact and 4 or 6)
 local step=(arrows-y)/n
 if mode~='610' and mode~='Avalon' and mode~='ATB' and mode~='80' then step=math.min(63*z,step)end
 if abbey then
  arrows=abbey.top
  n=abbey.rows
  step=(arrows-y-2*z)/n
 end
 local first=math.min(math.max(0,math.ceil(#sends/n)-1),math.floor((page.first-1)/n))*n+1
 page.first=first
 local bus=mode=='Avalon' and E.is_bus(t)
 for j=0,n-1 do
  local send=sends[first+j]
  if not send then break end
  local db=E.send_db(t,send)
  local base=y+j*step
  local key='sendLevel'..send.index..send.guid
  local value=db<=-90 and '−∞ dB' or string.format('%.1f dB',db)
  local function edit()E.editSend(t,send,db)end
  label(send.name,cx,base+7*z,w-4*z,12)
  hit(key..'Name','button',send.name,x,base,w,14*z,{navigation=true,tooltip=true,click=function()end,doubleClick=edit})
  local side=math.floor(math.min(w,step-14*z,mode=='ATB' and atb.knobDiameter*(atbScale or .7*z)*68/44 or 48*z)+.5)
  if abbey then side=abbey.dial end
  local f,cy=clamp((db+90)/102,0,1),base+(step+14*z)/2
  local split=x+w*.53
  local cx=x+w*.28
  if mode=='Drums' then art.customPan(cx,cy,inputScale or z,f*2-1,send.color)
  elseif mode=='Avalon' then
   local q=math.min(inputScale,(step-14*z)/88,w*.5/88)
   local sx,sy=q*400/375,q*2172/2036
   gfx.mode=0;gfx.a=1
   gfx.blit(backing737(bus),1,0,0,0,83,81,cx-41.5*sx,cy+1286*sy-1416*q,83*sx,81*sy)
   art.pan737(cx,cy,33*q,(2*f-1)*math.rad(125))
  elseif mode=='80' then
   local radius=side*23/68
   E.custom80cap(cx,cy,radius,f,'blue',radius/15,nil,true,send.color)
  elseif mode=='4000' and sslZoom then art.sslDial(cx,cy,send.color,f,sslZoom)
  else knob(mode,send.color,f,cx,cy,mode=='A-Range' and 68*z or side)end
  hit(key,'knob','Send: '..send.name,x,base+14*z,split-x,step-14*z,{lo=-90,hi=12,default=-90,value=db,
    resetOnClick=true,tooltip=true,help=send.name..'  '..value,doubleClick=edit,set=function(v)E.set_send(t,send,v)end})
  local pre=E.send_pre(t,send)
  local caption=uppercasePre[mode] and 'PRE' or 'Pre'
  preKey(x+w*.75,cy,pre,step-14*z,caption)
  hit(key..'Pre','button',caption,split,base+14*z,x+w-split,step-14*z,
   {tooltip=true,help=send.name..(pre and ' · Pre-Fader' or ' · Post-Fader'),
    click=function()E.toggle_send_pre(t,send)end})
 end
 local function pixel(n)return math.floor(n+.5)end
 local half=math.max(2,pixel(math.min(w-4*z,mode=='610' and 76*z or 40*z)/2))
 local arrowH=abbey and abbey.key or 24*z
 if abbey then half=abbey.key end
 arrows=pixel(arrows)
 for _,d in ipairs({-1,1})do
  local left=pixel(cx)-(d==-1 and half or 0)
  if abbey then left=pixel(cx-half/2)+(d<0 and -half or half) end
  local right=left+half
  local bw=half*2
  local active=d==-1 and first>1 or d==1 and first+n<=#sends
  local face=arrowsByMode[mode] or {56,56,56}
  local delta=-.005/z
  if mode=='610' or mode=='Avalon' then
   local radius=math.max(2,math.floor(4*z+.5))
   local h=math.floor(24*z+.5)
   for row=0,h-1 do
    local dy=math.max(0,radius-.5-math.min(row,h-row-1))
    local inset=math.floor(radius-math.sqrt(radius*radius-dy*dy)+.5)
    gfx.set(.09,.09,.095,1);gfx.rect(left+inset,arrows+row,bw/2-2*inset,1,1)
    if row>0 and row<h-1 then
     local m=delta*row
     gfx.set(face[1]/255+m,face[2]/255+m,face[3]/255+m,1)
     gfx.rect(left+inset+1,arrows+row,bw/2-2*inset-2,1,1)
    end
   end
  else
  gfx.set(.09,.09,.095,1);gfx.rect(left,arrows,bw/2,arrowH,1)
  gfx.gradrect(left+z,arrows+z,bw/2-2*z,arrowH-2*z,face[1]/255,face[2]/255,face[3]/255,1,0,0,0,0,delta,delta,delta,0)
  end
  local u,v=(left+right)/2-1,arrows+math.floor(arrowH+.5)/2-.5
  color(face[2]>128 and {33,31,29} or ink,active and 1 or .38)
  local a=mode=='610' and 1.5*z or z
  for k=0,1 do
   gfx.line(pixel(u-2*d*a)+k,pixel(v-4*a),pixel(u+2*d*a)+k,pixel(v),1)
   gfx.line(pixel(u+2*d*a)+k,pixel(v),pixel(u-2*d*a)+k,pixel(v+4*a),1)
  end
  gfx.a=1
  hit(d<0 and 'prevSends' or 'nextSends','button',d<0 and 'Previous Sends' or 'Next Sends',left,arrows,bw/2,arrowH,
   {navigation=true,tooltip=true,click=function()if active then page.first=first+d*n end end})
 end
end
end
