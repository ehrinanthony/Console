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
local noop=function()end
gfx=setmetatable({texth=10,loadimg=function(slot)return slot end,measurestr=function()return 9 end},{__index=function()return noop end})
local hits={}
local picked,shown,folderRight,inputLeft
local applyEdit,dragKey,dragFraction
local ui=dofile(dir..'classic_ui.lua')({E=M,R=R,drag_fraction=function(key)if key==dragKey then return dragFraction end end,utility_icon=make_icons(noop),text=function(v)shown=v end,folder_icon=function(t,x,y,w,h)folderRight=x+w end,input_selector=function(t,x)picked=t;inputLeft=x end,edit_volume=noop,edit_pan=noop,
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
local sub=track();sub.name='Sub-Master';sub.ext['P_EXT:EhrinStageMixer.role']='normal'
for _,classic in ipairs({'610','API','A-Range','ISA'})do
 mode=classic;assert(roles.is_sub(sub) and roles.classic_bus(sub))
 roles.toggle_bus(sub);assert(roles.is_sub(sub) and roles.is_bus(sub))
 roles.classic_stage(sub,classic);assert(roles.classic_find(sub,roles.classics[classic][2])>=0)
 assert(not roles.classic_bus(master))
end
mode=''
local manual=R.TrackFX_AddByName(t,'JS: Ehrin Classics/610A-EQ.jsfx')
local function switch(m)local job=M.mode_begin(m,0);while not M.mode_step(job)do end;M.mode_finish(job)end
for _,m in ipairs({'610','API','A-Range','ISA'})do
 switch(m);local ids=M.classics[m]
 hits={};ui.master_output(m,master,'volume',0,0,70,200,1)
 assert(hits.Volume and hits.Volume.kind==(m=='610' and 'knob' or 'fader'))
 ui.master_output(m,master,'pan',0,0,40,40,1);assert(hits.Pan)
 if m=='610' or m=='API' or m=='A-Range' or m=='ISA' then
  M.meter_read=function()return {}end;R.GetToggleCommandState=function()return 0 end
  assert(ui.master(m,master,0,0,1)==layouts[m..'-input'].h)
  if m=='API' then for _,name in ipairs({'MONO','MUTE'})do assert(hits[name].box[3]==20 and hits[name].box[4]==20)end end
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
   assert(hits.Reset.box[3]==48 and hits.Reset.box[4]==28)
  end
  for _,key in ipairs({'Volume','Pan','MUTE','MONO','Reset','Select Master','Routing','Sends','Plugins'})do assert(hits[key] or (key=='Reset' and hits.RESET),key)end
 end
 for _,tr in ipairs({t,b})do
  local eq=M.classic_find(tr,ids[1]);local comp=M.classic_find(tr,ids[2])
  assert(eq>=0 and (comp>=0)==(tr==b) and t.fx[manual+1].on)
  for variant=0,(m=='API' and 1 or 0)do
   if m=='API' then M.classic_write(tr,m,1,0,variant)end
   hits={};ui.draw(m,tr,0,0,1)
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
   R.GetMediaTrackInfo_Value=read;picked=nil;ui.draw(m,tr,0,0,1);assert(not picked and not folderRight)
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
   end
   local gain=hits.Gain or hits['Input drive'] or hits['Input gain']
   assert(gain.lo==(m=='ISA' and -24 or 0) and gain.hi==(m=='ISA' and 24 or 20))
   hits['Edit '..gain.label].doubleClick()
   assert(not applyEdit('invalid'));assert(applyEdit('5'))
   assert(R.TrackFX_GetParam(tr,eq,m=='610' and 4 or m=='API' and 22 or 16)==5)
   if tr==b then (hits.Ratio or hits['Compression ratio']).set(3);assert(R.TrackFX_GetParam(tr,comp,2)==3)end
   if m=='API' then
    for _,name in ipairs({'LF gain','LF frequency','HF gain','HF frequency'})do
     local box=hits[name].box;assert(math.abs(box[1]+box[3]/2-panel.w/2)<.00001)
    end
    assert(hits['LF frequency'].dragSteps==(variant==0 and 4 or 6))
    assert(hits['LF gain'].dragSteps==10 and not hits.Gain.dragSteps and not hits.Pan.dragSteps)
    if hits.Level.kind=='fader' then local box=hits.Level.box;assert(math.abs(box[1]+box[3]/2-panel.w/2)<.00001)end
    for i,name in ipairs({'Routing','Polarity','Plugins','Sends'})do
     local box=hits[name].box;assert(box[1]+box[3]/2==13.5+(i-1)*27)
    end
    if tr==b then
     assert(hits.Solo.box[1]+hits.Solo.box[3]/2==40.5)
     assert(hits.Mute.box[1]+hits.Mute.box[3]/2==67.5)
    end
    local rowY=tr==b and 451 or 278
    for i,name in ipairs({'A/B','LF shelf','HF shelf','EQ in'})do
     local box=hits[name].box
     assert(box[1]==2+(i-1)*27 and box[2]==rowY and box[3]==23 and box[4]==23)
    end
    assert(hits['HF gain'].box[3]>=40 and hits['HF frequency'].box[3]>=26)
    for _,band in ipairs(variant==0 and {'HF','MF','LF'} or {'HF','HM','LM','LF'})do
     local gain,freq=hits[band..' gain'].box,hits[band..' frequency'].box
     assert(math.abs(gain[1]-freq[1])<.00001 and math.abs(gain[3]-freq[3])<.00001)
     assert(math.abs(gain[2]+gain[4]-freq[2])<.00001)
     assert(math.abs(gain[4]-freq[4])<.00001 and math.abs(gain[4]*2-gain[3])<.00001)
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
    else assert(hits.Solo.box[1]==hits.Mute.box[1] and hits.Solo.box[2]<hits.Mute.box[2])end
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
switch('610');assert(R.TrackFX_GetParam(t,M.classic_find(t,'610A-EQ'),4)==5)
local read=R.GetMediaTrackInfo_Value
R.GetMediaTrackInfo_Value=function(tr,key)if key=='I_FXEN' then return tr.chain or 1 end return read(tr,key) end
R.SetMediaTrackInfo_Value=function(tr,key,v)assert(key=='I_FXEN');tr.chain=v end
local active=M.classic_find(t,'610A-EQ')
R.TrackFX_SetEnabled(t,manual,false)
assert(M.plugins_enabled(t));M.set_plugins_enabled(t,false)
assert(not M.plugins_enabled(t) and R.TrackFX_GetEnabled(t,active))
M.set_plugins_enabled(t,true);assert(M.plugins_enabled(t) and not R.TrackFX_GetEnabled(t,manual))
for i=0,#t.fx-1 do R.TrackFX_SetEnabled(t,i,false) end
assert(not M.plugins_enabled(t));M.set_plugins_enabled(t,true)
assert(M.plugins_enabled(t) and R.TrackFX_GetEnabled(t,manual) and R.TrackFX_GetEnabled(t,active))
for i=0,#t.fx-1 do local fam=M.fx_family(t,i);assert(not fam or fam=='610' or not R.TrackFX_GetEnabled(t,i))end
local hw=dofile(dir..'ui2448.lua')({R=R,E=M},noop,noop)
for _,v in ipairs({{{10,25,60},255},{{255,245,175},0},{{0,0,255},255},{{0,255,0},0}})do
 t.color=v[1];local ink,dark=hw.nameplate(t,0,0,100,22)
 assert(ink[1]==v[2] and dark==(v[2]==0))
end
local named=R.TrackFX_GetNamedConfigParm
local comp=R.TrackFX_AddByName(master,'JS: test')
R.TrackFX_SetParam(master,comp,10,1)
R.TrackFX_GetNamedConfigParm=function(tr,i,k)if k=='GainReduction_dB' then return true,'-7.25' end return named(tr,i,k) end
assert(M.classic_reduction(master,comp)==7.25)
R.TrackFX_SetParam(master,comp,5,0);assert(M.classic_reduction(master,comp,5)==0)
R.TrackFX_SetParam(master,comp,5,1);assert(M.classic_reduction(master,comp,5)==7.25)
R.TrackFX_SetEnabled(master,comp,false);assert(M.classic_reduction(master,comp)==0)
R.TrackFX_GetNamedConfigParm=named
local rollback=M.mode_begin('ISA',0);M.mode_step(rollback);M.mode_rollback(rollback);assert(M.mode()=='610' and t.fx[manual+1].on)
M.sync_classic_tracks(0);local n=track('bus');tracks[3]=n;state=state+1;M.sync_classic_tracks(0)
assert(M.classic_find(n,'176-Bus')>=0 and M.classic_find(n,'610A-EQ')>=0)
""")
print('PASS: all Lua scripts compile; 10 panels rendered with mock host, every visible control bound, parameters, bus eligibility, API A/B, mode recall, rollback, new-track insertion and standalone ownership verified.')
