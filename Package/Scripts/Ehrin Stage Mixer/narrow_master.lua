-- Narrow master. The atlas has normal panels, engaged keys (+800)
-- and printed scales. Fader geometry uses the input strip scale. Coordinates use the
-- 1080p design space. Meter values, dial angles and levels are live.
return function(A,dir)
local E,R,art,g=A.E,A.R,A.art,gfx
local M={}
local atlas=939
local lens=dofile(dir..'lenses.lua')(dir)
local abbeyKeys={routing='Route',sends='Sends',plugins='FX',reset='Reset',mute='Cut',mono='Mono'}
local output=art.stripOutput
local panels={
 ['Drums']={i=1,meter=47,height=379,pan=632,
  mono={15,550,49,32},mute={72,550,49,32},plugins={6,513,58,29},viewTape={72,513,58,29},routing={6,476,58,29},sends={72,476,58,29},reset={31,439,74,29}},
 ['610']={i=2,meter=47,height=496,pan=771,
  mono={12,679,51,42},mute={71,679,51,42},plugins={13,606,31,65},sends={52,606,31,65},routing={91,606,31,65},reset={42,556,51,42},viewTape={42,556,51,42}},
 ['Avalon']={i=3,meter=47,height=469,pan=694,
  mono={4,610,69,34},mute={81,610,69,34},plugins={9,573,40,29},sends={57,573,40,29},routing={105,573,40,29},reset={9,529,63,36},viewTape={82,529,63,36}},
 ['80']={i=4,meter=47,height=412,pan=678,
  mute={40,603,59,25},mono={27,570,84,25},plugins={6,538,59,24},sends={73,538,59,24},routing={7,506,124,24},reset={6,471,59,28},viewTape={73,471,59,28}},
 ['API']={i=5,meter=47,height=336,pan=636,
  mono={17,553,33,33},mute={58,553,33,33},plugins={38,502,32,43},routing={19,451,31,43},sends={58,451,32,43},reset={15,396,38,52},viewTape={56,396,38,52}},
 ['4000']={i=6,meter=69,height=373,pan=605,
  mono={17,511,44,44},mute={69,511,44,44},plugins={13,485,30,18},sends={50,485,30,18},viewTape={87,485,30,18},reset={38,455,54,22},routing={6,44,118,17}},
 ['A-Range']={i=7,meter=47,height=460,pan=667,
  mono={12,590,41,27},mute={61,590,41,27},plugins={4,555,30,27},sends={42,555,30,27},routing={80,555,30,27},reset={12,520,41,27},viewTape={61,520,41,27}},
 ['Abbey']={i=8,meter=47,height=145,pan=548.5,
  reset={53,152,46,46},viewTape={53,198,46,46},plugins={53,244,46,46},routing={53,290,46,46},sends={53,336,46,46},mono={53,382,46,46},mute={53,428,46,46}},
 ['ATB']={i=9,meter=47,height=459,pan=732,
  mono={11,649,31,33},mute={50,649,31,33},plugins={32,612,29,29},routing={13,575,29,29},sends={50,575,29,29},reset={13,538,31,29},viewTape={48,538,34,29}},
 ['ISA']={i=10,meter=47,height=459,pan=674,
  mono={13,602,45,22},mute={66,602,43,22},plugins={4,564,33,30},sends={45,564,33,30},routing={86,564,33,30},reset={13,519,44,37},viewTape={65,519,44,37}},
}
local widths={136,134,154,138,108,130,114,152,92,122}
local accents={0xf4d363,0xffdd95,0xffaa65,0xffdd8a,0x87d8ff,0xa2e29a,0xffdda1,0xffcd79,0xb4ebbf,0x94d8ff}
local function rnd(n)return math.floor(n+.5)end
local function col(c,a)g.set((c>>16)/255,((c>>8)&255)/255,(c&255)/255,a or 1)end
local function box(x,y,w,h,c,a)col(c,a);g.rect(rnd(x),rnd(y),rnd(x+w)-rnd(x),rnd(y+h)-rnd(y),1)end
local function fade(x,y,w,h,a,b)
 local r,s,t=a>>16,(a>>8)&255,a&255
 g.gradrect(rnd(x),rnd(y),rnd(w),rnd(h),r/255,s/255,t/255,1,0,0,0,0,((b>>16)-r)/(255*h),(((b>>8)&255)-s)/(255*h),((b&255)-t)/(255*h),0)
