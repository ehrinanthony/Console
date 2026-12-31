-- Native vector UI: rigid winged knobs, concentric frequency rings, shared metal.
return function(A)
local R,E=A.R,A.E
local C={panel={43,53,60},ink={239,230,205},dark={22,26,29},silver={177,184,187},blue={75,109,137},red={129,30,35}}
local z=1
local function color(c)gfx.set(c[1]/255,c[2]/255,c[3]/255,1)end
local function rect(x,y,w,h,c)color(c);gfx.rect(x,y,w,h,1)end
local function line(x,y,a,b,c)color(c);gfx.line(x,y,a,b)end
local function stroke(x,y,a,b,width,c)
 local length=math.sqrt((a-x)^2+(b-y)^2);if length==0 then return end
 local dx,dy=-(b-y)/length*width/2,(a-x)/length*width/2
 color(c);gfx.triangle(x+dx,y+dy,a+dx,b+dy,a-dx,b-dy,x-dx,y-dy)
end
local function text(s,x,y,w,size,c)A.text(s,x,y,w,math.max(12,(size or 14)*z),c or C.ink)end
local function shade(c,n)return {math.max(0,math.min(255,c[1]+n)),math.max(0,math.min(255,c[2]+n)),math.max(0,math.min(255,c[3]+n))}end
local panels={}
-- 295-309 belong to classic meter/610/API artwork; 310+ holds their atlases.
-- 400-655 belong to 80 knob sprites. Keep panel textures in a separate range.
local panelFirst,panelLast=700,707
local function panel(x,y,w,height)
 local iw,ih=math.ceil(w),math.ceil(height)
 local key=iw..':'..ih..':'..string.format('%.3f',z)
 local slot=panels[key]
 if not slot then
  if panels.count and panels.count>=8 then for i=panelFirst,panelLast do gfx.setimgdim(i,-1,-1)end;panels={}end
  slot=panelFirst+(panels.count or 0);panels.count=(panels.count or 0)+1;panels[key]=slot
  local dest=gfx.dest;gfx.setimgdim(slot,iw,ih);gfx.dest=slot
  A.gradient(0,0,iw,ih,shade(C.panel,5),shade(C.panel,-5))
  local seed=8317
  for yy=0,math.ceil(690*z)-1 do
   for xx=0,iw-1,2 do
    seed=(seed*48271)%2147483647
    local d=(seed%11)-5;local c=shade(C.panel,d+4-yy/ih*9)
    rect(xx,yy,2,1,c)
   end
  end
  A.gradient(0,690*z,iw,ih-690*z,{195,199,201},{162,169,173})
  for yy=math.ceil(690*z),ih-1 do
   seed=(seed*48271)%2147483647;gfx.set(1,1,1,(seed%8)/120);gfx.line(0,yy,iw,yy)
  end
  gfx.dest=dest
 end
 gfx.a=1;gfx.blit(slot,1,0,0,0,iw,ih,x,y,w,height)
end
local function buttonFace(t,key,x,y,w,h,on,style,z)
 local c=key=='plugins' and not on and {179,182,184} or key=='monitor' and R.GetMediaTrackInfo_Value(t,'I_RECMON')==2 and {120,205,130} or style=='red' and (on and {237,57,42} or C.red) or style=='blue' and (on and {110,174,226}or {82,125,162}) or on and {250,205,119} or {226,213,181}
 rect(x-1*z,y-1*z,w+2*z,h+4*z,{15,20,23})
 for i=4,1,-1 do gfx.set(0,0,0,.12);gfx.rect(x+i*z*.5,y+i*z,w,h,1)end
 A.gradient(x,y,w,h,shade(c,24),shade(c,-45))
 A.gradient(x+2*z,y+2*z,w-4*z,h-5*z,shade(c,14),shade(c,-8))
 line(x+z,y,x+w-z,y,shade(c,45));line(x,y+z,x,y+h-2*z,shade(c,30))
 line(x+z,y+h-2*z,x+w-z,y+h-2*z,shade(c,-65));line(x+w-z,y+2*z,x+w-z,y+h-z,shade(c,-55))
