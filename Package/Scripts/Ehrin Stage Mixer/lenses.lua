-- Shared illuminated pushbuttons. Off and lit faces occupy adjacent rows.
return function(dir)
 local slot=661
 local index={Solo=0,Cut=1,Rec=2,Rec4000=3,Sends=4,Route=5,Mon=6,FX=7,Polarity=8,Mono=9,Reset=10,MonAuto=11}
 -- Cache the illuminated Cut/Mute artwork with its central lettering
 -- replaced by the Solo print. Compose at atlas resolution before scaling
 -- so the bevel, black surround and edge pixels are identical to Mute.
 local function redSolo(src,target,sx,sy,mx,size,l,t,w,h,g,b,x,y,dw,dh)
  gfx.mode=0;gfx.a=1
  if gfx.getimgdim(target)~=size then
   local dest=gfx.dest
   gfx.setimgdim(target,size,size);gfx.dest=target
   gfx.blit(src,1,0,mx,sy,size,size,0,0,size,size)
   gfx.blit(src,1,0,sx+l,sy+t,w,h,l,t,w,h)
   gfx.muladdrect(l,t,w,h,1,g,b)
   gfx.dest=dest
  end
  gfx.blit(target,1,0,0,0,size,size,x,y,dw,dh)
 end
 local function lens(name,x,y,w,h,on,defeat)
  if gfx.getimgdim(slot)~=1080 then
   assert(gfx.loadimg(slot,dir..'classic/Console-lenses.png')>=0,'Missing Console switches')
  end
  gfx.mode=0;gfx.a=1
  if defeat then
   redSolo(slot,930,0,180,180,180,38,70,104,41,.55,.57,x,y,w,h)
  elseif name=='Pre' then
   -- Preserve the Solo lens surround and extend the unprinted face through its legend.
   local sy=on and 180 or 0
   gfx.blit(slot,1,0,0,sy,180,180,x,y,w,h)
   gfx.blit(slot,1,0,27,sy+55,126,6,x+w*.15,y+h*.34,w*.70,h*.32)
  elseif name=='Switch' then
   gfx.blit(slot,1,0,on*200,720,200,296,x,y,w,h)
  else
   local i=index[name]
   gfx.blit(slot,1,0,i%6*180,(math.floor(i/6)*2+(on and 1 or 0))*180,180,180,x,y,w,h)
  end
 end
 return lens,redSolo
end