end
local function txt(str,x,y,w,h,sz,c,font)
 A.setfont(1,font or 'Segoe UI',sz,98)
 if type(c)=='table' then g.set(c[1]/255,c[2]/255,c[3]/255,1)else col(c)end
 while sz>9 and g.measurestr(str)>w-3 do sz=sz-1;A.setfont(1,font or 'Segoe UI',sz,98)end
 g.x=rnd(x);g.y=rnd(y);g.drawstr(str,5,rnd(x+w),rnd(y+h))
end
local function circle(x,y,r,c,a)col(c,a);g.circle(x,y,r,1,1)end
local function meter(i,x,y,w,h,t)
 box(x,y,w,h,0x0f1011)
 box(x+1,y+1,w-2,h-2,i==10 and 0 or 0x17191a)
 local n=math.max(1,math.min(44,math.floor((h-12)/5.8)))
 local d=(h-12)/n
 for k=1,2 do
  local db=E.amp_db(R.Track_GetPeakInfo(t,k-1))
  for j=0,n-1 do
   local f=j/n
   local fill=f>.94 and 0xfa4b43 or f>.77 and 0xffc442 or 0x54d976
   if db < -60+j*60/math.max(1,n-1) then fill=f>.94 and 0x442323 or f>.77 and 0x403823 or 0x23352a end
   local xx=x+4+(k-1)*10
   local yy=y+h-6-(j+.5)*d
   if i==1 or i==8 then box(xx,yy-d*.37,8,d*.74,fill)
   else circle(xx+4,yy,math.min(2.7,d*.38),fill)end
  end
 end
end
local function readouts(i,x,y,w,h,t)
 local values=E.meter_read() or {}
 -- Follow each full master on the dark display. ISA uses its light-on-dark
 -- variant; Abbey and 737 retain dedicated numeric display colours.
 local title,valueInk,unit=0xdcdcdc,accents[i],0xb4b8b7
 if i==1 then title=art.customInk;valueInk=title;unit=title
 elseif i==2 then title=art.ink610.label;valueInk=art.readoutInk;unit=title
 elseif i==3 then valueInk=0xffb94a
 elseif i==4 then title=A.cache.panInk80;valueInk=title;unit=title
 elseif i==5 then title=art.readoutInk;valueInk=title;unit=title
 elseif i==6 then title=art.sslLabel;valueInk=art.sslReadout;unit=title
 elseif i==9 then title=art.atbInk;valueInk=title;unit=title
 elseif i==10 then title=0xffffff;valueInk=title;unit=title end
 meter(i,x,y,26,h,t)
 local left=x+29;local ww=w-29
 box(left,y,ww,h,0x0e0f10)
 local d=h/4
 for j,name in ipairs({'Momentary','Short-Term','Integrated','True Peak'})do
  local top=y+(j-1)*d
  local db=values[({'m','s','i','peak'})[j]]
  local value=not db and '—' or db<=-99 and '−∞' or string.format('%.1f',db)
  if i==10 then box(left+1,top+1,ww-2,d-2,0)else fade(left+1,top+1,ww-2,d-2,0x262728,0x141619)end
  if d<39 then
   txt(name,left,top,ww,d*.4,11,title)
   txt(value,left,top+d*.38,ww*.58,d*.6,15,valueInk,'Consolas')
   txt(j==4 and 'dBTP' or 'LUFS',left+ww*.58,top+d*.38,ww*.42,d*.6,10,unit)
  else
  txt(name,left,top+1,ww,d*.31,math.min(13,rnd(ww/4.15)),title)
  txt(value,left,top+d*.27,ww,d*.47,math.min(24,rnd(ww*.42),rnd(d*.51)),valueInk,'Consolas')
  txt(j==4 and 'dBTP' or 'LUFS',left,top+d*.69,ww,d*.29,11,unit)
  end
 end
end

function M.size(mode,h,dpi,inputScale)
 local z=math.max(h/1037,math.min(dpi,.82+math.max(0,h-725)*.18/312,h/800))
 -- Three 22-unit switches span 68 units including the two gaps.
 local minimum=mode=='610' and 76*(inputScale or h/544) or mode=='A-Range' and 92*inputScale or 0
 return z,math.max(minimum,90*math.min(dpi,h/677),widths[panels[mode].i]*z)
