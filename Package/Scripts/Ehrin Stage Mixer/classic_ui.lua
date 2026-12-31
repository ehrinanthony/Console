return function(A,dir)
local setfont=A.setfont or gfx.setfont
local R,E=A.R,A.E
local monitor=dofile(dir..'monitor_controls.lua')(A)
local layouts=dofile(dir..'classic/layouts.lua')
local eq={
 ['610']={Gain=4,['100 Hz']=0,['10 kHz']=1},
 API={Gain=22,['EQ in']=20,A=0,B=0},
 ['A-Range']={['Input gain']=16,['High frequency']=6,['High gain']=7,['High mid frequency']=4,['High mid gain']=5,['Low mid frequency']=2,['Low mid gain']=3,['Low frequency']=0,['Low gain']=1,['HP 25 Hz']=8,['HP 50 Hz']=9,['HP 100 Hz']=10,['LP 9k Hz']=11,['LP 12k Hz']=12,['LP 15k Hz']=13,['EQ in']=14},
 ISA={['Input drive']=16,['Output trim']=17,['HIGH shelf frequency']=2,['HIGH shelf gain']=3,['LOW shelf frequency']=0,['LOW shelf gain']=1,['HI MID frequency']=8,['HI MID range']=9,['HI MID gain']=10,['HI MID Q']=11,['LO MID frequency']=4,['LO MID range']=5,['LO MID gain']=6,['LO MID Q']=7,['High pass']=12,['Low pass']=13,['EQ in']=14}
}
local api={
 [0]={['LF frequency']=1,['LF gain']=2,['LF shelf']=3,['MF frequency']=4,['MF gain']=5,['HF frequency']=6,['HF gain']=7,['HF shelf']=8},
 [1]={['LF frequency']=10,['LF gain']=11,['LF shelf']=12,['LM frequency']=13,['LM gain']=14,['HM frequency']=15,['HM gain']=16,['HF frequency']=17,['HF gain']=18,['HF shelf']=19}
}
local comp={
 ['610']={In=0,Out=1,Ratio=2,ATK=3,REL=4,Compressor=5},
 API={['Input trim']=0,['Output gain']=1,Ratio=2,Threshold=3,Attack=4,Release=5,TYPE=7,KNEE=8,THRUST=9,['Comp in']=10},
 ['A-Range']={['Compressor input trim']=0,['Compressor output gain']=1,['Compression ratio']=2,Attack=3,Release=4,['Compressor in']=5},
 ISA={['Compressor input trim']=0,['Compressor output gain']=1,['Compression ratio']=2,Threshold=3,Attack=4,Release=5,['Auto release']=6,['Compressor in']=7}
}
local native={Polarity={'polarity','B_PHASE'},Solo={'solo','I_SOLO'},Mute={'mute','B_MUTE'},REC={'record','I_RECARM'}}
local volume={Level=true,['Channel level']=true,['Bus level']=true}
local slots,nextSlot={},310
-- Printed LEVEL and PAN ink from the 610 panel, and the live readout ink.
local readoutInk={.92*255,.92*255,.87*255}
local ink610={label={236,235,220},value=readoutInk}
local function readout(s,x,y,w,h,dark,bold)
 setfont(1,'Segoe UI',math.max(7,math.floor(h+.5)),bold and 98 or 0)
 local width=gfx.measurestr(s)
 local c=readoutInk
 if dark then gfx.set(.16,.15,.13,1)else gfx.set(c[1]/255,c[2]/255,c[3]/255,1)end
 gfx.x=x+(w-width)/2;gfx.y=y;gfx.drawstr(s)
end
-- The same dark level display is used on every A Range output.
local function rangeDisplay(v,x,y,z)
 gfx.set(.12,.13,.15,1);gfx.rect(x,y,26*z,10*z,1)
 readout(v<=-90 and '-inf' or string.format('%.1f',v),x,y,26*z,10*z,false)
end
local function format(v,s)
 if s and s.labels then return s.labels[math.floor(v+.5)+1] or tostring(v) end
 return string.format('%.2f',v):gsub('%.?0+$','')
end
local function parse_value(input,s)
 local function clean(v)return tostring(v):lower():gsub('%s+','')end
 local v=clean(input)
 if s.labels then
  for i,label in ipairs(s.labels)do
   if clean(label)==v then return s.lo+(i-1)*s.step end
  end
 end
 local function number(text)
  local raw,unit=text:match('^([%+%-]?[%d%.]+)(.*)$')
  local n=tonumber(raw)
  if not n then return end
  if unit=='k' or unit=='khz' then return n*1000 end
  if unit=='s' then return n*1000 end
  if unit=='' or unit=='hz' or unit=='ms' or unit=='db' or unit==':1' then return n end
 end
 local n=number(v)
 if s.labels and n then
  for i,label in ipairs(s.labels)do if number(clean(label))==n then return s.lo+(i-1)*s.step end end
  return nil
 end
 return n
end
local function draw_sprite(stem,sprite,x,y,w,h,angle)
 local page,sx,sy,sw,sh=table.unpack(sprite)
 local file=stem..'-hd'..page
 if not slots[file]then
  assert(gfx.loadimg(nextSlot,dir..'classic/'..file..'.png')>=0,'Missing Console artwork '..file)
  slots[file]=nextSlot;nextSlot=nextSlot+1
 end
 gfx.a=1;gfx.mode=0;gfx.blit(slots[file],1,angle or 0,sx,sy,sw,sh,x,y,w,h)
