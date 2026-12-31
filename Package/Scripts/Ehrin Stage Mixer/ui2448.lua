-- Hardware faces are drawn at the current strip scale. Concentric rotors
-- share an axis, but each has its own pointer, parameter and hit region.
return function(A,readout,output,dir)
local setfont=A.setfont or gfx.setfont
local R,E=A.R,A.E
local H={}
local function panel(x,y,w,h) gfx.set(.15,.16,.20,1);gfx.rect(x,y,w,h,1) end
local function silver(v)gfx.set(v,v*.995,v*.96,1)end
local hardware,redSolo
local function loadHardware()
 if not hardware then
  hardware=gfx.loadimg(302,dir..'classic/2448-hardware.png')
  assert(hardware>=0,'Missing 2448 hardware artwork')
  -- Bake the center band into the atlas face, clear of both bevels.
  local dest=gfx.dest
  gfx.dest=hardware;gfx.mode=0
  gfx.set(.035,.04,.045,1);gfx.rect(848+7,572+65,56,10,1)
  gfx.set(.95,.96,.93,1);gfx.rect(848+7,572+68,56,4,1)
  gfx.dest=dest
  redSolo=select(2,dofile(dir..'lenses.lua')(dir))
 end
end
local function sprite(sx,sy,sw,sh,x,y,w,h,angle)
 loadHardware()
 gfx.mode=0;gfx.a=1
 gfx.blit(hardware,1,angle or 0,sx,sy,sw,sh,x,y,w,h)
end
function H.customKey(x,y,side,on)
 sprite(on and 544 or 448,512,96,96,x,y,side,side)
end
-- Rotate an isolated square image around its shaft. Atlas neighbours must
-- never enter the sample area when REAPER filters an oblique rotation.
local rotors={}
local rotorSlots={black=303,blue=304,silver=305,red=306,inner=307,outer=308,teal=309}
local function frequency_angle(f)
 return math.atan(-34*math.cos(math.pi*f),-(4+18*math.sin(math.pi*f)))
