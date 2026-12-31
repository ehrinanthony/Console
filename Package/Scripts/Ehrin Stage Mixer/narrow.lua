-- Narrow Fader is a track view. Processing, grouping, automation and menu
-- gestures stay in the same engine as the full strips.
return function(A,dir)
local R,E=A.R,A.E
local M={}
local lens=dofile(dir..'lenses.lua')(dir)
local abbeyKeys={'Route','Sends','FX','Mon','Solo','Cut','Rec4000','Polarity'}
local widths={Drums=44,['610']=76,Avalon=64,['80']=46,API=48,['4000']=44,['A-Range']=52,Abbey=60,ATB=48,ISA=42}
local function clamp(v,l,h)return math.min(h,math.max(l,v))end
local function round(v)return math.floor(v+.5)end
local function map(v,src,dst)
 for i=2,#src do
  if v<=src[i] then
   return dst[i-1]+(dst[i]-dst[i-1])*clamp((v-src[i-1])/(src[i]-src[i-1]),0,1)
  end
 end
 return dst[#dst]
end
-- Fractions increase from silence to +12 dB. Use the very same landmarks
-- for cap movement, click-drag and fine adjustment as the full consoles.
local curves={}
local function curve(mode,levels,points,total)
 for i,n in ipairs(points)do points[i]=n/total end
 curves[mode]={function(v)return map(v,levels,points)end,function(f)return map(f,points,levels)end}
end
curve('Avalon',{-90,-40,-30,-20,-15,-10,-6,-3,0,3,6,10,12},{0,26,50,74,98,122,148,174,202,228,254,280,302},302)
curve('API',{-90,-60,-40,-30,-20,-15,-10,-5,0,5,10,12},{0,8,16,24,32,42.5,53,64.5,76,86,94,100},100)
curve('A-Range',{-90,-60,-40,-30,-20,-10,-5,0,5,10,12},{0,8,18,26,34,52,63,74,84.833333,95.666667,100},100)
curves.ISA=curves['A-Range']
curve('Abbey',{-90,-40,-30,-20,-15,-10,-5,0,5,12},{0,1,2,3,4,5,6,7,8,9},9)
curve('ATB',{-90,-40,-30,-25,-20,-15,-10,-5,0,5,12},{0,17,39,57,79,101,137,164,191,224,241},241)
curves.Drums={function(v)return (clamp(v+90,0,102)/102)^2 end,function(f)return 102*math.sqrt(f)-90 end}
local linear={function(v)return clamp((v+90)/102,0,1)end,function(f)return 102*f-90 end}
if A.art then A.art.curve=function(mode)return curves[mode] or linear end end
local slots={}
for i,mode in ipairs(E.native_views)do slots[mode]=949+i end
-- Reserve the native cap, graduations and label width at the current DPI.
local minWidth={Drums=70,['610']=72,Avalon=218,['80']=84,API=62,['4000']=78,['A-Range']=92,Abbey=436,ATB=96,ISA=64}
function M.size(mode,h,dpi,inputScale)
 local z=math.max(.01,math.min(dpi,h/673))
 return z,math.max(widths[mode]*z,minWidth[mode]*(inputScale or 0))
end
local dark={30,28,25}
-- The upper panel and the button faces use different inks on several consoles.
local function panelType(mode,bus)
 local art=A.art
 if mode=='610' then return art.ink610.label,'Segoe UI',true end
 if mode=='4000' then return A.cache.sslPanelInk,'Segoe UI',true end
 if mode=='ATB' then return art.atbInk,'Arial',true end
 if mode=='Abbey' then return art.abbeyPanInk,'Arial Narrow',true end
 if mode=='A-Range' then return art.readoutInk,'Segoe UI',true end
 return art.stripOutput.ink(mode,true,bus),mode=='Drums' and 'Segoe UI Semibold' or 'Segoe UI',false
end
local labels={'Routing','Sends','Plugins','Monitor','Solo','Mute','Record','Polarity'}
-- Make red variants once at the original 2x resolution. The 2448 lamp
-- and caption are separate from its key, and stay in their normal state.
local redKeys={
 API={932,68,23,26,25,1.68,.78,.72},
 ['80']={934,48,26,64,30,1,.36,.38},ISA={935,47,23,66,36,1,.46,.59}
}
local function redKey(mode,slot)
 local id,x,y,w,h,r,g,b=table.unpack(redKeys[mode])
 if gfx.getimgdim(id)~=160 then
  local dest=gfx.dest
  gfx.setimgdim(id,160,80);gfx.dest=id;gfx.mode=0;gfx.a=1
  gfx.blit(slot,1,0,800,80,160,80,0,0,160,80)
  gfx.muladdrect(x,y,w,h,r,g,b)
  gfx.dest=dest
 end
 return id
end
local function noop()end
-- The icon sits above the center of several 2x faces. Move only the
-- printed region at native resolution, keeping the bevel and shadow fixed.
local shifts={
 ['610']={{1,65,26,31,28,0,1},{2,62,23,34,29,1,3},{4,64,24,32,31,0,2},{8,66,24,28,32,0,1}},
 ['80']={{1,65,24,31,28,0,2},{3,69,23,22,32,0,1},{4,64,22,32,32,0,3},{8,66,22,28,34,0,2}},
 ['4000']={{1,65,26,31,28,0,1},{2,60,26,40,28,0,1},{4,64,24,32,31,0,1},{8,66,24,28,32,0,1}}
}
local function centerTiles(mode,slot)
 if not shifts[mode] then return end
 local dest,blend,alpha=gfx.dest,gfx.mode,gfx.a
 local scratch=787
 gfx.setimgdim(scratch,64,64)
 gfx.mode=2;gfx.a=1
 for _,key in ipairs(shifts[mode])do
  local i,x,y,w,h,dx,dy=table.unpack(key)
  for row=0,80,80 do
   local l,t=i*160+x,row+y
   gfx.dest=scratch
   gfx.blit(slot,1,0,l,t,w,h,0,0,w,h)
   gfx.blit(slot,1,0,l-3,t,1,h,48,0,1,h)
   gfx.dest=slot
   gfx.blit(scratch,1,0,48,0,1,h,l,t,w,h)
   gfx.blit(scratch,1,0,0,0,w,h,l+dx,t+dy,w,h)
  end
 end
 gfx.dest=dest;gfx.mode=blend;gfx.a=alpha
end
local function steps(peak)
 -- Exactly the draw_meter thresholds, including the red 0 dB segment.
 local db=E.amp_db(peak)
 for i=23,0,-1 do if db>=-60+i*60/23 then return i+1 end end
 return 0
end
-- Reserve the empty 1600..1759 tile for a red copy of the enabled
-- Plugins key. Tint the transparent sprite before it meets the strip.
local function bypassTile(mode,slot)
 if mode=='Drums' or mode=='ATB' or mode=='Abbey' then return end
 local dest,blend,alpha=gfx.dest,gfx.mode,gfx.a
 gfx.dest=slot;gfx.mode=2;gfx.a=1
 gfx.blit(slot,1,0,480,80,160,80,1600,0,160,80)
 gfx.mode=0
 E.bypassFace(mode,1600,0,160,80,'tile')
 E.emptyPluginFace(mode,480,0,160,80,'tile')
 gfx.dest=dest;gfx.mode=blend;gfx.a=alpha
end
function M.draw(mode,t,x,y,w,h,z,master,sslZoom,q,sslTravel,previous,nextTrack)
 local slot=slots[mode]
 if gfx.getimgdim(slot)~=2048 then
  assert(gfx.loadimg(slot,dir..'narrow/'..mode..'.png')>=0,'Missing narrow strip: '..mode)
  centerTiles(mode,slot)
  if E.bypassFace then bypassTile(mode,slot)end
 end
 local guid=R.GetTrackGUID(t)
 local function val(k)return R.GetMediaTrackInfo_Value(t,k)end
 local function hit(key,kind,label,left,top,width,height,extra)
  local item=extra or {}
  item.key=guid..key;item.track=t;item.kind=kind;item.label=label;item.narrow=true
  return A.hit(item,left,top,width,height)
 end
 local cx=x+w/2
 -- Source artwork is double resolution. Round shared boundaries, not widths.
 local function blit(sx,sy,sw,sh,l,u,bw,bh,source)
  local a,b=round(l),round(u)
  -- Clip transparent tile margins to this strip, even at fractional zoom.
  local left,right=math.max(a,round(x)),math.min(round(l+bw),round(x+w))
  if right<=left then return end
  local step=sw/(round(l+bw)-a)
  gfx.mode=0;gfx.a=1
  gfx.blit(source or slot,1,0,2*(sx+(left-a)*step),sy*2,2*(right-left)*step,sh*2,left,b,right-left,round(u+bh)-b)
 end
 local function label(str,center,cy,width,size,ink,font,bold,button)
  local fs=math.max(6,round(size*z))
  A.setfont(1,font or 'Segoe UI Semibold',fs,bold and 98 or 0)
  while fs>math.max(7,round(size*.8*z)) and gfx.measurestr(str)>width do fs=fs-1;A.setfont(1,font or 'Segoe UI Semibold',fs,bold and 98 or 0)end
  if gfx.measurestr(str)>width then
   repeat str=str:sub(1,(utf8.offset(str,-1) or 1)-1) until #str==0 or gfx.measurestr(str..'…')<=width
   str=str..'…'
  end
  gfx.set(ink[1]/255,ink[2]/255,ink[3]/255,1)
  if button then return E.center_caption(str,center,cy)end
  gfx.x,gfx.y=center-width/2,cy-size*z
  gfx.drawstr(str,5,center+width/2,cy+size*z)
 end
 local output=A.art.stripOutput
 local compact=h/z<825
 local page=E.sendPage and E.sendPage(t)
 local c=E.color(t)
 local divider=mode=='4000' and y+(49+176/346*1190)*q+math.min(120*q,sslTravel*.25)
 local py=mode=='Drums' and y+581*q or mode=='610' and y+366*q
  or mode=='Avalon' and y+(master and 1454 or 1416)*q or mode=='80' and y+650*q
  or mode=='API' and y+338*q or mode=='A-Range' and y+471*q
  or mode=='Abbey' and y+1780*q or mode=='ATB' and y+(1011-A.art.atbLift)*q
  or mode=='ISA' and y+460*q or divider-43*q
 local controlsEnd=math.min(py-33*z,mode=='A-Range' and y+447*q or mode=='ATB' and y+(956-A.art.atbLift)*q or mode=='Avalon' and y+1330*q or py-30*z)
 
 if mode=='API' or mode=='610' or mode=='80' or mode=='ISA' then controlsEnd=math.min(controlsEnd,py-23*q-15*z)end
 if mode=='Drums' then controlsEnd=py-39*q end
 if mode=='610' then controlsEnd=py-34*q end
 local meterH=mode=='Abbey' and (compact and 53 or 92) or compact and 74 or 138
 local meterEnd=y+math.min(meterH*z+12*z,controlsEnd-y-8*29*z)
 local abbeySend,panScale=nil,q
 if mode=='Abbey' then
  local edge,side=output.abbeyGrid(y,q)
  if page then
   local rows=compact and 4 or 6
   local key=math.max(1,math.floor(math.min(32*z,(w-4)/3)))
   local seam=y+1957*q
   local available=seam-meterEnd-key-8*z-rows*14*z
   local dial=math.max(1,math.floor(math.min(w*.52,available/(rows+1.25))))
   panScale=dial*60/(68*380)
   py=seam-.60*dial-3*z
   controlsEnd=round(py-.65*dial-2*z)
   abbeySend={key=key,rows=rows,dial=dial,top=controlsEnd-key}
  else
   controlsEnd=edge
   meterEnd=edge-side*8
  end
 elseif page then meterEnd=math.min(meterEnd,controlsEnd-(compact and 249 or 343)*z)end
 local inset610=mode=='610' and not page
 if inset610 then controlsEnd=controlsEnd-19*q end
 local pitch=math.min(mode=='Abbey' and w/z or 44,(controlsEnd-meterEnd)/(8*z))
 if inset610 then
  pitch=math.min(pitch,(controlsEnd-meterEnd-23*q)/(8*z))
 end
 local bus737=mode=='Avalon' and E.is_bus(t)
 local bg=({['80']=0x2b353c,API=0x242731,['4000']=0x2a2d2f,['A-Range']=0x51454e,ATB=0x28282a,ISA=0x3f517d})[mode]
 output.bake(mode,t,x,y,w,h,q,master,sslTravel,function(x,y)
  if bg then
   gfx.set((bg>>16)/255,((bg>>8)&255)/255,(bg&255)/255,1)
   gfx.rect(round(x),round(y),round(x+w)-round(x),round(y+h)-round(y),1)
  end
 end)
 if inset610 then
  local l,r=round(x),round(x+w)
  local u,b=round(meterEnd+q),round(y+509*q)
  local cap=round(18*q)
  local foot=round(16*q)
  gfx.gradrect(l,round(y),r-l,u-round(y),.196,.204,.176,1,0,0,0,0,-.086/(u-y),-.086/(u-y),-.074/(u-y),0)
  A.art.finish(0,768,440,72,l,u,r-l,cap)
  A.art.finish(0,840,440,840,l,u+cap,r-l,b-u-cap-foot)
  A.art.finish(0,1680,440,64,l,b-foot,r-l,foot)
  gfx.set(.93,.92,.86,1)
  local m=round((r-l)*.09)
  gfx.rect(l+m,round(py-42*q),r-l-2*m,math.max(1,round(.85*q)),1)
  output.legend610(false,cx,y+408*q,q)
 end
 if mode=='ISA' then gfx.set(0,0,0,1);gfx.rect(x,y,w,meterEnd-y,1)end
 local function meter(channel)
  local n=steps(R.Track_GetPeakInfo(t,channel))
  blit(80+34*n+17*channel,510,17,134,cx+(channel-1)*17*z,y+10*z,17*z,meterEnd-y-13*z)
 end
 meter(0);meter(1)
 local mon=clamp(math.floor(val('I_RECMON')),0,2)
 local locked=val('I_RECMODE')==2
 local armed=not locked and val('I_RECARM')~=0
 local states={false,true}
 if not page then
  states={A.routing(t),A.sendsOpen(t),E.plugin_lamp(t),mon,val('I_SOLO')~=0,val('B_MUTE')~=0,locked and 2 or armed,val('B_PHASE')~=0}
 end
 local function button(i,cy,stride)
  local title=labels[i];local key=title:lower()
  local scale=math.min(1,stride/(mode=='API' and 39 or mode=='4000' and 28 or 32))
  
  local defeat=i==5 and val('B_SOLO_DEFEAT')~=0
  local state=defeat or states[i]
  local row=type(state)=='number' and state or (state and 1 or 0)
  local options={click=noop,tooltip=true,navigation=i<=3}
  if i==1 then options.click=function()E.open_routing(t)end
  elseif i==2 then options.click=function()A.sends(t)end
  elseif i==3 then options.click=function()R.TrackFX_Show(t,0,1)end
  elseif i==4 then title='Monitor: '..({'Off','On','Auto'})[mon+1]
  elseif master and i==6 then options.click=function()R.CSurf_OnMuteChange(t,-1)end end
  if mode=='Drums' then
   A.art.customKey(key,title,cx-28*q,cy-14*q,q,state,locked,defeat)
  elseif mode=='610' and i>=5 and i<=7 then
   local size=math.min(q,(stride*z-1)/22)
   local bw,bh=27*size,22*size
   local l,u=cx-bw/2,cy-bh/2
   A.art.key610(({[5]='Solo',[6]='Mute',[7]='REC'})[i],row==1,defeat,l,u,bw,bh,size)
   if i==7 and locked then options.recordFace={l,u,bw,bh}end
  elseif mode=='4000' and i>=5 and i<=7 then
   local side=round(math.min(w-2*z,54*q,stride*z-1))
   lens(({[5]='Solo',[6]='Cut',[7]='Rec4000'})[i],round(cx-side/2),round(cy-side/2),side,side,row==1,defeat)
  elseif mode=='80' and i==7 then
   A.cache.button80(t,key,cx-11*q,cy-11*q,22*q,22*q,armed,'red',q)
  elseif mode=='Avalon' and i>=5 and i<=7 then
   local bw,bh=83*q,41*q
   local left,upper=cx-bw/2,cy-bh/2
   gfx.mode=0;gfx.a=1
   gfx.blit(bus737 and 711 or 708,1,0,47*375/400,1460*2036/2172,83*375/400,41*2036/2172,left,upper,bw,bh)
   A.art.legend737(({[5]='Solo',[6]='Mute',[7]='Rec'})[i],left,upper,bw,bh,q,row==1 or defeat)
  elseif mode=='A-Range' and i>=5 and i<=7 then
   local unit=math.min(q,(stride*z-1)/22)
   A.art.rangeKey(({[5]='Solo',[6]='Mute',[7]='REC'})[i],row==1,cx-15*unit,cy-11*unit,30*unit,22*unit,defeat)
  elseif mode=='ISA' and (i==5 or i==6) then
   local unit=math.min(q,(stride*z-3)/18,w/34)
   A.art.isaKey(i==5 and 'Solo' or 'Cut',cx-15*unit,cy-8*unit,30*unit,16*unit,unit,row,false,true,defeat)
  elseif mode=='ATB' and A.art and A.art.atbKey then
   local size=math.min(h/1440,1.05*z*scale)
   local caption=({'ROUTE','SENDS','FX','MON','SOLO','MUTE','REC','Ø'})[i]
   local down=states[i]==true or states[i]==1 or i==4 and row==2 or A.held and A.held(guid..key)
   label(caption,round(cx),cy-10*size,w-2*z,math.max(9,(i==8 and 21 or 15)*size/z),A.art.atbInk,'Arial',true,true)
   if i==4 and row==2 then label('A',cx-20*size,cy+9*size,15*size,math.max(8,12*size/z),A.art.atbInk,'Arial',true)end
   local kx,ky=round(cx),round(cy+9*size)
   A.art.atbKey(state=='bypass' and 7 or i,kx,ky,size,down and state~='bypass',defeat)
  elseif mode=='Abbey' then
   local side=math.min(round(w),round(cy+stride*z/2)-round(cy-stride*z/2))
   local face=i==4 and row==2 and 'MonAuto' or abbeyKeys[i]
   lens(face,round(cx-side/2),round(cy-stride*z/2),side,side,row==1 or i==4 and row==2,defeat)
  else
   local unit=z*scale
   local red=defeat and redKey(mode,slot)
   local sx,sy=red and 0 or 80*i,red and 0 or 40*row
   if state=='bypass' then sx,sy=800,0 end
   blit(sx,sy,80,40,cx-40*unit,cy-20*unit,80*unit,40*unit,red)
  end
  if state=='bypass' and mode=='Abbey' then
   local side=math.min(round(w),round(cy+stride*z/2)-round(cy-stride*z/2))
   E.bypassFace(mode,round(cx-side/2),round(cy-stride*z/2),side,side)
  end
  local bw,bh=w-2*z,(stride-1)*z
  if mode=='Drums' then bw,bh=56*q,28*q
  elseif mode=='Abbey' then
   bw,bh=round(stride*z),round(stride*z)
   return hit(key,i==1 and 'routing' or 'button',title,round(cx-bw/2),round(cy-bh/2),bw,bh,options)
  end
  hit(key,i==1 and 'routing' or 'button',title,cx-bw/2,cy-bh/2,bw,bh,options)
 end
 if page then
  local keyH=abbeySend and abbeySend.key or mode=='Drums' and math.max(32*z,30*q) or 32*z
  local ink,font,bold=panelType(mode,bus737)
  local function marking(str,center,cy,width,size)
   label(str,center,cy,width,mode=='Abbey' and size+2 or size,ink,font,bold)
  end
  local function preKey(px,cy,on,room,caption)
   local u=abbeySend and abbeySend.key/31 or math.min(z,room/33)
   local function legend(size,col,face,heavy)
    local half=20*u*(mode=='610' and .91 or 1)
    local tx=(round(px-half)+round(px+half))/2
    local ty=(round(cy-half)+round(cy+half))/2
    if mode=='Abbey' then
     local side=round(31*u)
     tx,ty=round(px-side/2)+side/2,round(cy-side/2)+side/2
    elseif mode=='610' or mode=='ISA' then ty=ty+u
    elseif mode=='80' then ty=ty-u end
    label(caption,tx,ty,30*u,size*u/z,col or dark,face or 'Segoe UI',heavy~=false,true)
   end
   if mode=='Drums' then
    A.art.customKey('pre','Pre',px-18*u,cy-9*u,36*u/56,on)
   elseif mode=='Avalon' then
    local l,b=px-18*u,cy-11*u
    gfx.set(.24,.21,.21,1);gfx.rect(l,b,36*u,22*u,1)
    gfx.set(.86,.83,.8,1);gfx.rect(l+1,b+1,36*u-2,22*u-2,1)
    A.art.legend737('Pre',l,b,36*u,22*u,.55*u,on)
   elseif mode=='Abbey' then
    local side=round(31*u)
    lens('Pre',round(px-side/2),round(cy-side/2),side,side,on)
    legend(13,ink,font,bold)
   elseif mode=='ATB' then
    label(caption,round(px),cy-9*u,28*u,11*u/z,ink,font,bold,true)
    A.art.atbKey(2,round(px),round(cy+6*u),.73*u,on)
   elseif mode=='API' then
    local height=math.min(39*u,room)
    A.art.api.key(caption,px-16*u,cy-height/2,32*u,height,1.5*u,on)
   elseif mode=='A-Range' then
    local l,b=round(px-15*u),round(cy-10*u)
    local bw,bh=round(30*u),round(20*u)
    gfx.set(.14,.115,.12,1);gfx.rect(l,b,bw,bh,1)
    gfx.gradrect(l+1,b+1,bw-2,bh-2,on and .94 or .91,on and .46 or .86,on and .35 or .75,1,0,0,0,0,-.12/bh,-.12/bh,-.12/bh,0)
    legend(12,dark,'Segoe UI Semibold',false)
   elseif mode=='ISA' then
    local sy=on and 40 or 0
    blit(420,sy,40,40,px-20*u,cy-20*u,40*u,40*u)
    blit(426,sy+13,1,14,px-13*u,cy-7*u,26*u,14*u)
    legend(11,{.16*255,.15*255,.13*255},'Segoe UI Semibold',false)
   else
    -- Use the mode's Sends switch, carrying the blank edge across its icon.
    local row=on and 40 or 0
    local scale=mode=='610' and .91*u or u
    blit(180,row,40,40,px-20*scale,cy-20*scale,40*scale,40*scale)
    blit(186,row+12,1,16,px-12*scale,cy-8*scale,24*scale,16*scale)
    if mode=='80' then legend(12,{23,28,30},'Segoe UI',false)
    elseif mode=='4000' then legend(12,{28,29,30})
    else legend(12)end
   end
  end
  M.sendView(mode,t,page,x,meterEnd,w,controlsEnd-keyH+32*z,z,hit,marking,q,sslZoom,q,compact,preKey,abbeySend)
  button(2,controlsEnd-keyH/2,keyH/z)
 else
  -- Reserve the normal 4000 lens height plus clearance.
  -- Its shorter utility keys can share the remaining height on small screens.
  if mode=='Drums' then pitch=math.max(pitch,31*q/z)end
  local lower=mode=='4000' and math.min(math.max(44,54*q/z+2),(pitch*8-5*28)/3) or pitch
  local upper=(pitch*8-3*lower)/5
  local row=controlsEnd-8*pitch*z
  local shift=0
  if inset610 then
   local panelTop=round(meterEnd+q)+round(8*q)
   local recTop=row+(5*upper+.5*lower)*z-11*math.min(q,(lower*z-1)/22)
   shift=round((panelTop+recTop)/2-(row+2.5*upper*z))
  end
  for j,i in ipairs({1,2,3,4,8,7,5,6})do
   local stride=j<=5 and upper or lower
   if not master or i<=3 or i==6 then button(i,row+stride*z/2+(j<=5 and shift or 0),stride)end
   row=row+stride*z
  end
 end
 local pan=E.control_binding(t,'pan')
 local balance=pan.get()
 local radius
 if abbeySend then
  radius=abbeySend.dial*30/68
  A.art.abbeySendPan(cx,py,panScale,(balance+1)/2)
 else radius=output.panFace(mode,t,cx,py,q,master,pan,balance)end
 local panInk=output.ink(mode,true,bus737)
 local value=math.abs(balance)<.005 and 'C' or string.format('%.0f%s',math.abs(balance)*100,balance<0 and 'L' or 'R')
 if mode=='80' or mode=='4000' then value=string.format('%.0f',balance*100)end
 local valueY=py-radius-9*z
 if mode=='ATB' then
  -- The fixed C is a scale mark, as on the full ATB.
  valueY=py-40*q
 elseif mode=='Drums' then
  label('Pan',cx,py-29*q,w,13*q/z,panInk)
  valueY=py+26*q
  label(value,cx,valueY,w-2*z,12*q/z,panInk)
 elseif mode=='610' then
  output.legend610(true,cx,py-26*q,q)
  valueY=py+25*q
  A.art.readout(value,x,valueY-5.5*q,w,11*q)
 elseif mode=='API' then
  A.art.api.legend('Pan',cx-radius,py-radius,radius*2,radius*2,q,false)
  valueY=py+radius+14.5*q
  A.art.readout(value,x,valueY-4.5*q,w,9*q)
 elseif mode=='ISA' then
  A.art.readout('PAN',x,py-24*q,w,9*q)
  valueY=py+24.5*q
  A.art.readout(value,x,valueY-5.5*q,w,11*q)
 elseif mode=='A-Range' then
  A.art.readout('PAN',x,py-5*q,w/2-radius,10*q,true)
  valueY=py+24*q
  A.art.readout(value,x,valueY-4.5*q,w,9*q,true)
 else
  if mode=='Abbey' then valueY=py+(abbeySend and radius+5*z or 155*q)
  elseif mode=='Avalon' then valueY=py+(master and 47 or 60)*q
  elseif mode=='4000' then valueY=py+33*q end
  if mode=='80' then
   valueY=py+radius+11*q
   A.text('Pan',x,py-radius-17*q,w,math.max(12,12*q),panInk)
   A.text(value,x,valueY-7*q,w,math.max(12,12*q),panInk)
  else label(value,cx,valueY,w-2*z,mode=='4000' and 16*q/z or 10,panInk)end
 end
 hit('pan','knob','Pan',x,py-radius,w,2*radius,{lo=-1,hi=1,value=balance,default=0,set=pan.set,resetOnDoubleClick=true})
 hit('panText','button','Edit Pan',x,valueY-5*z,w,10*z,{navigation=true,click=noop,doubleClick=function()A.edit_pan(t)end})
 output.fader(mode,t,x,y,w,h,q,master,hit,sslTravel,'live')
 output.plate(mode,t,x,y,w,h,q,master,hit,previous,nextTrack,true)
 if inset610 then
  local c=E.color(t)
  gfx.set(c[1]/255,c[2]/255,c[3]/255,1)
  gfx.rect(round(x),round(y),round(x+w)-round(x),round(3*q),1)
 else output.frame(mode,t,x,y,w,h,q,master)end
end
return M
end
