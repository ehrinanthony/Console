-- Custom stereo compressors. Paint static faces with the strip, then update
-- only the needle or LED segments in the live pass. Pages are UI state only.
local M={}
local grey,yellow,black={182,185,187},{255,219,58},{8,9,10}
local needles=setmetatable({},{__mode='k'})
local pages=setmetatable({},{__mode='k'})
function M.page(t,c)
 if not c or not c.mastering then return 0 end
 return (pages[t] and pages[t][c.id]) or (c.bank=='effect' and 1) or ((c.name=='SMC 2BM' or c.name=='Shadow') and 2 or 1)
end
local function geometry(name)
 if name=='TG12413' then return 102,60 end
 if name=='CL 1B' then return 110,51 end
 return 156,({['670']=72,['Vari-Mu']=47,Shadow=52})[name] or 43
end
local function analog(name,f,top)
 local w,h=geometry(name)
 local a=(f-.5)*1.66
 return 4+w/2,(top or 126)+h-4,math.sin(a)*w*.55,-math.cos(a)*(h-12)
end
local function isvu(name,mode)
 return name=='1973' or name=='CL 1B' and mode~=1
end
local function scale(name,mode,page,rect,grad,line,text,disc,lufsTop)
 if name=='SMC 2BM' then
  for j,s in ipairs({'L','M','H'})do
   text(s,12,123+j*13,12,10,grey,true)
   rect(22,118+j*13,113,10,black)
  end
 elseif name=='Alpha' then
  for i=0,30 do
   local a=(i/30-.5)*4.65
   line(82+21*math.sin(a),154-21*math.cos(a),82+26*math.sin(a),154-26*math.cos(a),black)
  end
  disc(82,154,19,{31,33,36})
  text('dB GR',82,162,32,8,grey,true)
 else
  local w,h=geometry(name)
  local dark=name=='33609 / C' or name=='TG12413'
  local ink=dark and grey or {49,27,10}
  local top=lufsTop or 126
  rect(4,top,w,h,black)
  grad(7,top+3,w-6,h-6,dark and {10,11,14} or name=='Vari-Mu' and {204,189,163} or {184,132,67},
   dark and {33,36,40} or name=='670' and {255,208,133} or {255,241,199})
  local vu=isvu(name,mode)
  local labels=lufsTop and {'-48','-36','-24','-12','0'} or vu and {'-20','-10','-5','0','+3'} or {'20','10','5','2','0'}
  for i=0,32 do
   local x,y,u,v=analog(name,i/32,top)
   local col=(vu or lufsTop) and i>24 and {164,44,14} or ink
   local r=i%4==0 and .65 or .75
   line(x+u*r,y+v*r,x+u*.84,y+v*.84,col)
   if i%8==0 then text(labels[1+i//8],x+u,y+v,lufsTop and 22 or 17,lufsTop and 11 or w>120 and 8 or 7,col,true)end
  end
  local label=lufsTop and 'LUFS' or name=='Shadow' and (page==1 and 'OPT GR' or 'DISC GR') or vu and 'VU' or 'GR'
  text(label,4+w*(name=='Shadow' and .21 or .5),top+h*.67,40,lufsTop and 11 or 9,ink,true)
 end
end
local function pointer(name,f,rect,line,top)
 local x,y,u,v=analog(name,f,top)
 local col=(name=='33609 / C' or name=='TG12413') and {255,102,81} or {105,24,12}
 for j=-.5,.5,.5 do line(x+j,y,x+j+u*.92,y+v*.92,col)end
 rect(x-3,y-1,6,3,black)
end
-- Use the Custom 670 movement with a linear -48 to 0 LUFS scale.
function M.loudnessFace(top,rect,grad,line,text)
 scale('670',nil,nil,rect,grad,line,text,nil,top)
end
function M.loudnessNeedle(top,v,rect,line)
 pointer('670',math.max(0,math.min(1,1+(v or -48)/48)),rect,line,top)
end
function M.live(t,c,live,read,rect,line,text,now)
 local name=c.name
 local function meter(n,rest)return live and read('comp',c.meter-1+n) or rest or 0 end
 local gr=meter(0)
 if name=='SMC 2BM' then
  for j=1,3 do
   local db=meter(j-1)
   for i=1,16 do
    rect(16+i*7,119+j*13,5,8,db>=i*.75 and yellow or {26,44,52})
   end
   text(('%.1f'):format(-db),148,123+j*13,29,10,grey,true)
  end
 elseif name=='Alpha' then
  for i=0,math.min(30,math.floor(gr*3+.5))-1 do
   local a=(i/30-.5)*4.65
   for j=-1,1 do
    line(82+j+21*math.sin(a),154-21*math.cos(a),82+j+26*math.sin(a),154-26*math.cos(a),yellow)
   end
  end
  text(('%.1f'):format(-gr),82,151,34,11,yellow,true)
 else
  local mode=name=='CL 1B' and math.floor(read('comp',6)+.5) or 1
  local vu=isvu(name,mode)
  if name=='Shadow' then gr=meter(M.page(t,c)-1)end
  local db=vu and meter(name=='1973' and 0 or mode==0 and 1 or 2,-60) or -gr
  needles[t]=needles[t] or {}
  local channel=c.bank or 'comp'
  local state=needles[t][channel]
  if not state or state.model~=c or state.mode~=mode or state.page~=M.page(t,c) then
   state={model=c,mode=mode,page=M.page(t,c),db=db,time=now};needles[t][channel]=state
  end
  if live and not vu then db=db+(state.db-db)*math.exp(-math.max(0,now-state.time)/.065)end
  state.db,state.time=db,now
  local ticks=vu and {-20,-10,-5,0,3} or {-20,-10,-5,-2,0}
  local f=0
  for i=1,4 do
   if db>=ticks[i] then f=(i-1+math.min(1,(db-ticks[i])/(ticks[i+1]-ticks[i])))/4 end
  end
  pointer(name,f,rect,line)
 end
end

-- Small caps use the same silhouette and index as the corresponding rack.
local hardware={['670']='dot',Shadow='scallop',['1973']='knurl',['CL 1B']='tube',
 ['SMC 2BM']='tube',['Vari-Mu']='wing'}
local function hardwareCap(style,cx,cy,r,angle,disc,line)
 local u,v=math.sin(angle),-math.cos(angle)
 local function stroke(lo,hi,offset,col)
  line(cx+r*(u*lo+v*offset),cy+r*(v*lo-u*offset),
       cx+r*(u*hi+v*offset),cy+r*(v*hi-u*offset),col)
 end
 local function rim(count,inner,outer)
  for i=1,count do
   local t=angle+i*math.pi*2/count
   local dx,dy=r*math.sin(t),-r*math.cos(t)
   line(cx+inner*dx,cy+inner*dy,cx+outer*dx,cy+outer*dy,
    i%2==0 and {85,87,87} or black)
  end
 end
 disc(cx,cy+1,r+1,black)
 disc(cx,cy,r,style=='dot' and {138,139,135} or {53,54,55})
 disc(cx,cy,r*.93,black)
 if style=='dot' or style=='scallop' then
  local count=style=='dot' and 12 or 8
  local size=style=='dot' and .135 or .24
  for i=1,count do
   local t=angle+2*math.pi*i/count
   local x,y=cx+r*(.95-size)*math.sin(t),cy-r*(.95-size)*math.cos(t)
   disc(x,y-.45,r*size,{69,69,68});disc(x,y,r*size,black)
  end
 else
  rim(style=='knurl' and 36 or 24,.71,.94)
 end
 local radius=style=='dot' and .71 or style=='knurl' and .65 or .8
 for i=0,7 do
  local shade=(style=='knurl' and 32 or 16)+i*4
  disc(cx-i*r*.023,cy-i*r*.029,r*radius*(1-i*.09),{shade,shade+1,shade+2})
 end
 if style=='dot' then
  disc(cx,cy,r*.55,{14,15,16});disc(cx,cy,r*.49,{40,40,40})
  disc(cx+u*r*.65,cy+v*r*.65,math.max(1.2,r*.092),grey)
  return
 end
 if style=='wing' or style=='tube' then
  local width=style=='wing' and .24 or .14
  for j=-5,5 do
   local shade=18+(5-j)*3
   stroke(-.75,.85,j*width/5,{shade,shade+1,shade+3})
  end
  stroke(-.74,.83,-width,{93,94,98})
  stroke(-.74,.83,width,black)
 end
 local start=style=='knurl' and .63 or style=='wing' and .36 or .08
 for i=-1,1 do stroke(start,.92,i*.035,grey)end
end
-- Large Effect caps. Slots 764 and 765 follow the Custom meter caches.
local function rotor(alpha)
 local slot=alpha and 764 or 765
 local R=96
 if gfx.getimgdim(slot)==2*R then return slot end
 local dest,mode,a=gfx.dest,gfx.mode,gfx.a
 gfx.setimgdim(slot,-1,-1)
 gfx.setimgdim(slot,2*R,2*R)
 gfx.dest=slot;gfx.mode=0;gfx.a=1
 local sin,cos,sqrt,atan,abs=math.sin,math.cos,math.sqrt,math.atan,math.abs
 local function sample(a,b)
  local d=sqrt(a*a+b*b)
  local t=atan(a,-b)
  local l=cos(t+.62)
  local h=cos(t*2+1.18)
  if d>.96 then return 17,16,15 end
  if d>.91 then
   local c=27+14*l
   return c,c+2,c+4
  end
  if alpha then
   if d>.82 then
    local c=134+56*h+30*l+26*cos(69*t)+18*cos(90*d)
    return c-8,c,c+6
   end
   if d>.785 then return 9,23,46 end
   local s=.68+.18*h+.15*l*d+.09*cos(4*t-1)*d+.08*(1-d)+.025*cos(2.7*R*d)
   if d>.72 then s=.68+.46*l end
   return 23*s,94*s,188*s+13
  end
  local contour=.838+.066*cos(10*t)
  local k=d/contour
  if k>1 then
   local c=26+11*l
   return c,c+4,c+6
  end
  if b<-.12 and abs(a)<.054 then return 240,235,213 end
  local s=.76-.21*b-.11*a
  if k>.90 then s=.56+.37*l+.26*sin(10*t)*sin(t+.62)
  elseif k>.84 then s=1.03+.37*l
  elseif d<.566 then s=.94-.19*b-.12*a
  elseif d<.60 then s=.66-.25*l end
  return 48*s,120*s,151*s
 end
 for j=0,2*R-1 do
  for i=0,2*R-1 do
   local u,v=(i+.5-R)/R,(j+.5-R)/R
   if u*u+v*v<.965 then
    local red,green,blue=sample(u,v)
    gfx.set(red/255,green/255,blue/255,1)
    gfx.rect(i,j,1,1,1)
   end
  end
 end
 gfx.dest,gfx.mode,gfx.a=dest,mode,a
 return slot
end
local function machined(alpha,cx,cy,r,angle,disc,coords)
 local slot=rotor(alpha)
 disc(cx,cy+1,r*.97,{19,17,16})
 local x,y,radius=coords(cx,cy,r)
 gfx.blit(slot,1,alpha and 0 or angle,0,0,192,192,x-radius,y-radius,2*radius,2*radius)
 if alpha then
  local u,v=math.sin(angle)*radius,-math.cos(angle)*radius
  local function edge(d,w)return x+u*d-v*w,y+v*d+u*w end
  local a,b=edge(.32,-.048)
  local c,d=edge(.32,.048)
  local e,f=edge(.78,.048)
  gfx.set(.94,.96,.94,1)
  gfx.triangle(a,b,c,d,e,f,edge(.78,-.048))
 end
end
local function cap(name,n,cx,cy,r,f,disc,line,pointer,coords)
 local blue=name=='33609 / C' or name=='Alpha'
 local tg=name=='TG12413'
 local col=blue and (name=='Alpha' and {26,77,174} or {4,133,171}) or
  tg and (n<=2 and {206,21,16} or {73,101,118}) or {24,25,26}
 for j=0,16 do
  local a=(j/16-.5)*4.76
  local u,v=math.sin(a),-math.cos(a)
  local outer=r+(j%4==0 and 4 or 3)
  if coords and blue then
   disc(cx+u*(r+2.6),cy+v*(r+2.6),j%4==0 and 1.35 or .77,grey)
  else line(cx+u*(r+1),cy+v*(r+1),cx+u*outer,cy+v*outer,grey)end
 end
 if coords and blue then return machined(name=='Alpha',cx,cy,r,(f-.5)*4.76,disc,coords)end
 if hardware[name] then return hardwareCap(hardware[name],cx,cy,r,(f-.5)*4.76,disc,line)end
 disc(cx,cy+1,r+.6,black)
 disc(cx,cy,r,blue and {189,196,202} or {76,77,78})
 disc(cx,cy,r-1,black)
 if name=='Alpha' then disc(cx,cy,r-1.5,{182,185,189})end
 for j=0,7 do
  local add=j*j*.83
  disc(cx-j*.24,cy-j*.42,(r-(name=='Alpha' and 3 or 2))*(1-.086*j),
   {col[1]+add,col[2]+add,col[3]+add})
 end
 local a=(f-.5)*4.76
 local u,v=math.sin(a),-math.cos(a)
 if tg then
  for j=-3,3 do
   line(cx-u*r*.77+v*j,cy-v*r*.77-u*j,cx+u*r+v*j,cy+v*r-u*j,col)
  end
 end
 pointer(cx,cy,r,a,tg and grey or yellow)
end
function M.paint(t,c,get,set,rect,grad,line,text,button,hit,skin,disc,pointer,coords)
 local large=c.bank=='effect'
 local name=c.name
 local page=M.page(t,c)
 local function val(n)return get(c,n)end
 local function index(n)return math.floor(val(n)+.5)end
 local meterMode=name=='CL 1B' and index(7) or 1
 scale(name,meterMode,page,rect,grad,line,text,disc)
 local function btn(x,y,w,h,n,label,target)
  local selected=n==0 and page or index(n)
  local on=selected==(target or 1)
  button(c.id..'_'..n..'_'..label,label,x,102+y,w,h,on,function()
   if n==0 then
    pages[t]=pages[t] or {};pages[t][c.id]=target
   else set(c,n,target or (1-selected))end
  end,label,n==0)
 end
 local function tabs(y,n,labels,x,w)
  local pitch=((w or 156)+2)/#labels
  for i,label in ipairs(labels)do btn((x or 4)+(i-1)*pitch,y,pitch-2,large and 26 or 18,n,label,n==0 and i or i-1)end
 end
 local function toggles(y,list)
  local w=158/#list
  for i,item in ipairs(list)do btn(4+(i-1)*w,y,w-2,large and 26 or 18,item[1],item[2],item[3])end
 end
 local function row(y,h,list,x,width)
  local w=(width or 158)/#list
  local cy=102+y+h*.5
  for i,item in ipairs(list)do
   local n,label,unit=item[1],item[2],item[3] or ' dB'
   local p=c.params[n]
   local cx=(x or 3)+(i-.5)*w
   local v=val(n)
   local steps=math.floor((p.hi-p.lo)/p.step+.5)
   local log=p.lo>0 and p.hi/p.lo>=10 and steps>32
   local fixed=name=='CL 1B' and index(6)==0 and (n==4 or n==5)
   if fixed then v=n==4 and 1 or 50 end
   local f=log and math.log(math.max(v,p.lo)/p.lo)/math.log(p.hi/p.lo) or (v-p.lo)/(p.hi-p.lo)
   local radius=large and math.min((h-48)*.5,w*.5-6,53) or math.min((h-31)*.5,w*.5-6,24)
   local x4=name=='SMC 2BM' and n==1 and index(3)==1
   local mode=c.timings and index(6)+1
   local function format(a)
    if name=='CL 1B' and n==1 and a<=-60 then return 'Off'end
    if x4 then a=a*4 end
    if c.timings and (n==4 or n==5) then a=c.timings[n-3][mode][math.floor(a+.5)+1];unit=' ms' end
    local opt=p.options[math.floor(a-p.lo+.5)+1]
    if opt then return opt end
    if name=='1973' and label=='Thresh' and a>=20 then return 'Off'end
    if unit==' Hz' and a>=1000 then return ('%.3g kHz'):format(a/1000)end
    if unit==' ms' and a>=1000 then return ('%.3g s'):format(a/1000)end
    return ('%.4g'):format(a)..unit
   end
   local shown=format(v)
   text(label,cx,102+y+(large and 10 or 6),w-2,large and 13 or 11,grey,true)
   cap(name,n,cx,cy,radius,math.min(1,math.max(0,f)),disc,line,pointer,large and coords)
   text(shown,cx,102+y+h-(large and 10 or 6),w-2,large and 13 or 11,fixed and {132,135,137} or grey,true)
   if not fixed then
    local stops
    if steps<=32 then
     stops={}
     for j=0,steps do stops[j+1]=format(p.lo+j*p.step)end
    end
    local key='custom_comp_'..(n-1)
    local parse=skin.parser(c,n,label,format,v,stops)
    if x4 then
     local parseHz=skin.parser(c,n,label,format,-1,nil)
     parse=function(input)
      local v=parseHz(input)
      if v then return v/4 end
     end
    end
    local function write(a)set(c,n,a)end
    hit({key=key,kind='knob',label=label,value=v,lo=p.lo,hi=p.hi,default=p.default,
      log=log,dragSteps=stops and steps,tooltip=true,help=name..' • '..label..' • '..shown,
      eqReset=true,set=write,shown=shown,parse=parse},cx-w/2+1,102+y,w-2,h-13)
    hit({key=key..'Value',kind='value',label=label,value=v,shown=shown,parse=parse,
      lo=p.lo,hi=p.hi,set=write},cx-w/2+1,102+y+h-13,w-2,13)
   end
  end
 end
 local th={1,'Thresh',' dBu'}
 local makeup={3,'Gain'}
 local attack={4,'Attack',' ms'}
 local release={5,'Release',' ms'}
 if large then
  if name=='33609 / C' then
   tabs(76,0,{'Comp','Limiter'})
   if page==2 then
    row(115,144,{{6,'Limit',' dBu'}});row(261,143,{{7,'Recovery'}})
    text('Attack',82,523,150,13,grey,true);tabs(437,8,{'Fast','Slow'})
   else
    row(111,137,{th});row(251,118,{{2,'Ratio'},makeup});row(369,105,{{4,'Recovery'}},4,75)
    text('Attack',121,492,78,13,grey,true);tabs(401,5,{'Fast','Slow'},81,79)
   end
   toggles(479,{{9,'Comp In'},{10,'Limit In'}})
  elseif name=='670' then
   tabs(108,4,{'Left / Right','Mid / Side'})
   row(145,145,{{1,'Input Atten'}});row(298,145,{{2,'Threshold',''}})
   text('Time Constant',82,563,140,13,grey,true);tabs(479,3,{'1','2','3','4','5','6'})
  elseif name=='Vari-Mu' then
   tabs(78,6,{'Compress','Limit'})
   row(110,141,{{2,'Thresh',' dBu'}});row(252,110,{{1,'Input'},{3,'Output'}});row(364,110,{attack,{5,'Recovery'}})
   toggles(479,{{7,'SC Filter'}})
  elseif name=='CL 1B' then
   for j,label in ipairs({'In','GR','Out'})do btn(117,24+(j-1)*17.5,43,16,7,label,j-1)end
   row(83,150,{{3,'Thresh',' dBu'}});row(239,115,{{1,'Gain'},{2,'Ratio',':1'}});row(359,115,{attack,release})
   tabs(479,6,{'Fixed','Manual','Fix / Man'})
  elseif name=='TG12413' then
   btn(109,24,51,19,8,'THD');btn(109,45,51,18,7,'Low',0);btn(109,65,51,19,7,'High',1)
   row(91,120,{{1,'Input'},{2,'Output'}});row(216,128,{{3,'SC HPF'}});row(351,120,{attack,release})
   tabs(479,6,{'Comp 1','Comp 2','Limit'})
  elseif name=='Alpha' then
   btn(4,29,47,41,8,'M/S');btn(113,29,47,18,9,'Warm');btn(113,52,47,18,10,'Feed Fwd')
   tabs(81,0,{'Dynamics','Filter'})
   if page==2 then
    row(115,114,{{11,'Niveau'},{12,'Pivot',' Hz'}});row(245,114,{{13,'SC Freq',' Hz'},{16,'Soft Clip',' dBu'}})
    text('Sidechain Filter',82,492,150,13,grey,true);tabs(410,14,{'Off','HP','LP'})
    toggles(479,{{17,'EQ In'},{18,'Clip'}})
   else
    row(113,134,{th});row(251,110,{{2,'Ratio',':1'},makeup});row(364,110,{attack,release})
    toggles(479,{{6,'Auto Attack'},{7,'Auto Release'}})
   end
  elseif name=='Shadow' then
   tabs(79,0,{'Optical','Discrete'})
   if page==2 then
    row(111,125,{{3,'Thresh',' dBu'}});row(237,104,{{4,'Ratio'},{5,'Gain'}});row(341,101,{{6,'Attack'},{7,'Recover'}})
   else
    row(115,153,{th});row(276,153,{{2,'Gain'}})
   end
   toggles(445,{{8,'Opt In'},{9,'Disc In'},{10,'SC HPF'}});tabs(479,11,{'Nickel','Iron','Steel'})
  else
   tabs(75,0,{'Low','Mid','High','Main'})
   if page==4 then
    row(132,125,{{1,'Lo Split',' Hz'},{2,'Hi Split',' Hz'}})
    local smc=name=='SMC 2BM'
    row(296,145,smc and {{4,'Output'},{5,'Balance'}} or {{4,'Output'}})
    toggles(479,smc and {{3,'Range ×4'}} or {{3,'Big'},{6,'Air'}})
   elseif name=='SMC 2BM' then
    local n=6+(page-1)*7
    row(109,140,{{n,'Thresh'}})
    row(251,110,{{n+1,'Ratio'},{n+2,'Gain'}})
    row(364,110,{{n+3,'Attack'},{n+4,'Release'}})
    toggles(479,{{n+6,'Solo'},{n+5,'Band In'}})
   else
    local n=7+(page-1)*5
    row(113,150,{{n,'Thresh'}})
    row(270,93,{{n+1,'Gain'}})
    row(365,108,{{n+2,'Attack'},{n+3,'Release'}})
    tabs(479,n+4,{'On','Mute','Bypass'},4,page==2 and 156 or 112)
    if page~=2 then btn(118,479,42,26,page==1 and 3 or 6,page==1 and 'Big' or 'Air')end
   end
  end
  return
 end
 if name=='33609 / C' then
  tabs(70,0,{'Comp','Limiter'})
  if page==1 then
   row(90,61,{th,{2,'Ratio'},makeup})
   row(152,60,{{4,'Recovery'}},4,74)
   text('Attack',120,264,78,11,grey,true)
   tabs(174,5,{'Fast','Slow'},79,81)
  else
   row(90,75,{{6,'Limit',' dBu'},{7,'Recovery'}})
   tabs(179,8,{'Fast','Slow'})
  end
  toggles(213,{{9,'Comp In'},{10,'Limit In'}})
 elseif name=='670' then
  tabs(99,4,{'Left / Right','Mid / Side'})
  row(119,77,{{1,'Input Atten'},{2,'Threshold',''}})
  text('TIME CONSTANT',82,305,140,10,grey,true)
  tabs(213,3,{'1','2','3','4','5','6'})
 elseif name=='Vari-Mu' then
  tabs(74,6,{'Compress','Limit'})
  row(94,58,{{1,'Input'},{2,'Thresh',' dBu'},{3,'Output'}})
  row(153,58,{attack,{5,'Recovery'}})
  toggles(213,{{7,'SC Filter'}})
 elseif name=='CL 1B' then
  for j,label in ipairs({'In','GR','Out'})do btn(117,24+(j-1)*17.5,43,16,7,label,j-1)end
  row(77,66,{{1,'Gain'},{2,'Ratio',':1'},{3,'Thresh',' dBu'}})
  row(144,66,{attack,release})
  tabs(213,6,{'Fixed','Manual','Fix / Man'})
 elseif name=='TG12413' then
  btn(109,24,51,19,8,'THD');btn(109,45,51,18,7,'Low',0);btn(109,65,51,19,7,'High',1)
  row(86,61,{{1,'Input'},{2,'Output'},{3,'SC HPF'}})
  row(149,61,{attack,release})
  tabs(213,6,{'Comp 1','Comp 2','Limit'})
 elseif name=='Alpha' then
  btn(4,29,47,41,8,'M/S');btn(113,29,47,18,9,'Warm');btn(113,52,47,18,10,'Feed Fwd')
  tabs(81,0,{'Dynamics','Filter & Mix'})
  if page==1 then
   row(100,55,{th,{2,'Ratio',':1'},makeup})
   row(156,55,{attack,release})
   toggles(213,{{6,'Auto Attack'},{7,'Auto Release'}})
  else
   row(100,55,{{11,'Niveau'},{12,'Pivot',' Hz'},{13,'SC Freq',' Hz'}})
   row(156,55,{{15,'Mix','%'},{16,'Soft Clip',' dBu'}})
   btn(4,213,44,18,17,'EQ In')
   tabs(213,14,{'Off','HP','LP'},50,74)
   btn(126,213,34,18,18,'Clip')
  end
 elseif name=='Shadow' then
  tabs(79,0,{'Optical','Discrete'})
  if page==1 then
   row(101,83,{th,{2,'Gain'}})
   toggles(190,{{8,'Opt In'},{9,'Disc In'},{10,'SC HPF'}})
  else
   row(99,55,{{3,'Thresh',' dBu'},{4,'Ratio'},{5,'Gain'}})
   row(155,56,{{6,'Attack'},{7,'Recover'}})
  end
  tabs(213,11,{'Nickel','Iron','Steel'})
 else
  local smc=name=='SMC 2BM'
  tabs(70,0,{'Low','Mid','High','Main'})
  if page==4 then
   row(91,60,{{1,'Lo Split',' Hz'},{2,'Hi Split',' Hz'}})
   row(152,60,{{4,'Output'},smc and {5,'Balance'} or {5,'Mix','%'}})
   toggles(213,smc and {{3,'Range ×4'}} or {{3,'Big'},{6,'Air'}})
  elseif smc then
   local n=6+(page-1)*7
   row(90,61,{{n,'Thresh'},{n+1,'Ratio'},{n+2,'Gain'}})
   row(152,60,{{n+3,'Attack'},{n+4,'Release'}})
   toggles(213,{{n+6,'Solo'},{n+5,'Band In'}})
  else
   local n=7+(page-1)*5
   row(90,60,{{n,'Thresh'},{n+1,'Gain'}})
   row(151,60,{{n+2,'Attack'},{n+3,'Release'}})
   tabs(213,n+4,{'On','Mute','Bypass'},4,page==2 and 156 or 112)
   if page~=2 then btn(118,213,42,18,page==1 and 3 or 6,page==1 and 'Big' or 'Air')end
  end
 end
end
return M
