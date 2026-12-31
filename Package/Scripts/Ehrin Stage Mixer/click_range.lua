-- Vertical piano. One equal travel step per semitone, with black keys
-- centered over the join between their neighboring white keys.
local names={'C','C#','D','D#','E','F','F#','G','G#','A','A#','B'}
local function note(n)return names[n%12+1]..(n//12-1)end
local function parse(s)
 local key,acc,oct=s:lower():match('^([a-g])([#b]?)(%-?%d+)$')
 if not key then return end
 local n=(tonumber(oct)+1)*12+({c=0,d=2,e=4,f=5,g=7,a=9,b=11})[key]+(acc=='#' and 1 or acc=='b' and -1 or 0)
 if n>=0 and n<=127 then return n end
end
local function sharp(n)return #names[n%12+1]==2 end
local dark,black={12,18,25},{26,30,36}
local divider={117,127,136}
local teal,deep,ink={120,184,182},{38,82,82},{184,188,188}
return function(rect,text,hit,set,first,last,cx,top,height,scale,narrow)
 local unit=narrow and scale or 1
 local px=narrow and 1 or 1/scale
 local width=(narrow and 26 or 66)*unit
 local left,right=cx-width/2,cx+width/2
 local step=height/128
 local function pos(n)return top+(127.5-n)*step end
 local function active(n)return n>=first and n<=last end
 rect(left-px,top-px,width+2*px,height+2*px,dark)
 for n=0,127 do
  if not sharp(n)then
   local y=n==127 and top or pos(n+(sharp(n+1) and 1 or .5))
   local bottom=n==0 and top+height or pos(n-(sharp(n-1) and 1 or .5))
   rect(left,y,width,bottom-y,active(n)and teal or ink)
   if n~=127 then rect(left,y,width,px,active(n)and deep or divider)end
  end
 end
 for n=1,126 do
  if sharp(n)then
   local h=math.max(2*px,step*1.15)
   rect(left,pos(n)-h/2,width*.61,h,active(n)and deep or black)
   if active(n)then rect(left,pos(n)-h/2,width*.57,px,teal)end
  end
 end
 local function handle(index,n,label,side)
  local y=pos(n)
  local edge=side<0 and left or right
  local w=(narrow and 12 or 39)*unit
  local h=(narrow and 15 or 23)*unit
  local x=side<0 and edge-w or edge
  local shown=note(n)
  local function target(key,a,b,ww,hh)
   hit({key='click'..index..key,kind=key=='Name' and 'value' or 'fader',label='Note '..label,shown=shown,parse=parse,
    value=n,lo=0,hi=127,default=index==4 and 12 or 19,travel=127*step*(narrow and 1 or scale),
    tooltip=true,help='Note '..label..' · '..shown..(key=='Name' and ' · Double-Click To Edit' or ' · Shift For Fine Adjustment'),
    set=function(v)set(index,v)end},a,b,ww,hh)
  end
  rect(x,y-h/2,w,h,dark)
  rect(x+px,y-h/2+px,w-2*px,h-2*px,teal)
  if narrow then
   for i=-1,1 do rect(x+3*unit,y+i*3*unit,w-6*unit,px,dark)end
  else text(shown,x+w/2,y,w-4,14,dark,true)end
  for i=0,4 do
   rect(edge+(side<0 and i or -i-1)*px,y-(4-i)*px,px,(9-2*i)*px,teal)
  end
  local reach=(narrow and 9 or 10)*unit
  target('Handle',side<0 and x or edge-reach,y-h*.65,w+reach,h*1.3)
  local cy=side>0 and top-17*unit or top+height+17*unit
  local cap=narrow and 52*unit or 130
  text((narrow and label or 'Note '..label)..'  '..shown,cx,cy,cap,(narrow and 11 or 15)*unit,ink,true)
  target('Name',cx-cap/2,cy-10*unit,cap,20*unit)
 end
 handle(5,last,'End',1)
 handle(4,first,'Start',-1)
end
