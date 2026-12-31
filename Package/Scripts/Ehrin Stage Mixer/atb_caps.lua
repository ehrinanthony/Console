-- Shared ATB trim finish. Keep the source cap's bevel and radial brushing.
local M={knobDiameter=38,faderHeight=70.4}
function M.gain(x,y,r)
 gfx.set(.14,.08,.11,1);gfx.circle(x,y,r,1,1)
 gfx.set(.79,.42,.55,1);gfx.circle(x,y-.025*r,.96*r,1,1)
 for i=0,95 do
  local a=i*math.pi/48
  local b=a+math.pi/48
  local light=.046*math.cos(2*a+1.3)+.018*math.cos(6*a)+.008*(i%2)-.035*math.sin(a)
  gfx.set(.735+light,.239+light,.426+light,1)
  gfx.triangle(x,y,x+.91*r*math.cos(a),y+.91*r*math.sin(a),
   x+.91*r*math.cos(b),y+.91*r*math.sin(b))
 end
end
-- Silver and yellow use dark indices. Red and blue use white.
function M.fader(master,bus,x,y,z,width,height,yellow,custom,clickInk)
 width=width or M.knobDiameter*z; height=height or M.faderHeight*z
 -- Custom and ATB share the source image but cache their finishes separately.
 local slot
 if clickInk then slot=1015
 elseif yellow then slot=943
 elseif custom then slot=master and 1013 or bus and 1012 or 1014
 else slot=master and 671 or bus and 670 or 0 end
 local w,h=gfx.getimgdim(0)
 gfx.mode=0;gfx.a=1
 if slot~=0 and gfx.getimgdim(slot)~=w then
  local dest=gfx.dest
  gfx.setimgdim(slot,w,h);gfx.dest=slot
  gfx.blit(0,1,0,0,0,w,h,0,0,w,h)
  if clickInk then gfx.muladdrect(0,0,w,h,.28,.28,.28) -- Charcoal to match Custom's buttons and knobs
  elseif yellow then gfx.muladdrect(0,0,w,h,1.06,.97,.71)
  elseif custom then
   if master then gfx.muladdrect(0,0,w,h,.222,.492,.96)
   elseif bus then gfx.muladdrect(0,0,w,h,.96,.204,.213)
   else gfx.muladdrect(0,0,w,h,.92,.92,.92)end
  elseif master then gfx.muladdrect(0,0,w,h,.18,.48,1)
  else gfx.muladdrect(0,0,w,h,1,.16,.17)end
  -- Bake into the 54 x 117 cap, preserving both one-pixel side rims.
  if master or bus or yellow or clickInk then
   if clickInk then gfx.set(clickInk[1]/255,clickInk[2]/255,clickInk[3]/255,1)
   elseif yellow then gfx.set(0,0,0,1)
   else gfx.set(1,1,1,1) end
   gfx.rect(1,56,52,5,1)
  end
  gfx.dest=dest
 end
 gfx.blit(slot,1,0,0,0,w,h,x,y,width,height)
end
return M
