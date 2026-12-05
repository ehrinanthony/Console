-- Hardware faces are drawn at the current strip scale. Concentric rotors
-- share an axis, but each has its own pointer, parameter and hit region.
return function(A,readout,output,dir)
local R,E=A.R,A.E
local H={}
local function panel(x,y,w,h) gfx.set(.15,.16,.20,1);gfx.rect(x,y,w,h,1) end
local function silver(v)gfx.set(v,v*.995,v*.96,1)end
local hardware
local function sprite(sx,sy,sw,sh,x,y,w,h,angle)
 if not hardware then
  hardware=gfx.loadimg(302,dir..'classic/2448-hardware.png')
  assert(hardware>=0,'Missing 2448 hardware artwork')
 end
 gfx.mode=0;gfx.a=1
 gfx.blit(hardware,1,angle or 0,sx,sy,sw,sh,x,y,w,h)
end
-- Rotate an isolated square image around its shaft. Atlas neighbours must
-- never enter the sample area when REAPER filters an oblique rotation.
local rotors={}
local rotorSlots={black=303,blue=304,silver=305,red=306,inner=307,outer=308,teal=309}
local function frequency_angle(f)
 return math.atan(-34*math.cos(math.pi*f),-(4+18*math.sin(math.pi*f)))
end
function H.knob(name,x,y,w,h,f,spec)
 local inner=name:match(' frequency$')
 local role=inner and 'inner' or name:match('^%u+ gain$') and 'outer' or
  name=='Gain' and 'blue' or name=='Ratio' and 'teal' or (name=='Release' or name=='Threshold') and 'silver' or name=='Output gain' and 'red' or 'black'
 if not rotors[role] then
  rotors[role]=gfx.loadimg(rotorSlots[role],dir..'classic/2448-rotor-'..role..'.png')
  assert(rotors[role]>=0,'Missing 2448 knob '..role)
 end
 local sourceSize=160
 if inner or role=='outer' then
  sourceSize=80
  if inner then
   -- The frequency control has a smaller hit area but shares the gain spindle.
   local dw,dh=w*14/26,h*14/26
   x,y,w,h=x-dw/2,y-dh/2,w+dw,h+dh
  else
   local cx,cy=x+w/2,y+h/2
   gfx.set(0,0,0,.23)
   gfx.circle(cx+w*.008,cy+h*.022,math.min(w,h)*.31,true,true)

  end
 else
  sprite(800,0,160,160,x,y,w,h)
 end
 if inner or role=='outer' then
  local cx,cy=x+w/2,y+h/2
  local z=w/40
  if spec and spec.labels then
   for i,value in ipairs(spec.labels)do
    local q=(i-1)/(#spec.labels-1)
    local angle=(q-.5)*math.pi*1.5
    local dx,dy=15*math.sin(angle),-15*math.cos(angle)
    if inner then
     angle=frequency_angle(q)
     dx,dy=21*math.sin(angle),-21*math.cos(angle)
    end
    local n=tonumber(value);local text=inner and n and n>=1000 and string.format('%gk',n/1000) or value
    gfx.setfont(1,'Arial',math.max(6,math.floor(5.3*z+.5)))
    if inner then gfx.set(.30,.72,.91,1)else gfx.set(.92,.92,.87,1)end
    gfx.x=cx+dx*z-gfx.measurestr(text)/2
    gfx.y=cy+dy*z-2.6*z
    gfx.drawstr(text)
   end
  end
  x,y,w,h=cx-w*.40,cy-h*.40,w*.8,h*.8
 end
 local angle=inner and frequency_angle(f)-math.pi or (f-.5)*math.pi*1.5
 gfx.a=1;gfx.mode=0
 gfx.blit(rotors[role],1,angle,0,0,sourceSize,sourceSize,x,y,w,h,0,0)
end
local marks={{-90,0},{-60,.08},{-40,.16},{-30,.24},{-20,.32},{-15,.425},{-10,.53},{-5,.645},{0,.76},{5,.88},{10,1}}
function H.fader(x,y,w,h,db)
 local z=w/70;local cx=x+w*.5;local capW,capH=17*z,29*z
 local top=y+capH/2+z;local travel=h-capH-2*z
 panel(x,y,w,h)
 gfx.set(.035,.036,.045,1);gfx.rect(cx-2.5*z,top,5*z,travel,1)
 local f=0
 for i,m in ipairs(marks)do
  local yy=top+(1-m[2])*travel
  gfx.set(.36,.76,.92,1);gfx.line(cx-11*z,yy,cx-3*z,yy);gfx.line(cx+3*z,yy,cx+11*z,yy)
  if i>1 then readout(tostring(m[1]),cx+12*z,yy-3*z,16*z,6*z)end
  if db>=m[1] then
   local nextMark=marks[i+1]
   f=nextMark and m[2]+(math.min(db,nextMark[1])-m[1])/(nextMark[1]-m[1])*(nextMark[2]-m[2]) or 1
  end
 end
 local left,cy=cx-capW*34/72,top+(1-f)*travel
 sprite(848,572,72,140,left,cy-capH/2,capW,capH)
 -- The cap's center is the scale position, independent of its grip ridges.
 local indexX,indexW=left+capW*4/72,capW*60/72
 local band=math.max(3,2.4*z);local stroke=math.max(1,.8*z)
 gfx.set(.035,.04,.045,1);gfx.rect(indexX,cy-band/2,indexW,band,1)
 gfx.set(.95,.96,.93,1);gfx.rect(indexX,cy-stroke/2,indexW,stroke,1)
end
local faces={['GAIN REDUCTION']={0,160},MOMENTARY={364,160},['SHORT-TERM']={0,308},VU={0,0}}
function H.face(x,y,w,h,title,f)
 local src=faces[title]
 sprite(src[1],src[2],364,148,x,y,w,h)
 local fraction=math.max(0,math.min(1,f))
 gfx.set(.19,.15,.1,1)
 local angle=math.rad(-62+124*fraction)
 gfx.line(x+w*.5,y+h*128/148,x+w*(.5+155/364*math.sin(angle)),y+h*(128/148-75/148*math.cos(angle)),1)
end
function H.sections(x,y,z,bus)
 -- Cover whole destination pixels so fractional scaling cannot expose the
 -- old baked controls through a one-pixel gap between cleared sections.
 local function clear(top,bottom)
  local left,right=math.floor(x),math.ceil(x+108*z)
  local first,last=math.floor(y+top*z),math.ceil(y+bottom*z)
  panel(left,first,right-left,last-first)
 end
 if bus then
  clear(100,621)
  sprite(0,512,432,224,x,y+201*z,108*z,56*z)
  gfx.set(.06,.065,.08,1);gfx.rect(x,y+258*z,108*z,2*z,1)
 else
  clear(55,302);clear(306,431);clear(431,621)
 end

end
-- Paint the same seam after all background tiles, including the bus bridge.
function H.divider(x,y,z,h)
 local left=math.floor(x+.5);local width=math.max(1,math.floor(z+.5))
 gfx.set(.07,.075,.09,1);gfx.rect(left,y,width,h*z,1)
 gfx.set(.25,.26,.29,1);gfx.rect(left+width,y,width,h*z,1)
end
local compressorColumns={KNEE=0,THRUST=1,TYPE=2,['Comp in']=3}
function H.compressor_key(name,x,y,z,value,held)
 local col=compressorColumns[name]
 local left=x+col*27*z
 local engaged=name=='Comp in' and value==1
 local down=engaged or held
 local cap=(name=='THRUST' and 2 or 0)+(down and 1 or 0)
 sprite(448+cap*96,512,96,96,left+6*z,y+27*z,15*z,15*z)
 if col<3 or engaged then
  local row=name=='THRUST' and 2-value or value
  local color=col<2 and row or name=='TYPE' and value==0 and 1 or 2
  local cx=col==3 and 13.5 or 4.5
  local cy=col==3 and 21.5 or 5.5+8*row
  sprite(448+32*color,624,32,32,left+(cx-2)*z,y+(cy-2)*z,4*z,4*z)
 end
 return left,y,27*z,56*z
end
function H.legend(name,x,y,w,h,z,bus)
 local band=name:match('^(%u+) gain$')
 if band then readout(band,x-25*z,y+h/2-4*z,17*z,7*z)
 elseif name:match(' frequency$') then return
 elseif (name=='Gain' or name=='Pan') and not bus then
  readout(name:upper(),x+w,y+h/2-10*z,33*z,8*z)
 elseif name~='Level' or bus then
  local labels={['Input trim']='IN',['Output gain']='OUT',Threshold='THRESH',Release='REL',Attack='ATK'}
  readout(labels[name] or name:upper(),x-3*z,y-9*z,w+6*z,8*z)
 end
end
local icon={Polarity=0,Plugins=1,Sends=2,Routing=3}
local legends={RESET='Reset',MONO='Mono',Solo='Solo',Mute='Mute',['EQ in']='In',['LF shelf']='LF',['HF shelf']='HF',['Comp in']='COMP IN'}
function H.key(name,x,y,w,h,z,down)
 if name=='Monitor' then
  local state=down or 0;local side=math.min(w,h);local cx,cy=x+w/2,y+h/2
  -- Reuse Record's round bezel, with the monitoring lens colors.
  sprite(512,752,128,128,cx-side/2,cy-side/2,side,side)
  local top=state==2 and {181,235,180} or state==1 and {255,231,188} or {184,186,181}
  local bottom=state==2 and {65,161,82} or state==1 and {232,163,84} or {147,151,143}
  local radius=side*.32
  for row=-math.ceil(radius),math.ceil(radius) do
   if math.abs(row)<=radius then
    local f=(row+radius)/(2*radius);local half=math.sqrt(radius*radius-row*row)
    gfx.set((top[1]+(bottom[1]-top[1])*f)/255,(top[2]+(bottom[2]-top[2])*f)/255,(top[3]+(bottom[3]-top[3])*f)/255,1)
    gfx.line(cx-half,cy+row,cx+half,cy+row,1)
   end
  end
  gfx.set(.30,.72,.91,1);gfx.setfont(1,'Arial',math.max(6,math.floor(6*z+.5)))
  gfx.x=cx-gfx.measurestr('Monitor')/2;gfx.y=y+h;gfx.drawstr('Monitor')
  return
 end
 local lens=({Solo=0,Mute=1,MUTE=1,REC=2,MONO=3})[name]
 if lens then
  local side=math.min(w,h)
  sprite(128*(lens*2+(down and 1 or 0)),752,128,128,x+(w-side)/2,y+(h-side)/2,side,side)
  if name=='REC' then
   gfx.set(.30,.72,.91,1);gfx.setfont(1,'Arial',math.max(6,math.floor(6*z+.5)))
   gfx.x=x+(w-gfx.measurestr('Record'))/2;gfx.y=y+h;gfx.drawstr('Record')
  end
  return
 end
 local label=legends[name] or name
 local cx=x+w*.5
 local mark=icon[name]
 local side=math.min(14*z,h*.51)
 local lamp=h*.23
 if down then sprite(512,624,32,32,cx-lamp/2,y,lamp,lamp)
 else gfx.set(.12,.22,.15,1);gfx.circle(cx,y+lamp/2,lamp*.36,1,1)end
 sprite(down and 544 or 448,512,96,96,cx-side/2,y+lamp,side,side)
 local below=y+lamp+side
 if mark then
  local sz=math.min(w*.6,h*.34)
  sprite(364+mark*64,400,64,64,cx-sz/2,below,sz,sz)
 else readout(label,x,below,w,math.min(8*z,h*.31))end
end
local function linear(v)
 v=v/255
 if v<=.04045 then return v/12.92 end
 return ((v+.055)/1.055)^2.4
end
function H.nameplate(t,x,y,w,h)
 local c=E.color(t)
 gfx.set(c[1]/255,c[2]/255,c[3]/255,1);gfx.rect(math.floor(x),math.floor(y),math.ceil(x+w)-math.floor(x),math.ceil(y+h)-math.floor(y),1)
 local luminance=.2126*linear(c[1])+.7152*linear(c[2])+.0722*linear(c[3])
 local dark=(luminance+.05)/.05 >= 1.05/(luminance+.05)
 return dark and {0,0,0} or {255,255,255},dark
end
function H.folder_triangle(closed,x,y,w,h)
 if closed then gfx.triangle(x,y,x+w,y,x+w/2,y+h)
 else gfx.triangle(x,y,x+w,y+h/2,x,y+h)end
end
function H.folder_end(x,y,w,h,dark)
 if dark then gfx.set(.10,.10,.10,1)else gfx.set(.94,.94,.94,1)end
 local stroke=math.max(1,w*.20)
 gfx.rect(x+w-stroke,y,stroke,h,1)
 gfx.rect(x,y,w,stroke,1)
 gfx.rect(x,y+h-stroke,w,stroke,1)
end
function H.master(t,x,y,z)
 local w=108*z;local guid=R.GetTrackGUID(t)
 local function label(s,a,b,ww,size)readout(s,x+a*z,y+b*z,ww*z,size*z)end
 local function hit(key,title,a,b,ww,hh,fn,edit)
  A.hit({key=guid..key,label=title,kind=key=='routing' and 'routing' or 'button',track=t,navigation=true,click=fn,doubleClick=edit},x+a*z,y+b*z,ww*z,hh*z)
 end
 local function key(id,title,a,b,ww,on,fn)
  local hh=(id=='mute' or id=='mono') and 20 or 27
  H.key(title,x+a*z,y+b*z,ww*z,hh*z,z,on or (A.held and A.held(guid..id)))
  hit(id,title,a,b,ww,hh,fn)
 end
 panel(x,y,w,621*z)
 gfx.set(.105,.112,.13,1);gfx.rect(x,y,w,155*z,1)
 local vals=E.meter_read() or {}
 for i,k in ipairs({'m','s'}) do
  local v=vals[k];local top=8+(i-1)*73
  H.face(x+8*z,y+(top+4)*z,91*z,37*z,k=='m' and 'MOMENTARY' or 'SHORT-TERM',((v or -48)+48)/48)
  label(v and v>-99 and string.format('%.1f LUFS',v) or '-inf LUFS',0,top+49,108,8)
 end
 for i,k in ipairs({'i','peak'})do
  local a=(i-1)*54;label(i==1 and 'INTEGRATED' or 'TRUE PEAK',a,163,54,8)
  label(string.format('%s %s',vals[k] and vals[k]>-99 and string.format('%.1f',vals[k]) or '-inf',i==1 and 'LUFS' or 'dBTP'),a,177,54,8)
 end
 key('reset','RESET',36,202,36,false,E.meter_reset)
 key('plugins','Plugins',4,249,32,E.plugins_enabled(t),function()R.TrackFX_Show(t,0,1)end)
 key('sends','Sends',38,249,32,false,function()A.sends(t)end)
 key('routing','Routing',72,249,32,false,function()E.open_routing(t)end)
 label('PAN',0,288,108,9);output('API',t,'pan',x+36*z,y+300*z,36*z,36*z,z)
 local pan=E.control_binding(t,'pan').get()
 label(math.abs(pan)<.005 and 'C' or string.format('%.0f%s',math.abs(pan)*100,pan<0 and 'L' or 'R'),0,339,108,9)
 hit('panText','Edit Pan',29,338,50,14,function()end,function()A.edit_pan(t)end)
 key('mono','MONO',21,368,20,R.GetToggleCommandState(40917)==1,function()R.Main_OnCommand(40917,0)end)
 key('mute','MUTE',67,368,20,R.GetMediaTrackInfo_Value(t,'B_MUTE')~=0,function()R.CSurf_OnMuteChange(t,-1)end)
 output('API',t,'volume',x+19*z,y+401*z,70*z,169*z,z)
 label(string.format('%.1f dB',E.control_binding(t,'volume').get()),0,577,108,9)
 hit('volumeText','Edit Volume',24,575,60,15,function()end,function()A.edit_volume(t)end)
 local ink=H.nameplate(t,x+4*z,y+596*z,100*z,22*z)
 A.text('Master',x+4*z,y+599*z,100*z,14*z,ink);hit('select','Select Master',4,596,100,22,function()A.select(t)end)
 H.divider(x,y,z,621)
 return y+621*z
end
return H
end
