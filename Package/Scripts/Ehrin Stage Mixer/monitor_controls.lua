return function(A)
local setfont=A.setfont or gfx.setfont
local R=A.R
local icon=dofile(debug.getinfo(1,'S').source:sub(2):match('^(.*[/\\])')..'monitor_icon.lua')
local M={}
local labels={'Off','On','Auto'}
function M.state(t)return math.floor(R.GetMediaTrackInfo_Value(t,'I_RECMON'))end
function M.set(t,v)
 R.SetTrackUIInputMonitor(t,math.max(0,math.min(2,math.floor(v+.5))),3)
 R.TrackList_AdjustWindows(false)
end
function M.hit(t,x,y,w,h,rotary)
 local v=M.state(t)
 local item={key=R.GetTrackGUID(t)..'monitor',label='Monitor: '..labels[v+1],tooltip=true}
 if rotary then
  item.kind='knob';item.value=v;item.lo=0;item.hi=2;item.default=0;item.dragSteps=2
  item.set=function(n)M.set(t,n)end
 else item.kind='button';item.click=function()M.set(t,(M.state(t)+1)%3)end end
 A.hit(item,x,y,w,h)
end
function M.key(label,x,y,w,h,z,state,record,isa,defeat)
 local top=state==2 and {181,235,180} or state==1 and {255,231,188} or {184,186,181}
 local bottom=state==2 and {65,161,82} or state==1 and {232,163,84} or {147,151,143}
 if isa then
  if defeat then top={244,100,85};bottom=top
  elseif state==0 then top={235,235,226};bottom={185,186,180}
  elseif state==1 then top={244,217,144};bottom=top end
 end
 gfx.set(.06,.07,.08,1);gfx.rect(x-z,y-z,w+2*z,h+2*z,1)
 for row=0,math.max(1,math.ceil(h))-1 do
  local f=row/math.max(1,h-1)
  gfx.set((top[1]+(bottom[1]-top[1])*f)/255,(top[2]+(bottom[2]-top[2])*f)/255,(top[3]+(bottom[3]-top[3])*f)/255,1)
  gfx.rect(x,y+row,w,1,1)
 end
 if record then
  gfx.set(state>0 and 1 or .72,.06,.04,1);gfx.circle(x+w/2,y+h/2,math.min(w,h)*.23,1,1)
 elseif label=='Monitor' then
  icon(x+w/2,y+h/2,math.min(w,h)*.88)
 elseif isa and (label=='Solo' or label=='Cut' or label=='Comp' or label=='Auto') then
  local size=(label=='Solo' or label=='Cut') and 11 or 9
  setfont(1,'Segoe UI',math.max(7,math.floor(size*z+.5)),98)
  gfx.set(.16,.15,.13,1);gfx.x=x+(w-gfx.measurestr(label))/2;gfx.y=y+(h-size*z)/2;gfx.drawstr(label)
 else A.text(label,x,y+(h-10*z)/2,w,10*z,{23,28,30})end
end
function M.button(t,x,y,w,h,z,isa)
 M.key('Monitor',x,y,w,h,z,M.state(t),false,isa);M.hit(t,x,y,w,h)
end
function M.slider(t,x,y,z)
 local v=M.state(t)
 icon(x+4*z,y-8*z,12*z,{220,215,199})
 -- Top-down metal flange around a recessed black travel slot.
 gfx.set(.055,.06,.055,1);gfx.rect(x-z,y-z,10*z,38*z,1)
 gfx.set(.27,.28,.25,1);gfx.line(x-z,y-z,x+9*z,y-z);gfx.line(x-z,y-z,x-z,y+37*z)
 gfx.set(.015,.018,.015,1);gfx.line(x+9*z,y,x+9*z,y+37*z);gfx.line(x,y+37*z,x+9*z,y+37*z)
 gfx.set(.012,.014,.012,1);gfx.rect(x,y,8*z,36*z,1)
 gfx.set(.10,.105,.095,1);gfx.line(x+z,y+z,x+z,y+35*z)
 gfx.set(.18,.19,.17,1);gfx.line(x+7*z,y+z,x+7*z,y+35*z)
 for i=0,2 do
  local yy=y+i*12*z
  setfont(1,'Arial',math.max(5,math.floor(5*z+.5)))
  gfx.set(.86,.84,.78,1);gfx.x=x+11*z;gfx.y=yy+2*z;gfx.drawstr(labels[i+1])
  A.hit({key=R.GetTrackGUID(t)..'monitor'..i,kind='button',label='Monitor: '..labels[i+1],tooltip=true,
   click=function()M.set(t,i)end},x,yy,13*z,12*z)
 end
 -- Raised molded slider cap: cast shadow, beveled sides and four grip ribs.
 local left,top=x-z,y+(1+v*12)*z
 gfx.set(0,0,0,.65);gfx.rect(left+1.2*z,top+1.5*z,10.5*z,10*z,1)
 gfx.set(.025,.028,.026,1);gfx.rect(left,top,10*z,10*z,1)
 gfx.set(.115,.12,.11,1);gfx.rect(left+.7*z,top+.6*z,8.6*z,8.2*z,1)
 gfx.set(.23,.24,.22,1);gfx.line(left+.5*z,top+.4*z,left+8.8*z,top+.4*z)
 gfx.set(.15,.16,.145,1);gfx.line(left+.4*z,top+.5*z,left+.4*z,top+8.6*z)
 gfx.set(.012,.015,.012,1);gfx.rect(left+8.9*z,top+z,1.1*z,9*z,1);gfx.rect(left+z,top+8.8*z,9*z,1.2*z,1)
 for rib=0,3 do
  local ry=top+(1.1+rib*1.9)*z
  gfx.set(.045,.05,.045,1);gfx.rect(left+1.1*z,ry+.9*z,7.5*z,.9*z,1)
  gfx.set(.24,.25,.23,1);gfx.line(left+1.1*z,ry,left+8.4*z,ry)
  gfx.set(.15,.16,.145,1);gfx.line(left+1.1*z,ry+.55*z,left+8.4*z,ry+.55*z)
 end
end
return M
end
