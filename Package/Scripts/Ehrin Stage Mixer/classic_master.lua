-- The master uses the selected channel's hardware at its original proportions.
return function(A,layouts,draw_sprite,output,finish,tape,readout,range_face,isaMaster,mute610,rangeKey,rangeDisplay,nameplate,dir)
local setfont=A.setfont or gfx.setfont
local R,E=A.R,A.E
--@windows
local function tapeFace(slot,file,sy,w,h,x,y,dw,dh)
 if gfx.getimgdim(slot)<=0 then assert(gfx.loadimg(slot,dir..'classic/'..file..'.png')>=0)end
 gfx.mode=0;gfx.a=1;gfx.blit(slot,1,0,E.tapeIn and w or 0,sy,w,h,x,y,dw,dh)
end
--@endwindows
local themes={
 ['610']={case={101,115,94},plate={32,32,29},trim={224,221,199},key={202,186,150}},
 API={case={19,22,29},plate={40,44,55},trim={95,109,128},key={201,206,210}},
 ['A-Range']={case={81,69,78},plate={64,53,63},trim={162,147,151},key={218,207,179}},
 ISA={case={38,52,82},plate={63,81,125},trim={138,159,195},key={236,201,89}}
}
local cream={237,234,217};local black={29,28,25}
local function color(c)gfx.set(c[1]/255,c[2]/255,c[3]/255,1)end
return function(mode,t,x,y,z)
 local stem=mode..'-input';local L=layouts[stem];local w,h=L.w,L.h
 local isRange=mode=='A-Range'
 local isISA=mode=='ISA'
 local theme=themes[mode];local guid=R.GetTrackGUID(t);local ctl={}
 local meterColor={0,0,0}

 for _,c in ipairs(L.controls)do ctl[c.name]=c end
 local function box(a,b,ww,hh,c,fill)
  color(c);gfx.rect(x+a*z,y+b*z,ww*z,hh*z,fill==false and 0 or 1)
 end
 local function label(str,b,size,ink,a,ww)
  local rows={MOMENTARY=0,['SHORT-TERM']=1,INTEGRATED=2,['TRUE PEAK']=3}
  local row=rows[str]
  if row and not isRange and not isISA then
   local dw=math.min(65,(ww or w)-2)
   local scale=dw/65
   finish(440,row*44,260,44,x+((a or 0)+((ww or w)-dw)/2)*z,y+b*z,dw*z,11*z*scale)
  elseif isISA and ink==nil then
   setfont(1,'Segoe UI',math.max(7,math.floor(size*z+.5)))
   gfx.set(1,1,1,1)
   gfx.x=x+((a or 0)+(ww or w)/2)*z-gfx.measurestr(str)/2;gfx.y=y+b*z;gfx.drawstr(str)
  else
   readout(str,x+(a or 0)*z,y+b*z,(ww or w)*z,size*z,ink==black)
  end
 end
 local function hit(key,title,a,b,ww,hh,fn,edit)
  A.hit({key=guid..key,kind=title=='Routing' and 'routing' or 'button',track=t,label=title,navigation=true,click=fn,doubleClick=edit},
   x+a*z,y+b*z,ww*z,hh*z)
 end
 box(0,0,w,h,theme.case)
 local nameY=h-26;local keysY=ctl.Solo.box[2]
 local vol=ctl.Level or ctl['Channel level'];local pan=ctl.Pan
 local function control(c,k,b)
  local ww,hh=c.box[3],c.box[4];local xx=(w-ww)/2
  if isISA then
   local bx,by,bw,bh=table.unpack(k=='pan' and isaMaster.pan or isaMaster.fader)
   output(mode,t,k,x+bx*z,y+by*z,bw*z,bh*z,z)
   if k=='pan' then readout('PAN',x+bx*z,y+(by-11)*z,bw*z,9*z,false)end
   local v=E.control_binding(t,k).get()
   local rx,ry,rw,rh=table.unpack(k=='pan' and isaMaster.panRead or isaMaster.levelRead)
   local value=k=='volume' and (v<=-90 and '-inf' or string.format('%.1f',v)) or
    (math.abs(v)<.005 and 'C' or string.format('%d%s',math.floor(math.abs(v)*100+.5),v<0 and 'L' or 'R'))
   readout(value,x+rx*z,y+ry*z,rw*z,rh*z,false)
   hit(k..'Text','Edit '..k,rx,ry,rw,rh,function()end,function()if k=='volume' then A.edit_volume(t)else A.edit_pan(t)end end)
   return
  end
  if isRange and k=='volume' then
   -- Match the channel's fader position, dimensions, and numeric readout.
   local faderY=499-5
   local faderH=hh+c.box[2]-faderY
   output(mode,t,k,x+c.box[1]*z,y+faderY*z,ww*z,faderH*z,z)
   local v=E.control_binding(t,k).get();local rx,ry,rw,rh=table.unpack(c.read)
   rangeDisplay(v,x+rx*z,y+ry*z,z)
   hit('volumeText','Edit Volume',rx,ry,rw,rh,function()end,function()A.edit_volume(t)end)
   return
  end

  if isRange and k=='pan' then
   readout('PAN',x+8*z,y+467*z,38*z,10*z,true)
   output(mode,t,k,x+c.box[1]*z,y+c.box[2]*z,ww*z,hh*z,z)
   local v=E.control_binding(t,k).get()
   local value=math.abs(v)<.005 and 'C' or string.format('%d%s',math.floor(math.abs(v)*100+.5),v<0 and 'L' or 'R')
   local rx,ry,rw,rh=table.unpack(c.read)
   readout(value,x+rx*z,y+ry*z,rw*z,rh*z,true)
   hit('panText','Edit Pan',rx,ry,rw,rh,function()end,function()A.edit_pan(t)end)
   return
  end
  if isRange or isISA then label(k=='volume' and 'LEVEL' or 'PAN',b,9,black)
  else finish(240,k=='volume' and 1750 or 1794,160,44,x+(w/2-20)*z,y+b*z,40*z,11*z)end
  output(mode,t,k,x+xx*z,y+(b+11)*z,ww*z,hh*z,z)
  local v=E.control_binding(t,k).get()
  local value=k=='volume' and (v<=-90 and '-inf' or string.format('%.1f',v)) or
   (math.abs(v)<.005 and 'C' or string.format('%d%s',math.floor(math.abs(v)*100+.5),v<0 and 'L' or 'R'))
  local readY=b+12+hh
  readout(value,x,y+readY*z,w*z,c.read[4]*z,isRange)
  hit(k..'Text','Edit '..k,10,readY,w-20,12,function()end,function()
   if k=='volume' then A.edit_volume(t)else A.edit_pan(t)end
  end)
 end
 local first,last=vol,pan;local k1,k2='volume','pan'
 if vol.cap or mode=='610' then first,last=pan,vol;k1,k2='pan','volume' end
 local lastY=keysY-last.box[4]-27;local firstY=lastY-first.box[4]-27
 local utilityY=firstY-ctl.Plugins.box[4]-5
 local infoY=utilityY-85
 local divider=utilityY-20+(isRange and 12 or 0)
 -- Continue the recessed meter bridge to just beneath Reset.
 if isRange or isISA then box(0,0,w,divider,isISA and meterColor or {32,29,32})else
 gfx.gradrect(x,y,w*z,divider*z,50/255,52/255,45/255,1,0,0,0,0,
  -22/(255*divider*z),-22/(255*divider*z),-19/(255*divider*z),0)end
 box(0,divider,w,1,{68,74,64})
 local plateTop=divider
 if isRange then
  box(0,plateTop,w,h-26-plateTop,theme.case)
  box(0,449,w,h-449,{164,159,152})
 elseif isISA then box(0,plateTop,w,h-plateTop,theme.plate)
 else
  local last=math.floor(y+(h-31)*z+.5)
  finish(0,768,440,976,x,y+plateTop*z,w*z,last-(y+plateTop*z))
  finish(0,1742,440,1,x,last-1,w*z,math.ceil(y+h*z)-last+1)
 end
 control(first,k1,isRange and 444 or firstY);control(last,k2,lastY)
 local actions={Plugins=function()R.TrackFX_Show(t,0,1)end,Sends=function()A.sends(t)end,Routing=function()E.open_routing(t)end}
 for i,name in ipairs({'Plugins','Sends','Routing'})do
  local c=ctl[name];local ww,hh=isISA and 28 or c.box[3],isRange and 20 or c.box[4];local xx=w/2+(i-2)*29-ww/2
  local up=name=='Routing' or name=='Sends' and E.has_sends and E.has_sends(t) or name=='Plugins' and E.plugin_lamp(t)
  local buttonY=isRange and (plateTop+449-hh)/2 or utilityY
  draw_sprite(stem,c.frames[up and 17 or 1],x+xx*z,y+buttonY*z,ww*z,hh*z)
  if name=='Plugins' and not up then E.emptyPluginFace(mode,x+xx*z,y+buttonY*z,ww*z,hh*z)end
  if up=='bypass' then E.bypassFace(mode,x+xx*z,y+buttonY*z,ww*z,hh*z)end
  hit(name,name,xx,buttonY,ww,hh,actions[name])
 end
 local vals=E.meter_read() or {}
 local function fmt(v)return v and v>-99 and string.format('%.1f',v) or '-inf' end
 local faceW,faceH=95,40
 local function meter(title,v,top)
  local left,yy=L.meters[1][1],top+L.meters[1][2]
  if not isRange and not isISA then finish(0,600,380,160,x+left*z,y+yy*z,faceW*z,faceH*z)end
  local f=math.max(0,math.min(1,((v or -48)+48)/48))
  local tip=8.75+77.5*f
  color(black)
  if isRange or isISA then
   range_face(isISA and 'ISA_LUFS' or 'LUFS',x+left*z,y+yy*z,(isISA and L.meters[1][3] or 97)*z,41*z,f)
  else
  gfx.line(x+(left+faceW*.5)*z,y+(yy+faceH-4)*z,x+(left+tip)*z,y+(yy+17)*z,1)
  end
  label(title,top+59,9,nil)
  label(fmt(v),top+70,8,nil)
 end
 meter('MOMENTARY',vals.m,mode=='610' and -2 or 0);meter('SHORT-TERM',vals.s,mode=='610' and 81 or 88)
 local statsY=infoY-(isRange and 20 or isISA and 12 or 15)
 local titleSize,valueSize=isRange and 8 or 7,isRange and 10 or 8
 local valueY=statsY+(isRange and 13 or 10)
 label('INTEGRATED',statsY,titleSize,nil,5,w/2-5);label('TRUE PEAK',statsY,titleSize,nil,w/2,w/2-5)
 label(fmt(vals.i),valueY,valueSize,nil,4,w/2-4);label(fmt(vals.peak),valueY,valueSize,nil,w/2,w/2-4)
 local resetH=(isRange or isISA) and 28 or 22
 local resetW=(isRange or isISA) and 48 or 27
 local resetX,resetY=(w-resetW)/2,infoY+(mode=='610' and 10 or isRange and 34 or 18)
