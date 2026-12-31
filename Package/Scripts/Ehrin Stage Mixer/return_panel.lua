-- Custom Effect panels. Geometry is in the 164 x 517 return area.
local P={}
local ink,lit,muted={194,197,200},{255,219,58},{135,140,143}
local coral,gold,blue,lime={255,112,118},{255,199,75},{131,158,255},{177,211,108}
local function clamp(v)return math.max(0,math.min(1,v))end
local function number(v)return ('%.2f'):format(v):gsub('0+$',''):gsub('%.$','')end
function P.format(d,n,v)
 local unit=d.units[n]
 if unit=='pan' then return math.abs(v)<.5 and 'C' or ('%.0f'):format(math.abs(v))..(v<0 and ' L' or ' R')end
 if unit=='Hz' and v>=1000 then return number(v/1000)..' kHz'end
 if unit=='s' or unit=='rate' then return ('%.2f'):format(v)..(unit=='s' and ' s' or ' Hz')end
 if d.name=='DrumVerb' and n==1 and v<=-79.99 then return 'Off'end
 return number(v)..(unit=='%' and '%' or ' '..unit)
end
local function heldB(v)return clamp((v+80)/80)end
local voices=setmetatable({},{__mode='k'})
function P.voice(t)return voices[t] or 1 end
function P.tempo(R)
 local bpm=R.TimeMap_GetDividedBpmAtTime and R.TimeMap_GetDividedBpmAtTime(
   (R.GetPlayStateEx(0)&5)~=0 and R.GetPlayPosition() or R.GetCursorPosition())
 return math.max(30,math.min(300,bpm or 120))
end
function P.paint(t,R,d,get,set,knob,button,text,line,rect,disc,hit)
 local function dial(n,label,x,y,r)knob(d,n,label,x,y+102,r,x==82 and 130 or 76)end
 local function bar(y)line(8,y+102,156,y+102,{89,83,80})end
 local function key(k,label,x,y,w,h,on,action,nav)
  button(k,label,x,y+102,w,h,on,action,label,nav)
 end
 if d.name=='DrumVerb' then
  hit({key='drumThreshold',kind='pad',label='Input Threshold',move=function(x,y)
   set(d,1,-80*clamp(y))
  end},10,136,144,54)
  dial(1,'Input Threshold',82,164,36)
  bar(238)
  dial(2,'Decay',42,307,26);dial(3,'Pre-Delay',122,307,26)
  dial(4,'Damping',42,441,26);dial(5,'Diffusion',122,441,26)
 elseif d.name=='Dark Reverb' then
  local span=get(d,1); local lead=get(d,2)*.45
  for j=0,136 do
   local u=math.max(0,j-lead)/136
   local a=31*math.min(1,u*14)*math.exp(-2.8*u/span)*(.31+.69*math.abs(math.sin(j*1.79)*math.cos(j*2.3)))
   line(14+j,165-a,14+j,165+a,lime)
  end
  dial(1,'Decay',82,173,43);bar(253)
  dial(2,'Pre-Delay',42,321,26);dial(3,'Damping',122,321,26)
  dial(4,'Diffusion',82,447,30)
 elseif d.name=='Duck Delay' then
  local sync=get(d,1)>.5
  key('duckSync','Sync',7,94,73,24,sync,function()set(d,1,sync and 0 or 1)end)
  local notes={'1/16','1/8','1/8 Dotted','1/4','1/4 Dotted','1/2','1/2 Dotted'}
  local n=math.floor(get(d,3)+.5)+1
  key('duckNote',notes[n],83,94,74,24,true,function()
   local choices={}
   for i,label in ipairs(notes)do choices[i]=(i==n and '!' or '')..label end
   gfx.x,gfx.y=gfx.mouse_x,gfx.mouse_y
   local choice=gfx.showmenu(table.concat(choices,'|'))
   if choice>0 then set(d,3,choice-1)end
  end)
  local bpm=sync and P.tempo(R) or get(d,2)
  text(number(bpm)..' BPM',82,234,134,12,ink)
  if not sync then
   hit({key='manualTempo',kind='value',label='Manual BPM',lo=30,hi=300,value=bpm,
    set=function(v)set(d,2,v)end},25,222,114,22)
  end
  dial(4,'Feedback',42,199,24);dial(5,'Damping',122,199,24)
  bar(258);dial(6,'Threshold',82,324,30)
  dial(7,'Hold',42,448,24);dial(8,'Release',122,448,24)
 else
  local selected=P.voice(t)
  rect(9,132,146,99,{30,30,32})
  for x=24,140,29 do line(x,138,x,214,{71,72,76})end
  for y=142,208,22 do line(15,y,149,y,{71,72,76})end
  text('L',19,223,12,9);text('Pan',82,223,42,10);text('R',145,223,12,9)
  local function voice(i)
   local n=2+5*(i-1)
   local x=82+get(d,n)*.66
   local y=208-(get(d,n+1)-12)*66/58
   if i==selected then disc(x,y,10,lit);disc(x,y,8.5,{30,30,32})end
   disc(x,y,7.5,get(d,n+4)>.5 and blue or muted)
   text(tostring(i),x,y,13,10,{16,20,30},true)
   hit({key='adtPoint'..i,kind='pad',label='ADT Voice '..i,relative=true,
    select=function()voices[t]=i end,
    move=function(u,v)
     set(d,n,(clamp((x-16+u*18)/132)*2-1)*100)
     set(d,n+1,12+58*clamp((208-y-v*18)/66))
    end},x-9,y-9,18,18)
  end
  for i=1,4 do
   if i~=selected then voice(i)end
   key('adtVoice'..i,tostring(i),8+(i-1)*28,138,26,23,selected==i,function()voices[t]=i end,true)
  end
  voice(selected)
  local n=2+5*(selected-1)
  local on=get(d,n+4)>.5
  key('adtIn','In',121,138,35,23,on,function()set(d,n+4,on and 0 or 1)end)
  dial(n,'Pan',42,222,21);dial(n+1,'Delay',122,222,21)
  dial(n+2,'Motion',42,326,21);dial(n+3,'Level',122,326,21)
  bar(382);dial(1,'Rate',82,446,28)
 end
end

-- Overlay live meters after the static strip cache. Do not invalidate the
-- entire strip at audio-block frequency.
local traces=setmetatable({},{__mode='k'})
function P.live(t,R,d,index,top,line,now)
 local drum=d.name=='DrumVerb'
 if not drum and d.name~='Duck Delay' then return end
 local active=R.TrackFX_GetEnabled(t,index) and not R.TrackFX_GetOffline(t,index)
 local h=traces[t]
 if not h or h.model~=d then h={model=d,at=0,next=0};traces[t]=h end
 if now>=h.next then
  h.at=h.at%137+1;h.next=now+.025
  h[h.at]=active and heldB(R.TrackFX_GetParam(t,index,drum and 5 or 8)) or 0
  if not drum then h[h.at+137]=active and R.TrackFX_GetParam(t,index,9) or 1 end
 end
 local threshold=drum and heldB(R.TrackFX_GetParam(t,index,0))
 local prev
 for j=0,136 do
  local k=(h.at+j)%137+1;local v=h[k] or 0
  if drum then
   line(14+j,top+88,14+j,top+88-54*v,v>=threshold and coral or muted)
  else
   line(14+j,top+58-24*v,14+j,top+58+24*v,muted)
   local y=top+75-36*(h[k+137] or 1)
   if prev then line(13+j,prev,14+j,y,gold)end
   prev=y
  end
 end
 if drum then line(10,top+88-54*threshold,154,top+88-54*threshold,ink)end
end
return P