end
if A.outputArt then
 A.outputArt.button80=buttonFace
 A.outputArt.panInk80=C.ink
 A.outputArt.levelInk80=C.dark
end
local function button(t,key,label,x,y,w,h,on,fn,style,navigation)
 if key=='solo' and R.GetMediaTrackInfo_Value(t,'B_SOLO_DEFEAT')~=0 then on,style=true,'red' end
 buttonFace(t,key,x,y,w,h,on,on=='bypass' and 'red' or style,z)
 if key=='polarity' then A.utility_icon('Polarity',x+w/2,y+h/2,16*z)
 else A.text(label,x,y,w,math.max(12,13*z),{23,28,30},h) end
 if key=='monitor' then label='Monitor: '..({'Off','On','Auto'})[math.floor(R.GetMediaTrackInfo_Value(t,'I_RECMON'))+1]end
 A.hit({key=R.GetTrackGUID(t)..key,kind='button',label=label~='' and label or 'Record Arm',tooltip=true,navigation=navigation,click=fn},x,y,w,h)
end
local function route(t,x,y,w)
 button(t,'routeFace','Routing',x+8*z,y,w-16*z,22*z,false,function()end,nil,true)
 A.hit({key=R.GetTrackGUID(t)..'routing',kind='routing',track=t,label='Routing',navigation=true,tooltip=true},x+8*z,y,w-16*z,22*z)
