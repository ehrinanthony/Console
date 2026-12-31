-- Artwork and controls for a single 164 x 517 Effect return.
local grey={182,185,187}
local rule={100,92,89}
local lit={255,218,32}
local noteNames={'Sixteenth','Eighth','Dotted Eighth','Quarter','Dotted Quarter','Half','Dotted Half','Whole'}
local modInk={ensemble={129,182,210},rotary={197,154,117},mistress={117,178,156},
 grey_flange={176,181,190},script_phase={224,143,102},univibe={173,146,197}}
-- Fixed grain and phase offsets are common to every instance.
local density,vibrato={},{}
for j=0,136 do
 density[j]=math.abs(.52*math.sin(j*416.3)+.48*math.cos(j*24.61))
 vibrato[j]=.09*math.sin(2*math.pi*(j/136))
end
local function modulationGraphic(d,get,line,disc)
 local id=d.modulation
 local color=modInk[id]
 local muted={122,125,125}
 local pi=math.pi
 if id=='rotary' then
  local spread=24+get(d,4)*4.6
  local angle=1.03+get(d,5)*.32
  for _,sign in ipairs({-1,1})do
   local radius=sign<0 and 22 or 33
   for n=0,47 do
    local a=n*pi/24
    disc(82+radius*math.cos(a),162+radius*.76*math.sin(a),.85,muted)
   end
   for n=0,1 do
    local a=sign*angle+n*pi
    local x,y=82+radius*math.cos(a),162+radius*.76*math.sin(a)
    local c=sign>0 and color or grey
    line(82,162,x,y,c);line(82,163,x,y+1,c);disc(x,y,3.8,c)
   end
  end
  disc(82,162,5,{17,18,20});disc(82,162,2,grey)
  for _,x in ipairs({82-spread,82+spread})do
   line(x,154,x,170,grey);line(x-3,156,x-3,168,muted);line(x+3,156,x+3,168,muted)
  end
  return
 end
 local wave=id=='ensemble' or id=='univibe'
 local p=get(d,1)
 local q=id~='script_phase' and get(d,2) or 0
 local fixed=id=='mistress' and get(d,4)>.5
 if not wave then
  for y=141,183,21 do
   for x=14,150,5 do line(x,y,x+1,y,rule)end
  end
 end
 for j=1,0,-1 do
  local prev
  for n=0,136 do
   local u=n/136
   local y
   if wave then
    local shift=id=='ensemble' and .5*j or vibrato[n]+.29*j
    y=162+(6+2.1*q)*math.sin(2*pi*((.8+.2*p)*u+shift))
   elseif id=='script_phase' then
    local x=u-j*(.05+.011*p)
    y=143+40*(math.exp(-((x-.24)/.059)^2)+math.exp(-((x-.68)/.059)^2))
   else
    local cycles=id=='mistress' and (1.45+.3*q) or (2.6+.5*p)
    local spread=fixed and 0 or .114*q
    y=141+42*(.5-.5*math.cos(2*pi*(cycles+j*spread)*u))^(id=='mistress' and 2 or 3)
   end
   if prev then line(13+n,prev,14+n,y,j==0 and color or muted)end
   prev=y
  end
 end
end
local function note(cx,cy,n,fg,line,rect,disc)
 local dotted=n==3 or n==6 or n==12
 local x,y=cx-(dotted and 4 or 0)-(n<4 and 2 or 0),cy+(n==16 and 0 or 10)
 -- Draw the heads from horizontal strokes so the symbols do not depend on a font.
 local function oval(r,h,col)
  for j=-h,h,.5 do
   local w=r*math.sqrt(math.max(0,1-(j/h)^2))
   rect(x-w-j*.38,y+j,2*w,.8,col)
  end
 end
 oval(n==16 and 9 or 6,5,fg)
 if n>=8 then oval(n==16 and 4 or 4.4,n==16 and 4 or 2.5,{37,37,38})end
 if n~=16 then rect(x+4.5,cy-15,2,26,fg)end
 for j=1,n==1 and 2 or n<4 and 1 or 0 do
  for k=0,14 do
   local u=k/14
   rect(x+5+7*math.sin(u*2.35),cy-15+7*(j-1)+k,2.5,2,fg)
  end
 end
 if dotted then disc(x+11,y,2,fg)end
