-- Reuse Console's source artwork and rotor caches. Only the faces change;
-- Custom owns parameter ranges, capture, section bounds and automation.
return function(A,dir)
 -- Shared Custom foreground, including the inactive icon atlas.
 local ink={182,185,187,cacheBase=720}
 local litInk={255,219,58,cacheBase=730}
 local K={ink=ink,litInk=litInk}
 local metal=dofile(dir..'metal737.lua')
 local atb=dofile(dir..'atb_caps.lua')
 local ir,ig,ib=ink[1]/255,ink[2]/255,ink[3]/255
 local function mark()gfx.set(ir,ig,ib,1)end
 local family={
  UV='ssl',BAX='ssl',Envelope='chrome',
  Silky='tape',Exciter='exciter',['737']='chrome',['737 Output']='chrome',ATB='atb',['EQP-1A']='pultec',
  ['160']='vca',['1176']='fet',['LA-2A']='opto',
  ['1073']='neve',['2254']='neve',
  ['2448']='api',['2500']='api',['550']='api',
  ISA='isa',['130']='isa',['ISA 110']='isa',
  ['610']='tube',['176']='tube',['610-A']='tube',
  ['A-Range']='range',['9146']='trident',Abbey='abbey',
  Jensen='ssl',Black='ssl',Brown='ssl',Pink='ssl',['4000']='ssl',['G-Bus']='ssl'}

 family['Gate/Exp']='ssl'
 K.filterPage={}
 K.modulePages=setmetatable({}, {__mode='k'})
 local apiRoles={'Input trim','Output gain','Ratio','Threshold','Attack','Release','Release'}
 local function style(d)
  if not d or d.slot=='filters' and d.name=='A-Range' then return end
  return family[d.name]
 end
 -- The same sweep drives the pointer, scale dots and labeled detents.
 function K.angle(d,f)
  if style(d)=='chrome' then return math.rad(268*f-134)end
  return (f-.5)*math.pi*(d and d.name=='Abbey' and 1 or 1.5)
 end
 local function scaleDots(x,y,r,z,d)
  mark()
  for i=0,10 do
   local a=K.angle(d,i/10)-math.pi/2
   gfx.circle(x+math.cos(a)*(r+4*z),y+math.sin(a)*(r+4*z),.72*z,1,1)
  end
 end
 local sslBlue={54,126,166}
 local modelColors={Black={37,39,40},Brown={100,75,69},Pink={171,108,137}}
 local function sslColor(d,n)
  local name=d.name
  if d.slot=='gain' then return {141,36,33}end
  if name=='UV' then
   if n>=13 then return {92,98,103} end
   if n>=11 then return {81,42,109} end
   -- UV numbers run high to low, opposite the SSL strip.
   n=n<=2 and 10 or n<=6 and 7 or 4
  end
  if name=='BAX' then return {38,38,40} end
  if name=='Gate/Exp' then return n>=6 and {48,105,70} or modelColors.Black end
  if d.slot=='filters' then return modelColors[name] or {146,150,148}end
  if name=='G-Bus' then return sslBlue end
  if name=='4000' then return n>=6 and {48,105,70} or {157,157,152}end
  if n>=10 then return {141,36,33} elseif n>=7 then return {35,75,54} elseif n>=4 then return sslBlue end
  return modelColors[name] or modelColors.Brown
 end
 -- A single circular cap avoids the elliptical shading baked into the 610 tiles.
 local function tube(x,y,r,z,f)
  gfx.set(.06,.06,.05,1);gfx.circle(x,y,r,1,1)
  for j=0,16 do
   local t=j/16
   gfx.set(.115+t*.17,.115+t*.17,.10+t*.15,1)
   gfx.circle(x-.25*r*t,y-.3*r*t,r*(.94-.7*t),1,1)
  end
  local a=(f-.5)*math.pi*1.5
  local u,v=math.sin(a),-math.cos(a)
  local w=math.max(.8*z,.055*r)
  mark()
  gfx.triangle(x+.49*r*u-v*w,y+.49*r*v+u*w,x+.49*r*u+v*w,y+.49*r*v-u*w,
    x+.9*r*u+v*w,y+.9*r*v-u*w,x+.9*r*u-v*w,y+.9*r*v+u*w)
 end
 -- Draw these caps against the strip itself so no source plate rotates with them.
 local function stripe(x,y,r,a,start,finish,width)
  local u,v=math.sin(a),-math.cos(a)
  local dx,dy=-v*r*width,u*r*width
  local x1,y1=x+r*start*u,y+r*start*v
  local x2,y2=x+r*finish*u,y+r*finish*v
  gfx.triangle(x1+dx,y1+dy,x1-dx,y1-dy,x2-dx,y2-dy,x2+dx,y2+dy)
 end
 -- EQP-1A skirted pots and tapered frequency switch handles.
 local function pultec(x,y,r,z,a,selector)
  local u,v=math.sin(a),-math.cos(a)
  local function disk(size,c)
   gfx.set(c,c,c+.004,1);gfx.circle(x,y,size*r,1,1)
  end
  disk(1,.025)
  if selector then
   local function handle(w,tip,tail,c)
    local dx,dy=-v*r*w,u*r*w
    local tx,ty=x+u*r*tip,y+v*r*tip
    local bx,by=x-u*r*tail,y-v*r*tail
    gfx.set(c,c,c+.004,1)
    gfx.triangle(tx,ty,x+dx,y+dy,x-dx,y-dy)
    gfx.triangle(x+dx,y+dy,bx+dx,by+dy,bx-dx,by-dy,x-dx,y-dy)
    gfx.circle(bx,by,r*w,1,1)
   end
   handle(.45,1.14,.51,.36)
   handle(.38,1.06,.51,.085)
   mark()
   stripe(x,y,r,a,-.26,1.06,.065)
  else
   disk(.96,.19)
   disk(.91,.055)
   for i=0,15 do
    local b=i*math.pi/8
    local c=.14+.11*math.cos(b+.72)
    gfx.set(c,c,c+.006,1)
    stripe(x,y,r,b,.68,.91,.122)
   end
   for i=0,9 do
    local b=a+i*math.pi/5
    local c=.18+.14*math.cos(b+.72)
    gfx.set(c,c,c+.008,1)
    gfx.circle(x+.57*r*math.sin(b),y-.57*r*math.cos(b),.18*r,1,1)
   end
   disk(.61,.025)
   disk(.54,.15)
   disk(.49,.065)
   mark()
   stripe(x,y,r,a,.31,1,math.max(.052,.66*z/r))
  end
 end
 local function holdCap(x,y,r,a)
  for j=0,2 do
   if j==0 then gfx.set(.065,.062,.077,1)
   elseif j==1 then gfx.set(.215,.21,.24,1)
   else gfx.set(.135,.132,.165,1)end
   local size=r*(1-j*.052)
   gfx.circle(x,y,.91*size,1,1)
   for i=0,7 do
    local b=a+i*math.pi/4
    gfx.circle(x+.66*size*math.sin(b),y-.66*size*math.cos(b),.34*size,1,1)
   end
  end
  mark()
  stripe(x,y,r,a,.08,.86,.047)
 end
 -- Cache the original face and tabs only. The atlas also contains the
 -- offset base and a fringe from the source panel outside these contours.
 local function rotor(slot,size,span,copy)
  if gfx.getimgdim(slot)==size then return end
  local dest=gfx.dest
  gfx.setimgdim(slot,size,size);gfx.dest=slot;gfx.mode=0;gfx.a=1
  for y=0,size-1 do
   local left,right=span(y)
   if left then copy(left,y,right-left+1)end
  end
  gfx.dest=dest
 end
 local function rangeCap(x,y,r,f)
  local stem='A-Range-input'
  local frame=A.art.layouts[stem].controls[2].frames[9]
  rotor(662,144,function(y)
   local left,right
   for x=0,143 do
    local u,v=x-72,y-72
    if u*u+v*v<=41*41
      or (u-v>=52 and u-v<=77 and math.abs(u+v)<=12)
      or (u<=-36 and u>=-54 and math.abs(v+.19*u)<=8)
      or (v>=36 and v<=54 and math.abs(u+.22*v)<=8) then
     left=left or x;right=x
    end
   end
   return left,right
  end,function(a,b,w)
   A.art.sprite(stem,{frame[1],frame[2]+a,frame[3]+b-1,w,1},a,b,w,1,0)
  end)
  local half=r*1.44
  gfx.mode=0;gfx.a=1
  gfx.blit(662,1,math.rad(-180+270*f),0,0,144,144,x-half,y-half,2*half,2*half)
 end
 K.stripe=stripe
 function K.isa(x,y,r,f,yellow)
   gfx.set(.11,.13,.17,1);gfx.circle(x,y,r,1,1)
   gfx.set(.3,.33,.37,1)
   for i=1,32 do
    local a=i*math.pi/16;local dx,dy=math.sin(a)*r,math.cos(a)*r
    gfx.line(x+.82*dx,y+.82*dy,x+dx,y+dy,1)
   end
   if yellow then gfx.set(.65,.42,.09,1)else gfx.set(.41,.44,.49,1)end
   gfx.circle(x,y,.81*r,1,1)
   if yellow then gfx.set(.914,.706,.216,1)else gfx.set(.714,.733,.761,1)end
   gfx.circle(x,y,.73*r,1,1)
   local angle=K.angle(nil,f)
   gfx.set(.09,.10,.13,1)
   stripe(x,y,r,angle,0,.99,.086)
 end
 local function exciter(x,y,r,z,f)
  -- Glossy black cap with recessed skirt, scale arc and round index.
  local a=K.angle(nil,f)
  gfx.set(.42,.46,.49,1)
  for j=0,52 do
   local t=-.93+j*2.1/52
   gfx.circle(x+(r+3*z)*math.sin(t),y-(r+3*z)*math.cos(t),1.42*z,1,1)
  end
  scaleDots(x,y,r,z)
  gfx.set(.045,.048,.05,1);gfx.circle(x,y+z,r,1,1)
  gfx.set(.25,.26,.27,1);gfx.circle(x,y-z*.5,r*.98,1,1)
  gfx.set(.055,.06,.065,1);gfx.circle(x,y,r*.94,1,1)
  for j=0,12 do
   local t=j/12
   local c=.09+.16*t*t
   gfx.set(c,c+.004,c+.009,1)
   gfx.circle(x-r*t*.18,y-r*t*.50,r*(.88-.61*t),1,1)
  end
  gfx.set(.066,.069,.074,1);gfx.circle(x,y+r*.25,r*.64,1,1)
  gfx.set(.34,.35,.36,1)
  for i=-11,4 do stripe(x,y,r,i*.056,.86,.897,.03)end
  mark();gfx.circle(x+math.sin(a)*r*.58,y-math.cos(a)*r*.58,r*.14,1,1)
 end
 -- Skirted caps on the shared track tint. Plate has a turned metal face.
 local capColors={
  Color={172/255,48/255,81/255},['Vintage Exciter']={233/255,184/255,60/255},
  Clipper={192/255,202/255,85/255},['Stereo Width']={67/255,201/255,221/255},
  ['Mid/Side']={161/255,5/255,13/255},['5-Band Comp']={224/255,124/255,189/255},
  ['True Peak Limit']={181/255,196/255,219/255},
  DrumVerb={.557,.412,.69},['Duck Delay']={213/255,161/255,50/255},
  ADT={99/255,125/255,215/255},['Dark Reverb']={.081,.081,.09},
  ['Transformer Saturation']={.84,.43,.19},
  Smooth={86/255,214/255,188/255},['Transient Shaper']={242/255,172/255,100/255},
  ['Sine Kick']={.31,.60,.82},
  ['De-Esser']={.29,.68,.57},
  ['7-Band Parametric EQ']={.66,.48,.83},
['Room Reverb']={.32,.30,.29},['Hall Reverb']={.29,.36,.45},
  ['Custom Click']={.18,.56,.71},
  ['3-Band Splitter']={.20,.67,.33},Ensemble={.325,.608,.761},['Rotary Speaker']={.686,.455,.259},
  Mistress={.259,.588,.467},['Grey Flange']={.576,.604,.651},
  ['Script Phase']={.835,.4,.176},UniVibe={211/255,83/255,87/255},
  Chorus={.25,.47,.46},Delay={.24,.25,.26},['Slapback Delay']={.24,.25,.26}}
 local blackPointer={
  Smooth=true,['Transient Shaper']=true,
  ['Vintage Exciter']=true,
  Clipper=true,['Stereo Width']=true,['Mid/Side']=true,['5-Band Comp']=true,['True Peak Limit']=true,
  ['Grey Flange']=true, -- existing dark indicator
  ['Transformer Saturation']=true,['Sine Kick']=true,['De-Esser']=true,['7-Band Parametric EQ']=true,
  DrumVerb=true,['Duck Delay']=true,ADT=true
 }
 local function returnCap(d,x,y,r,z,f)
  local a=K.angle(d,f)
  local plate=d.space==0
  local face=plate and .72 or .79
  local count=d.space==1 and 12 or d.space==2 and 20 or 40
  scaleDots(x,y,r,z,d)
  gfx.set(.30,.29,.28,1);gfx.circle(x,y,r,1,1)
  gfx.set(.063,.063,.067,1);gfx.circle(x,y,r*.96,1,1)
  gfx.set(.22,.21,.2,1)
  for j=1,count do stripe(x,y,r,a+j*2*math.pi/count,face,.92,.56/count)end
  mark();gfx.circle(x,y,r*(face+.018),1,1)
  if plate then
   for j=0,127 do
    local u=j*math.pi/64
    local v=.72+.13*math.sin(4*u)+.04*math.sin(8*u)
    gfx.set(v,v*.91,v*.77,1)
    gfx.triangle(x,y,x+r*face*math.cos(u),y+r*face*math.sin(u),
      x+r*face*math.cos(u+.055),y+r*face*math.sin(u+.055))
   end
  else
   local col=capColors[d.name]
   for j=0,16 do
    local u=j/16
    local v=.59+.55*u
    gfx.set(col[1]*v,col[2]*v,col[3]*v,1)
    gfx.circle(x,y-.51*r*u,r*(face-.51*u),1,1)
   end
  end
  if d.name=='Mid/Side' then gfx.set(1,.97,.93,1)
  elseif blackPointer[d.name] then gfx.set(0,0,0,1)
  elseif d.name=='Dark Reverb' or d.name=='Color' then gfx.set(1,1,1,1)else mark()end
  stripe(x,y,r,a,plate and .73 or .17,plate and .99 or .76,.045)
 end
 function K.knob(d,n,x,y,r,z,f,stops)
  if d and d.name=='Roominator' then
   for i=0,30 do
    local a=K.angle(d,i/30)
    if i<=f*30 then gfx.set(litInk[1]/255,litInk[2]/255,litInk[3]/255,1)else gfx.set(.41,.43,.43,1)end
    gfx.circle(x+1.04*r*math.sin(a),y-1.04*r*math.cos(a),1.25*z,1,1)
   end
   metal.knob(x,y,r*.88,K.angle(d,f),3)
   return true
  end
  if d and (d.slot=='effect' or capColors[d.name]) then returnCap(d,x,y,r,z,f);return true end
  local s=style(d)
  if s=='tape' then
   if d.slot~='gain' then scaleDots(x,y,r,z,d)end
   metal.knob(x,y,r,K.angle(d,f),n)
   return true
  end
  if not s or not A.art then return false end
  local k,name=d.slot,d.name
  if s=='exciter' then
   exciter(x,y,r,z,f)
  elseif s=='chrome' then
   metal.knob(x,y,r,K.angle(d,f))
  elseif s=='pultec' then
   pultec(x,y,r,z,K.angle(d,f),stops)
  elseif s=='atb' then
   -- Sample the interior of the original dark ATB cap, excluding the plate.
   if gfx.getimgdim(710)~=1100 then assert(gfx.loadimg(710,dir..'classic/ATB.png')>=0)end
   rotor(665,60,function(row)
    local dx=math.floor(math.sqrt(900-(row-30)^2))
    return 30-dx,math.min(59,30+dx)
   end,function(a,b,w)gfx.blit(710,1,0,35+a,370+b,w,1,a,b,w,1)end)
   mark()
   for i=0,10 do
    local a=math.rad(25.6*i-128)
    gfx.circle(x+(r+3*z)*math.sin(a),y-(r+3*z)*math.cos(a),.72*z,1,1)
   end
   gfx.mode=0;gfx.a=1
   if k=='gain' then atb.gain(x,y,r)
   else gfx.blit(665,1,0,0,0,60,60,x-r,y-r,2*r,2*r)end
   mark();stripe(x,y,r,math.rad(256*f-128),.15,.91,.066)
  elseif s=='vca' then
   mark()
   for j=0,20 do
    local a=K.angle(d,j/20)
    local u,v=math.sin(a),-math.cos(a)
    local outer=r+(j%5==0 and 6 or 4)*z
    gfx.line(x+u*(r+2*z),y+v*(r+2*z),x+u*outer,y+v*outer,1)
   end
   gfx.set(.06,.06,.06,1);gfx.circle(x,y,r,1,1)
   gfx.set(.35,.35,.36,1);gfx.circle(x,y-z,.93*r,1,1)
   gfx.set(.14,.14,.15,1);gfx.circle(x,y,.77*r,1,1)
   mark();stripe(x,y,r,K.angle(d,f),.32,.95,.065)
  elseif s=='fet' or s=='opto' then
   local angle=K.angle(d,f)
   local optical=s=='opto'
   local count=optical and 10 or n>2 and 6 or 12
   mark()
   for i=0,count do
    local a=K.angle(d,i/count)
    local u,v=math.sin(a),-math.cos(a)
    gfx.line(x+u*(r+2*z),y+v*(r+2*z),x+u*(r+5*z),y+v*(r+5*z),1)
   end
   gfx.set(.055,.054,.05,1);gfx.circle(x,y,r,1,1)
   if optical then
    for j=0,9 do
     local a=angle+j*math.pi/5
     gfx.set(.22,.21,.20,1)
     gfx.circle(x+.73*r*math.sin(a),y-.73*r*math.cos(a),.24*r,1,1)
    end
    gfx.set(.075,.073,.069,1);gfx.circle(x,y,.83*r,1,1)
    gfx.set(.145,.14,.135,1);gfx.circle(x,y,.74*r,1,1)
    mark();stripe(x,y,r,angle,.23,.96,.045)
   else
    -- Rev D black skirt, fine knurling, turned aluminium insert.
    local level=n<=2
    local cap=level and .63 or .55
    gfx.set(.19,.185,.18,1);gfx.circle(x,y,r*.965,1,1)
    gfx.set(.046,.045,.043,1);gfx.circle(x,y,r*.924,1,1)
    for j=0,31 do
     gfx.set(.18,.175,.17,1)
     stripe(x,y,r,angle+j*math.pi/16,.69,.86,.026)
    end
    gfx.set(.078,.074,.07,1);gfx.circle(x,y,r*.78,1,1)
    mark();stripe(x,y,r,angle,cap,.99,level and .067 or .085)
    gfx.set(.41,.397,.37,1);gfx.circle(x,y,r*(cap+.026),1,1)
    mark();gfx.circle(x,y,r*cap,1,1)
    local face=r*(cap-.045)
    for j=0,47 do
     local a=j*math.pi/24
     local b=a+math.pi/24
     local c=.72+.136*math.cos(2*a+.8)+.05*math.sin(4*a)+.018*(j%2)
     gfx.set(c,c*.988,c*.95,1)
     gfx.triangle(x,y,x+math.cos(a)*face,y+math.sin(a)*face,x+math.cos(b)*face,y+math.sin(b)*face)
    end
   end
  elseif s=='neve' then
   local wing=k=='gain' and 'redwing' or k=='filters' and 'blackwing' or k=='eq' and (n==1 or n==3) and 'blue'
   if stops then wing="detent_"..(wing or "gray")end
   A.E.custom80cap(x,y,r,f,wing or nil,z,ink)
  elseif s=='ssl' then
   if not stops then scaleDots(x,y,r,z)end
   A.ssl(x,y,r,sslColor(d,n),f,z,true,ink)
  elseif s=='api' then
   -- Use independent full-size rotors for the two halves of a 550 control.
   local role=k=='comp' and apiRoles[n] or 'Gain'
   -- Both 550 banks use blue gain caps and silver frequency selectors.
   if k=='eq' and (n==2 or n==5 or n==7 or n==11 or n==14 or n==16 or n==18) then
    role='Threshold'
   end
   local w=r*2.55
   if not stops then scaleDots(x,y,r,z)end
   A.art.api.knob(role,x-w/2,y-w/2,w,w,f,nil,true)
  elseif s=='abbey' then
   local angle=K.angle(d,f)
   if not stops then scaleDots(x,y,r,z,d)end
   if k=='comp' and n==5 then
    holdCap(x,y,r,angle)
    return true
   end
   local slot=657
   if gfx.getimgdim(slot)~=1000 then assert(gfx.loadimg(slot,dir..'classic/Abbey-parts.png')>=0)end
   local index=k=='gain' and 2 or k=='eq' and 1 or 0
   gfx.mode=0;gfx.a=1
   local half=r*1.28
   -- Keep the Abbey pointer and stem, cutting off the displaced base.
   local cap=index==2 and 666 or 663+index
   rotor(cap,200,function(row)
    if row<18 or row>161 then return end
    local dx=math.floor(math.sqrt(math.max(0,53^2-(row-100)^2)))
    if row<55 then dx=math.max(dx,math.ceil((row-18)*.6))end
    if row>100 then dx=math.max(dx,28)end
    return 100-dx,100+dx
   end,function(a,b,w)
    gfx.blit(slot,1,0,index*200+a,b,w,1,a,b,w,1)
   end)
   gfx.blit(cap,1,angle,0,0,200,200,x-half,y-half,2*half,2*half)
  elseif s=='isa' then
   -- The ISA atlas includes the blue console plate. Draw its ribbed cap
   -- directly so the original track gradient shows between the teeth.
   local yellow=k=='gain' or k=='comp' and (n==3 or n==4 or n==5)
     or k=='eq' and (n==2 or n==4 or n==7 or n==11)
   if not stops then scaleDots(x,y,r,z)end
   K.isa(x,y,r,f,yellow)
  elseif s=='trident' then
   -- CB9146 black fluted aluminium with a narrow, radial index.
   if not stops then scaleDots(x,y,r,z)end
   local a=K.angle(d,f)
   gfx.set(.048,.049,.055,1);gfx.circle(x,y,r,1,1)
   for j=0,31 do
    local b=a+j*math.pi/16
    local c=.16+.065*math.cos(b+.65)
    gfx.set(c,c,c+.014,1)
    stripe(x,y,r,b,.87,.985,.055)
   end
   gfx.set(.17,.17,.183,1);gfx.circle(x,y,.923*r,1,1)
   gfx.set(.037,.038,.048,1);gfx.circle(x,y,.885*r,1,1)
   for j=0,31 do
    local b=j*math.pi/16
    local c=.057+.021*math.cos(2*b+.48)
    gfx.set(c,c,c+.012,1)
    gfx.triangle(x,y,x+r*.86*math.cos(b),y+r*.86*math.sin(b),
     x+r*.86*math.cos(b+math.pi/16),y+r*.86*math.sin(b+math.pi/16))
   end
   mark()
   stripe(x,y,r,a,0,.935,math.max(.032,.65*z/r))
  elseif s=='range' then
   if not stops then scaleDots(x,y,r,z)end
   rangeCap(x,y,r,f)
  else
   if not stops then scaleDots(x,y,r,z)end
   tube(x,y,r,z,f)
  end
  return true
 end
 -- Cache the oval from the same artwork used by the full 737 strip.
 local function meterX(u)return 82+(u-187.5)*150/336 end
 local function meterY(v)return 124+(v-17)*54/156 end
 function K.face737(x,y,z)
  if gfx.getimgdim(708)~=375 then assert(gfx.loadimg(708,dir..'classic/Avalon-input.png')>=0)end
  rotor(669,336,function(row)
   if row>=156 then return end
   local dx=math.floor(168*math.sqrt(1-((row-77.5)/78)^2))
   return 168-dx,167+dx
  end,function(a,b,w)gfx.blit(708,1,0,20+a,17+b,w,1,a,b,w,1)end)
  gfx.mode=0;gfx.a=1
  gfx.blit(669,1,0,0,0,336,156,x+7*z,y+124*z,150*z,54*z)
 end
 -- Needle tips in source pixels, measured at the printed VU ticks.
 local vu737={{0,234,67},{1,210,64},{3,185,63},{5,160,64},{7,136,68},{10,110,75},{20,80,85},{48,60,95}}
 local function tip737(db)
  for i=2,#vu737 do
   local a,b=vu737[i-1],vu737[i]
   if db<=b[1] then
    local f=(db-a[1])/(b[1]-a[1])
    return meterX(a[2]+f*(b[2]-a[2])),meterY(a[3]+f*(b[3]-a[3]))
   end
  end
  return meterX(60),meterY(95)
 end
 local analog={['737']=true,['1176']=true,['LA-2A']=true,['176']=true,['2254']=true,['2500']=true,['9146']=true,Abbey=true,['G-Bus']=true}
 function K.analog(d)return analog[d.name]end
 -- Keep the same arc for the scale and pointer. G-Bus reads left to right.
 local dark,red={42,34,26},{147,44,28}
 local function point(db,name)
  local dx=(name=='160' and db+10 or name=='G-Bus' and (db-10)*3 or (10-db)*3)*2.23
  return 82+dx,140+.0017*dx*dx
 end
 function K.scale(rect,grad,line,text,name)
  local level,bus=name=='160',name=='G-Bus'
  rect(bus and 7 or 3,125,bus and 150 or 158,bus and 36 or 38,{12,12,13})
  if bus then grad(8,126,148,34,{0,0,0},{16,18,19})
  else grad(5,127,154,34,{212,180,127},{255,239,201})end
  local majorStep=bus and 4 or level and 10 or 5
  for db=level and -40 or 0,20,level and 2 or 1 do
   local x,y=point(db,name)
   local major=db%majorStep==0
   local color=bus and ink or db>(level and 0 or 16) and red or dark
   line(x,y,x+(82-x)*.025,y+(major and 4 or 2),color)
   if major then text(db,x,y-6,20,10,color,true)end
  end
 end
 local needles=setmetatable({},{__mode='k'})
 function K.needle(t,d,db,x,y,z,now)
  local level=d.name=='160'
  local optical=d.name=='737'
  if not level then db=math.max(0,math.min(optical and 48 or 20,db))end
  needles[t]=needles[t] or {}
  local channel=d.bank or 'comp'
  local state=needles[t][channel]
  if not state or state.model~=d then state={model=d,db=db,time=now};needles[t][channel]=state end
  if state.db~=db then
   local tau=optical and (db>state.db and .065 or .22) or level and .085 or .12
   state.db=db+(state.db-db)*math.exp(-math.max(0,now-state.time)/tau)
  end
  state.time=now
  if optical then
   local u,v=tip737(state.db)
   local base=x+82*z
   gfx.set(.12,.09,.07,1)
   gfx.triangle(base-.75*z,y+176*z,x+(u-.38)*z,y+v*z,x+(u+.38)*z,y+v*z,base+.75*z,y+176*z)
   return
  end
  local px,py=point(math.max(-40,math.min(20,state.db)),d.name)
  local foot=x+(82+(px-82)*.82)*z
  if d.name=='G-Bus' then foot=x+(82+(px-82)*.43)*z;mark()else gfx.set(.62,.16,.09,1)end
  gfx.triangle(foot-z,y+160*z,x+(px-.45)*z,y+py*z,x+(px+.45)*z,y+py*z,foot+z,y+160*z)
 end
 function K.meter160(t,d,db,excess,live,x,y,z,now)
  K.needle(t,d,db,x,y,z,now)
  for i=1,2 do
   local cx=x+(i==1 and 23 or 141)*z
   local cy=y+222*z
   local light=not live and .13 or math.abs(excess)<.15 and .48 or (excess>0)==(i==2) and 1 or .16
   gfx.set(.07,.065,.06,1);gfx.circle(cx,cy,5.5*z,1,1)
   gfx.set(light,(i==1 and .69 or .21)*light,.12*light,1);gfx.circle(cx,cy,4.1*z,1,1)
  end
 end
 -- Translate the printed units back to the model's native slider.
 function K.parser(d,n,kind,format,current,stops)
  local p=d.params[n]
  local function clean(s)return tostring(s):lower():gsub('%s','')end
  local function split(s)
   local raw,unit=clean(s):match('^([+-]?[%d.]+)(.*)$')
   local x=tonumber(raw)
   if not x then return end
   if unit=='k' or unit=='khz' then return x*1000,'hz' end
   return x,unit
  end
  return function(input)
   local raw=clean(input)
   local printed=clean(format(current))
   if raw==printed then return current end
   local x,unit=split(raw)
   if stops then
    for i,stop in ipairs(stops)do
     local value=p.lo+(i-1)*p.step
     local shown=clean(format(value))
     local y,u=split(shown)
     if raw==shown or raw==clean(stop) or x and y and
      (x==y and (unit=='' or unit==u) or unit=='hz' and u=='hz' and x==y
       or unit=='ms' and u=='s' and x==1000*y or unit=='s' and u=='ms' and 1000*x==y) then return value end
    end
    return
   end
   if d.studio then
    if not x then return end
    if d.name=='5-Band Comp' and unit=='s' and ((n-5)%7==2 or (n-5)%7==3) then return x*1000 end
    return x
   end
   if d.units then
    local u=d.units[n]
    if u=='pan' and raw=='c' then return 0 end
    if d.name=='DrumVerb' and n==1 and raw=='off' then return -80 end
    if not x then return end
    if u=='pan' and unit=='l' then return -math.abs(x) end
    if u=='s' and unit=='ms' then return x/1000 end
    if u=='ms' and unit=='s' then return x*1000 end
    return x
   end
   if raw=='out' then return kind=='HPF' and p.lo or kind=='LPF' and p.hi or nil end
   if raw=='limit' or raw=='∞:1' then return kind=='Ratio' and p.hi or nil end
   if not x then return end
   local _,shownUnit=split(printed)
   if unit=='' then unit=shownUnit end
   if d.slot=='effect' then
    if d.splitter then return unit=='hz' and x or nil end
    if (d.space==1 or d.space==2) and n==1 then return unit=='%' and x/100 or nil end
    if d.space and n==1 and unit=='ms' then return x/1000 end
    if (d.space and n==2 or not d.space and n==1) and unit=='s' then return x*1000 end
    return x
   end
   if d.name=='1176' and n>=3 then
    if x<=0 then return end
    if n==3 then return 1-6*math.log((unit=='ms' and x*1000 or x)/800,40) end
    return 1-6*math.log((unit=='s' and x*1000 or x)/1100,22)
   end
   if d.name=='160' and n==1 and unit=='v' then return x*1000 end
   local seconds=d.name=='4000' or d.name=='Gate/Exp'
   if unit=='s' and not seconds then return x*1000 end
   if unit=='ms' and seconds then return x/1000 end
   if d.name=='UV' and (n==3 or n==7) then return x/split(format(1)) end
   if kind=='Gain' and p.lo==-1 and p.hi==1 then return x/split(format(1)) end
   if kind=='Q' and p.lo==0 and p.hi==1 then
    if x<=0 then return end
    return math.log(x/.5,d.name=='Black' and 9 or 5)
   end
   if kind=='Freq' then
    local top=split(format(p.hi))
    if top and top>0 then return x*p.hi/top end
   end
   return x
  end
 end
 return K
end
