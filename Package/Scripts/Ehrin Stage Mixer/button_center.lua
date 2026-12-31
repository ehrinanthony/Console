-- Button captions use visible ink, not line height or the font's side bearings.
-- Bake visible glyphs at the requested font size and ink. Slot 788 is
-- the measurement surface, 940 holds the reusable transparent captions.
local atlas=940
local tiles,col,row,stride={},0,0,0
local generation=0
local function caption(key,xy,w,h)
 local width,height=math.ceil(w)+8,math.ceil(h)+8
 if width>256 or height>80 or gfx.a~=1 or gfx.mode~=0 or not gfx.muladdrect then return end
 local r,g,b=gfx.r,gfx.g,gfx.b
 local last=xy.last
 if last and last.owner==generation and last.r==r and last.g==g and last.b==b then return last end
 local id=table.concat({key,r,g,b},'|')
 local tile=tiles[id]
 if tile then xy.last=tile;return tile end
 if col+width>1024 then col,row,stride=0,row+stride,0 end
 if row+height>512 or gfx.getimgdim(atlas)~=1024 then
  gfx.setimgdim(atlas,-1,-1);gfx.setimgdim(atlas,1024,512)
  if gfx.getimgdim(atlas)~=1024 then return end
  generation=generation+1
  tiles,col,row,stride={},0,0,0
 end
 -- Expand the white-on-black measurement into straight alpha, preserving
 -- edge coverage on both light and dark backgrounds.
 local dest=gfx.dest
 gfx.dest=atlas
 for n=1,#xy.pixels,3 do
  local i,j,v=xy.pixels:byte(n,n+2)
  gfx.muladdrect(col+i,row+j,1,1,0,0,0,0,r,g,b,v/255)
 end
 gfx.dest=dest
 tile={col,row,width,height,r=r,g=g,b=b,owner=generation}
 xy.last=tile
 tiles[id]=tile
 col=col+width;stride=math.max(stride,height)
 return tile
end
local slot=788
local cache,count={},0
local function round(v)return math.floor(v+.5)end
local function bounds(s,w,h)
 local dest,mode,r,g,b,a,a2,x,y=gfx.dest,gfx.mode,gfx.r,gfx.g,gfx.b,gfx.a,gfx.a2,gfx.x,gfx.y
 local width,height=math.ceil(w)+8,math.ceil(h)+8
 local sw,sh=gfx.getimgdim(slot)
 if sw<width or sh<height then gfx.setimgdim(slot,math.max(192,width),math.max(48,height))end
 gfx.dest=slot;gfx.mode=0
 gfx.set(0,0,0,1);gfx.rect(0,0,width,height,1)
 gfx.set(1,1,1,1);gfx.x,gfx.y=4,4;gfx.drawstr(s)
 local pixels=width<=256 and height<=80 and {}
 local l,t,right,bottom=width,height,-1,-1
 for j=0,height-1 do
  for i=0,width-1 do
   gfx.x,gfx.y=i,j
   local _,v=gfx.getpixel()
   if pixels and v>0 then pixels[#pixels+1]=string.char(i,j,round(v*255))end
   if v>.4 then
    if i<l then l=i end
    if i>right then right=i end
    if j<t then t=j end
    bottom=j
   end
  end
 end
 gfx.dest=dest;gfx.mode=mode;gfx.set(r,g,b,a);gfx.a2=a2;gfx.x,gfx.y=x,y
 if right<0 then return {w/2,h/2}end
 return {(l+right+1)/2-4,(t+bottom+1)/2-4,pixels=pixels and table.concat(pixels)}
end
return function(s,cx,cy)
 if s=='' then return end
 local w,h=gfx.measurestr(s)
 h=h or tonumber(gfx.texth) or 0
 local face=gfx.getfont and select(2,gfx.getfont())
 local dx,dy=w/2,h/2
 if face and gfx.getpixel and w>0 and h>0 then
  local key=table.concat({face,h,w,gfx.measurestr('MWi'),s},'|')
  local xy=cache[key]
  if not xy then
   if count>=1024 then cache={};count=0 end
   xy=bounds(s,w,h)
   cache[key]=xy;count=count+1
  end
  dx,dy=xy[1],xy[2]
  local tile=xy.pixels and caption(key,xy,w,h)
  if tile then
   local x,y,tw,th=table.unpack(tile)
   gfx.blit(atlas,1,0,x,y,tw,th,round(cx-dx)-4,round(cy-dy)-4,tw,th)
   return
  end
 end
 gfx.x,gfx.y=round(cx-dx),round(cy-dy)
 gfx.drawstr(s)
end