end
return function(d,get,set,knob,button,text,line,rect,disc,accent,grad,hit)
 local function bar(y)line(6,y,158,y,rule)end
 local function dial(n,label,x,y,r)
  knob(d,n,label,x,y,r,x==82 and 130 or 76)
 end
 if d.name=='Roominator' then
  -- The room expands at a fixed 3:2 aspect ratio. Scale both axes equally.
  local length=math.max(20,math.min(50,get(d,2)))
  local distance=math.max(5,math.min(20,get(d,1)))
  local unit=2.34
  local mid=165
  local w=length*unit/2
  local h=length*unit/3
  local offset=distance*unit/2
  local sx,mic=82-offset,82+offset
  local dim={126,128,131}

  local function path(x,y,x2,y2,col)line(x,y,x2,y2,col or dim)end
  for _,k in ipairs({-1,1})do
   local y=mid+k*h
   path(82-w,mid,82-w,y,grey);path(82+w,mid,82+w,y,grey);path(82-w,y,82+w,y,grey)
   -- The primary hits the midpoint. The farther contact feeds only the rear wall.
   path(sx,mid,82,y);path(82,y,mic,mid)
   disc(82,y,1.35,grey)
   local bounce=82+w-offset
   local side=mid+k*h*(w-offset)/w
   path(sx,mid,bounce,y,grey);path(bounce,y,82+w,side,grey);path(82+w,side,mic,mid,grey)
   disc(bounce,y,1.35,grey);disc(82+w,side,1.35,grey)
  end
  local muted=get(d,5)>=.5
  if not muted then path(sx,mid,mic,mid,accent)end
  disc(sx,mid,5,grey);disc(sx,mid,3,{38,39,39});disc(sx,mid,1.6,grey)
  rect(mic-2.5,mid-4,5,9,accent)
  disc(mic,mid-4,2.5,accent);disc(mic,mid+4,2.5,accent)
  path(mic,mid+6,mic,mid+11,accent);path(mic-4,mid+11,mic+4,mid+11,accent)
  dial(1,'Mic Distance',82,265,40)
  dial(2,'Room Size',82,408,40)
  button('selfDestruct','Self Destruct',20,470,124,24,muted,function()set(d,5,muted and 0 or 1)end)
  dial(3,'Tone',42,548,29);dial(4,'Room Level',122,548,29)
 elseif d.space then
  local span=.6+get(d,1)*.18
  local lead=get(d,2)*.47
  for j=0,136 do
   local u=(j-lead)/136
   if u>=0 then
    local env=d.space==2 and math.min(1,9*u) or 1
    if d.space==1 and u<.25 then env=j%6==2 and 1 or .12 end
    local v=27*env*(.33+.67*density[j])*math.exp(-4*u/span)
    line(14+j,160-v,14+j,160+.55*v,grey)
   end
  end
  line(12,160,152,160,grey)
  dial(1,'Decay',82,244,42)
  bar(315)
  dial(2,'Pre-Delay',42,368,27)
  dial(3,'Size',122,368,27)
  dial(4,d.space==1 and 'Early Ref.' or 'Diffusion',42,468,27)
  dial(5,'Damping',122,468,27)
  dial(6,'Width',82,567,30)
 elseif d.modulation then
  modulationGraphic(d,get,line,disc)
  bar(209)
  local id=d.modulation
  if id=='ensemble' or id=='univibe' then
   dial(1,id=='ensemble' and 'Rate' or 'Speed',82,313,58)
   bar(414)
   dial(2,id=='ensemble' and 'Depth' or 'Intensity',82,515,58)
  elseif id=='rotary' then
   dial(1,'Drive',43,294,31);dial(2,'Balance',121,294,31)
   dial(3,'Distance',43,438,31);dial(4,'Width',121,438,31)
   bar(511)
   text('Speed',82,535,140,13,grey)
   for i,label in ipairs({'Slow','Stop','Fast'})do
    button('rotarySpeed'..i,label,7+51*(i-1),555,48,36,get(d,5)==i-1,function()set(d,5,i-1)end)
   end
  elseif id=='mistress' then
   dial(1,'Rate',82,306,52)
   dial(2,'Range',43,456,31);dial(3,'Color',121,456,31)
   bar(528)
   local fixed=get(d,4)>.5
   button('filterMatrix','Filter Matrix',19,551,126,39,fixed,function()set(d,4,fixed and 0 or 1)end)
  elseif id=='grey_flange' then
   dial(1,'Manual',43,315,32);dial(2,'Width',121,315,32)
   bar(414)
   dial(3,'Speed',43,510,32);dial(4,'Regen',121,510,32)
  elseif id=='script_phase' then
   dial(1,'Speed',82,414,64)
  end
 elseif d.id=='effect_Dimension' then
  -- The original three automation lanes remain Modes 2, 3 and 4.
  local one=get(d,4)
  local deep,fast,boost=get(d,1)>.5,get(d,2)>.5,get(d,3)>.5
  local other=deep or fast or boost
  local base=one==1 or (one==0 and not other)
  local off=not (base or other)
  local depth=(deep and 26 or 16)*(fast and 1.117 or 1)*(boost and 1.25 or 1)
  local cycles=(fast and 1.5 or 1)+(boost and 2 or 0)
  if base and other then depth=(16+depth)/2;cycles=(1+cycles)/2 end
  for _,side in ipairs({-1,1})do
   local prev
   for j=0,136 do
    local y=205+(off and 0 or side*depth*(1-4*math.abs((j*cycles/136)%1-.5)))
    if prev then line(13+j,prev,14+j,y,side==1 and accent or grey)end
    prev=y
   end
  end
  bar(259)
  local function press(mode,on)
   if mode==0 then
    set(d,4,2)
    for n=1,3 do set(d,n,0)end
   elseif mode==1 then
    set(d,4,on and 2 or 1)
   else
    if one==0 then set(d,4,base and 1 or 2)end
    set(d,mode-1,on and 0 or 1)
   end
  end
  -- A continuous recessed rail with individual beveled keycaps.
  local x,start,pitch,w=60,304,58,76
  rect(x-3,start-2,w+6,5*pitch+6,{88,85,80})
  rect(x-3,start-3,w+6,5*pitch+6,{12,11,10})
  for i,on in ipairs({off,base,deep,fast,boost})do
   local mode=i-1
   local row=start+mode*pitch
   local red=mode==0
   local label=red and 'Off' or tostring(mode)
   text(label,33,row+pitch/2,41,red and 18 or 22,on and accent or grey,true)
   local top,face,shine
   if red then
    top=on and {183,56,23} or {255,107,52}
    face=on and {220,63,19} or {255,83,27}
    shine={255,182,139}
   elseif mode==4 then
    top=on and {148,144,135} or {226,222,210}
    face=on and {187,182,171} or {209,204,192}
    shine={244,241,228}
   else
    top=on and {174,164,146} or {255,253,242}
    face=on and {213,205,188} or {248,239,218}
    shine={255,255,255}
   end
   local y=row+(on and 9 or 1)
   local h=on and 38 or 44
   grad(x+2,y,w-4,9,{81,64,46},top)
   rect(x+1,y+9,w-2,h+3,{110,91,66})
   grad(x,y+9,w-1,h,top,face)
   rect(x+3,y+8,w-7,1.5,on and face or shine)
   rect(x+2,y+9+h,w-5,1,face)
   hit({key=d.id..'Mode'..mode,label=red and 'Off' or 'Mode '..mode,kind='button',
    tooltip=true,click=function()press(mode,on)end},12,row,126,pitch-1)
  end
 elseif d.name=='Chorus' then
  local span=math.min(6,1.4+get(d,3)*.5)*2*math.pi/136
  local depth=get(d,4)
  local muted={132,134,135}
  for k=0,2 do
   local prev=164
   for j=0,136 do
    local y=164+math.sin(j*span+k*.85)*26*depth
    if j>0 then line(13+j,prev,14+j,y,k==1 and grey or muted)end
    prev=y
   end
  end
  dial(3,'Rate',82,255,43)
  bar(327)
  dial(1,'Length',42,395,31)
  dial(2,'Voices',122,395,31)
  dial(4,'Pitch Fudge',82,526,45)
 else
  local length=d.notes and get(d,7) or nil
  local spacing=length and 9+74*length or 33+get(d,1)*.14
  local gain=2^(get(d,2)/6)
  line(12,164,152,164,grey)
  for j=0,math.floor(130/spacing)do
   local x=18+j*spacing
   local v=j==0 and 29 or 24*gain^(j-1)
   for k=-4,4 do
    local h=v*math.exp(-math.abs(k)*.7)
    line(x+k,164-h,x+k,164+.55*h,grey)
   end
  end
  if length then
   text('Note Length',82,201,140,13,grey,true)
   for i,n in ipairs(d.notes)do
    local x,y=8+(i-1)%2*76,217+math.floor((i-1)/2)*48
    local on=math.abs(length-n/16)<.0001
    button('note'..n,noteNames[i]..' Note',x,y,72,45,on,function()set(d,7,n/16)end,' ')
    note(x+36,y+22,n,on and lit or grey,line,rect,disc)
   end
  else
   dial(1,'Delay',82,306,59)
   text('1',25,365,25,11)
   text('500',139,365,32,11)
  end
  bar(419)
  dial(2,'Feedback',82,517,53)
 end
end
