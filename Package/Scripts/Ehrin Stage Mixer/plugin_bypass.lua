-- Shared bypass artwork for the full and narrow channel and master panels.
return function(E,icon)
 -- Only the Plugins glyph uses this tint (slot 718).
 E.pluginRed={255,80,67,cacheBase=715}
 function E.bypassLamp(x,y,r)
  gfx.set(.36,.035,.025,1);gfx.circle(x,y,r,1,1)
  gfx.set(.97,.16,.12,1);gfx.circle(x,y,r*.82,1,1)
  gfx.set(1,.62,.51,1);gfx.circle(x-r*.24,y-r*.26,r*.34,1,1)
 end
 local function round(v)return math.floor(v+.5)end
 -- Neutralize the unlit key without changing the surrounding panel.
 function E.emptyPluginFace(mode,x,y,w,h,layout)
  if mode=='Avalon' then
   if layout=='tile' then x,y,w,h=x+29,y+7,102,65 end
   local l,u,bw,bh=round(x),round(y),round(w),round(h)
   gfx.set(.16,.17,.18,1);gfx.rect(l,u,bw,bh,1)
   gfx.gradrect(l+1,u+1,bw-2,bh-2,.51,.52,.53,1,0,0,0,0,-.26/bh,-.26/bh,-.26/bh,0)
   gfx.set(.75,.76,.77,1);gfx.rect(l+2,u+1,bw-4,1,1)
   icon('Plugins',x+w/2,y+h/2,h*35/60,true)
  elseif mode=='API' then
   local tile=layout=='tile'
   gfx.set(.32,.33,.34,1)
   gfx.circle(x+w/2,y+(tile and 10 or h*.14),tile and 7 or h*.095,1,1)
  elseif mode=='610' and layout~='tile' then
   gfx.muladdrect(round(x+w*.24),round(y+h*.63),round(w*.52),round(h*.37),.69,.70,.77,1,.043,.042,.029,0)
  elseif mode=='80' or mode=='610' or mode=='A-Range' or mode=='ISA' then
   gfx.muladdrect(round(x),round(y),round(w),round(h),.79,.84,.97,1)
  end
 end
 function E.bypassFace(mode,x,y,w,h,layout)
  local cx,cy=x+w/2,y+h/2
  local function tint(a,b,width,height)
   local l,u=round(a),round(b)
   gfx.muladdrect(l,u,round(a+width)-l,round(b+height)-u,1.16,.32,.34,1,0,0,0,0)
  end
  if mode=='API' then
   if layout=='tile' then E.bypassLamp(cx,y+10,7)
   else E.bypassLamp(cx,y+h*.14,h*.095)end
  elseif mode=='610' and layout~='tile' then
   -- Keep the metal toggle intact. Tint only the legend beneath it.
   local top=y+h*.63
   gfx.muladdrect(round(cx-w*.26),round(top),round(w*.52),round(h*.37),1.16,.16,.11,1,-.025,.105,.095,0)
  elseif mode=='Abbey' then
   tint(x+w*.08,y+h*.08,w*.81,h*.81)
  elseif mode=='Avalon' then
   if layout=='tile' then x,y,w,h=x+29,y+7,102,65 end
   local inset=math.max(1,round(h*.06))
   local l,u=round(x)+inset,round(y)+inset
   local bw,bh=round(w)-2*inset,round(h)-2*inset
   gfx.set(1,.26,.2,1);gfx.rect(l,u,bw,bh,1)
   gfx.set(.14,.09,.09,1);gfx.rect(l+1,u+1,bw-2,bh-2,1)
   icon('Plugins',cx,cy,h*35/60,true,E.pluginRed)
  else
   tint(x,y,w,h)
  end
 end
end
