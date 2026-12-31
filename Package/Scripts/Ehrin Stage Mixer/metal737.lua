-- One chrome finish for the 737 strip and all its Custom slots.
-- Only the engraved index rotates. Light reflections stay fixed.
local M={}
local function bake(slot,w,h,sample)
 local dest,mode,a=gfx.dest,gfx.mode,gfx.a
 gfx.setimgdim(slot,-1,-1)
 gfx.setimgdim(slot,w,h)
 gfx.dest=slot;gfx.mode=0
 for y=0,h-1 do
  for x=0,w-1 do
   local v,g,b=sample(x,y)
   if v then
    v=math.max(0,math.min(1,v))
    if g then gfx.set(v,g,b,1) else gfx.set(v*.97,v*.992,math.min(1,v*1.025),1) end
    gfx.rect(x,y,1,1,1)
   end
  end
 end
 gfx.dest,gfx.mode,gfx.a=dest,mode,a
end
local function chrome(i,j)
 local x,y=(i-47.5)/47.5,(j-47.5)/47.5
 local r=math.sqrt(x*x+y*y)
 if r>1 then return end
 local t=math.atan(y,x)
 if r>.964 then return .11 end
 local edge=math.cos(t+2.2)
 if r>.865 then return .51+.36*edge+.16*math.cos(7*t)+.12*math.sin(54*r)end
 if r>.837 then return .24-.17*edge end
 -- Keep chrome highlights on the bevel, away from the index.
 return .76-.105*y+.045*math.cos(2*t+.9)*r+.018*math.cos(104*r)

end
local function handle(i,j)
 -- Narrow raised grip, rolled ends and a recessed black center line.
 local y=math.abs(j-54.5)
 local x=math.abs(i-32.5)
 if x>31 or y>53 then return .16 end
 if x>29 then return i<32 and .94 or .31 end
 if y<2 then return .055 end
 if y<3 then return j<55 and .29 or 1 end
 local metal=.77+.09*math.cos(i*.09)+.025*math.sin(j*1.8)
 if y>50 then metal=.4+.13*(54-y)
 elseif y>36 then metal=.38+(y-36)*.036
 elseif y>29 then metal=.88-(y-29)*.063
 elseif y>26 then metal=.95
 elseif y>22 then metal=.56
 else metal=metal-.17*math.cos(y*.20) end
 return metal
end
local knobReady,faderReady
-- Tape uses the 737 bevel, with a brushed anodized face.
local function tapeFace(n)
 return function(i,j)
  local v=chrome(i,j)
  if not v then return end
  local x,y=(i-47.5)/47.5,(j-47.5)/47.5
  local r,t=math.sqrt(x*x+y*y),math.atan(y,x)
  if r>.837 then return v end
  local a=2*t+1.25
  local light=.12*math.cos(a)+.055*math.cos(3*a)+.018*math.cos(141*r)-.105*y
  local shine=math.max(0,math.cos(a))^8*.17
  local function channel(c)return math.max(0,math.min(1,c+light+shine))end
  if n==3 then return channel(.52),channel(.21),channel(.78) end -- Roominator
  if n==1 then return channel(.73),channel(.105),channel(.11) end
  return channel(.055),channel(.36),channel(.73)
 end
end
local tapeReady={}
function M.knob(x,y,r,angle,tape)
 local slot=667
 if tape then
  slot=671+tape
  if not tapeReady[tape] then bake(slot,96,96,tapeFace(tape));tapeReady[tape]=true end
 end
 if not tape and not knobReady then bake(667,96,96,chrome);knobReady=true end
 gfx.a=1;gfx.mode=0
 gfx.blit(slot,1,0,0,0,96,96,x-r,y-r,2*r,2*r)
 local u,v=math.sin(angle),-math.cos(angle)
 -- One opaque black index on the 737, including the Sends panel.
 local half=tape and math.max(.7,r*.058) or math.max(.95,r*.089)
 local function stripe(w,start,finish,c)
  local dx,dy=-v*w,u*w
  local ax,ay=x+u*r*start,y+v*r*start
  local bx,by=x+u*r*finish,y+v*r*finish
  gfx.set(c,c,c,1)
  gfx.triangle(ax+dx,ay+dy,ax-dx,ay-dy,bx-dx,by-dy,bx+dx,by+dy)
 end
 if tape then
  stripe(half,.19,.785,.035)
  return
 end
 stripe(half,.08,.948,0)

end
function M.fader(x,y,z)
 if not faderReady then bake(668,66,110,handle);faderReady=true end
 gfx.mode=0;gfx.a=1
 gfx.blit(668,1,0,0,0,66,110,x,y,66*z,110*z)
end
return M