end
function H.knob(name,x,y,w,h,f,spec,plain)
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
 elseif not plain then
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
    setfont(1,'Arial',math.max(6,math.floor(5.3*z+.5)))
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
-- One set of detents for the printed scale, the index and mouse travel.
-- The bottom position (-90 in Console) sends silence to REAPER.
local marks={{-90,0},{-60,.08},{-40,.16},{-30,.24},{-20,.32},{-15,.425},{-10,.53},{-5,.645},{0,.76},{5,.86},{10,.94},{12,1}}
local function interpolate(v,src,dst)
 if v<=marks[1][src] then return marks[1][dst]end
 for i=2,#marks do
  local a,b=marks[i-1],marks[i]
  if v<=b[src] then return a[dst]+(v-a[src])/(b[src]-a[src])*(b[dst]-a[dst])end
 end
 return marks[#marks][dst]
end
function H.toFraction(db)return interpolate(db,1,2)end
function H.fromFraction(f)return interpolate(f,2,1)end
H.faderTop,H.faderHeight=380,211
function H.fader(x,y,w,h,db,layer)
 local z=w/70;local cx=x+w*.5;local capW,capH=22*z,38*z
 local top=y+capH/2+z;local travel=h-capH-2*z
 if layer~='live' then
  -- The strip background is already clear. Preserve the controls beside the rail.
  gfx.set(.035,.036,.045,1);gfx.rect(cx-2.5*z,top,5*z,travel,1)
  for i,m in ipairs(marks)do
   local yy=top+(1-m[2])*travel
   gfx.set(.36,.76,.92,1);gfx.line(cx-11*z,yy,cx-3*z,yy);gfx.line(cx+3*z,yy,cx+11*z,yy)
   local label=i==1 and '-inf' or (m[1]>0 and '+' or '')..m[1]
   -- Leave room for the channel readout and separate the closest top ticks.
   local leftLabel=i==1 or (m[1]==10 and h<180*z and travel*.06<8)
   readout(label,cx+(leftLabel and -28 or 12)*z,yy-3.5*z,16*z,7*z)
  end
 end
 if layer=='print' then return end
 local f=H.toFraction(db)
 local left,cy=cx-capW*34/72,top+(1-f)*travel
 sprite(848,572,72,140,left,cy-capH/2,capW,capH)
 return travel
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
-- 560 faders use the same centre-weighted scale as the Custom module.
local bands={'16k','8k','4k','2k','1k','500','250','125','63','31'}
local function travel(db)
 local a=math.abs(db)
 return .5+(db<0 and -1 or 1)*(a<=4 and a/16 or .25+(a-4)/32)
end
local function gain(f)
 local a=math.abs(f-.5)
 return (f<.5 and -1 or 1)*(a<=.25 and a*16 or 4+(a-.25)*32)
end
function H.graphic(t,fx,x,y,z,observe)
 local guid=R.GetTrackGUID(t)
 local on=fx>=0 and observe(R.TrackFX_GetEnabled,t,fx)
 for i,hz in ipairs(bands)do
  local p=i-1
  local key='api560_'..p
  local v=fx>=0 and observe(R.TrackFX_GetParam,t,fx,p) or 0
  local cy=y+(270+18.7*p)*z
  local cx=x+(27+52*travel(v))*z
  readout(hz,x+z,cy-5*z,21*z,10*z,false,true)
  local shown=('%+.1f'):format(v)
  readout(shown,x+84*z,cy-4.5*z,23*z,9*z)
  for j=0,8 do
   local px=x+(27+6.5*j)*z
   local h=(j==4 and 8 or j%2==0 and 6 or 4)*z
   if j==4 then gfx.set(.30,.72,.91,1)else silver(.62)end
   gfx.line(px,cy-h,px,cy+h)
  end
  gfx.set(.03,.04,.055,1);gfx.rect(x+24*z,cy-2*z,58*z,4*z,1)
  gfx.rect(cx-5*z,cy-7*z,10*z,15*z,1)
  for row=0,11 do
   local light=1-.035*row
   if i==5 then gfx.set(.95*light,.20*light,.15*light,1)else silver(light)end
   gfx.rect(cx-4*z,cy+(row-6)*z,8*z,math.ceil(z),1)
  end
  gfx.set(.04,.06,.09,1);gfx.rect(cx-.7*z,cy-6*z,1.4*z,12*z,1)
  local function write(n)
   local binding=E.control_binding(t,key)
   if binding then binding.set(n)end
  end
  local title='560 '..hz..' Hz'
  A.hit({key=guid..key,kind='knob',horizontal=true,travel=52*z,toFraction=travel,fromFraction=gain,
   label=title,help=title..' • '..shown..' dB',tooltip=true,value=v,lo=-12,hi=12,default=0,
   eqReset=true,set=write},x+z,cy-9*z,83*z,18*z)
  A.hit({key=guid..key..'Value',kind='value',label='Edit '..title,shown=shown,
   value=v,lo=-12,hi=12,set=write},x+84*z,cy-9*z,23*z,18*z)
 end
 readout('±12 dB',x+29*z,y+456*z,48*z,10*z,false,true)
 -- Match the Sends key below and leave the caption area clear.
 local bx,by,bw,bh=x+83*z,y+447.5*z,23*z,25*z
 H.key('',bx,by,bw,bh,z,on)
 A.hit({key=guid..'api560In',kind='button',label='EQ in',tooltip=true,click=function()
  for _,tr in ipairs(E.control_targets(t))do
   if E.track_mode(tr)=='API' and E.classic_bus(tr) then
    local index=E.stage_find(tr,'API','eq')
    if index>=0 then R.TrackFX_SetEnabled(tr,index,not on)end
   end
  end
 end},bx,by,bw,bh)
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
  gfx.set(.06,.065,.08,1)
  for _,top in ipairs({258,473})do gfx.rect(x,y+top*z,108*z,2*z,1)end
 else
  clear(55,302);clear(306,621)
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
 elseif name=='Gain' and not bus then
  readout('GAIN',x+w,y+h/2-10*z,33*z,8*z)
 elseif name=='Pan' and not bus then
  readout('PAN',x,y+h+z,w,8*z)
 elseif name~='Level' or bus then
  local labels={['Input trim']='IN',['Output gain']='OUT',Threshold='THRESH',Release='REL',Attack='ATK'}
  readout(labels[name] or name:upper(),x-3*z,y-9*z,w+6*z,8*z)
 end
end
local icon={Polarity=0,Plugins=1,Sends=2,Routing=3}
local legends={RESET='Reset',MONO='Mono',Solo='Solo',Mute='Mute',['EQ in']='In',['LF shelf']='LF',['HF shelf']='HF',['Comp in']='COMP IN'}
function H.key(name,x,y,w,h,z,down,defeat)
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
  gfx.set(.30,.72,.91,1);setfont(1,'Arial',math.max(6,math.floor(6*z+.5)))
  gfx.x=cx-gfx.measurestr('Monitor')/2;gfx.y=y+h;gfx.drawstr('Monitor')
  return
 end
 local lens=({Solo=0,Mute=1,MUTE=1,REC=2,MONO=3})[name]
 if lens then
  local side=math.min(w,h)
  if defeat then
   loadHardware()
   return redSolo(hardware,931,128,752,384,128,32,55,65,21,.70,1.18,x+(w-side)/2,y+(h-side)/2,side,side)
  end
  sprite(128*(lens*2+(down and 1 or 0)),752,128,128,x+(w-side)/2,y+(h-side)/2,side,side)
  if name=='REC' then
   gfx.set(.30,.72,.91,1);setfont(1,'Arial',math.max(6,math.floor(6*z+.5)))
   gfx.x=x+(w-gfx.measurestr('Record'))/2;gfx.y=y+h;gfx.drawstr('Record')
  end
  return
 end
 local label=legends[name] or name
 local cx=x+w*.5
 local mark=icon[name]
 local side=math.min(14*z,h*.51)
 local lamp=h*.23
 if down=='bypass' then E.bypassLamp(cx,y+lamp/2,lamp*.39)
 elseif down then sprite(512,624,32,32,cx-lamp/2,y,lamp,lamp)
 elseif name=='Plugins' then gfx.set(.32,.33,.34,1);gfx.circle(cx,y+lamp/2,lamp*.36,1,1)
 else gfx.set(.12,.22,.15,1);gfx.circle(cx,y+lamp/2,lamp*.36,1,1)end
 sprite(down and 544 or 448,512,96,96,cx-side/2,y+lamp,side,side)
 local below=y+lamp+side
 if mark then
  local sz=math.min(w*.6,h*.34)
  sprite(364+mark*64,400,64,64,cx-sz/2,below,sz,sz)
 elseif label~='' then readout(label,x,below,w,math.min(8*z,h*.31))end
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
  local hh=(id=='mute' or id=='mono') and 30 or 27
  H.key(title,x+a*z,y+b*z,ww*z,hh*z,z,on or (A.held and A.held(guid..id)))
  hit(id,title,a,b,ww,hh,fn)
 end
 panel(x,y,w,621*z)
 gfx.set(.105,.112,.13,1);gfx.rect(x,y,w,155*z,1)
 local vals=E.meter_read() or {}
 local function value(v)return v and v>-99 and string.format('%.1f',v) or '-inf' end
 for i,k in ipairs({'m','s'}) do
  local v=vals[k];local top=8+(i-1)*73
  H.face(x+8*z,y+(top+4)*z,91*z,37*z,k=='m' and 'MOMENTARY' or 'SHORT-TERM',((v or -48)+48)/48)
  label(value(v),0,top+49,108,8)
 end
 for i,k in ipairs({'i','peak'})do
  local a=(i-1)*54;label(i==1 and 'INTEGRATED' or 'TRUE PEAK',a,163,54,8)
  label(value(vals[k]),a,177,54,8)
 end
--@windows
 key('reset','RESET',13,202,36,false,E.meter_reset)
 key('viewTape','Tape',59,202,36,E.tapeIn,E.toggleTape)
--@endwindows
--@portable  key('reset','RESET',36,202,36,false,E.meter_reset)
 key('plugins','Plugins',4,249,32,E.plugin_lamp(t),function()R.TrackFX_Show(t,0,1)end)
 key('sends','Sends',38,249,32,E.has_sends and E.has_sends(t),function()A.sends(t)end)
 key('routing','Routing',72,249,32,false,function()E.open_routing(t)end)
 label('PAN',0,279,108,9);output('API',t,'pan',x+36*z,y+291*z,36*z,36*z,z)
 local pan=E.control_binding(t,'pan').get()
 label(math.abs(pan)<.005 and 'C' or string.format('%.0f%s',math.abs(pan)*100,pan<0 and 'L' or 'R'),0,330,108,9)
 hit('panText','Edit Pan',29,329,50,14,function()end,function()A.edit_pan(t)end)
 key('mono','MONO',16,349,30,R.GetToggleCommandState(40917)==1,function()R.Main_OnCommand(40917,0)end)
 key('mute','MUTE',62,349,30,R.GetMediaTrackInfo_Value(t,'B_MUTE')~=0,function()R.CSurf_OnMuteChange(t,-1)end)
 output('API',t,'volume',x+19*z,y+H.faderTop*z,70*z,H.faderHeight*z,z)
 local db=E.control_binding(t,'volume').get()
 label(db<=-90 and '-inf' or string.format('%.1f dB',db),66,578,40,9)
 hit('volumeText','Edit Volume',66,575,40,15,function()end,function()A.edit_volume(t)end)
 local ink=H.nameplate(t,x+4*z,y+596*z,100*z,22*z)
 A.text('Master',x+4*z,y+599*z,100*z,14*z,ink);hit('select','Select Master',4,596,100,22,function()A.select(t)end)
 H.divider(x,y,z,621)
 return y+621*z
end
return H
end
