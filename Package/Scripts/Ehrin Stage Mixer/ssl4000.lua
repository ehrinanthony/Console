-- SL 4000 input strip. Both pages use the same 166 x 680 face and key sizes.
return function(A)
 local E,R=A.E,A.R
 local ink,rule,dark={223,220,206},{183,181,166},{21,22,21}
 A.cache.sslPanelInk=ink
 local valueInk=A.colors.muted
 local grey,green={157,157,152},{48,105,70}
 function A.cache.uvShelf(item,p,name,options,index)
  if item then
   item.dragSteps=#options-1;item.options=options;item.tooltip=true
   item.help=name..'  '..options[index]..' Hz'
   item.parse=function(raw)
    local hz=tonumber((raw:gsub('hz$',''):gsub('k$','')))
    if hz and p==1 and hz>=1000 then hz=hz/1000 end
    for i,str in ipairs(options)do if tonumber((str:gsub('k','')))==hz then return i-1 end end
   end
  end
 end
 function A.cache.uvFocus(t,k,p,title,l,u,ww,hh)
  local on=A.cache.read(E.uv_read,t,p)>.5
  A.rect(l-1,u-1,ww+2,hh+2,dark)
  local green=k=='uvHMF'
  local hi,lo={224,225,224},{166,169,167}
  local c=green and A.colors.green or A.colors.blue
  if on then
   hi=green and {186,255,202} or {192,239,255}
   lo=green and {54,221,117} or {56,181,255}
   c={14,28,30}
  end
  A.gradient(l,u,ww,hh,hi,lo)
  A.rect(l+1,u+1,ww-2,1,{246,247,246})
  A.rect(l,u+hh-2,ww,2,on and (green and {12,48,30} or {14,52,78}) or {76,78,77})
  local size=math.max(7,math.floor(ww/3+.5))
  A.setfont(1,'Segoe UI',size,98)
  while size>6 and gfx.measurestr('Focus')>ww-1 do
   size=size-1;A.setfont(1,'Segoe UI',size,98)
  end
  A.color(c);E.center_caption('Focus',l+ww/2,u+(hh-2)/2)
  A.hit({kind='button',key=R.GetTrackGUID(t)..k,label='Focus',tooltip=true,
   help=title..' Focus · Gain ×2 · Q ×4',click=function()E.control_button(t,k)end},l,u,ww,hh)
 end
 local function paint(t,x,y,w,h,dyn,s)
  local z,v=w/166,h/680
  local guid=R.GetTrackGUID(t)
  local function X(a)return x+a*z end
  local function Y(b)return y+b*v end
  local function path(...)
   local a={...}
   for i=3,#a,2 do A.line(X(a[i-2]),Y(a[i-1]),X(a[i]),Y(a[i+1]),rule)end
  end
  local function label(str,a,b,width,size,col,bold,button)
   local n=math.max(9,math.floor((size or 13)*z+.55))
   A.setfont(1,'Segoe UI',n,bold and 98 or 0)
   while n>7 and gfx.measurestr(str)>width*z do n=n-1;A.setfont(1,'Segoe UI',n,bold and 98 or 0)end
   A.color(col or ink)
   if button then return E.center_caption(str,X(a),Y(b)) end
   gfx.x=X(a)-gfx.measurestr(str)/2;gfx.y=Y(b)-gfx.texth/2
   gfx.drawstr(str)
  end
  local function lamp(a,b,on,c,r)
   A.color(dark);gfx.circle(X(a),Y(b),(r+1)*z,1,1)
   A.color(c,on and 1 or .25);gfx.circle(X(a),Y(b),r*z,1,1)
   if on then A.color({255,249,196},.8);gfx.circle(X(a-.7),Y(b-.7),r*z*.48,1,1)end
  end
  local keyWidth=39
  local function key(k,caption,a,b,on,help,fn,tall)
   local width,height=tall and 24 or keyWidth,tall and 44 or 20
   local l,u=X(a-width/2),Y(b-height/2)
   local ww,hh=width*z,height*v
   A.rect(l-1,u-1,ww+2,hh+2,dark)
   local c={28,29,30}
   A.gradient(l,u,ww,hh,on and {255,247,195} or {235,223,192},on and {250,182,92} or {165,147,118})
   A.rect(l+1,u+1,ww-2,1,{255,248,221})
   A.rect(l,u+hh-2,ww,2,{89,76,57})
   if caption~='In' and caption~='Split' then c=on and {130,45,11} or {48,41,34} end
   local top,below=caption:match('^(.-)/(.*)$')
   label(top or caption,a,b-1/v-(below and 6.5 or 0),width-3,13,c,true,true)
   if below then label(below,a,b-1/v+6.5,width-3,13,c,true,true)end
   A.hit({kind='button',key=guid..k,label=caption:gsub('/',' '),tooltip=true,help=help,click=fn},l,u,ww,hh)
  end
  local function route(k,caption,a,b,help,tall)
   local function act()
    local desired=not E.ssl_state(t)[k]
    for _,tr in ipairs(E.control_targets(t))do E.ssl_press(tr,k,desired)end
   end
   key('ssl_'..k,caption,a,b,s[k],help,act,tall)
  end
  local function toggle(p,caption,a,b,help,tall)
   local on=E.dyn_read(t,p)>.5
   local lit=on~=(p==8) -- DSP stores Expand, the physical switch selects Gate.
   key('dyntoggle_'..p,caption,a,b,lit,help,function()E.dyn_write(t,p,on and 0 or 1)end,tall)
  end
  local function dial(k,name,a,b,cap,val,lo,hi,default,log,reverse,set,unit)
   local item=A.knob(guid..k,name,X(a),Y(b),18*z,cap,val,lo,hi,default,set,nil,log,nil,1,reverse)
   if item then
    item.unit=unit;item.eqHelp=true;item.eqReset=true
    if k=='dyn_1' and val>=20.095 then item.tooltip=true;item.help='Ratio  Limit'end
   end
   return item
  end
  local model=E.model(t)
  local function footer()
   local title=dyn and 'Dynamics' or 'Equalizer'
   label(title,83,602,78,13,nil,true)
   local gap=gfx.measurestr(title)/(2*z)+5
   path(83-gap,602,36,602,36,615)
   path(83+gap,602,130,602,130,615)
   if dyn then
    route('chin','In',36,637,'Dynamics Before EQ',true)
    route('chout','Out',130,637,'Dynamics After EQ',true)
    lamp(36,669,s.chin,{73,215,114},4)
    lamp(130,669,s.chout,{255,194,67},4)
   else
    route('ch','CH',36,637,'EQ To Channel',true)
    toggle(13,'SC',130,637,'Filters To Compressor And Gate Sidechain',true)
    lamp(36,669,s.ch,{73,215,114},4)
    lamp(130,669,E.dyn_read(t,13)>.5,{255,194,67},4)
   end
  end
  local L,H=42,124
  if dyn then
   local gain=E.input4000_read(t)
   local g=dial('input4000','Gain',L,38,A.colors.red,gain,0,36,0,false,false,function(n)E.input4000_write(t,n)end,'dB')
   label('Gain',H,17,66,14,nil,true)
   key('input4000In','In',H,43,E.input4000_enabled(t),'Input Gain In',function()E.input4000_enable(t,not E.input4000_enabled(t))end)
   label(('%.1f dB'):format(gain),L,72,76,nil,valueInk)
   A.value_hit(g,X(7),Y(64),70*z,16*v)
   path(6,90,160,90)
   label('COMPRESSOR',83,103,112,12,nil,true)
   local function control(p,name,a,b,cap,reverse)
    local spec=E.dyn_specs[p];local n=E.dyn_read(t,p)
    local unit=p==1 and ':1' or (p==3 or p==7) and 's' or 'dB'
    local title=(p==2 or p==3) and 'Compressor '..name or p>=5 and 'Gate '..name or name
    local d=dial('dyn_'..p,title,a,b,cap,n,spec[1],spec[2],spec[3],spec[4],reverse,function(x)E.dyn_write(t,p,x)end,unit)
    local str=p==1 and (n>=20.095 and 'Limit' or ('%.1f:1'):format(n)) or ('%.3g %s'):format(n,unit)
    local lo,hi=spec[1],spec[2]
    if reverse then lo,hi=hi,lo end
    label(('%g'):format(lo),a-30,b+22,21,11,valueInk)
    label(p==1 and '∞' or ('%g'):format(hi),a+29,b+22,21,11,valueInk)
    label(name,a,b-39,78,13,nil,true);label(str,a,b+39,76,nil,valueInk)
    A.value_hit(d,X(a-36),Y(b+30),72*z,19*v)
   end
   control(1,'Ratio',L,163,grey)
   control(2,'Threshold',H,218,grey,true)
   control(3,'Release',L,293,grey)
   toggle(4,'Fast',L,365,'Compressor Fast Attack')
   path(6,388,65,388,100,289,160,289)
   control(5,'Threshold',H,352,green)
   control(6,'Range',L,447,green)
   control(7,'Release',L,548,green)
   toggle(9,'Fast',H,578,'Gate Fast Attack')
   toggle(8,'Gate',H,423,'Gate When Lit · Expander When Off')
   local cg,gg=E.dyn_read(t,10),E.dyn_read(t,11)
   for i,n in ipairs({20,14,10,6,3})do
    local b=449+21*(i-1)
    lamp(102,b,gg>=n,{63,213,113},6)
    label(tostring(n),124,b,22,13,valueInk)
    lamp(146,b,cg>=n,n>=14 and {247,65,48} or {251,214,63},6)
   end
   footer();return
  end
  local function eq(name,a,b,cap,band,p,lo,hi,def,unit,log,kind)
   kind=kind or 'eq'
   if p==1 then hi=E.range(t,band);lo=-hi end
   local val=A.cache.read(E.read,t,kind,band,p,def)
   local item=dial(kind..band..p,name,a,b,cap,val,lo,hi,def,log,p==2,function(n)E.write(t,kind,band,p,n)end,unit)
   if item and kind=='eq' and p==0 and E.model(t)==2 and (band==1 or band==2) and E.bell(t,band==1 and 0 or 3) then
    item.tooltip=true
    item.help=('%s  %.1f Hz  (%g Hz %s)'):format(name,band==1 and val/3 or val*3,val,band==1 and '÷3' or '×3')
   end
   local left,right=lo,hi
   if unit=='kHz' then left,right=lo/1000,hi/1000 end
   if p==2 then left,right=hi,lo end
   label(('%g'):format(left),a-28,b+18,21,11,valueInk)
   label(('%g'):format(right),a+28,b+18,21,11,valueInk)
   label(p==1 and name:gsub(' Gain',' dB') or unit,a,b+30,64,12,valueInk,p==1)
  end
  label('FILTERS',L,13,72,13,nil,true)
  eq('High-Pass Filter',H,34,A.colors.gray,0,0,20,350,20,'Hz',true,'filters')
  eq('Low-Pass Filter',L,76,A.colors.gray,1,0,3000,20000,20000,'kHz',true,'filters')
  key('filtersIn','In',L,35,E.enabled(t,'filters'),'Filters In',function()E.toggle(t,'filters')end)
  route('split','Split',H,93,'Split Filters To Input · Sidechain Takes Priority')
  path(6,118,160,118)
  local red,g,b=A.colors.red,A.colors.green,A.colors.blue
  local uv=model==3
  local lf=uv and {105,60,150} or model==2 and {171,108,137} or model==1 and {37,39,40} or A.colors.brown
  local function bell(band,y)
   local caption=model==2 and (band==3 and '×3' or '÷3') or 'Bell'
   local help=model==2 and (band==3 and 'HMF Frequency ×3' or 'LMF Frequency ÷3') or 'Switch Shelf And Bell'
   key(band==3 and 'hfBell' or 'lfBell',caption,H,y,E.bell(t,band),help,function()E.toggle_bell(t,band)end)
  end
  local function uvDial(p,name,a,y,cap,unit)
   local spec=E.uv_binding(t,p)
   local val=A.cache.read(E.uv_read,t,p)*spec.scale
   local q=unit=='Q'
   local item=dial('uv4000_'..p,name,a,y,cap,val,spec.lo,spec.hi,spec.default,spec.log,q,spec.set,unit)
   if #spec.options>0 then
    local index=math.floor(val+.5)+1
    A.cache.uvShelf(item,p,name,spec.options,index)
    for j,hz in ipairs(spec.options)do
     local theta=math.rad(-135+90*(j-1))
     label(hz,a+math.sin(theta)*36,y-math.cos(theta)*41,31,12,j==index and {255,218,86} or valueInk,true)
    end
    return
   end
   local div=unit=='kHz' and 1000 or 1
   label(('%g'):format((q and spec.hi or spec.lo)/div),a-28,y+18,23,11,valueInk)
   label(('%g'):format((q and spec.lo or spec.hi)/div),a+28,y+18,23,11,valueInk)
   label(unit=='dB' and name:gsub(' Gain',' dB') or unit,a,y+30,72,12,valueInk,unit=='dB')
  end
  local function focus(k,p,y,title)
   A.cache.uvFocus(t,k,p,title,X(H-keyWidth/2),Y(y-10),keyWidth*z,20*v)
  end
  local function gain(band,name,cy,c)eq(name..' Gain',L,cy,c,band,1,0,0,0,'dB')end
  local function q(band,name,cy,c)eq(name..' Q',L,cy,c,band,2,.5,E.qmax(t),1.5,'Q',true)end
  if uv then
   uvDial(0,'HF Gain',L,154,red,'dB')
   focus('uvHMF',5,144,'HMF')
   uvDial(1,'HF Shelf',H,195,red,'Hz')
   path(6,202,61,202,101,239,160,239)
   uvDial(2,'HMF Gain',L,240,g,'dB')
   uvDial(4,'HMF Frequency',H,275,g,'kHz')
   uvDial(3,'HMF Q',L,316,g,'Q')
  else
   gain(3,'HF',154,red);bell(3,144)
   eq('HF Frequency',H,195,red,3,0,1500,16000,8000,'kHz',true)
   path(6,202,61,202,104,236,160,236)
   gain(2,'HMF',240,g)
   eq('HMF Frequency',H,275,g,2,0,600,7000,3000,'kHz',true)
   q(2,'HMF',316,g)
  end
  -- Round the shared right edge before positioning the narrower switch.
  local bellRight=math.floor(X(H+keyWidth/2)+.5)
  local scale=w/346
  A.line(X(6),Y(358),bellRight-3*math.floor(38*scale+.5)-2*math.max(2,math.floor(10*scale+.5))-6*z,Y(358),rule)
  A.cache.modelKeys(t,bellRight,Y(358),scale,h/1190)
  if uv then
   uvDial(6,'LMF Gain',L,395,b,'dB')
   uvDial(8,'LMF Frequency',H,430,b,'Hz')
   uvDial(7,'LMF Q',L,474,b,'Q')
   focus('uvLMF',9,565,'LMF')
   path(6,517,68,517,94,470,160,470)
   uvDial(11,'LF Shelf',H,513,lf,'Hz')
   uvDial(10,'LF Gain',L,555,lf,'dB')
   footer()
   return
  end
  gain(1,'LMF',395,b)
  eq('LMF Frequency',H,430,b,1,0,200,2500,1000,'Hz',true)
  q(1,'LMF',474,b)
  path(6,517,61,517,104,478,160,478)
  eq('LF Frequency',H,513,lf,0,0,30,450,200,'Hz',true)
  gain(0,'LF',555,lf);bell(0,565)
  footer()
 end
 return function(t,x,y,w,h,dyn)
  local s=E.ssl_state(t)
  local state={'4000E',R.GetTrackGUID(t),w,h,dyn or false,E.model(t),E.enabled(t,'filters') or false,E.bell(t,0),E.bell(t,3)}
  for _,k in ipairs({'split','chin','chout','ch'})do state[#state+1]=s[k]end
  state[#state+1]=E.dyn_read(t,13)
  if dyn then
   state[#state+1]=E.input4000_read(t);state[#state+1]=E.input4000_enabled(t)
   for p=0,11 do
    local n=E.dyn_read(t,p)
    if p>=10 then n=n>=20 and 5 or n>=14 and 4 or n>=10 and 3 or n>=6 and 2 or n>=3 and 1 or 0 end
    state[#state+1]=n
   end
  end
  A.cache.draw(t,x,y,w,h,state,function(a,b)paint(t,a,b,w,h,dyn,s)end)
 end
end