end
local function draw_cap(cx,cy,r,v,lo,hi,style,ringFraction,flat,markInk,tint)
 local f=math.max(0,math.min(1,(v-lo)/(hi-lo)));local a=math.rad(135+270*f)
 if ringFraction then
  local outer=r+10*z
  for j=5,1,-1 do gfx.set(0,0,0,.13);gfx.circle(cx+z,cy+j*z,outer+j*.3*z,1,1)end
  color({66,74,79});gfx.circle(cx,cy+3*z,outer,1,1)
  color({233,235,231});gfx.circle(cx,cy,outer,1,1)
  for j=0,6 do color(shade({191,197,199},18-j*8));gfx.circle(cx,cy+j*.18*z,outer-j*.7*z,1,1)end
  local angle=math.rad(135+270*ringFraction);local ux,uy=math.cos(angle),math.sin(angle)
  stroke(cx+ux*(r+3*z),cy+uy*(r+3*z),cx+ux*(outer-z),cy+uy*(outer-z),2.5*z,{28,34,37})
 end
 if not (style and style:match('^detent_')) then
 for i=0,10 do local b=math.rad(135+i*27);local mark=r+(style=='concentric' and 14 or 5)*z;color(markInk or C.ink);gfx.circle(cx+math.cos(b)*mark,cy+math.sin(b)*mark,.9*z,1,1)end
 else style=style:sub(8)end
 local wing=style=='redwing' or style=='blackwing'
 local c=tint or style=='redwing' and C.red or style=='blackwing' and {28,31,33} or style=='blue' and C.blue or {92,97,99}
 if not flat then for i=6,1,-1 do gfx.set(0,0,0,.09);gfx.circle(cx+1.5*z,cy+(i*.65+2)*z,r+(i*.45)*z,1,1)end end
 if wing then
  local ux,uy=math.cos(a),math.sin(a)
  local function body(dy,scale,col)
   local pts={}
   for _,p in ipairs({{-1.16,-.32},{1.16,-.32},{1.16,.32},{-1.16,.32}})do
    pts[#pts+1]=cx+r*scale*(p[1]*ux-p[2]*uy);pts[#pts+1]=cy+dy+r*scale*(p[1]*uy+p[2]*ux)
   end
   color(col);gfx.triangle(table.unpack(pts));gfx.circle(cx,cy+dy,r*.78*scale,1,1)
  end
  if not flat then body(4*z,1.03,shade(c,-48));body(2*z,1.02,shade(c,-28))end
  body(0,1,shade(c,26));body(.7*z,.94,c)
  for i=12,1,-1 do color(shade(c,14-i));gfx.circle(cx-r*.12,cy-r*.13,r*.65*i/12,1,1)end
  stroke(cx+ux*r*.84,cy+uy*r*.84,cx+ux*r*1.1,cy+uy*r*1.1,2*z,markInk or C.ink)
 else
  if not flat then color({35,39,42});gfx.circle(cx,cy+4*z,r,1,1)end
  local offset=flat and 0 or 2*z
  color({68,73,76});gfx.circle(cx,cy+offset,r,1,1)
  for i=0,31 do local b=i*math.pi/16;line(cx+math.cos(b)*r*.86,cy+offset+math.sin(b)*r*.86,cx+math.cos(b)*r,cy+offset+math.sin(b)*r,shade(c,i%2==0 and -32 or 15))end
  color({164,169,169});gfx.circle(cx,cy,r*.94,1,1)
  local rr=r*.87
  for yy=math.floor(-rr),math.ceil(rr) do local dx=math.sqrt(math.max(0,rr*rr-yy*yy));rect(cx-dx,cy+yy,dx*2,1,shade(c,17-34*(yy+rr)/(2*rr)))end
  stroke(cx+math.cos(a)*r*.24,cy+math.sin(a)*r*.24,cx+math.cos(a)*r*.85,cy+math.sin(a)*r*.85,1.7*z,markInk or C.ink)
 end
end
-- Render complete knobs (including rings, ticks and shadows) at 4x resolution.
-- Cache by dimensions/angles, then downsample once with linear filtering.
local sprites,spriteKeys,nextSprite={},{},400
local function cap(cx,cy,r,v,lo,hi,style,ringFraction,flat,markInk,tint)
 local f=math.max(0,math.min(1,(v-lo)/(hi-lo)))
 local key=string.format('%.3f:%.3f:%s:%d:%.6f',r,z,style or '',math.floor(f*1024+.5),ringFraction or -1)
 if flat then key='flat:'..key end
 if tint then key=key..':'..table.concat(tint,':')end
 local sprite=sprites[key]
 if not sprite then
  -- Recycle one slot on a miss. Flushing the whole bank mid-drag
  -- forces every visible strip to rebuild all of its caps at once.
  if nextSprite>=656 then nextSprite=400 end
  local previous=spriteKeys[nextSprite]
  if previous then
   sprites[previous]=nil
   gfx.setimgdim(nextSprite,-1,-1)
  end
  spriteKeys[nextSprite]=key
  local pad=math.ceil(r+18*z);local size=pad*2+2;local ss=4
  local dest=gfx.dest;local oldz=z;local slot=nextSprite;nextSprite=nextSprite+1
  gfx.setimgdim(slot,size*ss,size*ss);gfx.dest=slot;gfx.mode=0;z=oldz*ss
  draw_cap((pad+1)*ss,(pad+1)*ss,r*ss,v,lo,hi,style,ringFraction,flat,markInk,tint)
  z=oldz;gfx.dest=dest;sprite={slot=slot,size=size,pad=pad+1};sprites[key]=sprite
 end
 gfx.mode=0;gfx.a=1
 gfx.blit(sprite.slot,1,0,0,0,sprite.size*4,sprite.size*4,math.floor(cx-sprite.pad+.5),math.floor(cy-sprite.pad+.5),sprite.size,sprite.size)
end
-- Expose the same cached caps without registering a second control.
if A.customCaps then A.customCaps(function(cx,cy,r,f,style,scale,markInk,full,tint)
 local saved=z;z=scale
 cap(cx,cy,r,f,0,1,style,nil,not full,markInk,tint)
 z=saved
end)end
local choices={
 [3]={360,700,1600,3200,4800,7200},[5]={35,60,110,220},
 [7]={0,50,80,160,300},[12]={1.5,2,3,4,6},[13]={400,800,1500,'Auto'}}
local function knob(t,key,label,cx,cy,r,v,lo,hi,default,set,style,ringFraction)
 cap(cx,cy,r,v,lo,hi,style,ringFraction)
 local split=style=='concentric'
 local half=r+(split and 12 or 3)*z
 A.hit({key=R.GetTrackGUID(t)..key,kind='knob',options=choices[tonumber(key:match('n80_(%d+)'))],label=label,tooltip=true,value=v,lo=lo,hi=hi,default=default,set=set,resetOnDoubleClick=key=='pan',eqReset=key:match('n80_')~=nil},cx-half,split and cy or cy-half,2*half,split and half or 2*half)
end
local function param(t,p,cx,cy,r,style,ringFraction)
 local s=E.spec80[p];knob(t,'n80_'..p,s[4],cx,cy,r,E.read80(t,p),s[1],s[2],s[3],function(v)E.write80(t,p,v)end,style,ringFraction)
end
local function shown(t,p)
 local v=E.read80(t,p);local list=choices[p]
 if list then v=list[math.floor(v+.5)+1]end
 if v=='Auto'then return v end
 if p==7 and v==0 then return 'Off'end
 if p==12 then return tostring(v)..':1'end
 if p==13 then return tostring(v)..' ms'end
 if p==3 or p==5 or p==7 then return v>=1000 and string.format('%gk',v/1000)or tostring(v)end
 return string.format('%+.1f',v)
end
local function value(t,p,x,y,w,size,c)
 text(shown(t,p),x,y,w,size or 13,c)
 A.hit({key=R.GetTrackGUID(t)..'n80value_'..p,kind='button',navigation=true,label='Edit '..E.spec80[p][4],click=function()end,doubleClick=function()
  A.edit(shown(t,p),E.spec80[p][4],function(input)
   local raw=input:lower():gsub('%s','');local list=choices[p];local v
   if p==7 and raw=='off'then v=0
   elseif p==13 and raw=='auto'then v=3
   else
    local n=tonumber((raw:gsub('db$',''):gsub(':1$',''):gsub('khz$','k'):gsub('hz$',''):gsub('ms$',''):gsub('[ks]$','')))
    if not n then return false end
    if raw:match('k')then n=n*1000 elseif p==13 and raw:match('s$')and not raw:match('ms$')then n=n*1000 end
    if list then
     local distance=math.huge
     for i,q in ipairs(list)do if type(q)=='number'and math.abs(n-q)<distance then distance=math.abs(n-q);v=i-1 end end
    else local spec=E.spec80[p];v=math.max(spec[1],math.min(spec[2],n))end
   end
   if v==nil then return false end
   A.change(t,'n80_'..p,v);return true
  end)
 end},x,y,w,math.max(15*z,15))
end
local function toggle(t,p,label,x,y,w)
 button(t,'n80toggle_'..p,label,x,y,w,22*z,E.read80(t,p)>.5,function()E.write80(t,p,E.read80(t,p)>.5 and 0 or 1)end)
end
local function fmt(v)return string.format('%+.1f',v)end
local function eq(t,x,y,w,gap)
 local cx=x+w*.65;local r=18*z
 local rows={{'High',2,nil,'12k'},{'Mid',4,3,nil},{'Low',6,5,nil}}
 for i,row in ipairs(rows)do
  local cy=y+(i-1)*gap
  text(row[1],x+3*z,cy-24*z,w*.35,14)
  local freq=row[4] or (row[3]==3 and ({'360','700','1.6k','3.2k','4.8k','7.2k'})[math.floor(E.read80(t,3)+.5)+1] or ({'35','60','110','220'})[math.floor(E.read80(t,5)+.5)+1])
  if row[3]then value(t,row[3],x+3*z,cy-6*z,w*.35)else text(freq,x+3*z,cy-6*z,w*.35,13)end
  value(t,row[2],x+3*z,cy+12*z,w*.35)
  local ringFraction
  if row[3]then
   local outer=r+10*z
   local p=row[3];local s=E.spec80[p];ringFraction=(E.read80(t,p)-s[1])/(s[2]-s[1])
   -- The top half of both rotors selects frequency, the bottom selects gain.
   A.hit({key=R.GetTrackGUID(t)..'n80_'..p,kind='knob',options=choices[p],label=s[4],tooltip=true,value=E.read80(t,p),lo=s[1],hi=s[2],default=s[3],set=function(v)E.write80(t,p,v)end,eqReset=true},cx-outer-2*z,cy-outer-2*z,2*outer+4*z,outer+2*z)
  end
  param(t,row[2],cx,cy,r,row[3] and 'concentric' or nil,ringFraction)
 end
end
local function hp(t,x,y,w)
 text('HP',x+4*z,y-13*z,w*.35,12)
 value(t,7,x+4*z,y+2*z,w*.35,12)
 param(t,7,x+w*.65,y,18*z,'blackwing')
end
local function phase(t,x,y,w)
 button(t,'polarity','Polarity',x,y,w,22*z,R.GetMediaTrackInfo_Value(t,'B_PHASE')~=0,function()R.SetTrackUIPolarity(t,-1,3)end)
end
local function eqbuttons(t,x,y,w)
 toggle(t,8,'EQ',x+8*z,y,(w-24*z)/2);phase(t,x+w/2+4*z,y,(w-24*z)/2)
end
local function color_switch(t,x,y,w)
 toggle(t,9,'Colour',x+w*.25,y-11*z,w*.5)
end
local function utilities(t,x,y,w)
 button(t,'plugins','Plugins',x+8*z,y,(w-24*z)/2,22*z,E.plugin_lamp(t),function()R.TrackFX_Show(t,0,1)end,nil,true)
 button(t,'sends','Sends',x+w/2+4*z,y,(w-24*z)/2,22*z,E.has_sends and E.has_sends(t),function()A.sends(t)end,nil,true)
end
local function pan(t,x,y,w)
 text('Pan',x,y-17*z,w*.32,12)
 text(string.format('%.0f',R.GetMediaTrackInfo_Value(t,'D_PAN')*100),x,y,w*.32,12)
 A.hit({key=R.GetTrackGUID(t)..'panText',kind='button',navigation=true,label='Edit Pan',click=function()end,doubleClick=function()A.edit_pan(t)end},x,y,w*.32,16*z)
 knob(t,'pan','Pan',x+w*.63,y,15*z,R.GetMediaTrackInfo_Value(t,'D_PAN'),-1,1,0,function(v)R.CSurf_OnPanChange(t,v,false)end,'blue')
end
local function muteSolo(t,x,y,w,master)
 button(t,master and 'mono' or 'solo',master and 'Mono' or 'Solo',x+8*z,y,(w-24*z)/2,23*z,master and R.GetToggleCommandState(40917)==1 or not master and R.GetMediaTrackInfo_Value(t,'I_SOLO')~=0,function()if master then R.Main_OnCommand(40917,0)else R.CSurf_OnSoloChange(t,-1)end end)
 button(t,'mute','Mute',x+w/2+4*z,y,(w-24*z)/2,23*z,R.GetMediaTrackInfo_Value(t,'B_MUTE')~=0,function()R.CSurf_OnMuteChange(t,-1)end,'blue')
end
local function record(t,x,y,w)
 button(t,'record','',x+w/2-11*z,y,22*z,22*z,R.GetMediaTrackInfo_Value(t,'I_RECARM')~=0 and R.GetMediaTrackInfo_Value(t,'I_RECMODE')~=2,function()R.CSurf_OnRecArmChange(t,-1)end,'red')
end
local function name(t,x,y,w)
 A.draw_name(t,x,y,w,E.color(t))
end
local capReady=false
local function drawLevel(x,y,w,h,db,z,layer)
 local cx=x+w*.46
 if layer~='live' then
  rect(cx-3*z,y-z,6*z,h+2*z,{222,225,223});rect(cx-2*z,y,4*z,h,C.dark)
  for _,v in ipairs({12,0,-12,-24,-48,-90})do local yy=y+(12-v)/102*h
   A.text(v==-90 and '−∞' or tostring(v),x,yy-6*z,w*.25,math.max(12,10*z),C.dark);line(cx-14*z,yy,cx-7*z,yy,C.dark)
  end
 end
 if layer=='print' then return end
 local capy=y+(12-math.max(-90,math.min(12,db)))/102*h
 for i=5,1,-1 do gfx.set(0,0,0,.13);gfx.rect(cx-12*z+i*.5*z,capy-18*z+i*z,24*z,36*z,1)end
 if not capReady then
  -- Five source pixels per unit keep the bevel and both indices integral.
  local dest=gfx.dest
  gfx.setimgdim(1016,120,180);gfx.dest=1016;gfx.mode=0
  rect(0,0,120,180,{65,71,75})
  A.gradient(6,0,108,78,{244,246,244},{157,165,169})
  A.gradient(6,78,108,90,{123,131,137},{222,226,225})
  rect(6,6,5,156,{239,241,238})
  rect(6,82,108,5,{41,47,51})
  rect(6,93,108,5,{243,245,240})
  gfx.dest=dest;capReady=true
 end
 gfx.mode=0;gfx.a=1
 gfx.blit(1016,1,0,0,0,120,180,cx-12*z,capy-18*z,24*z,36*z)
end
if A.outputArt then A.outputArt.level80=drawLevel end
local function output(t,x,y,w,h,master)
 local db=E.amp_db(R.GetMediaTrackInfo_Value(t,'D_VOL'));local cx=x+w*.46
 drawLevel(x,y,w,h,db,z,'live')
 A.hit({key=R.GetTrackGUID(t)..'volume',kind='fader',label='Volume',value=db,lo=-90,hi=12,default=0,set=function(v)R.CSurf_OnVolumeChange(t,E.db_amp(v),false)end,travel=h},cx-18*z,y-8*z,36*z,h+16*z)
 A.meter(t,0,x+w*.75,y,h);if master or R.GetMediaTrackInfo_Value(t,'I_NCHAN')>=2 then A.meter(t,1,x+w*.75+10*z,y,h)end
 if not master then button(t,'record','',x+w*.75-3*z,y+h+10*z,22*z,22*z,R.GetMediaTrackInfo_Value(t,'I_RECARM')~=0 and R.GetMediaTrackInfo_Value(t,'I_RECMODE')~=2,function()R.CSurf_OnRecArmChange(t,-1)end,'red')end
 text(db<=-90 and '−∞ dB' or fmt(db)..' dB',x,y+h+12*z,w*.68,13,C.dark)
 A.hit({key=R.GetTrackGUID(t)..'volumeText',kind='button',navigation=true,label='Edit Volume',click=function()end,doubleClick=function()A.edit_volume(t)end},x,y+h+10*z,w*.68,18*z)
end
local needles={}
local function instrument(key,value,x,y,w,h,reduction,printing)
 local ix,iy,iw,ih=x+6*z,y+6*z,w-12*z,h-12*z
 local px,py=ix+iw*.5,iy+ih*.98;local rx,ry=iw*.45,ih*.79
 local function point(f,scale)local a=math.rad(155-130*f);return px+math.cos(a)*rx*scale,py-math.sin(a)*ry*scale end
 if printing then
  -- Same recessed bezel, printed scale, glass and movement for GR and LUFS.
  rect(x+2*z,y+4*z,w,h,{13,17,19})
  A.gradient(x,y,w,h,{111,119,121},{25,30,32})
  rect(x+2*z,y+2*z,w-4*z,h-4*z,{17,22,24})
  A.gradient(ix,iy,iw,ih,{216,205,171},{245,236,204})
  line(ix,iy,ix+iw,iy,{124,118,101});line(ix,iy,ix,iy+ih,{124,118,101})
  local lastx,lasty
  for i=0,60 do local xx,yy=point(i/60,1)
   if lastx then line(lastx,lasty,xx,yy,i>48 and {143,49,39} or {73,65,49})end;lastx,lasty=xx,yy
  end
  for i=0,20 do
   local f=i/20;local ax,ay=point(f,1);local bx,by=point(f,i%5==0 and .83 or .91)
   line(ax,ay,bx,by,i>16 and {143,49,39} or {73,65,49})
   if i%5==0 then local tx,ty=point(f,.65);text(reduction and tostring(20-i) or tostring(-48+i*2.4),tx-15*z,ty-5*z,30*z,9,{70,62,47})end
  end
  text(reduction and 'dB  GR' or 'LUFS',ix,iy+ih*.7,iw,10,{81,69,48})
  return
 end
 local target=reduction and 1-math.max(0,math.min(20,value or 0))/20 or math.max(0,math.min(1,((value or -48)+48)/48))
 local now=R.time_precise();local n=needles[key] or {v=target,time=now}
 n.v=n.v+(target-n.v)*(1-math.exp(-math.min(.1,now-n.time)/.12));n.time=now;needles[key]=n
 local tx,ty=point(n.v,.94)
 line(px+z,py+z,tx+z,ty+z,{169,155,123});line(px,py,tx,ty,{47,37,29})
 color({73,65,54});gfx.circle(px,py,3*z,1,1)
 -- Soft glass reflection, kept away from the printed scale.
 gfx.set(1,1,1,.13);gfx.triangle(ix,iy,ix+iw,iy,ix+iw,iy+ih*.15,ix,iy+ih*.35)
 gfx.a=1
end
local function compressor(t,x,y,w)
 for i,p in ipairs({10,11,12,13})do
  local cx=x+w*(i%2==1 and .25 or .75);local cy=y+(i<=2 and 121 or 184)*z
  text(E.spec80[p][4],cx-w*.24,cy-33*z,w*.48,12)
  param(t,p,cx,cy,11*z);value(t,p,cx-w*.24,cy+20*z,w*.48,12)
 end
 toggle(t,14,'Comp In',x+w*.25,y+224*z,w*.5)
end
local function eqcell(t,title,gain,freq,cx,cy,w)
 text(title,cx-w/2,cy-45*z,w,12)
 local r=18*z;local fraction
 if freq then
  local spec=E.spec80[freq];fraction=(E.read80(t,freq)-spec[1])/(spec[2]-spec[1])
  A.hit({key=R.GetTrackGUID(t)..'n80_'..freq,kind='knob',options=choices[freq],label=spec[4],tooltip=true,value=E.read80(t,freq),lo=spec[1],hi=spec[2],default=spec[3],set=function(v)E.write80(t,freq,v)end,eqReset=true},cx-30*z,cy-30*z,60*z,30*z)
 end
 param(t,gain,cx,cy,r,freq and 'concentric' or nil,fraction)
 value(t,gain,cx-w/2,cy+30*z,w/2,12)
 if freq then value(t,freq,cx,cy+30*z,w/2,12)else text('12k',cx,cy+30*z,w/2,12)end
end
local function loudness(t,x,y,w,printing)
 local values=not printing and E.meter_read() or {}
 local function value(v)return v and v>-99 and string.format('%.1f',v)or '−∞' end
 local guid=R.GetTrackGUID(t)
 for i,k in ipairs({'m','s'})do
  local yy=y+(i-1)*164*z
  instrument(guid..'80'..k,values[k],x+8*z,yy+25*z,w-16*z,82*z,false,printing)
  if printing then text(i==1 and 'Momentary' or 'Short-Term',x,yy,w,13)
  else text(value(values[k]),x,yy+116*z,w,14)end
 end
 if printing then
  text('Integrated',x,y+330*z,w,12)
  text('True Peak',x,y+386*z,w,12)
 else
  text(value(values.i),x,y+351*z,w,15)
  text(value(values.peak),x,y+407*z,w,15)
  button(t,'reset80','Reset',x+w*.27,y+444*z,w*.46,24*z,false,E.meter_reset,nil,true)
--@windows
  button(t,'viewTape','Tape',x+w*.27,y+486*z,w*.46,24*z,E.tapeIn,E.toggleTape,nil,true)
--@endwindows
 end
end
return function(t,x,y,w,scale,master,height)
 z=scale
 height=height or 940*z
 local effect=not master and E.is_effect and E.is_effect(t) or false
 local sub=not master and not effect and E.is_bus(t)
 local function controls(x,y)
  if not master then
   local mx,mw=x+8*z,w-16*z
   if sub then mx,mw=x+w*.51,w*.49-8*z end
   local state=math.floor(R.GetMediaTrackInfo_Value(t,'I_RECMON'))
   button(t,'monitor','Monitor',mx,y+506*z,mw,22*z,state~=0,function()R.SetTrackUIInputMonitor(t,(math.floor(R.GetMediaTrackInfo_Value(t,'I_RECMON'))+1)%3,3);R.TrackList_AdjustWindows(false)end)
  end
  route(t,x,y+536*z,w);utilities(t,x,y+570*z,w);pan(t,x,y+615*z,w)
  muteSolo(t,x,y+653*z,w,master)
 end
 if master then
  local function masterFace(x,y)
   panel(x,y,w,height)
   loudness(t,x,y+8*z,w,true)
   drawLevel(x,y+719*z,w,height-791*z,0,z,'print')
  end
  if A.cache then A.cache.draw(t,x,y,w,height,{'80master',z,w,height},masterFace)
  else masterFace(x,y)end
  loudness(t,x,y+8*z,w)
  output(t,x,y+719*z,w,height-791*z,true)
  controls(x,y)

 else
  local function paint(x,y)
   panel(x,y,w,height)
   drawLevel(x,y+719*z,w,height-791*z,0,z,'print')
   if sub then instrument(nil,nil,x+8*z,y+8*z,w-16*z,76*z,true,true)end
   if effect then
    phase(t,x+8*z,y+476*z,w-16*z)
   elseif sub then
    compressor(t,x,y,w)
    eqcell(t,'High',2,nil,x+w*.25,y+300*z,w*.48)
    eqcell(t,'Mid',4,3,x+w*.75,y+300*z,w*.48)
    eqcell(t,'Low',6,5,x+w*.25,y+400*z,w*.48)
    text('HP',x+w*.5,y+355*z,w*.5,14)
    param(t,7,x+w*.75,y+400*z,18*z,'blackwing');value(t,7,x+w*.5,y+430*z,w*.5)
    local bw=(w-32*z)/3
    toggle(t,8,'EQ',x+8*z,y+454*z,bw);phase(t,x+16*z+bw,y+454*z,bw);toggle(t,9,'Colour',x+24*z+2*bw,y+454*z,bw)
    text('Gain',x+2*z,y+490*z,w*.22,12);value(t,0,x+2*z,y+508*z,w*.22,12)
    param(t,0,x+w*.35,y+505*z,16*z,'redwing')
   else
    text('Gain',x,y+20*z,w*.33,12);value(t,0,x,y+38*z,w*.33)
    param(t,0,x+w*.65,y+38*z,19*z,'redwing')
    color_switch(t,x,y+94*z,w)
    eq(t,x,y+164*z,w,69*z);hp(t,x,y+372*z,w);eqbuttons(t,x,y+424*z,w)
   end
   controls(x,y)
  end
  if A.cache then
   local state={'80',R.GetTrackGUID(t),z,w,height,sub,effect,E.plugin_lamp(t) or false,E.has_sends and E.has_sends(t) or false}
   for _,k in ipairs({'B_PHASE','I_RECMON','D_PAN','I_SOLO','B_SOLO_DEFEAT','B_MUTE'})do
    state[#state+1]=R.GetMediaTrackInfo_Value(t,k)
   end
   if not effect then for p=0,sub and 14 or 9 do state[#state+1]=E.read80(t,p)end end
   A.cache.draw(t,x,y,w,height,state,paint)
  else paint(x,y)end
  if sub then
   instrument(R.GetTrackGUID(t)..'gr',E.read80(t,15),x+8*z,y+8*z,w-16*z,76*z,true)
  end
  output(t,x,y+719*z,w,height-791*z,false)
 end
 name(t,x,y+height-36*z,w)
 return y+height
end
end
