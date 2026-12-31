from pathlib import Path
from lupa.lua54 import LuaRuntime
lua=LuaRuntime()
lua.globals().dir=(Path(__file__).resolve().parents[1]/'Package/Scripts/Ehrin Stage Mixer').as_posix()+'/'
lua.execute("""
local function noop()end
local function zero()return 0 end
local hits,called={},{}
local expectedWidth,expectedHeight,integrated,keys,mono,right
local monitor,monitorFace=2,nil
local bus,cap,cy,needle,level
local pan,angle=0,nil
local lines,values,reads={},{m=-36,s=-12,i=-22},0
local function mark(key)return function()called[key]=true end end
local redBase
gfx={setimgdim=noop,muladdrect=function(x,y,w,h)
 if gfx.dest==930 then assert(redBase and x>=15 and y>=15 and x+w<=165 and y+h<=165) end
end,texth=48,set=noop,rect=function(x,y,w,h)if x==61 and h==10 then integrated=y+5 end end,drawstr=noop,measurestr=zero,line=function(x,y,x2,y2)needle=x2;lines[#lines+1]={x2,y2} end,getimgdim=zero,
 loadimg=function(slot,path)local f=assert(io.open(path,'rb'));f:close();return slot end,
 blit=function(slot,_,rotation,x,y,w,h,left,top,width,height)
  if gfx.dest==930 and w==180 then redBase=slot==661 and x==180 and y==180 end
  if slot==930 then assert(redBase and w==180 and h==180)end
  if slot==657 and x==400 and expectedWidth==720 then
   angle=rotation;assert(left+width/2==213 and top>1724 and top+height<2183)
  end
  if slot==301 then if y<416 then assert(width==expectedWidth and height==(expectedWidth==720 and 150 or 190));tapeDrawn=true end;return end
  if slot==661 and left==561 and top==2977 then monitorFace={x,y} end
  if slot==657 and x==800 then cap=y;cy=top end
  local sw=slot==661 and 1080 or slot==657 and 1000 or expectedWidth
  local sh=slot==661 and 1020 or slot==657 and 240 or expectedHeight/2
  assert(x>=0 and y>=0 and x+w<=sw and y+h<=sh)
 end}
local R={GetParentTrack=noop,GetTrackGUID=function()return '#' end,GetMediaTrackInfo_Value=function(_,k)return k=='I_RECMON' and monitor or 1 end,
 Track_GetPeakInfo=zero,time_precise=zero,TrackFX_Show=mark('plugins'),GetToggleCommandState=zero,
 Main_OnCommand=mark('mono'),CSurf_OnMuteChange=mark('mute')}
local E={center_caption=noop,toggleTape=mark('viewTape'),is_bus=function()return bus end,abbey_peaks=function()return level,right or level end,amp_db=function(db)return db end,meter_read=function()reads=reads+1;return values end,meter_reset=mark('RESET'),
 sends=function()return {{index=0,guid='dest',name='Verb'}}end,send_db=zero,set_send=mark('send'),
 control_binding=function(_,k)
  if k=='pan' then return {get=function()return pan end,set=function(v)pan=v;called.pan=true end,lo=-1,hi=1}end
  return {get=function()return k=='abbey_0' and mono or 1 end,set=mark(k),lo=-90,hi=12}end,
 plugin_lamp=zero,open_routing=mark('routing'),control_button=function(_,k)called[k]=true end,
 input_name=function()return 'Input' end,color=function()return {1,2,3}end}
local folderBox,closed,selectLeft
local source=assert(io.open(dir..'Ehrin Stage Mixer.lua','r'))
local code=source:read('a');source:close()
local iconSource=assert(code:match('(local function folder_icon.-)local function draw_name'))
local folderIcon=assert(load('return function(R,hit,color,collapsed,section) '..iconSource..' return folder_icon end'))()(
 R,function(item,x,y,w,h)folderBox={item=item,x=x,y=y,w=w,h=h}end,noop,function()return closed end,'EhrinStageMixer')
R.SetExtState=function(_,key,v)assert(key=='folder:#');closed=v=='1'end
local draw=dofile(dir..'abbey_ui.lua')({E=E,R=R,tape=dofile(dir..'classic_ui.lua')({E=E,R=R,setfont=noop,folder_icon=folderIcon},dir).tape_strip,folder=noop,input=noop,setfont=noop,routing=zero,
 sendsOpen=zero,sends=mark('sends'),select=mark('select'),hit=function(h,x,y,w,height)
 assert(x>=0 and y>=0 and x+w<=expectedWidth and y+height<=expectedHeight)
 if h.key=='#RESET' or y>=2180 and y<3200 and h.kind~="knob" and h.key~="#select" then assert(w==height);keys[h.key:sub(2)]={x,y,w} end
 if h.key=='#pan' and expectedWidth==720 then
  assert(x==25 and w==376 and y>1724 and y+height<2183 and x+w<432)
 end
 if h.key=='#select' then selectLeft=x end
 hits[h.key:sub(2)]=h
end},dir)
for _,master in ipairs({false,true})do
 hits={};called={};level=-30;needle=nil;lines={}
 expectedWidth=master and 720 or 1200;expectedHeight=master and 2960 or 3400;keys={};mono=0
 tapeDrawn=false;assert(draw({},0,0,1,master)==expectedHeight and tapeDrawn)
 if master then assert(keys.RESET[1]==458 and keys.RESET[2]==1528) else assert(redBase)end
 for j,k in ipairs(master and {'routing','sends','plugins','mono','viewTape','mute'} or {'sends','solo','routing','mute','monitor','record'})do
  local x,y,w=table.unpack(keys[k])
  assert(x==(master and 25 or 561)+(j-1)%2*w and y==(master and 2183 or 2617)+math.floor((j-1)/2)*w)
 end
 for _,k in ipairs({'plugins','routing','sends','mute','select'})do hits[k].click();assert(called[k])end
 for _,k in ipairs(master and {'mono','RESET','viewTape'} or {'solo','record','monitor','polarity'})do hits[k].click();assert(called[k])end
 for _,k in ipairs({'volume','pan'})do hits[k].set(0);assert(called[k])end
 for _,n in ipairs(master and {} or {0,1,2,3,4,5,6,7})do
  local key='abbey_'..n
  if n==0 or n==3 then hits[key].click()else hits[key].set(1)end
  assert(called[key])
 end
 if master then
  assert(#lines==51 and integrated==1206 and hits.pan and reads==1 and angle==0)
  assert(lines[2][1]<360 and lines[5][1]>360 and lines[2][2]<lines[5][2])
  values={m=4,s=-90,i=0};lines={};draw({},0,0,1,true)
  assert(lines[2][1]>580 and lines[5][1]<140 and integrated==887)
  values=nil;lines={};draw({},0,0,1,true)
  assert(#lines==51 and lines[2][1]==lines[5][1] and lines[2][1]<140 and integrated==1583)
  assert(hits.pan.resetOnDoubleClick and hits.pan.default==0)
  for _,value in ipairs({-1,1,0})do
   hits.pan.set(value);draw({},0,0,1,true)
   assert(hits.pan.value==value and math.abs(angle-math.rad(130*value))<1e-8)
  end
  for i=0,7 do assert(not hits['abbey_'..i])end
 else
  assert(monitorFace[1]==900 and monitorFace[2]==540)
  local quiet=lines[2][2]
  monitor=1;draw({},0,0,1,false);assert(monitorFace[1]==0 and monitorFace[2]==540)
  monitor=0;draw({},0,0,1,false);assert(monitorFace[1]==0 and monitorFace[2]==360)
  monitor=2;lines={};draw({},0,0,1,false)
  assert(#lines==6 and lines[2][1]<600 and lines[5][1]>600 and quiet==lines[5][2])
  level=-18;right=-90;lines={};local track={};draw(track,0,0,1,false)
  assert(lines[2][2]<quiet and lines[5][2]>quiet)
  mono=1;lines={};draw(track,0,0,1,false)
  assert(lines[2][2]==lines[5][2] and lines[2][1]+lines[5][1]==1200)
  level=-90;right=-15;mono=0;lines={};draw({},0,0,1,false)
  assert(lines[2][2]>quiet and lines[5][2]<quiet)
 end
 assert(cap==(master and 120 or 0) and cy>1700 and cy<2700)
 if not master then
  local prior=cy
  bus=true;draw({},0,0,1,false)
  assert(cap==120 and cy==prior)
  bus=false
 end
 local f=hits.volume
 local fit=expectedHeight/3400
 assert(math.abs(f.travel/expectedHeight-936/3400)<1e-9)
 for i,db in ipairs({12,5,0,-5,-10,-15,-20,-30,-40,-90})do
  local printed=(2114+104*(i-1))*fit
  assert(math.abs(3050*fit-f.travel*f.toFraction(db)-printed)<.001)
 end
 for i=-90,12 do assert(math.abs(f.fromFraction(f.toFraction(i))-i)<1e-6)end
end
local root,child,leaf={},{},{}
child.parent=root;leaf.parent=child
R.GetParentTrack=function(t)return t.parent end
R.GetMediaTrackInfo_Value=function(t,k)
 if k=='I_FOLDERDEPTH' then return t==leaf and -2 or 1 end
 if k=='I_RECARM' then return 1 end
 return 0
end
local art,ending
gfx.blit=function(slot,_,_,sx,sy,sw,sh,x,y,w,h)
 if slot==301 and sy==1850 then
  if sx==200 then ending={w,h} else art={sx,w,h}end
 end
end
local function near(a,b)assert(math.abs(a-b)<.0001)end
expectedWidth,expectedHeight=1200,3400
for _,height in ipairs({544,927,1781,2160})do
 local z=height/3400
 local scale=height/544
 for _,t in ipairs({root,child})do
  closed=false;folderBox=nil;art=nil
  draw(t,0,0,z,false,t.parent,t==root and child or leaf)
  local f=assert(folderBox)
  near(f.x,10*scale);near(f.w,18*scale);near(f.h,25*scale)
  near(f.x+f.w,selectLeft)
  assert(art[1]==0 and f.item.label=='Collapse Folder')
  near(art[2],18*.71*scale);near(art[3],art[2]*76/96)
  f.item.click();assert(closed)
  draw(t,0,0,z,false,t.parent,nil)
  near(folderBox.x,10*scale);near(folderBox.x+folderBox.w,selectLeft);assert(art[1]==96 and folderBox.item.label=='Expand Folder')
  folderBox.item.click();assert(not closed)
 end
 folderBox=nil;ending=nil
 draw(leaf,0,0,z,false,child,nil)
 assert(not folderBox);near(ending[1],7*scale);near(ending[2],13*scale)
end
""")
print('PASS: Abbey channel and master controls, bounds, fader mapping and folder inset and 610 icon sizing at four heights.')



