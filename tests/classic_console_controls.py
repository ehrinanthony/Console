from pathlib import Path
import sys,struct
r=Path(__file__).resolve().parents[1]; d=r/'Package/Scripts/Ehrin Stage Mixer'
sys.path.insert(0,str(r/'tests/python-deps'))
from lupa.lua54 import LuaRuntime
lua=LuaRuntime(unpack_returned_tuples=True)
lua.globals().dir=d.resolve().as_posix()+'/'
main=(d/'Ehrin Stage Mixer.lua').read_text(encoding='utf-8-sig')
icons=main[main.index('local utilityIcons='):main.index('local function button(label')]
lua.globals().make_icons=lua.execute('return function(color)\n'+icons+'\nreturn utility_icon end')
for f in (r/'Package').rglob('*.lua'):
 lua.execute('assert(load(...))',f.read_text(encoding='utf-8-sig'))
for f in (d/'classic').glob('*.png'):
 w,h=struct.unpack('>II',f.read_bytes()[16:24]);assert max(w,h)<=2048
lua.execute("""
local R,M={},{}
function R.GetParentTrack(tr)return tr.parent end
local mode,state,seq='',0,0
local function track(role)seq=seq+1;return {guid='t'..seq,fx={},ext={},role=role}end
local t,b,master=track(),track('bus'),track()
local tracks={t,b}
function R.GetSetMediaTrackInfo_String(t,k,v,set)if set then t.ext[k]=v end return true,t.ext[k] or '' end
function R.TrackFX_AddByName(t,name)seq=seq+1;t.fx[#t.fx+1]={id=name:sub(5),name='',guid='fx'..seq,on=true,p={}};return #t.fx-1 end
function R.TrackFX_GetFXGUID(t,i)return t.fx[i+1].guid end
function R.TrackFX_GetNamedConfigParm(t,i,k)local f=t.fx[i+1];return true,k=='fx_ident' and f.id or f.name end
function R.TrackFX_SetNamedConfigParm(t,i,k,v)t.fx[i+1].name=v end
function R.TrackFX_GetCount(t)return #t.fx end
function R.TrackFX_GetNumParams(t,i)return 26 end
function R.TrackFX_GetEnabled(t,i)return t.fx[i+1].on end
function R.TrackFX_SetEnabled(t,i,on)t.fx[i+1].on=on end
function R.TrackFX_GetParam(t,i,p)return t.fx[i+1].p[p] or 0 end
function R.TrackFX_SetParam(t,i,p,v)t.fx[i+1].p[p]=v end
function R.TrackFX_Delete(t,i)table.remove(t.fx,i+1)end
function R.CountTracks()return #tracks end
function R.GetTrack(_,i)return tracks[i+1]end
function R.GetTrackGUID(t)return t.guid end
function R.GetMasterTrack()return master end
function R.GetProjExtState()return 1,mode end
function R.SetProjExtState(_,_,_,v)mode=v end
function R.GetProjectStateChangeCount()return state end
function R.MarkProjectDirty()state=state+1 end
R.GetPlayStateEx=function()return 0 end;R.GetMediaTrackInfo_Value=R.GetPlayStateEx;R.Track_GetPeakInfo=R.GetPlayStateEx
M.input4000_find=function()return -1 end;M.end_frame=function()end;M.valid=function()return true end;M.is_sub=function()return false end
M.is_bus=function(t)return t.role=='bus' end;M.name=function()return 'track'end;M.amp_db=function()return -60 end
M.control_binding=function()return {lo=-90,hi=12,get=function()return 0 end,set=function()end}end
M.color=function(t)return t.color or {150,154,155}end
M.control_targets=function(t)return {t}end
dofile(dir..'classic_fx.lua')(M,R,dir)
dofile(dir..'modes.lua')(M,R)
dofile(dir..'processing_stages.lua')(M,R,dir)
dofile(dir..'drums.lua')(M,R,dir)
function R.GetTrackStateChunk(t)return true,t end
function R.SetTrackStateChunk()return true end
function R.TrackFX_EndParamEdit()end
function R.TrackFX_CopyToTrack(t,i,d,j)table.insert(d.fx,j+1,table.remove(t.fx,i+1))end
local noop=function()end
gfx=setmetatable({getimgdim=function()return 0,0 end,texth=10,loadimg=function(slot)return slot end,measurestr=function()return 9 end},{__index=function()return noop end})
local hits={}
local picked,shown,folderRight,inputLeft
local applyEdit,dragKey,dragFraction
dofile(dir..'plugin_bypass.lua')(M,make_icons(noop))
local ui=dofile(dir..'classic_ui.lua')({E=M,R=R,drag_fraction=function(key)if key==dragKey then return dragFraction end end,utility_icon=make_icons(noop),text=function(v)shown=v end,folder_icon=function(t,x,y,w,h,dark,custom)if mode=='API' then assert(custom==nil and type(dark)=='boolean')end;folderRight=x+w end,input_selector=function(t,x)picked=t;inputLeft=x end,edit_volume=noop,edit_pan=noop,
 edit=function(_,_,apply)applyEdit=apply end,change=function(tr,key,n)M.control_binding(tr,key).set(n)end,hit=function(h,x,y,w,hgt)h.box={x,y,w,hgt};hits[h.label]=h end},dir)
local layouts=dofile(dir..'classic/layouts.lua')
assert(M.mode_label('API')=='2448')
for stem,panel in pairs(layouts)do
 local function check(sprite)
  local page,x,y,w,h=table.unpack(sprite)
  local f=assert(io.open(dir..'classic/'..stem..'-hd'..page..'.png','rb'))
  local header=f:read(24);f:close()
  local pw,ph=string.unpack('>I4I4',header,17)
  assert(w>0 and h>0 and x>=0 and y>=0 and x+w<=pw and y+h<=ph)
 end
 local height=0
 for _,tile in ipairs(panel.base)do check(tile);height=height+tile[5] end
 assert(height==panel.h*4)
 for _,c in ipairs(panel.controls)do
  if c.cap then
   check(c.cap)
   assert(c.cap[5]<c.box[4]*4*.5 and c.motion[2]-c.motion[3]>c.box[4]*.4)
  else
   assert(#c.frames==17)
   for _,tile in ipairs(c.frames)do check(tile)end
  end
 end
end
for _,layout in pairs(layouts)do
 for _,height in ipairs({330,730,1037,2050})do
  local scale=ui.fit(layout,height,3840,0,1,1)
  assert(math.abs(layout.h*scale-height)<.001)
  for _,zoom in ipairs({.7,1,1.5})do
   local z=ui.fit(layout,height,480,3,1,zoom)
   assert(z>0 and layout.h*z<=height+.001)
   assert((5*layout.w+4)*z<=480.001)
  end
 end
end
local roles={valid=M.valid,name=function(tr)return tr.name or 'Track' end,mode=function()return mode end,track_mode=function()return mode end}
dofile(dir..'console.lua')(roles,R)
dofile(dir..'classic_fx.lua')(roles,R,dir)
dofile(dir..'processing_stages.lua')(roles,R,dir)
local sub=track();sub.name='Sub-Master';sub.ext['P_EXT:EhrinStageMixer.role']='normal'
for _,classic in ipairs({'610','API','A-Range','ISA'})do
 mode=classic;assert(roles.is_sub(sub) and roles.classic_bus(sub))
 roles.toggle_bus(sub);assert(roles.is_sub(sub) and roles.is_bus(sub))
 roles.stage_modules(sub,classic);assert(roles.classic_find(sub,roles.classics[classic][2])>=0)
 assert(not roles.classic_bus(master))
end
mode=''
local manual=R.TrackFX_AddByName(t,'JS: Ehrin/custom_eq_610-A.jsfx')
local function switch(m)local job=M.mode_begin(m,0);while not M.mode_step(job)do end;M.mode_finish(job)end
local function checkISA(isMaster)
 local f=hits[isMaster and 'Volume' or 'Channel level']
 local pan=hits.Pan.box
 local utils=hits.Plugins.box
 assert(utils[2]+utils[4]<=f.box[2])
 assert(pan[1]+pan[3]<f.box[1] and pan[2]==f.box[2]+12)
 assert(f.travel>(isMaster and 320 or 160))
 for _,key in ipairs(isMaster and {'Edit volume','Edit pan'} or {'Edit Channel level','Edit Pan'})do
  local box=hits[key].box
  assert(box[1]+box[3]<=f.box[1])
 end
 for _,key in ipairs(isMaster and {'MONO','MUTE'} or {'REC','Solo','Mute'})do
  local box=hits[key].box
  assert(box[2]>f.box[2]+f.box[4] and box[2]+box[4]<738)
 end
end
local function check2448(f)
 assert(f.box[2]==380 and f.box[4]==211 and math.abs(f.travel-171)<1e-6)
 assert(f.hi==12 and f.toFraction(12)==1 and f.toFraction(-90)==0)
 for i=-900,120 do assert(math.abs(f.fromFraction(f.toFraction(i/10))-i/10)<1e-6)end
 local line,rect,draw,blit=gfx.line,gfx.rect,gfx.drawstr,gfx.blit
 for _,z in ipairs({.7,1,1.75})do
  local tick,index,labels
  local cx=f.box[1]+f.box[3]/2
  gfx.blit=function(_,_,_,sx,sy,_,_,x,y,w,h)
   assert(sx==848 and sy==572)
   index=y+h/2
   assert(math.abs(w/z-22)<1e-6 and math.abs(h/z-38)<1e-6)
   assert(y/z>=f.box[2]+.99 and (y+h)/z<=f.box[2]+f.box[4]-.99)
   assert(x/z>f.box[1] and (x+w)/z<f.box[1]+f.box[3])
  end
  gfx.line=function(_,y)tick=y end
  gfx.rect=function(_,y,w,h)assert(w==5*z and h==f.travel*z,'unexpected live API indicator')end
  gfx.drawstr=function(text)labels[text]=tick end
  for _,db in ipairs({-90,-60,-40,-30,-20,-15,-10,-5,0,5,10,12})do
   labels={}
   local travel=ui.art.api.fader((cx-35)*z,f.box[2]*z,70*z,f.box[4]*z,db)
   local label=db==-90 and '-inf' or (db>0 and '+' or '')..db
   assert(math.abs(index-labels[label])<1e-6 and math.abs(travel-f.travel*z)<1e-6)
   assert(math.abs(f.fromFraction((labels['-inf']-index)/travel)-db)<1e-6)
  end
 end
 gfx.line,gfx.rect,gfx.drawstr,gfx.blit=line,rect,draw,blit
end
do
 R.time_precise=function()return 1 end
 local draw80=dofile(dir..'ui80.lua')({R=R,E=M,text=noop,gradient=noop,meter=noop,draw_name=noop,
  utility_icon=noop,hit=function(h,x,y,w,height)hits[h.label]={x,y,w,height}end})
 for _,size in ipairs({{1920,1080},{1366,768},{1280,720}})do
  local z=(size[2]-48)/940
  for _,tr in ipairs({t,b})do
   hits={};draw80(tr,0,0,164*z,z,false)
   for _,band in ipairs({'Mid','Low'})do
    local f,g=hits[band..' Frequency'],hits[band..' Gain']
    assert(math.abs(f[1]-g[1])<.001 and math.abs(f[3]-g[3])<.001)
    assert(math.abs(f[2]+f[4]-g[2])<.001 and math.abs(f[4]-g[4])<.001)
    assert(math.abs(f[3]-60*z)<.001 and math.abs(f[4]-30*z)<.001)
   end
  end
 end
end
for _,m in ipairs({'610','API','A-Range','ISA'})do
 switch(m);local ids=M.classics[m]
 hits={};ui.master_output(m,master,'volume',0,0,70,200,1)
 assert(hits.Volume and hits.Volume.kind==(m=='610' and 'knob' or 'fader'))
 ui.master_output(m,master,'pan',0,0,40,40,1);assert(hits.Pan)
 if m=='610' or m=='API' or m=='A-Range' or m=='ISA' then
  M.meter_read=function()return {}end;R.GetToggleCommandState=function()return 0 end
  local masterLabels={}
  if m=='ISA' then gfx.drawstr=function(str)masterLabels[str]=true end end
  assert(ui.master(m,master,0,0,1)==layouts[m..'-input'].h)
  if m=='ISA' then
   gfx.drawstr=noop
   checkISA(true)
   assert(masterLabels.Cut and not masterLabels.CUT and masterLabels.MONO)
  end
  if m=='API' then
   check2448(hits.Volume)
   local pan=hits['Edit Pan'].box
   for _,name in ipairs({'MONO','MUTE'})do
    local box=hits[name].box
    assert(box[3]==30 and box[4]==30 and box[2]>pan[2]+pan[4])
    assert(box[2]+box[4]<hits.Volume.box[2])
   end
   local read=hits['Edit Volume'].box
   assert(read[1]>64 and read[2]+read[4]<hits['Select Master'].box[2])
  end
  if m=='ISA' then
   for _,name in ipairs({'Plugins','Sends','Routing'})do assert(hits[name].box[3]==28 and hits[name].box[4]==22)end
   for _,db in ipairs({-90,-60,-40,-20,-10,0,5,10,12})do
    assert(math.abs(hits.Volume.fromFraction(hits.Volume.toFraction(db))-db)<.000001)
   end
  end
  if m=='A-Range' then
   assert(hits.Volume.travel>100 and hits.Volume.hi==12)
   assert(hits.Pan.box[1]==53 and hits.Pan.box[2]==454 and hits.Pan.box[3]==34 and hits.Pan.box[4]==34)
   for _,db in ipairs({-90,-60,-40,-20,-10,0,5,10,12})do
    assert(math.abs(hits.Volume.fromFraction(hits.Volume.toFraction(db))-db)<.000001)
   end
   assert(hits.Volume.toFraction(12)==1 and hits.Volume.toFraction(10)<1)
   for _,name in ipairs({'Plugins','Sends','Routing','MONO','MUTE'})do assert(hits[name].box[4]==20)end
   assert(hits.Reset.box[3]==hits.Tape.box[3] and hits.Reset.box[4]==28 and hits.Reset.box[1]+hits.Reset.box[3]<hits.Tape.box[1])
  end
  for _,key in ipairs({'Volume','Pan','MUTE','MONO','Reset','Select Master','Routing','Sends','Plugins'})do assert(hits[key] or (key=='Reset' and hits.RESET),key)end
 end
 for _,tr in ipairs({t,b})do
  if m=='610' or m=='A-Range' then
   local read,blit,draw=R.GetMediaTrackInfo_Value,gfx.blit,gfx.drawstr
   local function frame(stem,name,i)
    for _,c in ipairs(layouts[stem].controls)do if c.name==name then return c.frames[i]end end
   end
   for _,screen in ipairs({{1366,768},{1920,1080},{2560,1440}})do
    local z=(screen[2]-27-16)/layouts[m..'-input'].h
    for state=0,(m=='610' and 1 or 2)do
     R.GetMediaTrackInfo_Value=function(track,k)
      if k=='B_MUTE' or k=='I_RECMON' then return state end
      return read(track,k)
     end
     local face=m=='610' and frame('610-input','Mute',17) or frame('A-Range-bus','Compressor in',state==0 and 1 or 17)
     local function checkFace(isMaster)
      local sprites,words={},{}
      local muladd,green,red=gfx.muladdrect,false,false
      gfx.muladdrect=function(x,y,w,h,r,g,b)
       if g>1 and r<1 and g>b then green={x,y,w,h}end
       if r==1 and g<.6 and b<.8 then red={x,y,w,h}end
      end
      gfx.blit=function(_,_,_,sx,sy,sw,sh,x,y)
       if sx==face[2] and sy==face[3] and sw==face[4] and sh==face[5] then sprites[#sprites+1]={x,y}end
      end
      gfx.drawstr=function(str)words[str]=true end
      hits={}
      if isMaster then ui.master(m,master,0,27,z)else ui.draw(m,tr,0,27,z)end
      gfx.muladdrect=muladd
      local name=m=='610' and (isMaster and 'MUTE' or 'Mute') or 'Monitor: '..({'Off','On','Auto'})[state+1]
      local box=assert(hits[name],name).box
      local found=false
      for _,pos in ipairs(sprites)do if math.abs(pos[1]-box[1])<.01 and math.abs(pos[2]-box[2])<.01 then found=true end end
      assert(found==(m~='610' or state==1),name)
      if m=='A-Range' then
       assert(words[({'Off','On','Auto'})[state+1]] and box[3]==43*z and box[4]==20*z)
       assert((not not green)==(state==2))
       if green then
        for i=1,2 do assert(green[i]>box[i] and green[i]+green[i+2]<box[i]+box[i+2])end
       end
      else
       assert(not words.MUTE and (not not red)==(state==1))
       if red then for i=1,4 do assert(math.abs(red[i]-box[i])<=1)end end
      end
     end
     checkFace(false)
     if m=='610' and tr==t then checkFace(true)end
    end
   end
   R.GetMediaTrackInfo_Value,gfx.blit,gfx.drawstr=read,blit,draw
  end
  local eq=M.classic_find(tr,ids[1]);local comp=M.classic_find(tr,ids[2])
  assert(eq>=0 and (comp>=0)==(tr==b) and t.fx[manual+1].on)
  for variant=0,(m=='API' and tr==t and 1 or 0)do
   if m=='API' then M.classic_write(tr,m,1,0,variant)end
   local labels={}
   if m=='ISA' then gfx.drawstr=function(str)labels[str]=true end end
   hits={};ui.draw(m,tr,0,0,1)
   if m=='ISA' then
    gfx.drawstr=noop
    -- The three original ISA keys must be fully covered, including the
    -- space under the monitor and the seams at fractional zoom.
    local originalHits,rect,blit=hits,gfx.rect,gfx.blit
    for _,z in ipairs({.7,1,1.35,2.28})do
     local x,y=7.4,3.6
     local row=y+(tr==b and 627 or 476)*z
     local covered,keys=false,0
     gfx.rect=function(a,b,w,h)
      if a<=x+14*z and a+w>=x+98*z and b<=row-z and b+h>=row+24*z then covered=true end
     end
     gfx.blit=function(_,_,_,_,_,_,_,a,b,w,h)
      if b and math.abs(b-row)<.001 and math.abs(w-24*z)<.001 then
       assert(covered,'ISA utility row still exposes the old keys')
       keys=keys+1
      end
     end
     hits={};ui.draw(m,tr,x,y,z)
     assert(keys==3 and hits['Monitor: Off'])
    end
    hits,gfx.rect,gfx.blit=originalHits,rect,blit
    if tr==t then
     checkISA(false)
     assert(hits['High pass'].box[2]==428 and hits['Low pass'].box[2]==428)
     assert(hits['EQ in'].box[2]==433 and hits.Routing.box[2]==476)
    else
     assert(hits['High pass'].box[2]==578 and hits['Low pass'].box[2]==578)
     assert(hits['EQ in'].box[2]==583 and hits.Routing.box[2]==627)
     assert(hits.Pan.box[2]==667 and hits['Bus level'].box[2]==667)
    end
    assert(labels.Solo and labels.Cut)
    local routing,monitor=hits.Routing.box,hits['Monitor: Off'].box
    assert(monitor[1]==routing[1]+routing[3]+3 and monitor[2]==routing[2]+1)
    for i,key in ipairs({'REC','Solo','Mute'})do
     local box=assert(hits[key],key).box
     assert(box[1]==4+(i-1)*36 and box[2]==715)
     assert(box[3]==32 and box[4]==16)
    end
   end
   local read=R.GetMediaTrackInfo_Value
   if m=='610' then
    local center,brackets
    gfx.drawstr=function(str)if str=='track' or str=='Mic 4' then center=gfx.x+gfx.measurestr(str)/2 end end
    gfx.blit=function(_,_,_,sx,sy)if sx==200 and sy==1850 then brackets=brackets+1 end end
    M.input_name=function()return 'Mic 4' end
    for _,depth in ipairs({1,0,-1,-2})do for _,arm in ipairs({0,1})do
     center=nil;brackets=0
     R.GetMediaTrackInfo_Value=function(_,key)if key=='I_FOLDERDEPTH' then return depth elseif key=='I_RECARM' then return arm end return 0 end
     ui.draw(m,tr,0,0,1)
     assert(center==layouts['610-input'].w/2 and brackets==0)
    end end
    local parent,child,last=tr,track(),track()
    child.parent=parent;last.parent=parent
    R.GetMediaTrackInfo_Value=function(t,key)return key=='I_FOLDERDEPTH' and t==parent and 1 or 0 end
    local function edges(track,prev,next,expectedX,expectedW,expectedEnds)
     local seen=false;local ends=0
     gfx.blit=function(_,_,_,sx,sy,sw,sh)
      if sx==200 and sy==1850 then ends=ends+1 end
      if sh==104 and sy<416 then assert(sx==expectedX and sw==expectedW);seen=true end
     end
     ui.draw(m,track,0,0,1,prev,next);assert(seen and ends==(expectedEnds or 0))
    end
    edges(parent,nil,child,0,400);edges(child,parent,last,40,360)
    edges(last,child,nil,40,400);edges(parent,nil,nil,0,440)
    local nested,deep,leaf=track(),track(),track()
    nested.parent=parent;deep.parent=nested;leaf.parent=deep
    R.GetMediaTrackInfo_Value=function(t,key)return key=='I_FOLDERDEPTH' and ((t==parent or t==nested or t==deep) and 1 or 0) or 0 end
    edges(nested,child,deep,40,360);edges(deep,nested,leaf,40,360)
    edges(leaf,deep,last,40,360,2);edges(last,leaf,nil,40,400)
    edges(nested,child,last,40,360,1);edges(leaf,deep,nil,40,400,2)
    gfx.drawstr=noop;gfx.blit=noop;folderRight=nil
   end
   R.GetMediaTrackInfo_Value=function(target,key)if key=='I_RECARM' or key=='I_FOLDERDEPTH' then return 1 end return read(target,key)end
   M.input_name=function()return 'Mic 4' end
   picked=nil;ui.draw(m,tr,0,0,1);assert(picked==tr and (m=='610' or shown=='Mic 4'))
   assert(folderRight and folderRight<=inputLeft+.001);folderRight=nil
   -- A native arm flag must not replace a Monitor Only name with the input.
   R.GetMediaTrackInfo_Value=function(target,key)
    if key=='I_RECARM' then return 1 elseif key=='I_RECMODE' then return 2 end
    return read(target,key)
   end
   picked=nil;shown=nil;ui.draw(m,tr,0,0,1)
   assert(not picked and (m=='610' or shown=='track'),m)
   R.GetMediaTrackInfo_Value=read;picked=nil;ui.draw(m,tr,0,0,1);assert(not picked and not folderRight)
   if m=='610' then
    for i,name in ipairs({'Off','On','Auto'})do
     local item=assert(hits['Monitor: '..name])
     assert(item.kind=='button' and item.box[1]==13 and item.box[2]==(tr==b and 363 or 318)+(i-1)*12)
    end
   elseif m=='A-Range' then assert(hits['Monitor: Off'].kind=='button')end
   local panel=layouts[m..(tr==b and '-bus' or '-input')..(variant==1 and '-B' or '')]
   if m=='A-Range' then
    for _,c in ipairs(panel.controls)do
     if c.kind=='button' then assert(hits[c.name].box[4]==20 and math.abs(hits[c.name].box[3]-c.box[3])<.0001)end
    end
    if tr==t then
     local f=hits['Channel level'];assert(f.travel>100 and f.hi==12)
     for _,db in ipairs({-90,-60,-40,-20,-10,-5,0,5,10,12})do assert(math.abs(f.fromFraction(f.toFraction(db))-db)<.000001)end
    else assert(hits['Compressor input trim'].box[2]>=244)end
   end
   for _,c in ipairs(panel.controls) do
    if m=='API' and tr==b and (c.name=='A' or c.name=='B' or c.name:match(' shelf$') or c.name:match(' frequency$') or c.name:match('^%u+ gain$')) then
     assert(not hits[c.name]);goto skip550
    end
    local title=(m=='API' and (c.name=='A' or c.name=='B')) and 'A/B' or c.name
    assert(hits[title],m..' missing '..title)
    if c.kind~='button' then
     local control=hits[c.name]
     assert(control.eqReset and control.default~=nil)
     if m=='API' and (c.name:match(' frequency$') or c.name:match('^%u+ gain$')) then assert(control.doubleClick)
     elseif m=='A-Range' and c.name:match(' frequency$') then assert(not hits['Edit '..c.name])
     else assert(hits['Edit '..c.name].doubleClick)end
     control.set(control.default)
    end
    ::skip550::
   end
   local gain=hits.Gain or hits['Input drive'] or hits['Input gain']
   assert(gain.lo==(m=='ISA' and -24 or 0) and gain.hi==(m=='ISA' and 24 or 20))
   hits['Edit '..gain.label].doubleClick()
   assert(not applyEdit('invalid'));assert(applyEdit('5'))
   assert(R.TrackFX_GetParam(tr,M.stage_find(tr,m,'input'),0)==5)
   if tr==b then (hits.Ratio or hits['Compression ratio']).set(3);assert(R.TrackFX_GetParam(tr,comp,2)==3)end
   if m=='API' then
    if tr==t then
    for _,name in ipairs({'LF gain','LF frequency','HF gain','HF frequency'})do
     local box=hits[name].box;assert(math.abs(box[1]+box[3]/2-panel.w/2)<.00001)
    end
    assert(hits['LF frequency'].dragSteps==(variant==0 and 4 or 6))
    assert(hits['LF gain'].dragSteps==10 and not hits.Gain.dragSteps and not hits.Pan.dragSteps)
    if hits.Level.kind=='fader' then check2448(hits.Level);local box=hits.Level.box;assert(math.abs(box[1]+box[3]/2-panel.w/2)<.00001)end
    end
    for i,name in ipairs({'Routing','Polarity','Plugins','Sends'})do
     local box=hits[name].box;assert(box[1]+box[3]/2==13.5+(i-1)*27)
    end
    if tr==b then
     assert(hits.Solo.box[1]+hits.Solo.box[3]/2==40.5)
     assert(hits.Mute.box[1]+hits.Mute.box[3]/2==67.5)
    end
    if tr==b then
     assert(b.fx[eq+1].id=='Ehrin/custom_eq_560.jsfx' and not hits['A/B'] and not hits['550A Band Pass'])
     for _,size in ipairs({{1920,1080},{1366,768},{1280,720}})do
      local z=(size[2]-48)/panel.h
      local rect,set,draw=gfx.rect,gfx.set,gfx.drawstr
      local seam,reference,rgb
      gfx.set=function(r,g,b,a)rgb={r,g,b,a};set(r,g,b,a)end
      gfx.rect=function(x,y,w,h,...)
       if w==108*z and y==258*z then reference=rgb;assert(h==2*z)end
       if w==108*z and y>=472*z and y<477*z then
        assert(not seam and reference and h==2*z)
        for i=1,4 do assert(rgb[i]==reference[i])end
        seam={y,y+h}
       end
       rect(x,y,w,h,...)
      end
      gfx.drawstr=function(str,...)assert(str~='560' and str~='In');draw(str,...)end
      hits={};ui.draw(m,tr,0,0,z)
      gfx.rect,gfx.set,gfx.drawstr=rect,set,draw
      assert(seam and seam[1]>=hits['EQ in'].box[2]+hits['EQ in'].box[4] and seam[2]<hits.Routing.box[2])
      local bottom=260*z
      for i,hz in ipairs({'16k','8k','4k','2k','1k','500','250','125','63','31'})do
       local h=assert(hits['560 '..hz..' Hz'])
       assert(h.horizontal and h.box[2]>=bottom and h.box[1]+h.box[3]<=84*z+.001)
       bottom=h.box[2]+h.box[4]
       for _,v in ipairs({-12,-4,0,4,12})do assert(h.fromFraction(h.toFraction(v))==v)end
       h.set(i-5);assert(R.TrackFX_GetParam(tr,eq,i-1)==i-5)
      end
      assert(bottom<=hits['EQ in'].box[2]+.001)
      for _,i in ipairs({1,3,4})do assert(hits['EQ in'].box[i]==hits.Sends.box[i])end
      hits['EQ in'].click();assert(not R.TrackFX_GetEnabled(tr,eq))
      ui.draw(m,tr,0,0,z);hits['EQ in'].click();assert(R.TrackFX_GetEnabled(tr,eq))
     end
     hits={};ui.draw(m,tr,0,0,1)
    else
    local rowY=278
    local row={'A/B','LF shelf','HF shelf','EQ in'}
    if variant==0 then
     row[5]='550A Band Pass'
     local bp=assert(hits[row[5]])
     local before=M.classic_read(tr,m,1,9)
     bp.click()
     assert(M.classic_read(tr,m,1,9)==1-before)
    else assert(not hits['550A Band Pass']) end
    for i,name in ipairs(row)do
     local box=hits[name].box
     assert(box[1]==2+(i-1)*(variant==0 and 21 or 27) and box[2]==rowY and box[3]==(variant==0 and 19 or 23) and box[4]==23)
    end
    assert(hits['HF gain'].box[3]>=40 and hits['HF frequency'].box[3]>=26)
    for _,band in ipairs(variant==0 and {'HF','MF','LF'} or {'HF','HM','LM','LF'})do
     local gain,freq=hits[band..' gain'].box,hits[band..' frequency'].box
     assert(math.abs(gain[1]-freq[1])<.00001 and math.abs(gain[3]-freq[3])<.00001)
     assert(math.abs(gain[2]+gain[4]-freq[2])<.00001)
     assert(math.abs(gain[4]-freq[4])<.00001 and math.abs(gain[4]*2-gain[3])<.00001)
    end
    end
    assert(hits.REC.box[2]==575 and hits.REC.box[1]>=12)
    assert(hits.Solo.box[2]>=hits.Sends.box[2]+hits.Sends.box[4]+(tr==b and 3 or 8))
    assert(hits.REC.box[1]<hits.Level.box[1] and hits.REC.box[2]>hits.Mute.box[2])
    if tr==b then
     assert(hits.Solo.box[1]<hits.Mute.box[1] and hits.Solo.box[2]==hits.Mute.box[2])
     for _,name in ipairs({'Gain','Level','Pan'})do
      assert(hits[name].box[2]==537)
      local box=hits['Edit '..name].box;assert(box[2]+box[4]==hits.REC.box[2])
     end
    else
     local rail=hits.Level.box
     local gain,pan=hits.Gain.box,hits.Pan.box
     assert(gain[1]==19 and gain[2]==341 and pan[1]==4 and pan[2]==388)
     assert(rail[2]==gain[2]+gain[4]+2)
     assert(hits['Edit Gain'].box[2]+hits['Edit Gain'].box[4]<rail[2])
     for _,name in ipairs({'Pan','Edit Pan'})do
      local box=hits[name].box;assert(box[1]+box[3]<rail[1])
     end
     assert(hits.Solo.box[1]==84 and hits.Mute.box[1]==84 and hits.Solo.box[2]<hits.Mute.box[2])
    end
    if tr==t then
    local angles={};local blit=gfx.blit
    gfx.blit=function(slot,scale,angle)if slot==304 or slot==307 or slot==308 then angles[slot]=angle end end
    dragKey=hits['LF frequency'].key;dragFraction=.333
    local control=hits['LF frequency']
    ui.draw(m,tr,0,0,1)
    assert(math.abs(angles[307]-(math.atan(-34*math.cos(math.pi*(control.value-control.lo)/(control.hi-control.lo)),-(4+18*math.sin(math.pi*(control.value-control.lo)/(control.hi-control.lo))))-math.pi))<.00001)
    dragKey=hits.Gain.key;ui.draw(m,tr,0,0,1)
    assert(math.abs(angles[304]-(dragFraction-.5)*math.pi*1.5)<.00001)
    dragKey=nil
    -- Every labelled detent uses the printed scale's angular mapping.
    for _,name in ipairs({'LF frequency','LF gain'})do
     local c=hits[name]
     for n=c.lo,c.hi do
      c.set(n);ui.draw(m,tr,0,0,1)
      local f=(n-c.lo)/(c.hi-c.lo)
      local expected=name=='LF gain' and (f-.5)*math.pi*1.5 or math.atan(-34*math.cos(math.pi*f),-(4+18*math.sin(math.pi*f)))-math.pi
      assert(math.abs(angles[name=='LF gain' and 308 or 307]-expected)<.00001)
     end
     c.set(c.default)
    end
    gfx.blit=blit
    end
   end
   if m=='API' and tr==b then
    for _,control in ipairs({{'KNEE',8,3},{'THRUST',9,3},{'TYPE',7,2},{'Comp in',10,2}}) do
     local title,p,count=table.unpack(control)
     for step=1,count do
      local before=R.TrackFX_GetParam(tr,comp,p)
      hits[title].click();ui.draw(m,tr,0,0,1)
      assert(R.TrackFX_GetParam(tr,comp,p)==(before+1)%count)
     end
    end
   end
   if variant==1 then hits['HM frequency'].set(2);assert(R.TrackFX_GetParam(tr,eq,15)==2);assert(not hits.A and not hits.B);hits['A/B'].click();assert(R.TrackFX_GetParam(tr,eq,0)==0);ui.draw(m,tr,0,0,1);hits['A/B'].click();assert(R.TrackFX_GetParam(tr,eq,0)==1);assert(R.TrackFX_GetParam(tr,eq,15)==2)end
  end
 end
end
switch('610');assert(R.TrackFX_GetParam(t,M.stage_find(t,'610','input'),0)==5)
local read=R.GetMediaTrackInfo_Value
R.GetMediaTrackInfo_Value=function(tr,key)if key=='I_FXEN' then return tr.chain or 1 end return read(tr,key) end
R.SetMediaTrackInfo_Value=function(tr,key,v)assert(key=='I_FXEN');tr.chain=v end
local active=M.classic_find(t,'610A-EQ')
assert(R.TrackFX_GetEnabled(t,active))
R.TrackFX_SetEnabled(t,manual,false)
assert(M.plugins_enabled(t));M.set_plugins_enabled(t,false)
assert(not M.plugins_enabled(t) and R.TrackFX_GetEnabled(t,active))
M.set_plugins_enabled(t,true);assert(M.plugins_enabled(t) and not R.TrackFX_GetEnabled(t,manual))
for i=0,#t.fx-1 do R.TrackFX_SetEnabled(t,i,false) end
assert(M.plugins_enabled(t),'An enabled chain stays lit with all inserts bypassed')
for _,on in ipairs({false,true})do
 M.set_plugins_enabled(t,on)
 assert(M.plugins_enabled(t)==on and t.chain==(on and 1 or 0))
 assert(M.plugin_lamp(t)==(on or 'bypass'))
 for i=0,#t.fx-1 do assert(not R.TrackFX_GetEnabled(t,i),'Chain toggle enabled an insert')end
end
local empty=track('normal')
assert(M.plugins_enabled(empty) and not M.plugin_lamp(empty))
M.set_plugins_enabled(empty,false);assert(not M.plugins_enabled(empty) and not M.plugin_lamp(empty))
M.set_plugins_enabled(empty,true);assert(M.plugins_enabled(empty))
-- Restore the manual insert for the mode rollback test.
R.TrackFX_SetEnabled(t,manual,true)
local hw=dofile(dir..'ui2448.lua')({R=R,E=M},noop,noop)
for _,v in ipairs({{{10,25,60},255},{{255,245,175},0},{{0,0,255},255},{{0,255,0},0}})do
 t.color=v[1];local ink,dark=hw.nameplate(t,0,0,100,22)
 assert(ink[1]==v[2] and dark==(v[2]==0))
end
local named=R.TrackFX_GetNamedConfigParm
local comp=R.TrackFX_AddByName(master,'JS: test')
R.TrackFX_SetParam(master,comp,10,1);R.TrackFX_SetParam(master,comp,12,7.25)
R.TrackFX_GetNamedConfigParm=function(tr,i,k)if k=='GainReduction_dB' then return true,'-7.25' end return named(tr,i,k) end
assert(M.classic_reduction(master,comp)==7.25)
R.TrackFX_SetParam(master,comp,5,0);assert(M.classic_reduction(master,comp,5)==0)
R.TrackFX_SetParam(master,comp,5,1);assert(M.classic_reduction(master,comp,5)==7.25)
R.TrackFX_SetEnabled(master,comp,false);assert(M.classic_reduction(master,comp)==0)
R.TrackFX_GetNamedConfigParm=named
local rollback=M.mode_begin('ISA',0);M.mode_step(rollback);M.mode_rollback(rollback);assert(M.mode()=='610' and t.fx[manual+1].on)
M.sync_classic_tracks(0);local n=track('bus');tracks[3]=n;state=state+1;M.sync_classic_tracks(0)
assert(M.classic_find(n,'176-Bus')>=0 and M.classic_find(n,'610A-EQ')>=0)
-- Inspect the source artwork once and require one finished cap per live draw.
do
 local counts={[1016]=0,[302]=0,[668]=0}
 local red,draws
 gfx={dest=-1,setimgdim=noop,loadimg=function(id)return id end,
  set=function(r)red=r end,
  blit=function(id)
   assert(gfx.dest==-1 and counts[id])
   draws=draws+1
  end,
  rect=function(x,y,w,h)
   local id=gfx.dest
   if id==-1 then assert(w/h==24/36 or math.abs(w/h-24/36)<1e-6,'only 80 shadows are live')
   elseif id==302 then
    assert(x==855 and w==56 and y+h/2==642)
    counts[id]=counts[id]+1
   elseif id==1016 and h==5 then
    assert(x==6 and w==108)
    counts[id]=counts[id]+1
   elseif id==668 and y==54 then
    assert((red<.1)==(x>=4 and x<62))
    counts[id]=counts[id]+1
   end
  end}
 local out={}
 dofile(dir..'ui80.lua')({outputArt=out,gradient=noop,E=M,R=R})
 local api=dofile(dir..'ui2448.lua')({E=M,R=R},noop,noop,dir)
 local metal=dofile(dir..'metal737.lua')
 for _,size in ipairs({{1920,1080},{1366,768},{960,640},{3840,2160}})do
  local h=size[2]-43
  for _,db in ipairs({-90,0,12})do
   draws=0
   out.level80(10,10,138*h/940,149*h/940,db,h/940,'live')
   api.fader(10,10,70*h/621,211*h/621,db,'live')
   metal.fader(10,100-db,h/2172)
   assert(draws==3 and gfx.dest==-1)
  end
 end
 assert(counts[1016]==2 and counts[302]==2 and counts[668]==66)
 print('PASS: 80, API and Avalon bake indicators once and reuse the artwork')
end
""")
print('PASS: all Lua scripts compile; 10 panels rendered with mock host, every visible control bound, parameters, bus eligibility, API A/B, mode recall, rollback, new-track insertion and standalone ownership verified.')