end
-- Per mode: Tape, Reset, Mono, Mute. Each contains native sizes at 1080, 768 and 720 lines.
local keys={
 {{{58, 29}, {41, 20}, {38, 19}}},
 {{{51, 42}, {36, 30}, {34, 28}}},
 {{{63, 36}, {44, 25}, {41, 23}}, {{63, 36}, {44, 25}, {42, 23}}},
 {{{59, 28}, {41, 20}, {39, 18}}, {{59, 28}, {42, 20}, {39, 18}}},
 {{{38, 48}, {27, 33}, {25, 32}}, {{38, 48}, {26, 33}, {24, 32}}, {{33, 31}, {23, 21}, {21, 19}}, {{33, 31}, {23, 21}, {21, 19}}},
 {{{30, 18}, {21, 13}, {20, 12}}},
 {{{41, 27}, {29, 19}, {27, 17}}, {{41, 27}, {28, 19}, {27, 17}}, {{41, 27}, {28, 18}, {27, 17}}, {{41, 27}, {29, 18}, {27, 17}}},
 {{{46, 46}, {32, 32}, {30, 30}}},
 {{{34, 30}, {24, 21}, {23, 20}}},
 {{{44, 35}, {31, 25}, {28, 23}}, {{44, 35}, {31, 25}, {28, 23}}, {{45, 21}, {32, 14}, {29, 14}}, {{43, 21}, {31, 14}, {28, 14}}},
}
--@windows
local buttonOrder={'plugins','routing','sends','mono','mute','reset','viewTape'}
--@endwindows
--@portable local buttonOrder={'plugins','routing','sends','mono','mute','reset'}
local labels={viewTape="Tape",reset='Reset',plugins='FX',routing='Routing',sends='Sends',mono='Mono',mute='Mute'}
local function noop()end
function M.draw(mode,t,x,y,w,h,z,sslTravel)
 local p=panels[mode]
 local i=p.i
 local width=widths[i]
 local guid=R.GetTrackGUID(t)
 local sx,sy=w/width,h/1037
 local cx=rnd(x+w/2)
 -- Fit the hardware uniformly. Expand only the side margins on short screens.
 local scale=math.min(sx,sy)
 local function X(a)return rnd(x+w/2+scale*(a-width/2))end
 -- On tall displays the 1073 and 4000 inputs extend the throw instead
 -- of scaling every control. Keep the pan bank above the moving cap.
 local split,upperScale
 if i==2 then split=721;upperScale=math.min(sy,330*z/(split-27))
 elseif i==5 then split=594;upperScale=math.min(sy,312*z/(split-27))
 elseif i==10 then split=632;upperScale=math.min(sy,426*z/(split-27))
 elseif i==9 then split=685;upperScale=math.min(sy,(958-art.atbLift)*z/(split-27))
 elseif i==4 then split=721;upperScale=math.min(sy,694*z/(split-27))
 elseif i==6 then
  split=650
  local divider=(49+176/346*1190)*z+math.min(120*z,sslTravel*.25)
  upperScale=math.min(sy,divider/(split-27))
 end
 local function Y(b)
  if split and b<=split then return rnd(y+(b-27)*upperScale)end
  return rnd(y+(b-27)*sy)
 end
 local function hit(key,kind,label,l,u,bw,bh,opts)
  opts.track=t;opts.key=guid..key;opts.narrow=true;opts.kind=kind;opts.label=label
  A.hit(opts,l,u,bw,bh)
 end
 if g.getimgdim(atlas)~=1600 then assert(g.loadimg(atlas,dir..'narrow/Masters.png')>=0)end
 local function tile(a,b,bw,bh,l,u,right,bottom)
  g.a=1;g.mode=0
  g.blit(atlas,1,0,(i-1)*160+a,b,bw,bh,l,u,right-l,bottom-u)
 end
 local l,r=rnd(x),rnd(x+w)
 local face=({0x232a30,0x20201d,0xdfdad7,0x2b353c,0x242731,0x2a2d2f,0x51454e,0xd5cfc6,0x28282a,0x3f517d})[i]
 local function panel(b,bh,u,bottom)
  if X(0)==l and X(width)==r then tile(0,b,width,bh,l,u,r,bottom);return end
  local edge=i==3 and 4 or i==2 and 4 or 2
  local sample=i==3 and b==737 and 16 or edge
  tile(0,b,edge,bh,l,u,l+edge,bottom)
  tile(sample,b,1,bh,l+edge,u,X(edge),bottom)
  tile(edge,b,width-2*edge,bh,X(edge),u,X(width-edge),bottom)
  tile(width-sample-1,b,1,bh,X(width-edge),u,r-edge,bottom)
  tile(width-edge,b,edge,bh,r-edge,u,r,bottom)
 end
 output.bake(mode,t,x,y,w,h,z,true,sslTravel,function(a,b)
  local ox,oy=x,y
  x,y=a,b
  l,r=rnd(x),rnd(x+w)
  panel(33,1,rnd(y),Y(33))
  if i==3 then
   panel(33,704,Y(33),Y(737))
   panel(737,283,Y(737),Y(1020))
  elseif split then
   panel(33,split-33,Y(33),Y(split))
   panel(split,1020-split,Y(split),Y(1020))
  else panel(33,987,Y(33),Y(1020))end
  local clearTop=({1020,33,33,717,681,650,618,1020,685,713})[i]
  box(l+1,Y(clearTop),r-l-2,y+h-Y(clearTop),face)
  output.background(mode,t,x,y,w,h,z,true)
  -- The 4000 atlas has baked borders and a dark line at the original
  -- fader position. Draw only the controls over a clean panel instead.
  if i==9 then
   box(l+1,Y(505),r-l-2,Y(685)-Y(505),face)
  elseif i==5 or i==10 then
   local top=Y(i==5 and 594 or 632)
   box(l+1,top,r-l-2,y+h-top,face)
  elseif i==6 then
   box(l,rnd(y),r-l,h,face)
   g.set(art.sslReadout[1]/255,art.sslReadout[2]/255,art.sslReadout[3]/255,1)
   g.line(l,Y(551),r-1,Y(551))
  elseif i==8 then
   box(l+1,Y(33),r-l-2,Y(480)-Y(33),0xc2bfb8)
  end
  x,y=ox,oy
  l,r=rnd(x),rnd(x+w)
 end)
 -- Remove the former single-key artwork before placing the split controls.
 if i==1 then box(X(38),Y(512),X(98)-X(38),Y(543)-Y(512),0x232323)
 elseif i==3 then tile(24,529,7,36,X(32),Y(529),X(122),Y(565))
 elseif i==4 then tile(14,471,5,28,X(22),Y(471),X(117),Y(499))
 elseif i==5 then box(X(10),Y(396),X(98)-X(10),Y(451)-Y(396),face)
 elseif i==7 then tile(13,518,7,31,X(22),Y(518),X(92),Y(549))
 elseif i==10 then tile(12,516,5,43,X(10),Y(516),X(112),Y(559))end
 local states={viewTape=E.tapeIn,plugins=E.plugin_lamp(t),routing=A.routing(t),sends=A.sendsOpen(t),
  mono=R.GetToggleCommandState(40917)==1,mute=R.GetMediaTrackInfo_Value(t,'B_MUTE')~=0}