end
-- One calibrated curve drives A-Range drawing and pointer interaction.
local rangeStops={{-90,0},{-60,.08},{-40,.18},{-30,.26},{-20,.34},{-10,.52},{-5,.63},{0,.74},{5,.8483333333},{10,.9566666667},{12,1}}
local function range_map(value,inColumn,outColumn)
 value=math.max(rangeStops[1][inColumn],math.min(rangeStops[#rangeStops][inColumn],value))
 for i=2,#rangeStops do
  local a,b=rangeStops[i-1],rangeStops[i]
  if value<=b[inColumn] then return a[outColumn]+(value-a[inColumn])/(b[inColumn]-a[inColumn])*(b[outColumn]-a[outColumn])end
 end
end
local function range_fraction(db)return range_map(db,1,2)end
local function range_db(f)return range_map(f,2,1)end
-- The ISA master has more space below its utilities than a channel.
local function isaOutput(top)
 return {pan={8,top+12,26,26},panRead={4,top+44,34,11},
  fader={40,top,66,710-top},levelRead={4,687,34,11},keysY=715}
end
local isaChannel,isaEffect,isaMaster=isaOutput(503),isaOutput(498),isaOutput(331)
-- Use the nine units recovered by aligning the bus keys with the channel.
local isaGap={filters=6,utilities=7,output=8}
local isaCapWidth=17
local isaHandle
local function rangeHeight(y,h)
 -- Start five units above the bottom of Pan, keeping the lower endpoint.
 return h+y-(499-5),499-5
end
local function range_fader(stem,c,x,y,w,h,db,z,painted,layer)
 local isa=stem:match("^ISA")
 local scale=isa and z or w/c.box[3]
 local cw,ch=c.cap[4]*scale/4,c.cap[5]*scale/4
 -- The engraved black index is at source row 94.5, not the sprite midpoint.
 local index=94.5*scale/4
 if isa then cw=isaCapWidth*scale;ch=cw*117/54;index=ch/2 end
 local left=isa and x+(w-cw)/2 or x+c.motion[1]*scale;local cx=isa and x+w/2 or left+56*scale/4
 local top=y+5*scale+index;local travel=h-ch-10*scale
 if layer~='live' then
  if not painted then
    if isa then gfx.set(63/255,81/255,125/255,1)else gfx.set(164/255,159/255,152/255,1)end;gfx.rect(x,y+5*scale,w,h-5*scale,1)
  end
  gfx.set(.10,.09,.09,1);gfx.rect(cx-2*scale,top,4*scale,travel,1)
  for _,mark in ipairs(rangeStops)do
   local yy=top+(1-mark[2])*travel
   if isa then gfx.set(.85,.85,.8,1)else gfx.set(.20,.19,.18,1)end;gfx.line(cx+cw*.48,yy,cx+cw*.59,yy)
   if mark[1]~=10 then readout(mark[1]==-90 and '-inf' or (mark[1]>0 and '+' or '')..tostring(mark[1]),cx+cw*.60,yy-3.5*scale,24*scale,7*scale,not isa)end
  end
 end
 if layer=='print' then return end
 local yy=top+(1-range_fraction(db))*travel
 if isa then
  if not isaHandle then isaHandle=gfx.loadimg(296,dir..'fader-handle.png')end
  gfx.set(151/255,153/255,151/255,1);gfx.rect(left,yy-index,cw,ch,1)
  gfx.mode=0;gfx.a=1;gfx.blit(isaHandle,1,0,1,2,52,113,left,yy-index,cw,ch)
 else draw_sprite(stem,c.cap,left,yy-index,cw,ch)end
 return travel
end
local isaMeterSlot
local rangeMeterSlot
local function range_face(title,x,y,w,h,f)
 if title=='ISA_MONO' or title=='ISA_RESET' then
  if not isaMeterSlot then isaMeterSlot=gfx.loadimg(295,dir..'classic/ISA-meters.png')end
  local column=title=='ISA_RESET' and 2 or (f>0 and 1 or 0)
  gfx.mode=0;gfx.a=1;gfx.blit(isaMeterSlot,1,0,column*132,164,132,80,x,y,w,h)
  return
 end
 if title=='ISA_LUFS' then
  if not isaMeterSlot then isaMeterSlot=gfx.loadimg(295,dir..'classic/ISA-meters.png')end
  gfx.mode=0;gfx.a=1;gfx.blit(isaMeterSlot,1,0,0,0,392,164,x,y,w,h)
  f=math.max(0,math.min(1,f));gfx.set(.13,.11,.09,1)
  gfx.line(x+w/2,y+h*140/164,x+w*(43+299*f)/392,y+h*(88-158*f+146*f*f)/164,1)
  return
 end
 if not rangeMeterSlot then
  rangeMeterSlot=gfx.loadimg(297,dir..'classic/A-Range-meters.png')
  assert(rangeMeterSlot>=0,'Missing A-Range meter artwork')
 end
 if title=='MONO' then
  gfx.mode=0;gfx.a=1;gfx.blit(rangeMeterSlot,1,0,f>0 and 120 or 0,328,120,88,x,y,w,h)
  return
 end
 gfx.mode=0;gfx.a=1;gfx.blit(rangeMeterSlot,1,0,0,title=='GR' and 164 or 0,388,164,x,y,w,h)
 f=math.max(0,math.min(1,f))
 gfx.set(.13,.11,.09,1)
 gfx.line(x+w/2,y+h*140/164,x+w*(43+295*f)/388,y+h*(88-158*f+146*f*f)/164,1)
end
local rangeFrequencyLabels={
 ['High frequency']={'8','10','12','15'},
 ['High mid frequency']={'3','5','7','9'},
 ['Low mid frequency']={'250','500','1K','2K'},
 ['Low frequency']={'50','80','100','150'}
}
local rangeCompScale=.78
local function range_comp_background(stem,L,x,y,z)
 local left,right=math.floor(x),math.ceil(x+L.w*z)
 local top,bottom=math.floor(y+200*z),math.ceil(y+396*z)
 gfx.set(81/255,69/255,78/255,1);gfx.rect(left,top,right-left,bottom-top,1)
end
local function range_dividers(x,y,w,z,bus)
 local left,right=math.floor(x+.5),math.floor(x+w*z+.5)
 local edge=math.max(1,math.floor(z+.5))
 for _,row in ipairs(bus and {145,200,396} or {145,207})do
  local yy=math.floor(y+row*z+.5)
  gfx.set(162/255,147/255,151/255,1);gfx.rect(left+edge,yy,right-left-2*edge,math.max(1,.6*z),1)
 end
end
-- Use the family's output hardware on the real master while retaining its meters.
local hardware2448,dial610
-- Use the panel's physical knob size, including bus and master variants.
local function classicPan(mode,bus,master,cx,cy,z,binding,f)
 local stem=mode..(bus and '-bus' or '-input')
 for _,c in ipairs(layouts[stem].controls)do
  if c.name=='Pan' then
   local d=(mode=='ISA' and 26 or c.box[3])*z
   local x,y=cx-d/2,cy-d/2
   if mode=='610' then dial610(x,y,d,z,binding,f)
   elseif mode=='API' then hardware2448.knob('Pan',x,y,d,d,f)
   else
    local img=c.frames[1+math.floor(f*16+.5)]
    if mode=='ISA' then draw_sprite(stem,img,x-2*z,y-2*z,32*z,33*z)
    elseif master then draw_sprite(stem,img,x,y,d,d)
    else draw_sprite(stem,img,x+(c.art[1]-c.box[1])*z,y+(c.art[2]-c.box[2])*z,img[4]*z/4,img[5]*z/4)end
   end
   return d/2
  end
 end
end
local function master_output(mode,t,key,x,y,w,h,z)
 local stem=mode..'-input';local panel=layouts[stem]
 local binding=E.control_binding(t,key);local v=binding.get()
 for _,c in ipairs(panel.controls)do
  if (key=='volume' and volume[c.name]) or (key=='pan' and c.name=='Pan') then
   local f=math.max(0,math.min(1,(v-binding.lo)/(binding.hi-binding.lo)))
   local faderTravel=h
   if key=='pan' then classicPan(mode,false,true,x+w/2,y+h/2,z,binding,f)
   elseif mode=='API' then
    if c.cap then faderTravel=hardware2448.fader(x,y,w,h,v)
    else hardware2448.knob(c.name,x,y,w,h,f)end
   elseif (mode=='A-Range' or mode=='ISA') and c.cap then faderTravel=range_fader(stem,c,x,y,w,h,v,z)
   elseif c.cap then
    local bx,by,bw,bh=table.unpack(c.box);local offset=0
    for _,tile in ipairs(panel.base)do
     local first=math.max(by*4,offset);local last=math.min((by+bh)*4,offset+tile[5])
     if last>first then
      draw_sprite(stem,{tile[1],tile[2]+bx*4,tile[3]+first-offset,bw*4,last-first},
       x,y+(first-by*4)*h/(4*bh),w,(last-first)*h/(4*bh))
     end
     offset=offset+tile[5]
    end
    local stops={0,.18,.34,.52,.74,1}
    local db={-90,-40,-20,-10,0,10}
    for i=2,#db do if v<=db[i] or i==#db then
     f=math.min(1,stops[i-1]+(v-db[i-1])/(db[i]-db[i-1])*(stops[i]-stops[i-1]));break
    end end
    local cw,ch=c.cap[4]*w/(4*bw),c.cap[5]*w/(4*bw)
    draw_sprite(stem,c.cap,x+c.motion[1]*w/bw,y+(1-f)*(h-ch),cw,ch)
   else
    local sprite=c.frames[1+math.floor(f*16+.5)]
    local side=math.min(w,h)
    x=x+(w-side)/2;y=y+(h-side)/2;w=side;h=side
    if mode=='610' then dial610(x,y,w,z,binding,f)else draw_sprite(stem,sprite,x,y,w,h)end
   end
   A.hit({key=R.GetTrackGUID(t)..key,label=key=='pan' and 'Pan' or 'Volume',
    kind=c.cap and 'fader' or 'knob',value=v,lo=binding.lo,hi=binding.hi,default=0,
    eqReset=true,set=binding.set,travel=faderTravel,
    toFraction=c.cap and (mode=='API' and hardware2448.toFraction or range_fraction) or nil,
    fromFraction=c.cap and (mode=='API' and hardware2448.fromFraction or range_db) or nil},x,y,w,h)
   return
  end
 end
end
hardware2448=dofile(dir..'ui2448.lua')(A,readout,master_output,dir)
local finishSlot
local function finish(sx,sy,sw,sh,x,y,w,h)
 if not finishSlot then
  finishSlot=gfx.loadimg(301,dir..'classic/610-finish.png')
  assert(finishSlot>=0,'Missing 610 surface artwork')
 end
 gfx.mode=0;gfx.a=1;gfx.blit(finishSlot,1,0,sx,sy,sw,sh,x,y,w,h)
end
-- Assemble the 610 plate before scaling it. Separate scaled tiles and rim
-- repairs can round to different pixels, breaking the printed rules at joins.
local plates610={}
local function key_frames(stem,name)
 for _,c in ipairs(layouts[stem].controls)do
  if c.name==name then return c.frames end
 end
 error('Missing key '..stem..' '..name)
end
local litMute610=key_frames('610-input','Mute')[17]
-- Match the Solo key's cream face and preserve the bezel. Only the
-- inner 104 x 72 pixels of these 120 x 88 frames change when lit.
local rangeSoloFrames=key_frames('A-Range-input','Solo')
local rangeRecFrames=key_frames('A-Range-input','REC')
local function rangeKey(name,on,x,y,w,h,defeat)
 if name=='Solo' and defeat==false then return draw_sprite('A-Range-input',rangeSoloFrames[on and 17 or 1],x,y,w,h)end
 local slot=936
 if gfx.getimgdim(slot)~=120 then
  local dest=gfx.dest
  gfx.setimgdim(slot,120,5*88);gfx.dest=slot
  for i,title in ipairs({'Solo','Cut','Cut','Rec','Rec'})do
   local top=(i-1)*88
   local frames=title=='Rec' and rangeRecFrames or rangeSoloFrames
   local f=frames[i%2==1 and 17 or 1]
   draw_sprite('A-Range-input',f,0,top,120,88)
   if title~='Solo' then
    -- Extend an unprinted column across the old legend.
    draw_sprite('A-Range-input',{f[1],f[2]+12,f[3]+8,4,72},8,top+8,104,72)
    setfont(1,'Arial',32,98)
    gfx.set(.16,.15,.13,1);gfx.x=0;gfx.y=top;gfx.drawstr(title,5,120,top+88)
   end
   if i==1 or i==3 then gfx.muladdrect(8,top+8,104,72,1,.49,.68)end
  end
  gfx.dest=dest
 end
 local row=name=='Solo' and 0 or (name=='Mute' and 1 or 3)+(on and 1 or 0)
 gfx.a=1;gfx.mode=0;gfx.blit(slot,1,0,0,row*88,120,88,x,y,w,h)
end
local rangeCompKeys=key_frames('A-Range-bus','Compressor in')
local function mute610(x,y,w,h)
 -- Tint the original amber MUTE lens red, preserving the printed lettering.
 draw_sprite('610-input',litMute610,x,y,w,h)
 local l,t=math.floor(x+.5),math.floor(y+.5)
 gfx.muladdrect(l,t,math.floor(x+w+.5)-l,math.floor(y+h+.5)-t,1,.49,.68)
end
local output610={Solo=key_frames('610-input','Solo'),REC=key_frames('610-input','REC'),Mute=key_frames('610-input','Mute')}
local function key610(name,on,defeat,x,y,w,h,z)
 if name=='Mute' and on then
  mute610(x,y,w,h)
 else
  draw_sprite('610-input',output610[name][on and 17 or 1],x,y,w,h)
  if defeat then
   local l,u=math.floor(x+.5),math.floor(y+.5)
   gfx.muladdrect(l,u,math.floor(x+w+.5)-l,math.floor(y+h+.5)-u,1,.49,.68)
  end
 end
 finish(0,420,108,88,x+z,y+z,w-2*z,h-2*z)
end
local monitorModes={'Off','On','Auto'}
local function range_monitor(t,x,y,z)
 local state=monitor.state(t)
 local face=rangeCompKeys[state==0 and 1 or 17]
 local page,sx,sy,sw,sh=table.unpack(face)
 local w,h=sw*z/4,20*z
 -- Preserve the COMP IN bezel and vertical shading under the new label.
 draw_sprite('A-Range-bus',face,x,y,w,h)
 draw_sprite('A-Range-bus',{page,sx+16,sy,3,sh},x+4*z,y,w-8*z,h)
 -- Off and On use the original neutral and amber faces. Tint only the
 -- illuminated area green for Auto, leaving the rim and lettering intact.
 if state==2 then
  local left,top=math.floor(x+2.5*z+.5),math.floor(y+2.5*z+.5)
  local right,bottom=math.floor(x+w-2.5*z+.5),math.floor(y+h-2*z+.5)
  gfx.muladdrect(left,top,right-left,bottom-top,.57,1.14,1.04)
 end
 readout(monitorModes[state+1],x,y+5*z,w,10*z,true,true)
 monitor.hit(t,x,y,w,h)
end
-- Use one sweep for the scale and pointer. The original 17 sprites
-- contain a baked-in pointer and eleven ticks even for three-way switches.
dial610=function(x,y,w,z,s,f)
 local cx,cy=x+w/2,y+w/2
 local fixed=s.labels or s.step==5
 local steps=fixed and math.floor((s.hi-s.lo)/s.step+.5) or 10
 local r=w*(fixed and .31 or .36)
 local function vector(v)
  local a=math.rad(288*(v-.5))
  return math.sin(a),-math.cos(a)
 end
 gfx.set(.125,.126,.116,1);gfx.circle(cx,cy,w*.515,1,1)
 gfx.set(.035,.035,.033,1);gfx.circle(cx,cy+z,r+z,1,1)
 for j=30,1,-1 do
  local u=j/30
  local l=.13+.16*(1-u)
  gfx.set(l,l,l*.92,1)
  gfx.circle(cx-r*.32*(1-u),cy-r*.42*(1-u),u*r,1,1)
 end
 for i=0,steps do
  local dx,dy=vector(i/steps)
  gfx.set(.86,.84,.76,1)
  gfx.line(cx+dx*(r+z),cy+dy*(r+z),cx+dx*w*(fixed and .37 or .48),cy+dy*w*(fixed and .37 or .48),1)
  if fixed then
   local label=s.labels and s.labels[i+1] or tostring(s.lo+i*s.step)
   local size=math.max(6,math.min(9*z,w*.22))
   readout(label,cx+dx*w*.46-7*z,cy+dy*w*.46-size/2,14*z,size,false,true)
  end
 end
 local dx,dy=vector(f)
 local a,b=cx+dx*r*.43,cy+dy*r*.43
 local e,g=cx+dx*r*.94,cy+dy*r*.94
 local u,v=dy*r*.055,-dx*r*.055
 gfx.set(.96,.94,.82,1)
 gfx.triangle(a-u,b-v,a+u,b+v,e+u,g+v,e-u,g-v)
end
local function plate610(stem,L,x,y,z,bus)
 local slot=plates610[stem]
 if not slot then
  slot=bus and 299 or 298
  gfx.setimgdim(slot,L.w*2,L.h*2)
  local dest=gfx.dest
  gfx.dest=slot
  gfx.set(0,0,0,0);gfx.rect(0,0,L.w*2,L.h*2,1)
  local offset=0
  for _,tile in ipairs(L.base)do
   draw_sprite(stem,tile,0,offset*2,L.w*2,tile[5]/2)
   offset=offset+tile[5]/4
  end
  if bus then finish(700,0,440,564,0,0,L.w*2,282)end
  gfx.dest=dest
  plates610[stem]=slot
 end
 gfx.mode=0;gfx.a=1
 gfx.blit(slot,1,0,0,0,L.w*2,L.h*2,x,y,L.w*z,L.h*z)
 -- Move the printed legends with their dials. Snap the shared edge once.
 local start,split,stop=299,397,465
 if bus then start,split,stop=348,418,466 end
 local function section(a,b,top)
  local u=math.floor(y+top*z+.5)
  local v=math.floor(y+(top+b-a)*z+.5)
  gfx.blit(slot,1,0,21*2,a*2,68*2,(b-a)*2,x+21*z,u,68*z,v-u)
 end
 section(split,stop,start)
 section(start,split,start+stop-split)
end
local function ink_folder(closed,x,y,w,h)
 finish(closed and 96 or 0,1850,96,76,x,y,w,h)
end
-- Collect visible membership from the top folder down. Comparing the next
-- strip also handles a collapsed folder whose last child is hidden.
local function tape_folders(track)
 local path={}
 if track then
  if R.GetMediaTrackInfo_Value(track,'I_FOLDERDEPTH')<=0 then track=R.GetParentTrack(track) end
  while track do table.insert(path,1,track);track=R.GetParentTrack(track) end
 end
 return path
end
local function tape(t,name,x,y,w,h,reserve,inset,group,joinLeft,joinRight,large)
 local hash=0
 for c in R.GetTrackGUID(group or t):gmatch('.')do hash=(hash*33+c:byte())%65521 end
 local left=joinLeft and 40 or 0
 local right=joinRight and 400 or 440
 local x1=math.floor(x+.5)-(joinLeft and 1 or 0)
 local x2=math.floor(x+w+.5)
 finish(left,(hash%4)*104,right-left,104,x1,y,x2-x1,h)
 local margin=math.max(inset or 0,reserve or 0)
 if large then
  x=x+inset;w=w-inset-reserve
 else
  x=x+margin;w=w-2*margin
 end
 if large then
  -- Preserve two words at a readable size on narrow Abbey strips.
  local size=math.max(8,math.floor(h*.52))
  setfont(1,'Segoe Print',size)
  local split,best=nil,math.huge
  if gfx.measurestr(name)>w*.90 then
   for pos in name:gmatch('()%s+')do
    local widest=math.max(gfx.measurestr(name:sub(1,pos-1)),gfx.measurestr(name:sub(pos+1)))
    if widest<best then split,best=pos,widest end
   end
  end
  if split and best<gfx.measurestr(name)*.76 then
   local a,b=name:sub(1,split-1),name:sub(split+1)
   size=math.max(8,math.floor(h*.32))
   setfont(1,'Segoe Print',size)
   while size>8 and (gfx.texth>h*.50 or math.max(gfx.measurestr(a),gfx.measurestr(b))>w*.91)do
    size=size-1;setfont(1,'Segoe Print',size)
   end
   if math.max(gfx.measurestr(a),gfx.measurestr(b))<=w*.94 then
    gfx.set(.13,.12,.10,1)
    for i,line in ipairs({a,b})do
     gfx.x=x+(w-gfx.measurestr(line))/2;gfx.y=y+h*(i==1 and .29 or .71)-gfx.texth/2
     gfx.drawstr(line)
    end
    return
   end
  end
 end
 local size=math.max(8,math.floor(h*(large and .52 or .62)))
 setfont(1,'Segoe Print',size)
 while size>8 and gfx.measurestr(name)>w*.86 do size=size-1;setfont(1,'Segoe Print',size)end
 while #name>1 and gfx.measurestr(name)>w*.86 do name=utf8.offset(name,-1) and name:sub(1,utf8.offset(name,-1)-1) or '' end
 gfx.set(.13,.12,.10,1);gfx.x=x+(w-gfx.measurestr(name))/2;gfx.y=y+(h-gfx.texth)/2;gfx.drawstr(name)
end
-- Use 610 screen dimensions for folder ink, hit boxes and end marks.
-- Abbey keeps its taller tape and type independently of the folder scale.
local function tape_strip(t,label,x,y,width,z,armed,folder,previousTrack,nextTrack,large,panelHeight)
  local ref=layouts['610-input']
  local h=25
  local mark=panelHeight and panelHeight/ref.h or z
  local offset=(large and 10 or ref.name[1])*mark
  local target=math.min(18,ref.name[4]*.75)*mark
  local top=y+h*(z-mark)/2
  local inset=folder and (target+(large and offset or 0)) or 0
  local path=tape_folders(t);local following=tape_folders(nextTrack)
  local group=path[1];local shared=0
  while path[shared+1] and path[shared+1]==following[shared+1] do shared=shared+1 end
  local ends=math.max(0,#path-math.max(1,shared))
  local step=math.min(5,24/math.max(1,ends))
  local foldWidth=A.fold and A.fold.active(t) and math.min(24*mark,width*.2) or 0
  local endSpace=(ends>0 and (7+step*ends)*mark or 0)+foldWidth
  tape(t,label,x,y,width,h*z,(armed and (large and 9 or h*.8)*z or 0)+endSpace,inset,group,
   group and group==tape_folders(previousTrack)[1],group and group==following[1],large)
  for n=1,ends do
   finish(200,1850,40,76,x+width-foldWidth-(14+(n-1)*step)*mark,top+6*mark,7*mark,13*mark)
  end
  if folder then A.folder_icon(t,x+offset,top,target,h*mark,true,ink_folder)end
  if foldWidth>0 then A.fold.button(t,x+width-foldWidth,y,foldWidth,h*z,true)end
  return endSpace/z,inset/z,foldWidth/z
end
local function render(mode,t,x,y,z,previousTrack,nextTrack)
 local ids=E.classics[mode]
 local effect=E.is_effect and E.is_effect(t) or false
 local bus=not effect and E.classic_bus(t)
 local isaLayout=effect and isaEffect or isaChannel
 local fx={effect and -1 or E.classic_find(t,ids[1]),bus and E.classic_find(t,ids[2]) or -1}
 local function observe(fn,...)
  if A.cache then return A.cache.read(fn,...)end
  return fn(...)
 end
 local function value(unit,p)
  if E.classic_read then return observe(E.classic_read,t,mode,unit,p)end
  if fx[unit]>=0 then return R.TrackFX_GetParam(t,fx[unit],p) end
  return E.classic_spec(mode,unit,p).default
 end
 local graphic=mode=='API' and bus
 local variant=mode=='API' and not effect and not bus and math.floor(value(1,0)+.5) or 0
 local stem=mode..(bus and '-bus' or '-input')..(variant==1 and '-B' or '')
 local L=assert(layouts[stem])
 local guid=R.GetTrackGUID(t)
 local function paint(x,y)
  local function blit(sprite,dx,dy)
   draw_sprite(stem,sprite,x+dx*z,y+dy*z,sprite[4]*z/4,sprite[5]*z/4)
  end
  if mode=='610' then
   plate610(stem,L,x,y,z,bus)
   if effect then
    -- Sample the unprinted enamel between the EQ and utility row.
    for row=76,236,8 do
     draw_sprite(stem,{1,48,940,344,40},x+12*z,y+row*z,86*z,10*z)
    end
   end
  else
   local offset=0
   for _,sprite in ipairs(L.base)do blit(sprite,0,offset);offset=offset+sprite[5]/4 end
  end
  if mode=='ISA' then
   gfx.set(0,0,0,1);gfx.rect(x,y,L.w*z,58*z,1)
   -- Restore just the VU bezel and face over the black bridge.
   local m=L.meters[1];local base=L.base[1]
   local a,b,w,h=m[1]-2,m[2]-2,m[3]+4,m[4]+4
   draw_sprite(stem,{base[1],base[2]+a*4,base[3]+b*4,w*4,h*4},x+a*z,y+b*z,w*z,h*z)
  end
  if mode=='API' then hardware2448.sections(x,y,z,bus)end
  if mode=='A-Range' then
   local lower=bus and 640 or 449
   gfx.set(164/255,159/255,152/255,1);gfx.rect(x,y+lower*z,L.w*z,(L.h-lower)*z,1)
   if bus then
    readout('LEVEL',x+6*z,y+646*z,44*z,10*z,true)
    readout('PAN',x+59*z,y+646*z,38*z,10*z,true)
   else readout('PAN',x+8*z,y+467*z,38*z,10*z,true)end
   gfx.set(81/255,69/255,78/255,1);gfx.rect(x,y+115*z,L.w*z,30*z,1)
   gfx.set(164/255,159/255,152/255,1);gfx.rect(x,y+710*z,L.w*z,29*z,1)
   if bus then range_comp_background(stem,L,x,y,z)end
   local gainBottom=bus and 200 or 207
   gfx.set(81/255,69/255,78/255,1);gfx.rect(x,y+145*z,L.w*z,(gainBottom-145)*z,1)
   if effect then
    gfx.rect(x,math.floor(y+62*z),math.ceil(L.w*z),math.floor(y+449*z)-math.floor(y+62*z),1)
   else readout('Gain',x+8*z,y+147*z,38*z,8*z,false,true)end
   readout('Monitor',x+(effect and 35 or 62)*z,y+147*z,38*z,8*z,false,true)
  end
  if mode=='ISA' then
   -- Both backgrounds contain the original three keys and their shadows.
   -- Clear the full panel below the divider before drawing the four live keys.
   local top=bus and 649+isaGap.output or isaLayout.fader[2]
   local filterTop=bus and 562.5 or 412.5
   if not effect then
    -- The HP/LP legends and bottom rule are part of the second background tile.
    local tile=L.base[2]
    local edge=math.floor(y+filterTop*z+.5)
    gfx.set(65/255,85/255,131/255,1)
    gfx.rect(x,edge,L.w*z,math.ceil(y+(filterTop+.5+isaGap.filters)*z)-edge,1)
    gfx.set(63/255,81/255,125/255,1)
    gfx.rect(x,math.floor(y+(filterTop+53.5)*z),L.w*z,math.ceil(10*z),1)
    draw_sprite(stem,{tile[1],tile[2],tile[3]+(filterTop-384)*4,L.w*4,54.5*4},
     x,y+(filterTop+isaGap.filters)*z,L.w*z,54.5*z)
   end
   if effect then
    gfx.set(63/255,81/255,125/255,1)
    gfx.rect(x,math.floor(y+60*z),L.w*z,math.ceil(y+464*z)-math.floor(y+60*z),1)
    local base=L.base[1]
    draw_sprite(stem,{base[1],base[2]+78*4,base[3]+76*4,27*4,28*4},x+42.5*z,y+76*z,27*z,28*z)
   end
   local clearY=math.floor(y+(filterTop+54.5+(effect and 0 or isaGap.filters))*z)
   gfx.set(63/255,81/255,125/255,1)
   gfx.rect(x,clearY,L.w*z,math.ceil(y+L.h*z)-clearY,1)
   readout('PAN',x+(bus and 65 or 5)*z,y+(bus and top or top+1)*z,32*z,9*z,false)
   if bus then readout('LEVEL',x+12*z,y+top*z,32*z,9*z,false)end
  end
  local compactGain=mode=='610' and bus
  local readouts={}
  for _,c in ipairs(L.controls)do
   local name=c.name
   if effect and not (native[name] or volume[name] or name=='Pan' or name=='Routing' or name=='Sends' or name=='Plugins') then goto nextControl end
   local p=eq[mode][name];local unit=1
   if mode=='API' and p==nil then p=api[variant][name]end
   if p==nil then p=comp[mode][name];unit=2 end
   if graphic and unit==1 and p and p<=20 then goto nextControl end
   local a,b,w,h=table.unpack(c.box)
   local move=0
   if mode=='610' then
    if name=='Level' then move=bus and 48 or 68
    elseif name=='Pan' then move=bus and -70 or -98 end
    b=b+move
   end
   if mode=='API' then
    if name=='A' or name=='B' then a,b,w,h=2,(bus and 451 or 278),variant==0 and 19 or 23,23
    elseif name=='Routing' or name=='Sends' or name=='Polarity' or name=='Plugins' then
     local col=({Routing=0,Polarity=1,Plugins=2,Sends=3})[name]
     a,b,w,h=2+27*col,(bus and 477 or b-3),23,25
    elseif name=='LF shelf' or name=='HF shelf' or name=='EQ in' then
     local col=({['LF shelf']=1,['HF shelf']=2,['EQ in']=3})[name]
     a,b,w,h=2+(variant==0 and 21 or 27)*col,(bus and 451 or 278),variant==0 and 19 or 23,23
    elseif name=='Solo' or name=='Mute' then
     a=bus and (name=='Solo' and 30.5 or 57.5) or 84;b=bus and 505 or 397+(name=='Mute' and 21 or 0);w=20;h=20
    elseif name=='REC' then a=12;b=575;w=12;h=12
    elseif name=='Pan' and not bus then a=4
    elseif bus and (name=='Gain' or name=='Level' or name=='Pan') then
     a,b,w,h=({Gain=4,Level=40,Pan=76})[name],537,28,28
    elseif name:match('^%u+ gain$') or name:match(' frequency$') then
     local band=name:match('^(%u+) ')
     local count=variant==0 and 3 or 4
     local row=({HF=0,MF=1,HM=1,LM=2,LF=count-1})[band]
     local top,bottom=bus and 260 or 55,bus and 451 or 278
     local center=top+(row+.5)*(bottom-top)/count
     local size=variant==0 and (bus and 50 or 54) or (bus and 40 or 45)
     w=name:match(' frequency$') and size*26/40 or size;h=w
     a,b=(L.w-w)/2,center-h/2
    elseif c.cap then a=(L.w-w)/2;b=hardware2448.faderTop;h=hardware2448.faderHeight
    elseif bus and unit==2 and c.kind=='dial' then b=b+50 end
   end
   if mode=='A-Range' and c.cap then
    h,b=rangeHeight(b,h)
   end
   if mode=='A-Range' and name=='Input gain' then a,b,w,h=14,170,26,26 end
   if mode=='A-Range' and rangeFrequencyLabels[name] then a=a+5 end
   local shift=0
   if mode=='ISA' then
    if not effect then
     if name=='High pass' or name=='Low pass' or name=='EQ in' then shift=isaGap.filters
     elseif name=='Plugins' or name=='Sends' or name=='Routing' then shift=bus and isaGap.utilities or isaGap.filters
     elseif bus and (name=='Bus level' or name=='Pan') then shift=isaGap.output end
     b=b+shift
    end
    if effect and name=='Polarity' then a=(L.w-w)/2
    elseif name=='Pan' and not bus then a,b,w,h=table.unpack(isaLayout.pan)
    elseif name=='Pan' then a=a+3;w=26;h=26
    elseif name=='REC' or name=='Solo' or name=='Mute' then
     b=isaChannel.keysY
     w=32;h=16
     a=4+36*({REC=0,Solo=1,Mute=2})[name]
    elseif c.cap then a,b,w,h=table.unpack(isaLayout.fader)end
   end
   if mode=='ISA' and (name=='Auto release' or name=='Compressor in') then
    gfx.set(63/255,81/255,125/255,1);gfx.rect(x+a*z,y+b*z,w*z,h*z,1)
    h=h/2
   end
   if mode=='ISA' and (name=='Plugins' or name=='Sends' or name=='Routing') then
    local col=({Plugins=0,Sends=1,Routing=2})[name]
    a=5+col*26;w=24;h=22
   end
   local rangeComp=mode=='A-Range' and bus and unit==2 and p~=nil
   if rangeComp then
    a=L.w/2+(a-L.w/2)*rangeCompScale;b=396+(b-396)*rangeCompScale
    w=w*rangeCompScale;h=h*rangeCompScale
   end
   if mode=='A-Range' and c.kind=='button' then
    -- Keep each original rectangular width; only standardize its height.
    if rangeComp then a=L.w/2+(c.box[1]+c.box[3]/2-L.w/2)*rangeCompScale-c.box[3]/2;w=c.box[3]end
    if c.box[2]>=650 then gfx.set(164/255,159/255,152/255,1)else gfx.set(81/255,69/255,78/255,1)end
    gfx.rect(x+a*z,y+b*z,w*z,(math.max(h,20)+(c.box[4]>20 and 5 or 0))*z,1)
    h=20
   end
   if compactGain and name=='Gain' then a,b,w,h=19.5,105,30,30 end
   local xx,yy,ww,hh=x+a*z,y+b*z,w*z,h*z
   local k=guid..name;local item={key=k,label=name,tooltip=true}
   if rangeComp and c.kind~='button' then
    local title=({['Compressor input trim']='In',['Compressor output gain']='Out',Attack='ATK',Release='REL',['Compression ratio']='Ratio'})[name]
    if title then readout(title,xx-8*z,yy-13*z,ww+16*z,10*z,false,true)end
   end

   local originalBlit=blit
   local function blit(sprite,dx,dy)
    if mode=='A-Range' and c.kind=='button' then draw_sprite(stem,sprite,xx,yy,ww,hh)
    elseif rangeComp then
     draw_sprite(stem,sprite,x+(L.w/2+(dx-L.w/2)*rangeCompScale)*z,y+(396+(dy-396)*rangeCompScale)*z,sprite[4]/4*rangeCompScale*z,sprite[5]/4*rangeCompScale*z)
    else originalBlit(sprite,dx,dy)end
   end

   if mode=='API' and (name=='A' or name=='B') then
    if name=='A' then
     ww=w*z;item.kind='button';item.label='A/B';item.key=guid..'AB'
     hardware2448.key('A/B',xx,yy,ww,hh,z,variant==1)
     item.click=function()
      for _,tr in ipairs(E.control_targets(t))do E.classic_write(tr,mode,1,0,1-variant)end
     end
    end
   elseif native[name] then
    local n=native[name];local on=R.GetMediaTrackInfo_Value(t,n[2])~=0
    if name=='REC' and R.GetMediaTrackInfo_Value(t,'I_RECMODE')==2 then on=false end
    local defeat=name=='Solo' and R.GetMediaTrackInfo_Value(t,'B_SOLO_DEFEAT')~=0
    on=on or defeat
    if mode=='API' then hardware2448.key(name,xx,yy,ww,hh,z,on,defeat)
    elseif mode=='A-Range' and (defeat or name=='Mute' or name=='REC') then
     rangeKey(name,on,xx,yy,ww,hh)
    elseif mode=='610' and output610[name] then key610(name,on,defeat,xx,yy,ww,hh,z)
    elseif mode=='ISA' and name~='Polarity' then monitor.key(name=='Solo' and 'Solo' or name=='Mute' and 'Cut' or '',xx,yy,ww,hh,z,on and 1 or 0,name=='REC',true,defeat)
    else blit(c.frames[on and 17 or 1],a,b)end
    item.kind='button';item.key=guid..n[1];item.click=function()E.control_button(t,n[1])end
   elseif name=='Plugins' or name=='Routing' or name=='Sends' then
    local active=name=='Sends' and E.has_sends and E.has_sends(t) or name=='Plugins' and E.plugin_lamp(t)
    if mode=='610' then
     local up=name=='Routing' or active
     blit(c.frames[up and 17 or 1],a,b)
    elseif mode=='API' then
     local on=active or (A.held and observe(A.held,k))
     hardware2448.key(name,xx,yy,ww,hh,z,on)
    elseif mode=='ISA' then
     draw_sprite(stem,c.frames[active and 17 or 1],xx,yy,ww,hh)
    elseif mode=='A-Range' then
     blit(c.frames[active and 17 or 1],a,b)
    elseif name=='Plugins' then
     local on=E.plugin_lamp(t)
     gfx.set(.12,.10,.08,1);gfx.circle(xx+ww-4*z,yy+4*z,2*z,1,1)
     if on then gfx.set(1,.76,.32,1)else gfx.set(.29,.27,.23,1)end
     gfx.circle(xx+ww-4*z,yy+4*z,1.4*z,1,1)
    end
    if name=='Plugins' and not active and mode~='API' then E.emptyPluginFace(mode,xx,yy,ww,hh)end
    if active=='bypass' and mode~='API' then E.bypassFace(mode,xx,yy,ww,hh)end
    item.navigation=true;item.track=t;item.kind=name=='Routing' and 'routing' or 'button'
    item.click=function()if name=='Plugins' then R.TrackFX_Show(t,0,1)elseif name=='Sends' then A.sends(t)else E.open_routing(t)end end
   elseif p~=nil or volume[name] or name=='Pan' then
    local s,v,write,key
    if p~=nil then
     s=E.classic_spec(mode,unit,p);v=value(unit,p);key='classic_'..unit..'_'..p
     write=function(n)E.classic_write(t,mode,unit,p,n)end
    else
     key=volume[name] and 'volume' or 'pan'
     local binding=E.control_binding(t,key);s={lo=binding.lo,hi=binding.hi,default=0};v=binding.get();write=binding.set
    end
    local fraction=math.min(1,math.max(0,(v-s.lo)/(s.hi-s.lo)))
    if mode=='610' and name=='Compressor' and (fx[2]<0 or R.GetMediaTrackInfo_Value(t,'I_FXEN')==0 or not R.TrackFX_GetEnabled(t,fx[2]))then fraction=0 end
    if name=='A' then fraction=1-fraction end
    if name=='Pan' then
     local visual=mode=='API' and A.drag_fraction and observe(A.drag_fraction,guid..key) or fraction
     classicPan(mode,bus,false,xx+ww/2,yy+hh/2,z,s,visual)
     if mode=='API' then hardware2448.legend(name,xx,yy,ww,hh,z,bus)end
    elseif mode=='610' and c.kind=='dial' then
     dial610(xx,yy,ww,z,s,fraction)
    elseif mode=='API' and c.kind=='dial' then
     local visual=not s.labels and A.drag_fraction and observe(A.drag_fraction,guid..key) or fraction
     hardware2448.knob(name,xx,yy,ww,hh,visual,s)
     hardware2448.legend(name,xx,yy,ww,hh,z,bus)
    elseif mode=='API' and c.kind=='button' then
     if unit==2 then
      xx,yy,ww,hh=hardware2448.compressor_key(name,x,y+201*z,z,math.floor(v+.5),A.held and observe(A.held,guid..key))
     else hardware2448.key(name,xx,yy,ww,hh,z,fraction>.5)end
    elseif mode=='ISA' and (name=='Compressor in' or name=='Auto release') and fraction>.5 then
     monitor.key(name=='Auto release' and 'Auto' or 'Comp',xx,yy,ww,hh,z,1,false,true)
    elseif mode=='ISA' and (name=='Auto release' or name=='Compressor in') then
     gfx.set(.10,.15,.23,1);gfx.rect(xx,yy,ww,hh,1)
     if fraction>.5 then gfx.set(.96,.77,.26,1)else gfx.set(.88,.88,.83,1)end
     gfx.rect(xx+z,yy+z,ww-2*z,hh-2*z,1)
     readout(name=='Auto release' and 'Auto' or 'Comp',xx,yy+2*z,ww,9*z,true,true)
    elseif mode=='API' and c.cap then
     item.travel=hardware2448.fader(xx,yy,ww,hh,v)
     item.toFraction,item.fromFraction=hardware2448.toFraction,hardware2448.fromFraction
    elseif (mode=='A-Range' or mode=='ISA') and c.cap then
     item.travel=range_fader(stem,c,xx,yy,ww,hh,v,z)
     item.toFraction,item.fromFraction=range_fraction,range_db
    elseif mode=='A-Range' and name=='Input gain' then
     draw_sprite(stem,c.frames[1+math.floor(fraction*16+.5)],xx-2*z,yy-2*z,32*z,33*z)
    elseif mode=='A-Range' and rangeFrequencyLabels[name] then
     -- The horizontal slider tiles include old knob artwork; paint the
     -- frequency control after all tiles so they cannot cover its rotor.
     readouts[#readouts+1]=function()
     gfx.set(81/255,69/255,78/255,1)
     gfx.rect(xx-8*z,yy-14*z,45*z,52*z,1)
     draw_sprite(stem,c.frames[9],xx-2*z,yy-2*z,36*z,37*z,math.rad(-105+120*fraction))
     for i,label in ipairs(rangeFrequencyLabels[name])do
      local angle=math.rad(-60+(i-1)*40)
      local lx=xx+ww/2+18*z*math.sin(angle)
      local ly=yy+hh/2-18*z*math.cos(angle)
      readout(label,lx-10*z,ly-3.5*z,20*z,7*z,false)
     end
     end
    elseif c.cap then
     local dx,low,high=table.unpack(c.motion)
     low=math.min(h-c.cap[5]/4,low);high=math.max(0,high)
     local capY=low+(high-low)*fraction
     blit(c.cap,a+dx,b+capY)
    else blit(c.frames[1+math.floor(fraction*16+.5)],c.art and c.art[1] or a,c.art and c.art[2]+shift or b)end
    item.key=guid..key
    if c.kind=='button' then
     item.kind='button';item.click=function()
      local n=name=='A' and 0 or name=='B' and 1 or (math.floor(v+.5)-s.lo+1)%(s.hi-s.lo+1)+s.lo
      for _,tr in ipairs(E.control_targets(t))do E.classic_write(tr,mode,unit,p,n)end
     end
    else
     item.kind=c.kind=='fader' and 'fader' or 'knob';item.value=v;item.lo=s.lo;item.hi=s.hi;item.default=s.default
     item.options=s.labels;item.eqReset=true;item.set=write;item.horizontal=c.kind=='horizontal';item.travel=item.travel or math.max(ww,hh)
     local steps=s.step and (s.hi-s.lo)/s.step
     if item.kind=='knob' and steps and steps>=1 and steps<=24 then item.dragSteps=steps end
     if c.read and not (mode=='A-Range' and unit==1 and name:match(' frequency$')) then
      local rx,ry,rw,rh=table.unpack(c.read);ry=ry+move
      if mode=='A-Range' and volume[name] then
       rx,ry,rw,rh=rx+(rw-26)/2,ry,26,10
      end
      if mode=='ISA' then
       ry=ry+shift
       if c.cap then rx,ry,rw,rh=table.unpack(isaLayout.levelRead)
       elseif name=='Pan' and not bus then rx,ry,rw,rh=table.unpack(isaLayout.panRead)
       elseif name=='Pan' then ry=ry-6 end
      end
      if rangeComp then rx=L.w/2+(rx-L.w/2)*rangeCompScale;ry=396+(ry-396)*rangeCompScale;rw=rw*rangeCompScale;rh=rh*rangeCompScale end
      if mode=='A-Range' and name=='Input gain' then rx,ry,rw,rh=8,157,38,8 end

      if compactGain and name=='Gain' then rx,ry,rw=59,121,30 end
      if mode=='API' and (name:match(' frequency$') or name:match(' gain$')) and unit==1 and name~='Gain' then
       rh=rh/2;if name:match(' gain$')then ry=ry+rh end
      end
      if mode=='API' then
       if not bus and name=='Gain' then rx,ry,rw,rh=a+w,b+h/2+1,33,9
       elseif not bus and name=='Pan' then rx,ry,rw,rh=a,b+h+10,w,9
       elseif name=='Gain' and bus then rx=44 end
      end
      if mode=='API' and c.cap then rx,ry,rw=75,578,28 end
      if mode=='API' and bus and unit==2 then rx=a-3;rw=w+6;ry=ry+50 end
      if mode=='API' and bus and (name=='Gain' or name=='Level' or name=='Pan') then rx,ry,rw,rh=a-3,b+h+1,w+6,9 end
      local scaleOnly=mode=='API' and unit==1 and (name:match(' frequency$') or name:match('^%u+ gain$'))
      if scaleOnly then rx,ry,rw,rh=a,b,w,h end
      local shown=format(v,s)
      if volume[name] then shown=v<=-90 and '-inf' or string.format('%.1f',v)
      elseif name=='Pan' then shown=math.abs(v)<.005 and 'C' or string.format('%d%s',math.floor(math.abs(v)*100+.5),v<0 and 'L' or 'R')
      elseif mode=='ISA' and (p==4 or p==8) and unit==1 then shown=format(v*(value(1,p+1)>.5 and 3 or 1))
      end
      local variable=mode=='API' and name=='Release' and v>=6 and unit==2
      if variable then shown=format(value(2,6))..' ms' end
      readouts[#readouts+1]=function()
       if mode=='A-Range' and volume[name] then
        rangeDisplay(v,x+rx*z,y+ry*z,z)
       else
        if c.chip and mode~='API' then gfx.set(.12,.13,.15,1);gfx.rect(x+rx*z,y+ry*z,rw*z,rh*z,1)end
        if not scaleOnly then readout(shown,x+rx*z,y+ry*z,rw*z,rh*z,not c.chip and mode=='A-Range' and name=='Pan')end
       end
       local valueHit={kind='button',key=guid..key..'Value',navigation=true,label='Edit '..name,click=function()end,
        doubleClick=function()
         if volume[name] then A.edit_volume(t);return end
         if name=='Pan' then
          A.edit(shown,'Pan',function(input)
           local v=input:upper():gsub('%s','')
           local side=v:match('[LR]')
           local n=(v=='C' or v=='CENTER') and 0 or tonumber((v:gsub('[LR%%]','')))
           if not n then return false end
           if side then n=math.abs(n)*(side=='L' and -1 or 1) end
           if E.valid(t)then A.change(t,'pan',math.max(-100,math.min(100,n))/100)end
           return true
          end);return
         end
         A.edit(shown,name,function(input)
          if not E.valid(t)then return true end
          local target=key
          local n=parse_value(input,s)
          if variable then
           local ms=tonumber(input:lower():match('^%s*([%.%d]+)%s*ms%s*$')) or tonumber(input)
           if ms then target='classic_2_6';n=ms end
          end
          if not n then return false end
          if mode=='ISA' and unit==1 and (p==4 or p==8) and value(1,p+1)>.5 then n=n/3 end
          A.change(t,target,n);return true
         end)
        end}
       item.doubleClick=valueHit.doubleClick
       if not scaleOnly then A.hit(valueHit,x+rx*z,y+ry*z,rw*z,rh*z)end
      end
     end
    end
   end
   if item.kind then
    if mode=='API' and (name:match('^%u+ gain$') or name:match(' frequency$')) then
     -- Both rotors share one square: gain owns the upper half, frequency the
     -- lower half. Drawing geometry remains independent of the drag regions.
     local frequency=name:match(' frequency$')
     local size=frequency and ww*40/26 or ww
     local cx,cy=xx+ww/2,yy+hh/2
     A.hit(item,cx-size/2,frequency and cy or cy-size/2,size,size/2)
    elseif mode=='API' and c.cap then
     -- Keep the drag area on the rail, clear of the knobs and switches.
     A.hit(item,xx+ww/2-12*z,yy,24*z,hh)
    else A.hit(item,xx,yy,ww,hh)end
   end
   ::nextControl::
  end
  -- Monitor controls share REAPER's three input-monitoring states.
  if mode=='610' then
   monitor.slider(t,x+13*z,y+(bus and 363 or 318)*z,z)
  elseif mode=='API' then
   if graphic then
    hardware2448.graphic(t,fx[1],x,y,z,observe)
   elseif not effect and variant==0 then
    local bx,by=x+86*z,y+(bus and 451 or 278)*z
    local on=value(1,9)>.5
    hardware2448.key('BP',bx,by,19*z,23*z,z,on)
    A.hit({key=guid..'bandPass',label='550A Band Pass',kind='button',tooltip=true,click=function()
     for _,tr in ipairs(E.control_targets(t))do
      E.classic_write(tr,mode,1,9,on and 0 or 1)
     end
    end},bx,by,19*z,23*z)
   end
   local mx,my=x+(bus and 36 or 12)*z,y+(bus and 575 or 551)*z
   hardware2448.key('Monitor',mx,my,12*z,12*z,z,monitor.state(t))
   monitor.hit(t,mx,my,12*z,12*z)
  elseif mode=='ISA' then
   monitor.button(t,x+84*z,y+(bus and 621+isaGap.utilities or effect and 471 or 471+isaGap.filters)*z,22*z,20*z,z,true)
  elseif mode=='A-Range' then
   range_monitor(t,x+(effect and (54-rangeCompKeys[1][4]/8) or 59.5)*z,y+171*z,z)
  end
  for _,draw in ipairs(readouts)do draw()end
 end
 if A.cache then
  local c=E.color(t)
  local state={guid,stem,z,effect,c[1],c[2],c[3],fx[1],fx[2],E.plugin_lamp(t) or false,
   fx[2]>=0 and R.TrackFX_GetEnabled(t,fx[2]) or false,E.has_sends and E.has_sends(t) or false}
  for _,k in ipairs({'B_PHASE','I_SOLO','B_SOLO_DEFEAT','B_MUTE','I_RECARM','I_RECMODE','I_RECMON','D_VOL','D_PAN','I_FXEN'})do
   state[#state+1]=R.GetMediaTrackInfo_Value(t,k)
  end
  A.cache.draw(t,x,y,L.w*z,L.h*z,state,paint)
 else paint(x,y) end
 if mode=='ISA' and bus then
  gfx.set(63/255,81/255,125/255,1);gfx.rect(x+9*z,y+245*z,94*z,18*z,1)
  local reduction=E.classic_reduction(t,fx[2],7)
  readout('GR',x+10*z,y+249*z,15*z,7*z,false,true)
  for i,db in ipairs({1,2,3,4,6,10,15,20})do
   local cx=x+(31+(i-1)*9.5)*z;local cy=y+251*z
   gfx.set(.08,.12,.19,1);gfx.circle(cx,cy,2.7*z,1,1)
   if reduction>=db then
    if db>=15 then gfx.set(1,.27,.12,1)elseif db>=6 then gfx.set(1,.76,.12,1)else gfx.set(.38,1,.35,1)end
   else gfx.set(.20,.28,.27,1)end
   gfx.circle(cx,cy,1.9*z,1,1)
   readout(tostring(db),cx-4.5*z,y+255*z,9*z,5*z,false)
  end
 end
 if mode=='A-Range' and bus then range_face('GR',x+5*z,y+203*z,97*z,41*z,1-E.classic_reduction(t,fx[2],5)/20)end
 if mode=='610' and bus then
  local a,w,h=12,85.5,36
  local peak=math.max(R.Track_GetPeakInfo(t,0),R.Track_GetPeakInfo(t,1))
  local vu=math.min(1,math.max(0,(E.amp_db(peak)+48)/48))
  local gr=1-math.min(1,E.classic_reduction(t,fx[2],5)/20)
  gfx.set(.19,.15,.10,1)
  gfx.line(x+(a+w*.5)*z,y+(3+h*.91)*z,x+(a+w*(.5+(vu-.5)*.79))*z,y+(3+h*(.29+.20*math.abs(vu-.5)))*z,1)
  gfx.line(x+(a+w*.5)*z,y+(43+h*.90)*z,x+(a+w*(35+310*gr)/380)*z,y+(43+h*68/160)*z,1)
 elseif mode=='API' and bus then
  local bridge=layouts['API-input'].base[1]
  draw_sprite('API-input',{bridge[1],bridge[2],bridge[3],L.w*4,55*4},x,y,L.w*z,55*z)
  local input=E.classic_input_db(t,fx[1])
  hardware2448.face(x+8*z,y+8*z,91*z,37*z,'VU',(input+48)/48)
  draw_sprite('API-input',{bridge[1],bridge[2],bridge[3],L.w*4,55*4},x,y+50*z,L.w*z,55*z)
  local gr=E.classic_reduction(t,fx[2])
  hardware2448.face(x+8*z,y+58*z,91*z,37*z,'GAIN REDUCTION',1-gr/20)
 else
 for i,m in ipairs(L.meters)do
  local a,b,w,h=table.unpack(m)
  local peak=R.Track_GetPeakInfo(t,i-1);if #L.meters==1 then peak=math.max(peak,R.Track_GetPeakInfo(t,1))end
  local db=E.amp_db(peak);local n=math.max(0,math.min(1,(db+48)/48))
  if mode=='API' then hardware2448.face(x+a*z,y+b*z,w*z,h*z,'VU',n) else
  local cx,cy=x+(a+w*.5)*z,y+(b+h*.91)*z
  gfx.set(.19,.15,.1,1);gfx.line(cx,cy,cx+(n-.5)*w*.79*z,cy-h*(.62-.20*math.abs(n-.5))*z,1)end
 end
 end
 local a,b,w,h=table.unpack(L.name);local armed=R.GetMediaTrackInfo_Value(t,'I_RECARM')~=0 and R.GetMediaTrackInfo_Value(t,'I_RECMODE')~=2
 local label=armed and E.input_name(t) or E.name(t)
 local depth=R.GetMediaTrackInfo_Value(t,'I_FOLDERDEPTH')
 local folder=depth>0
 local inset=folder and math.min(18,h*.75) or 0
 local darkInk=true
 local endSpace,foldWidth=0,0
 if mode=='610' then
  b=L.h-26;h=25
  endSpace,inset,foldWidth=tape_strip(t,label,x,y+b*z,L.w*z,z,armed,folder,previousTrack,nextTrack)
 else
  local ink={37,38,36}
  if mode=='API' or mode=='ISA' then ink,darkInk=hardware2448.nameplate(t,x+a*z,y+b*z,w*z,h*z)
  else gfx.set(.86,.85,.78,1);gfx.rect(x+a*z,y+b*z,w*z,h*z,1)end
  if A.fold and A.fold.active(t) then
   foldWidth=math.min(h,w*.22)
   w=w-foldWidth
   A.fold.button(t,x+(a+w)*z,y+b*z,foldWidth*z,h*z,darkInk)
  end
  if mode=='API' or mode=='A-Range' then
   local margin=math.max(inset,depth<0 and 12 or 0)
   A.text(label,x+(a+margin)*z,y+(b+3)*z,(w-2*margin)*z,14*z,ink)
   if depth<0 then hardware2448.folder_end(x+(a+w-9)*z,y+(b+6)*z,6*z,10*z,darkInk)end
  else A.text(label,x+(a+inset)*z,y+b*z,(w-inset-(armed and h*.8 or 0))*z,h*z*.76,ink)end
 end
 if mode=='610' then w=w-foldWidth;endSpace=endSpace-foldWidth end
 local xx,yy,ww,hh=x+(a+inset)*z,y+b*z,(w-inset)*z,h*z
 A.hit({key=guid..'select',kind='button',navigation=true,label='Select Track',click=function()A.select(t)end,
  doubleClick=not armed and function()A.rename(t)end or nil},xx,yy,ww,hh)
 if armed then A.input_selector(t,xx,yy,ww-endSpace*z,hh,darkInk) end
 if folder and mode~='610' then A.folder_icon(t,x+a*z,yy,inset*z,hh,darkInk)end
 if mode=='API' then hardware2448.divider(x,y,z,L.h)end
 if mode=='A-Range' then
  local trackColor=E.color(t)
  gfx.set(trackColor[1]/255,trackColor[2]/255,trackColor[3]/255,1)
  gfx.rect(x+a*z,y+(b+h-3)*z,w*z,3*z,1)
  range_dividers(x,y,L.w,z,bus)
 end
 return y+L.h*z
end
-- Scale the complete panel and its hit regions together. The image dimensions
-- are artwork coordinates; the available mixer height determines their scale.
local master=dofile(dir..'classic_master.lua')(A,layouts,draw_sprite,master_output,finish,tape,readout,range_face,isaMaster,mute610,rangeKey,rangeDisplay,hardware2448.nameplate,dir)
local function fit(panel,height,width,pinned,masterScale,zoomFactor)
 local scale=math.max(1,height)/panel.h*math.min(1,zoomFactor)
 local row=(pinned+2)*panel.w+4
 return math.min(scale,math.max(1,width)/row)
end
return {art={isaKey=monitor.key,readout=readout,classicPan=classicPan,finish=finish,rangeDisplay=rangeDisplay,readoutInk=readoutInk,ink610=ink610,key610=key610,mute610=mute610,rangeKey=rangeKey,keyFrames=key_frames,tape=tape,rangeHeight=rangeHeight,rangeFader=range_fader,isaFader=isaChannel.fader,dial610=dial610,sprite=draw_sprite,layouts=layouts,api=hardware2448},draw=render,tape_strip=tape_strip,ink_folder=ink_folder,master_output=master_output,master=function(mode,t,x,y,z)
 if mode=='API' then return hardware2448.master(t,x,y,z)end
 return master(mode,t,x,y,z)end,fit=fit,layout=function(mode)return layouts[mode..'-input']end}
end
