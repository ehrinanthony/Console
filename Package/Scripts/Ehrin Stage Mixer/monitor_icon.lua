-- Shared solid headphone silhouette, matching the approved 24-unit vector.
local function draw(cx,cy,size,ink)
 local q=size/24;local x,y=cx-size/2,cy-size/2
 ink=ink or {35,40,38};gfx.set(ink[1]/255,ink[2]/255,ink[3]/255,1)
 -- Thick semicircular headband, with a six-unit clear inner radius.
 for i=0,39 do
  local a=math.pi+i*math.pi/40;local b=math.pi+(i+1)*math.pi/40
  local ax,ay=x+(12+9*math.cos(a))*q,y+(11+9*math.sin(a))*q
  local bx,by=x+(12+9*math.cos(b))*q,y+(11+9*math.sin(b))*q
  local ix,iy=x+(12+6*math.cos(a))*q,y+(11+6*math.sin(a))*q
  local jx,jy=x+(12+6*math.cos(b))*q,y+(11+6*math.sin(b))*q
  gfx.triangle(ax,ay,bx,by,jx,jy);gfx.triangle(ax,ay,jx,jy,ix,iy)
 end
 for _,left in ipairs({3,16})do
  gfx.rect(x+(left+1.5)*q,y+11*q,2*q,10*q,1)
  gfx.rect(x+left*q,y+12.5*q,5*q,7*q,1)
  for _,dx in ipairs({1.5,3.5})do
   for _,dy in ipairs({12.5,19.5})do gfx.circle(x+(left+dx)*q,y+dy*q,1.5*q,1,1)end
  end
 end
end

-- Render at four times nominal size, then filter once like the utility icons.
local cached={}
return function(cx,cy,size,ink)
 ink=ink or {35,40,38}
 local slot=ink.cacheBase and ink.cacheBase+6 or (ink[1]>128 and 781 or 780)
 local key=table.concat(ink,',')
 if cached[slot]~=key or gfx.getimgdim(slot)~=96 then
  local dest=gfx.dest
  gfx.setimgdim(slot,-1,-1);gfx.setimgdim(slot,96,96);gfx.dest=slot
  draw(48,48,96,ink)
  gfx.dest=dest;cached[slot]=key
 end
 gfx.a=1;gfx.mode=0
 -- The silhouette spans source rows 2..21 of 24, with an extra half unit below.
 local side=math.max(1,math.floor(size+.5))
 gfx.blit(slot,1,0,0,0,96,96,math.floor(cx-side/2+.5),math.floor(cy-side*11.5/24+.5),side,side)
end
