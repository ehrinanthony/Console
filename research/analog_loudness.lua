-- One cached cream face is shared by both LUFS meters. Only needles redraw.
local loudnessFaceW,loudnessFaceH=0,0
local loudnessNeedles={}
local function loudness_angle(value)return -1.06+clamp((value+48)/48,0,1)*2.12 end
local function analog_loudness_face(x,y,w,h)
 local ss=2;local iw,ih=math.max(1,math.floor(w*ss)),math.max(1,math.floor(h*ss))
 if iw~=loudnessFaceW or ih~=loudnessFaceH then
  loudnessFaceW,loudnessFaceH=iw,ih
  local dest=gfx.dest;gfx.setimgdim(6,iw,ih);gfx.dest=6
  local z=zoom*ss
  rect(0,0,iw,ih,{14,16,15})
  gradient(z,z,iw-2*z,ih-2*z,{100,101,89},{45,47,42})
  rect(3*z,3*z,iw-6*z,ih-6*z,{103,94,64})
  gradient(5*z,5*z,iw-10*z,ih-10*z,{249,231,172},{207,182,112})
  local cx,cy=iw*.5,ih*1.08;local rx,ry=iw*.44,ih*.69
  local ink={68,60,40};local red={163,47,33}
  local function point(a,r)return cx+math.sin(a)*rx*r,cy-math.cos(a)*ry*r end
  for i=0,95 do
   local a=-1.06+2.12*i/96;local b=-1.06+2.12*(i+1)/96
   local x1,y1=point(a,1);local x2,y2=point(b,1);line(x1,y1,x2,y2,ink)
   if a>=loudness_angle(-9) then
    for r=.91,.98,.012 do local xx,yy=point(a,r);local xx2,yy2=point(b,r);line(xx,yy,xx2,yy2,red)end
   end
  end
  for value=-48,0,3 do
   local a=loudness_angle(value);local major=value%12==0 or value==-18 or value==-6
   local x1,y1=point(a,1.01);local x2,y2=point(a,major and 1.12 or 1.07)
   line(x1,y1,x2,y2,value>=-9 and red or ink)
  end
  for _,value in ipairs({-48,-36,-24,-12,0})do
   local xx,yy=point(loudness_angle(value),1.24)
   xx=clamp(xx,17*z,iw-17*z)
   text(tostring(value),xx-14*z,yy-5*z,28*z,math.max(9,9*zoom)*ss,ink)
  end
  text('LUFS',8*z,ih-25*z,40*z,math.max(9,10*zoom)*ss,ink)
  line(6*z,7*z,iw-7*z,7*z,{255,247,211})
  line(5*z,ih-5*z,iw-5*z,ih-5*z,{69,65,48})
  gfx.dest=dest
 end
 gfx.blit(6,1,0,0,0,iw,ih,x,y,w,h)
end
local function analog_loudness(key,value,x,y,w,h)
 analog_loudness_face(x,y,w,h)
 local now=R.time_precise();local target=clamp(value or -60,-48,0)
 local state=loudnessNeedles[key]
 if not state then state={value=target,time=now};loudnessNeedles[key]=state end
 state.value=state.value+(target-state.value)*(1-math.exp(-math.max(0,now-state.time)/.08));state.time=now
 local a=loudness_angle(state.value)
 local cx,cy=x+w*.5,y+h*1.08
 local tx,ty=cx+math.sin(a)*w*.44*.98,cy-math.cos(a)*h*.69*.98
 -- The pivot lies below the window: clip the needle at its inner bottom edge.
 local bottom=y+h-6*zoom;local fraction=(cy-bottom)/(cy-ty)
 local sx,sy=cx+(tx-cx)*fraction,bottom
 line(sx+zoom,sy,tx+zoom,ty,{169,151,105})
 line(sx,sy,tx,ty,{38,35,27})
 line(sx-.5*zoom,sy,tx-.5*zoom,ty,{38,35,27})
end
local function draw_loudness(t,x,y,w,h)
 local vals=E.meter_read();local z=zoom
 local function fmt(v,unit)if not v then return '— '..unit end;return v>-99 and string.format('%.1f %s',v,unit) or '−∞ '..unit end
 local faceW=w-12*z;local faceH=faceW*.48;local stride=faceH+55*z
 for i,key in ipairs({'m','s'})do
  local yy=y+(i-1)*stride
  text(i==1 and 'Momentary' or 'Short-Term',x,yy+3*z,w,12*z)
  analog_loudness(R.GetTrackGUID(t)..key,vals and vals[key],x+6*z,yy+24*z,faceW,faceH)
  text(fmt(vals and vals[key],'LUFS'),x,yy+faceH+30*z,w,12*z)
 end
 local yy=y+math.max(2*stride+12*z,h-155*z)
 text('Integrated',x,yy,w,12*z);text(fmt(vals and vals.i,'LUFS'),x,yy+20*z,w,18*z)
 text('Peak',x,yy+53*z,w,12*z);text(fmt(vals and vals.peak,'dBTP'),x,yy+73*z,w,18*z)
 button('Reset',x+w/2-32*z,yy+108*z,64*z,25*z,false,function()E.meter_reset()end,'meterReset',false,true)
end