--@windows
 local tapeX,tapeY=resetX,resetY+26
 if isISA or isRange then
  resetW=math.min(48,(w-14)/2);resetX=w/2-resetW-3
  tapeX,tapeY=w/2+3,resetY
 end
 local tx,ty=x+tapeX*z,y+tapeY*z
 if isISA then
  tapeFace(1005,'tapeISA',164,132,80,tx,ty,resetW*z,resetH*z)
 elseif isRange then
  draw_sprite(stem,ctl.Solo.frames[E.tapeIn and 17 or 1],tx,ty,resetW*z,resetH*z)
  box(tapeX+3,tapeY+3,resetW-6,resetH-6,E.tapeIn and {255,197,76} or theme.key)
  readout('Tape',tx,ty+6*z,resetW*z,13*z,true,true)
 else
  tapeFace(1010,'tape610',0,108,88,tx,ty,27*z,22*z)
  finish(0,420,108,88,tx+z,ty+z,25*z,20*z)
 end
 hit('viewTape','Tape',tapeX,tapeY,resetW,resetH,E.toggleTape)
--@endwindows
 if isISA then
  range_face('ISA_RESET',x+resetX*z,y+resetY*z,resetW*z,resetH*z,0)
 elseif isRange then
  draw_sprite(stem,ctl.Solo.frames[1],x+resetX*z,y+resetY*z,resetW*z,resetH*z)
  box(resetX+3,resetY+3,resetW-6,resetH-6,theme.key)
  readout('Reset',x+resetX*z,y+(resetY+6)*z,resetW*z,13*z,true,true)
 else
 finish(440,1750,108,88,x+resetX*z,y+resetY*z,resetW*z,resetH*z)
 finish(0,420,108,88,x+(resetX+1)*z,y+(resetY+1)*z,25*z,20*z)
 end
 hit('RESET','Reset',resetX,resetY,resetW,resetH,function()E.meter_reset()end)
 if isISA then keysY=isaMaster.keysY end
 local function output_key(title,c,a,on,fn)
  local ww,hh=c.box[3],isISA and 16 or isRange and 20 or c.box[4]
  if isRange and title=='MUTE' then
   rangeKey('Mute',on,x+a*z,y+keysY*z,ww*z,hh*z)
  elseif isRange and title=='MONO' then
   range_face('MONO',x+a*z,y+keysY*z,ww*z,hh*z,on and 1 or 0)
  elseif isISA then
   -- Keep the original button faces and replace the baked-in lettering.
   local face=c.frames[on and 17 or 1]
   draw_sprite(stem,face,x+a*z,y+keysY*z,ww*z,hh*z)
   draw_sprite(stem,{face[1],face[2]+12,face[3],4,face[5]},x+(a+3)*z,y+keysY*z,(ww-6)*z,hh*z)
   readout(title=='MUTE' and 'Cut' or title,x+a*z,y+(keysY+(hh-9)/2)*z,ww*z,9*z,true,true)
  elseif mode=='610' and title=='MUTE' and on then mute610(x+a*z,y+keysY*z,ww*z,hh*z)
  elseif title=='MONO' then finish(on and 108 or 0,1750,108,88,x+a*z,y+keysY*z,ww*z,hh*z)
  else draw_sprite(stem,c.frames[on and 17 or 1],x+a*z,y+keysY*z,ww*z,hh*z)end
  if not isRange and not isISA then finish(0,420,108,88,x+(a+1)*z,y+(keysY+1)*z,(ww-2)*z,(hh-2)*z)end
  hit(title,title,a,keysY,ww,hh,fn)
 end
 output_key('MONO',ctl.Solo,w/2-ctl.Solo.box[3]-3,R.GetToggleCommandState(40917)==1,function()R.Main_OnCommand(40917,0)end)
 output_key('MUTE',ctl.Mute,w/2+3,R.GetMediaTrackInfo_Value(t,'B_MUTE')~=0,function()R.CSurf_OnMuteChange(t,-1)end)
 if isRange or isISA then
  local nx,ny,nw,nh=table.unpack(L.name)
  if isISA then
   local _,dark=nameplate(t,x+nx*z,y+ny*z,nw*z,nh*z)
   readout('Master',x+nx*z,y+(ny+3)*z,nw*z,14*z,dark)
  else box(nx,ny,nw,nh,{219,217,199});label('Master',ny+3,14,black,nx,nw)end
  if isRange then box(nx,ny+nh-3,nw,3,E.color(t))end
 else tape(t,'Master',x,y+nameY*z,w*z,25*z)end
 hit('select','Select Master',4,nameY,w-8,23,function()A.select(t)end)
 return y+h*z
end
end
