-- Compact controls and post-cache metering for the Custom studio modules.
local M={}
local ink,dim,grid,black={213,215,217},{141,145,150},{57,58,60},{23,25,28}
local pink,ice,cyan,gold,blue={224,124,189},{181,196,219},{67,201,221},{255,219,58},{94,161,212}
local function clamp(x)return math.max(0,math.min(1,x))end
local function val(x)return (('%.1f'):format(x):gsub('%.0$',''))end
function M.format(d,n,v)
 if d.name=='Stereo Width' then return val(v)..'%' end
 if d.name=='True Peak Limit' then return val(v)..({' dB',' dBTP',' LUFS'})[n]end
 if d.name=='5-Band Comp' then return val(v)..({' dB',':1',' ms',' ms',' dB'})[(n-5)%7+1]end
 return val(v)..' dB'
end
function M.paint(c,get,set,knob,button,hit,open,large)
 local function graph(key,caption,x,y,w,h)
  hit({key=key,kind='button',label=caption,navigation=true,tooltip=true,help=caption,click=open},x,y,w,h)
 end
 if c.name=='5-Band Comp' then
  local band=math.max(1,math.min(5,math.floor(get(c,51)+.5)))
  local n=5+(band-1)*7
  graph('bandGraph','Open 5-Band Comp',6,127,152,large and 137 or 42)
  for i=1,5 do
   button('bandSelect'..i,'Band '..i,8+(i-1)*30,large and 274 or 171,28,large and 28 or 19,
    band==i,function()set(c,51,i)end,tostring(i),true)
  end
  local r=large and 25 or 12.8
  knob(c,n,'Threshold',42,large and 371 or 220,r,76)
  knob(c,n+1,'Ratio',122,large and 371 or 220,r,76)
  knob(c,n+2,'Attack',42,large and 485 or 279,r,76)
  knob(c,n+3,'Release',122,large and 485 or 279,r,76)
  for i,label in ipairs({'Solo','Bypass'})do
   local k=n+7-i
   local on=get(c,k)>.5
   button('band'..label,label,4+(i-1)*79,large and 566 or 312,77,large and 34 or 21,on,
    function()set(c,k,on and 0 or 1)end,label)
  end
 else
  graph('limitGraph','Open True Peak Limit',6,127,152,large and 137 or 47)
  knob(c,1,'Threshold',42,large and 380 or 237,large and 26 or 19,76)
  knob(c,2,'Ceiling',122,large and 380 or 237,large and 26 or 19,76)
  knob(c,3,'Target',42,large and 523 or 305,large and 25 or 12,76)
  button('limitReset','Reset Meters',87,large and 506 or 293,68,large and 34 or 24,false,
   function()set(c,4,get(c,4)>.5 and 0 or 1)end,'Reset')
 end
end
local function meter(rect,x,y,w,h,f,count,col)
 local step=w/count
 for j=0,count-1 do rect(x+j*step,y,step-.8,h,j<math.floor(f*count+.5) and col or grid)end
end
local scopes=setmetatable({},{__mode='k'})
function M.filters(t,d,read,live,rect,line,disc,text)
 if d.name=='Stereo Width' then
  rect(107,28,51,49,black)
  for i=-1,1,2 do line(132.5-i*22,31,132.5+i*22,74,grid)end
  local a=scopes[t]
  if not a then a={pos=0};scopes[t]=a end
  if live then
   for i=0,11 do
    a[a.pos+1]=read('filters',3+2*i);a[a.pos+2]=read('filters',4+2*i)
    a.pos=(a.pos+2)%216
   end
   for j=1,#a,2 do
    local u,v=a[j]*41,a[j+1]*41
    if math.abs(u)<24 and math.abs(v)<23 then disc(132.5+u,52.5-v,.65,cyan)end
   end
  else scopes[t]=nil end
  local v=live and read('filters',2) or 0
  line(108,84,157,84,dim);line(132,84,132+24*v,84,cyan);disc(132+24*v,84,2,ink)
  text(('%+.2f'):format(v),132,93,49,10,ink,true)
 end
end
function M.dynamics(d,read,live,large,rect,line,disc,text)
 local function param(n)return read('comp',n-1)end
 local h=large and 137 or 42
 rect(6,127,152,h,black)
 if d.name=='5-Band Comp' then
  local band=math.floor(param(51)+.5)
  for i=0,4 do
   local x=9+30*i
   local level=live and clamp(1+param(40+i)/60) or 0
   local gr=live and clamp(param(45+i)/18) or 0
   local height=h-7
   local y=130+height*clamp(-param(5+i*7)/60)
   rect(x,130,26,height,grid)
   if level>0 then rect(x+3,130+height*(1-level),14,height*level,blue)end
   if gr>0 then rect(x+19,130,4,height*gr,gold)end
   line(x,y,x+26,y,i+1==band and pink or ink)
   if large then text(tostring(i+1),x+13,244,22,12,ink,true)end
  end
 else
  for i,label in ipairs({'LUFS-I','LUFS-S','dBTP'})do
   local x=32+50*(i-1)
   local v=live and param(i+4) or -100
   text(label,x,large and 161 or 139,48,11,dim,true)
   text(v<=-99 and '—' or ('%.1f'):format(v),x,large and 218 or 158,48,16,ice,true)
  end
  local y=large and 285 or 187
  local gr=live and param(8) or 0
  text('GR',18,y,26,11,ink,true);meter(rect,32,y-3,83,7,clamp(gr/12),22,gold)
  text(val(gr)..' dB',138,y,41,11,ink)
  line(8,large and 454 or 275,156,large and 454 or 275,grid)
 end
end
return M