--@windows
 local actions={viewTape=E.toggleTape,reset=E.meter_reset,plugins=function()R.TrackFX_Show(t,0,1)end,
--@endwindows
--@portable  local actions={reset=E.meter_reset,plugins=function()R.TrackFX_Show(t,0,1)end,
  routing=function()E.open_routing(t)end,sends=function()A.sends(t)end,
  mono=function()R.Main_OnCommand(40917,0)end,mute=function()R.CSurf_OnMuteChange(t,-1)end}
 local resetBottom=i==2 and Y(p.reset[2]+p.reset[4]/2-12)+11*z
 for _,key in ipairs(buttonOrder)do
  local label=labels[key]
  local a,b,bw,bh=table.unpack(p[key])
  local l,u,right,bottom=X(a),Y(b),X(a+bw),Y(b+bh)
  if i==2 then
   local names={plugins='Plugins',routing='Routing',sends='Sends',mute='Mute',mono='Solo'}
   local ctl
   for _,v in ipairs(art.layouts['610-input'].controls)do if v.name==names[key] then ctl=v;break end end
   local ww,hh=(ctl and ctl.box[3] or 27)*z,(ctl and ctl.box[4] or 22)*z
   local centers={mono=-16,mute=16,plugins=-23,sends=0,routing=23,reset=-16,viewTape=16}
   l=cx+centers[key]*z-ww/2;u=Y(b+bh/2-12)-hh/2
   right,bottom=l+ww,u+hh
   local on=states[key]
   g.mode=0;g.a=1
   if key=='viewTape' then
    l,u,right,bottom=rnd(l),rnd(u),rnd(right),rnd(bottom)
   elseif key=='reset' or key=='mono' then
    art.finish(key=='reset' and 440 or on and 108 or 0,1750,108,88,l,u,ww,hh)
   elseif key=='mute' and on then art.mute610(l,u,ww,hh)
   else art.sprite('610-input',ctl.frames[(on or key=='routing') and 17 or 1],l,u,ww,hh)end
   if key=='mono' or key=='mute' or key=='reset' then
    art.finish(0,420,108,88,l+z,u+z,ww-2*z,hh-2*z)
   end
  elseif i==8 or i==6 and (key=='mono' or key=='mute') then
   local side=rnd(i==6 and 54*z or bw*scale)
   if i==6 then l=X(a+bw/2)-rnd(side/2);u=rnd(A.cache.footer4000(z))
   else
    local edge
    edge,side=output.abbeyGrid(y,z)
    edge=Y(199)+7*side
    l=rnd(cx-side/2);u=edge-((474-b)/46)*side
   end
   right,bottom=l+side,u+side
  end
  if i==1 and key~='plugins' and key~='viewTape' or i==6 and (key=='mono' or key=='mute') then tile(a,b,bw,bh,l,u,right,bottom)end
  if i==3 and key~='reset' and key~='viewTape' then
   local margin=math.ceil(17*z)
   l,right=math.max(l,rnd(x)+margin),math.min(right,rnd(x+w)-margin)
   tile(a,b,bw,bh,l,u,right,bottom)
  end
  if i==6 and key=='routing' then
   local r=E.routing(t)
   local on={r.main,r.sends>0,r.receives>0,r.hardware>0}
   for j,c in ipairs({0x52ab65,0xe29b40,0x559edb,0xb47acc})do
    local left=X(7+(j-1)*30)
    box(left,Y(47),X(31+(j-1)*30)-left,Y(55)-Y(47),on[j] and c or 0x464b4b)
   end
  end
  local down=states[key] or A.held(guid..key)
  if i==9 and key=='viewTape' then bottom=bottom+1 end
  local slot=key=='viewTape' and 1
   or key=='reset' and (i==3 or i==4 or i==5 or i==7 or i==10) and 2
   or (i==5 or i==7 or i==10) and (key=='mono' and 3 or key=='mute' and 4)
  if slot then
   -- Baked keys below the original panels. Choose the closest native scale.
   local tier=scale>.85 and 1 or scale>.676 and 2 or 3
   local sw,sh=table.unpack(keys[i][slot][tier])
   local row=1560+(tier-1)*128+(slot>2 and 64 or 0)
   tile((slot-1)%2*80,row,sw,sh,l,u,right,bottom)
   if down then
    local ink=key=='mute' and 0xff5845 or 0xffc552
    box(l,u,right-l,bottom-u,ink,.26)
    box(l,bottom-2,right-l,2,ink)
   end
  elseif i==1 and key=='plugins' then
   local k=(right-l)/56
   art.customKey('plugins','Plugins',l,(u+bottom)/2-14*k,k,down)
  elseif i==6 and (key=='plugins' or key=='sends') then
   local src=key=='plugins' and 24 or 69
   local sy=485+(down and 800 or 0)
   local edge=rnd(4*scale)
   tile(src,sy,4,18,l,u,l+edge,bottom)
   tile(src+33,sy,4,18,right-edge,u,right,bottom)
   tile(src+5,sy,26,18,l+edge,u,right-edge,bottom)
  elseif i==8 then
   lens(abbeyKeys[key],l,u,right-l,bottom-u,down)
  elseif i==9 then
   local names={reset='RESET',routing='ROUTE',plugins='FX',sends='SENDS',mono='MONO',mute='MUTE'}
   local index=({routing=1,sends=2,plugins=3,mono=5,mute=6,reset=1})[key]
   local mid=rnd((l+right)/2)
   local size=math.max(8,rnd(15*z))
   A.setfont(1,'Arial',size,98)
   while size>7 and g.measurestr(names[key])>right-l+4 do size=size-1;A.setfont(1,'Arial',size,98)end
   col(0xece9dc)
   E.center_caption(names[key],mid,u+size/2)
   art.atbKey(down=='bypass' and 7 or index,mid,rnd(bottom-11*z),z,down and down~='bypass')
  elseif i~=2 and down then
   if b>=265 then tile(a,b+800,bw,bh,l,u,right,bottom)end
   if key=='reset' or key=='routing' then
    box(l,u,right-l,bottom-u,0xffc552,.25)
    box(l,bottom-2,right-l,2,0xffcf69)
   end
  end
  if key=='plugins' and not down then E.emptyPluginFace(mode,l,u,right-l,bottom-u,'master')end
  if down=='bypass' and i~=1 and i~=9 then E.bypassFace(mode,l,u,right-l,bottom-u,'master')end
  -- The 610 switch shadows extend into the row above. Keep hits separate.
  if i==2 and (key=='plugins' or key=='routing' or key=='sends') then
   u=math.max(u,rnd(resetBottom))
  end
  hit(key,key=='routing' and 'routing' or 'button',label,l,u,right-l,bottom-u,
   {click=actions[key],navigation=key~='mute',tooltip=true})
 end
 local inset=math.max(6,math.ceil((i==3 and 16 or i==2 and 2 or 0)*z)+2)
 if w>=65 then readouts(i,l+inset,Y(p.meter),r-l-2*inset,Y(p.meter+p.height)-Y(p.meter),t)
 else meter(i,cx-13,Y(p.meter),26,p.height*sy,t)end
 local pan=E.control_binding(t,'pan')
 local balance=pan.get()
 local cy=i==2 and y+366*z or i==5 and y+338*z or i==10 and y+460*z or i==3 and y+1454*z or i==7 and y+471*z or i==9 and y+(1011-art.atbLift)*z or i==8 and y+1810*z or Y(p.pan)
 local ink=output.ink(mode,true)
 
 local radius=output.panFace(mode,t,cx,cy,i==8 and .80*z or z,true,pan,balance)
 local value=math.abs(balance)<.005 and 'C' or string.format('%.0f%s',math.abs(balance)*100,balance<0 and 'L' or 'R')
 local valueY=cy+radius+10*sy
 if i==2 then
  output.legend610(true,cx,cy-26*z,z)
  valueY=cy+25*z
  art.readout(value,x,valueY-5.5*z,w,11*z)
 elseif i==5 then
  art.api.legend('Pan',cx-radius,cy-radius,radius*2,radius*2,z,false)
  valueY=cy+radius+14.5*z
  art.readout(value,x,valueY-4.5*z,w,9*z)
 elseif i==7 or i==10 then
  if i==7 then art.readout('PAN',x,cy-5*z,w/2-radius,10*z,true)
  else art.readout('PAN',x,cy-24*z,w,9*z)end
  valueY=cy+(i==7 and 24 or 24.5)*z
  local size=(i==7 and 9 or 11)*z
  art.readout(value,x,valueY-size/2,w,size,i==7)
 elseif i==4 or i==6 then
  valueY=cy+(i==4 and 26 or 33)*z
  A.text('Pan',x,cy-radius-17*z,w,math.max(12,12*z),ink)
  A.text(string.format('%.0f',balance*100),x,valueY-7*z,w,(i==4 and 12 or 16)*z,ink)
 elseif i==9 then valueY=cy-40*z
 elseif i==8 then valueY=cy+124*z;txt(value,x,valueY-6*sy,w,12*sy,math.max(8,rnd(10*sy)),ink)
 elseif i==3 then valueY=cy+47*z;txt(value,x,valueY-8*sy,w,16*sy,math.max(9,rnd(11*scale)),ink)
 else
  txt('Pan',x,cy-radius-20*sy,w,16*sy,math.max(9,rnd(12*scale)),ink)
  txt(value,x,valueY-8*sy,w,16*sy,math.max(9,rnd(11*scale)),ink)
 end
 hit('pan','knob','Pan',x,cy-radius,w,2*radius,{lo=-1,hi=1,value=balance,default=0,set=pan.set,resetOnDoubleClick=true})
 hit('panText','button','Edit Pan',x,valueY-7*sy,w,14*sy,{navigation=true,click=noop,doubleClick=function()A.edit_pan(t)end})
 output.fader(mode,t,x,y,w,h,z,true,hit,sslTravel,'live')
 output.plate(mode,t,x,y,w,h,z,true,hit)
 output.frame(mode,t,x,y,w,h,z,true)
end
return M
end
