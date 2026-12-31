"""Drive the real Console frame and exercise Custom Tape navigation and hit regions."""
from pathlib import Path
import sys
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tests/python-deps'))
from lupa.lua54 import LuaRuntime
lua=LuaRuntime()
lua.globals().dir=(root/'Package/Scripts/Ehrin Stage Mixer').as_posix()+'/'
host=(root/'tests/ehrin_load_check.py').read_text().split('lua.execute("""',1)[1].split('local shown',1)[0]
host=host.replace("dofile(dir..'Ehrin Stage Mixer.lua')","")
source=(Path(lua.globals().dir)/'Ehrin Stage Mixer.lua').read_text(encoding='utf-8-sig')
lua.globals().script=source.replace(' E.end_frame() -- Never reuse',' observe(hits,channels,viewW); E.end_frame() -- Never reuse')
lua.execute(host+"""
tracks={tracks[1],tracks[2],tracks[3]}
local original=reaper.GetSetMediaTrackInfo_String
reaper.GetSetMediaTrackInfo_String=function(t,k,v,set)
 if k=='P_EXT:EhrinStageMixer.tapeChoice' then
  if set then t.choice=v;state=state+1 end
  return true,t.choice or ''
 end
 if k=='P_EXT:EhrinStageMixer.excludeTape' then
  if set then t.skip=v;state=state+1 end
  return true,t.skip or ''
 end
 if k~='P_EXT:EhrinStageMixer.globalTapeView' then return original(t,k,v,set)end
 if set then t.page=v;state=state+1 end
 return true,t.page or ''
end
local hits,strips={},{}
function observe(items,channels,w)
 hits={};strips={}
 for _,ch in ipairs(channels)do strips[ch.track.id]=ch end
 for _,v in ipairs(items)do if v.key then hits[v.key]=v end end
end
assert(load(script,'@'..dir..'Ehrin Stage Mixer.lua'))()
engine.sync_classic_tracks=noop;engine.pending_tracks=zero
engine.track_mode=function(t)return t==tracks[3] and '80' or 'Drums' end
local oldName=reaper.GetTrackName
reaper.GetTrackName=function(t)
 if t==tracks[2] then return true,'Sub-Master' end
 return oldName(t)
end
local narrow=false
engine.narrow=function(t)return narrow and t==tracks[1]end
local function step(cap)
 gfx.mouse_cap=cap;clock=clock+.3;boundary=nil;nextFrame()
end
local function button(s)return hits['#1:'..s]end
local function click()
 local b=assert(hits['#0:viewTape'],'master toggle')
 gfx.mouse_x=b.x+b.w/2;gfx.mouse_y=b.y+b.h/2
 step(0);step(1);step(0);step(0)
end
local function focus(x)
 gfx.mouse_x=x;gfx.mouse_y=110;step(0);step(0)
end
for _,size in ipairs({{1920,1080},{1366,768},{1280,720}})do
 gfx.w,gfx.h=size[1],size[2]
 state=state+1;focus(35)
 local lower={}
 for _,key in ipairs({'volume','pan','routing','plugins','solo','mute','record','sends','monitor','polarity','select'})do
  lower[key]=assert(button(key),key)
 end
 assert(not button('viewTape') and not button('viewChannel') and button('customIncomp'))
 local full=strips[1].w
 assert(math.abs(strips[2].w-2*full)<.1 and strips[3].mode=='80')
 narrow=true;state=state+1;focus(gfx.w-45)
 assert(strips[1].narrow)
 click()
 full=full*200/164
 for i=1,3 do
  assert(not strips[i].narrow and math.abs(strips[i].w-full)<.1 and strips[i].mode=='Drums',i)
 end
 assert(hits['#0:tape_machine'] and hits['#0:viewTape'] and not hits['#0:volume'])
 assert(master.page=='1' and not tracks[1].page and not tracks[2].page)
 focus(35)
 assert(not button('customIncomp') and not engine.channelSection(tracks[1],50,120))
 for k in pairs(lower)do if k~='select' then assert(not button(k),k) end end
 local function press(key,id)
  local h=assert(hits['#'..(id or 1)..':tape_'..key],key)
  gfx.mouse_x=h.x+h.w/2;gfx.mouse_y=h.y+h.h/2
  step(0);step(1);step(0);step(0)
 end
 assert(button('tape_input') and button('tape_page2') and not button('tape_page3') and button('select'))
 local oldMenu=gfx.showmenu
 gfx.showmenu=function(menu)assert(menu:find('Follow Master',1,true));return 1 end
 press('machine')
 press('page2')
 assert(not button('tape_wow') and not button('tape_noise') and button('tape_stereo'))
 gfx.showmenu=function(menu)assert(menu:match('^!Follow Master'));return 3 end
 press('machine')
 assert(button('tape_wow') and button('tape_noise'))
 press('page1');gfx.showmenu=oldMenu
 local monitorY=button('tape_monitor1').y
 assert(not button('tape_speed') and not button('tape_formula') and not button('tape_machineSelect'))
 assert(not button('tape_last') and not button('tape_reset') and not hits['#0:tape_reset'])
 assert(not button('tape_open') and not button('tape_setup'))
 assert(button('tape_enabled').x>button('tape_machine').x+button('tape_machine').w)
 local before=button('tape_input').value
 local knob=button('tape_input')
 gfx.mouse_x=knob.x+knob.w/2;gfx.mouse_y=knob.y+knob.h/2
 step(0);step(1);gfx.mouse_y=gfx.mouse_y+(before>6 and 20 or -20);step(1);step(0);step(0)
 assert(button('tape_input').value~=before and tracks[1].D_VOL==1)
 local adjusted=button('tape_input').value
 assert(button('tape_high') and not button('tape_wow'))
 press('page2')
 assert(not button('tape_input') and button('tape_memory') and not button('tape_high'))
 assert(button('tape_monitor1').y==monitorY and not button('tape_speed') and not button('tape_formula'))
 press('mode2');assert(playing==0)
 press('slot12');assert(button('tape_slot24'))
 local menu=gfx.showmenu
 gfx.showmenu=function()return 10 end
 press('assign')
 assert(math.abs(strips[1].w-full*87/200)<1 and button('tape_assign') and not button('tape_machine'))
 assert(strips[2].x>=strips[1].x+strips[1].w-1 and button('select'))
 gfx.showmenu=function()return 1 end
 press('assign');gfx.showmenu=menu
 assert(math.abs(strips[1].w-full)<1 and button('tape_slot24'))
 focus(strips[2].x+20)
 assert(hits['#2:tape_slot24'] and not hits['#2:tape_wow'] and not hits['#2:volume'] and not hits['#2:customIncomp'])
 press('page1',2)
 focus(20);assert(button('tape_high') and button('tape_input').value==adjusted)
 focus(strips[3].x+20);assert(hits['#3:tape_high'])
 press('page2',3)
 focus(20);assert(button('tape_memory'))
 press('page1');assert(button('tape_input'))
 focus(strips[2].x+20);assert(hits['#2:tape_input'])
 focus(gfx.w-45)
 click();focus(35)
 full=full*164/200
 assert(strips[1].narrow and strips[3].mode=='80' and math.abs(strips[2].w-2*full)<.1)
 narrow=false;state=state+1;focus(35)
 assert(button('customIncomp') and master.page=='')
 print('PASS: global Custom master Tape toggle and two pages, narrow override, shared page and independent input and no hidden controls',gfx.w,gfx.h)
end
-- Exercise the real strip callbacks, including host state persistence.
local R=reaper
local fx={}
local target=tracks[1]
local function intercept(name,fn)
 local previous=R[name]
 R[name]=function(t,...)
  if t==target then return fn(...) end
  return previous(t,...)
 end
end
intercept('TrackFX_GetCount',function()return #fx end)
intercept('TrackFX_GetNumParams',function()return 43 end)
intercept('TrackFX_AddByName',function(name,rec,where)
 assert(name=='JS: Ehrin/Console_Tape.jsfx' and not rec and where==-1)
 fx[#fx+1]={};return #fx-1
end)
intercept('TrackFX_GetNamedConfigParm',function()return true,'Ehrin/Console_Tape.jsfx'end)
intercept('TrackFX_GetParam',function(i,n)return fx[i+1][n] or 0 end)
intercept('TrackFX_SetParam',function(i,n,v)fx[i+1][n]=v;return true end)
intercept('TrackFX_GetEnabled',function(i)return fx[i+1].enabled end)
intercept('TrackFX_SetEnabled',function(i,v)fx[i+1].enabled=v end)
focus(gfx.w-45);click();focus(30)
assert(#fx==0)
button('tape_enabled').click();step(0)
assert(#fx==1 and fx[1].enabled and fx[1][11]==1)
-- Count only selectable items and disabled section headings, never submenu titles.
do
 local old=gfx.showmenu
 local menuIndex=0
 gfx.showmenu=function(menu)
  local plain=menu:gsub('!','')
  assert(plain:find('>Dragon|1.875 IPS  /  ZX Metal|1.875 IPS  /  EX-II|<1.875 IPS  /  SX',1,true))
  assert(plain:find('>424 MkIII|3.75 IPS  /  Type II|<1.875 IPS  /  Type II',1,true))
  assert(plain:find('#Open Reel|A800|A820|ATR-102|J37|>MM-1200',1,true))
  assert(not plain:find('Revox') and not plain:find('Tascam'))
  return menuIndex
 end
 for index,id in ipairs({0,0,1,2,3,4,5,13,6,18,7,14,0,8,16,17,9,12,19,20,21,22,0,10,11,15,1})do
  if id>0 then
   menuIndex=index==27 and 3 or index
   button('tape_machine').click();step(0)
   assert(fx[1][0]==id-1,'Wrong profile '..id)
  end
 end
 assert(not button('tape_profile'))
 for _,case in ipairs({{7,13},{9,18},{11,14},{14,16},{25,15},{19,20}})do
  menuIndex=case[1]
  button('tape_machine').click();step(0)
  local modelMenu=gfx.showmenu
  gfx.showmenu=function(rows)
   assert(rows:sub(1,1)=='!' and not rows:find('>') and not rows:find('Follow Master'))
   return 2
  end
  assert(button('tape_profile')).click();step(0)
  assert(fx[1][0]==case[2]-1)
  gfx.showmenu=function(rows)assert(rows:find('|!',1,true));return 0 end
  button('tape_profile').click();step(0)
  assert(fx[1][0]==case[2]-1)
  gfx.showmenu=modelMenu
 end
 menuIndex=3;button('tape_machine').click();step(0)
 gfx.showmenu=old
 print('PASS: all 22 profiles selectable from 13 models')
end
button('tape_input').set(5);step(0)
assert(fx[1][1]==5 and fx[1][2]==-5)
button('tape_page2').click();step(0)
button('tape_mode1').click();step(0)
assert(fx[1][11]==0)
 local choose=gfx.showmenu
 gfx.showmenu=function(menu)assert(menu:find('A800 Economy',1,true));return 27 end
 button('tape_machine').click();step(0)
 assert(fx[1][38]==1)
 button('tape_machine').click();step(0)
 assert(fx[1][38]==0)
 gfx.showmenu=function(menu)assert(menu:find('Stereo Bleed Only',1,true));return 28 end
 button('tape_machine').click();step(0)
 assert(fx[1][39]==1)
 button('tape_machine').click();step(0)
 assert(fx[1][39]==0)
 gfx.showmenu=choose
local engine2=dofile(dir..'tape_engine.lua')(R)
local saved=engine2.state(R.GetTrackGUID(target),target)
assert(saved.input==5 and saved.output==-5 and saved.enabled)
button('tape_enabled').click();step(0)
assert(not fx[1].enabled)
button('tape_enabled').click();step(0)
assert(#fx==1 and fx[1].enabled)
print('PASS: Tape insert, bypass, reuse, linked trims, Studio/Physical and recall')
-- Shared identity, opt-in state and restoration of user performance flags.
local fake,tracks={},{{id='a',bits=1},{id='b',bits=2},{id='c',bits=0}}
local serial=0
function fake.genGuid()serial=serial+1;return ('{AC%05X}'):format(serial)end
function fake.TrackFX_GetCount(t)return t.fx and 1 or 0 end
function fake.TrackFX_AddByName(t)t.fx={};return 0 end
function fake.TrackFX_GetNamedConfigParm()return true,'Ehrin/Console_Tape.jsfx'end
function fake.TrackFX_GetEnabled(t)return t.on end
function fake.TrackFX_SetEnabled(t,f,v)t.on=v end
function fake.TrackFX_GetParam(t,f,n)return t.fx[n] or 0 end
function fake.TrackFX_SetParam(t,f,n,v)t.fx[n]=v end
function fake.GetMediaTrackInfo_Value(t,k)assert(k=='I_PERFFLAGS');return t.bits end
function fake.SetMediaTrackInfo_Value(t,k,v)assert(k=='I_PERFFLAGS');t.bits=v end
function fake.GetSetMediaTrackInfo_String(t,k,v,set)if set then t[k]=v end;return true,t[k] or '' end
function fake.GetTrackGUID(t)return t.id end
function fake.ValidatePtr2()return true end
function fake.time_precise()return 0 end
function fake.CountTracks()return #tracks end
function fake.GetTrack(_,i)return tracks[i+1]end
local E=dofile(dir..'tape_engine.lua')(fake)
local bank={}
for i,t in ipairs(tracks)do
 local a=E.state(t.id,t)
 E.set(a,'enabled',true);E.set(a,'group',i==3 and 3 or 2);bank[i]=a
end
local a,b,c=table.unpack(bank)
assert(a.reel>0 and b.reel==a.reel and b.track==2 and c.reel~=a.reel)
E.set(a,'economy',true)
assert(a.economy and b.economy and not c.economy)
assert(a.t.fx[38]==1 and b.t.fx[38]==1)
E.set(b,'economy',false)
assert(not a.economy and not b.economy)
E.set(a,'crosstalk',true)
assert(a.crosstalk and b.crosstalk and not c.crosstalk)
assert(tracks[1].bits==3 and tracks[2].bits==2 and tracks[3].bits==0)
E.set(b,'localBleed',true)
assert(a.localBleed and b.localBleed and not c.localBleed)
assert(tracks[1].bits==1 and tracks[2].bits==2 and a.t.fx[39]==1)
E.set(a,'localBleed',false)
assert(tracks[1].bits==3 and tracks[2].bits==2 and b.t.fx[39]==0)
E.set(a,'enabled',false);assert(tracks[1].bits==1)
E.set(a,'enabled',true);assert(tracks[1].bits==3)
E.set(b,'crosstalk',false)
assert(tracks[1].bits==1 and tracks[2].bits==2 and not a.crosstalk)
E.set(a,'crosstalk',true);E.set(a,'group',0)
assert(a.reel==0 and tracks[1].bits==1 and b.crosstalk and c.group==3)
local masterTrack={id='master'}
function fake.GetMasterTrack()return masterTrack end
E.set(E.state(masterTrack.id,masterTrack),'enabled',true)
assert(not masterTrack.fx)
for n=4,27 do tracks[n]={id=tostring(n),bits=0}end
local function masterState()return E.controller(masterTrack)end
E.set(a,'machine',6)
local preset=E.state(tracks[4].id,tracks[4])
E.set(preset,'machine',11)
assert(not tracks[4].fx and not preset.follow)
E.set(masterState(),'machine',5)
assert(a.machine==6 and b.group==2 and c.group==3 and not tracks[4].fx and masterState().count==23)
for i=1,4 do E.set(E.state(tracks[i].id,tracks[i]),'follow',true)end
E.set(masterState(),'machine',1)
assert(not masterTrack.fx and masterState().count==27 and not masterState().enabled)
for i,t in ipairs(tracks)do
 assert(t.fx[18]==(i-1)%24+1 and t.fx[26]==(i>24 and 24 or 0))
 assert(t.fx[17]==1 and t.fx[25]==a.reel and t.on==(i<=3))
end
E.set(masterState(),'enabled',true)
E.set(b,'input',4);E.set(masterState(),'noise',true)
for i,t in ipairs(tracks)do
 local level=i==2 and 4 or 0
 assert(t.fx[1]==level and t.fx[2]==-level and t.fx[9]==1 and t.on)
end
assert(masterState().mixed.input and masterState().enabled)
E.set(masterState(),'input',2)
assert(not masterState().mixed.input and a.input==2 and b.input==2 and b.output==-2)
E.set(b,'machine',6);assert(b.group==0 and a.machine==1 and c.machine==1)
E.set(masterState(),'machine',8)
assert(b.machine==6 and b.group==0 and masterState().count==26)
E.set(b,'enabled',false);assert(masterState().enabled,'Independent bypass changed Tape light')
E.set(b,'enabled',true)
assert(c.track==2 and tracks[4].fx[26]==2 and tracks[27].fx[26]==24)
E.set(masterState(),'mix',42);assert(a.mix==42 and c.mix==42 and b.mix==100)
E.set(b,'group',1);assert(b.bank==0 and b.track==2 and b.mix==100 and b.machine==8)
function fake.IsTrackSelected(t)return t==tracks[2] or t==tracks[3]end
function fake.CountSelectedTracks()return 2 end
function fake.GetSelectedTrack(_,i)return tracks[i+2]end
E.set(b,'enabled',false);assert(not b.enabled and not c.enabled and a.enabled and not masterState().enabled)
E.set(c,'enabled',true);assert(b.enabled and c.enabled and masterState().enabled)
E.set(a,'enabled',false);assert(not a.enabled and b.enabled and c.enabled)
E.set(masterState(),'enabled',false)
for _,t in ipairs(tracks)do assert(not t.on)end
assert(not masterTrack.fx)
function fake.TrackFX_Delete(t,f)assert(t.fx and f==0);t.fx=nil;t.on=false;return true end
E.set(masterState(),'machine',1)
E.set(b,'exclude',true)
assert(b.excluded and not tracks[2].fx and c.track==2 and tracks[25].fx[26]==0)
E.set(c,'enabled',true);assert(c.enabled and not tracks[2].fx)
local reload=dofile(dir..'tape_engine.lua')(fake)
local skipped=reload.state('b',tracks[2])
assert(skipped.excluded)
reload.set(reload.controller(masterTrack),'machine',4)
assert(not tracks[2].fx and tracks[3].fx[18]==2 and reload.controller(masterTrack).count==26)
reload.set(skipped,'group',1)
assert(not skipped.excluded and skipped.track==2 and skipped.machine==4 and not skipped.enabled and tracks[3].fx[18]==3)
print('PASS: Exclusion, slot compaction, reload, master change, selected In and rejoin')
local chain={'before','Ehrin/Console_Tape.jsfx','after'}
local time,revision,recording=1,1,4
local host=setmetatable({
 GetMasterTrack=false,
 CountTracks=function()return 1 end,
 GetTrack=function(_,i)assert(i==0);return tracks[1]end,
 GetProjectStateChangeCount=function()return revision end,
 time_precise=function()return time end,GetPlayStateEx=function()return recording end,
 TrackFX_GetCount=function()return #chain end,
 TrackFX_AddByName=function(t,name,rec,instantiate)
  assert(instantiate==0)
  for i,v in ipairs(chain)do if v=='Ehrin/Console_Tape.jsfx' then return i-1 end end
  return -1
 end,
 TrackFX_GetNamedConfigParm=function(t,f)return true,chain[f+1]end,
 TrackFX_CopyToTrack=function(t,f,to,dest,move)
  assert(move and t==to and t==tracks[1])
  table.insert(chain,dest+1,table.remove(chain,f+1))
 end},{__index=fake})
local ordering=dofile(dir..'tape_engine.lua')(host)
ordering.maintain(0);assert(chain[2]=='Ehrin/Console_Tape.jsfx')
time=2;recording=0;ordering.maintain(0)
assert(chain[2]=='after' and chain[3]=='Ehrin/Console_Tape.jsfx')
chain[4]='new';revision=2;time=3;ordering.maintain(0)
assert(chain[3]=='new' and chain[4]=='Ehrin/Console_Tape.jsfx')
assert(ordering.knobDefault({machine=4},'wow')==.045 and ordering.knobDefault({machine=4},'flutter')==.0225)
print('PASS: Automatic Tape order, recording guard, per-model motion defaults')
local master=function()return reload.controller(masterTrack)end
local function strip(i)return reload.state(tracks[i].id,tracks[i])end
for m=1,22 do
 reload.set(master(),'machine',m)
 local one,two=strip(1),strip(2)
 local stereo=m==6 or m==8 or m==9 or m==12 or m==16 or m==17 or m==18 or m>=19
 for k,v in pairs({input=3,output=5,mix=28,low=2,high=2,cal=-2,bias=3,auto=true,link=true,monitor=2})do
  if k=='monitor' and not reload.sync[m]then v=3 end
  local initial=0
  if type(v)=='boolean' then initial=false end
  if k=='monitor' then initial=1 end
  reload.set(master(),k,initial)
  reload.set(one,k,v)
  local paired=(stereo and k=='monitor') or (m==12 and (k=='input' or k=='output'))
  assert(one[k]==v and two[k]==(paired and v or initial),m..' '..k)
  reload.set(master(),k,v)
  assert(two[k]==v and strip(27)[k]==v)
 end
 reload.set(one,'bias',-1);reload.set(one,'wow',.081)
 assert(two.wow==.081 and strip(27).wow==.081 and two.bias==3 and one.bias==-1)
 if m==1 then reload.set(one,'monitor',3);assert(two.monitor==3)end
 if m==7 or m==14 or m==11 or m==15 then
  local mask=(m==7 or m==14) and 15 or 7
  reload.set(one,'dbxMask',mask)
  assert(two.dbxMask==mask and strip(1+reload.tracks[m]).dbxMask==0)
  reload.set(master(),'dbxMask',mask);assert(strip(27).dbxMask==mask)
  reload.set(master(),'nr',2);assert(two.dbxMask==0 and two.nr==2)
 elseif m==10 then reload.set(one,'nr',2);assert(one.nr==1)
 elseif m>=19 then
  assert(reload.switchOn(one,'encode')==(m>=21) and reload.switchOn(one,'mic')==(m>=21))
  assert(reload.switchOn(one,'decode')==(m==21))
  reload.set(master(),'limiter',2);reload.set(master(),'battery',13)
  assert(two.limiter==2 and strip(27).battery==13)
  reload.set(one,'decode',2);assert(two.decode==2)
 elseif stereo and m~=6 and m~=18 then
  reload.set(one,'nr',4);assert(two.nr==4 and strip(3).nr==1)
 end
end
print('PASS: All 22 profiles, local alignment, master broadcast, monitor selection, NR and bank boundaries')
-- Reflow in both directions. Keep the prefix, pairs, trims and bypass.
for m=1,22 do
 reload.set(master(),'machine',m)
 local w=reload.tracks[m]
 local function verify()
  local offset=0
  for i=1,27 do
   local o=strip(i)
   if o.stereo and offset%w==w-1 then offset=offset+1 end
   assert(o.track==offset%w+1 and o.bank==offset-offset%w, m..' track '..i)
   assert(not o.stereo or o.track<w)
   assert(tracks[i].fx[19]==(o.stereo and 1 or 0))
   offset=offset+(o.stereo and 2 or 1)
  end
  assert(master().banks==math.ceil(offset/w))
 end
 local reel=strip(1).reel
 reload.set(strip(w),'stereo',true);verify()
 assert(strip(w).track==1 and strip(w).bank==w)
 reload.set(strip(2),'stereo',true);verify()
 reload.set(strip(15),'stereo',true);verify()
 reload.set(strip(2),'stereo',false);verify()
 reload.set(strip(15),'stereo',false);verify()
 reload.set(strip(w),'stereo',false);verify()
 assert(reel==strip(27).reel)
end
reload.set(master(),'machine',4)
reload.set(strip(6),'exclude',true)
reload.set(strip(5),'group',0)
reload.set(strip(8),'group',2)
reload.set(strip(7),'bias',2.5)
reload.set(strip(7),'enabled',false)
local oldSlot=strip(8).track
reload.set(strip(3),'stereo',true)
assert(strip(3).track==3 and strip(4).bank==4 and strip(4).track==1)
assert(strip(7).bank==4 and strip(7).track==2 and not strip(7).enabled and strip(7).bias==2.5)
assert(strip(5).group==0 and strip(6).excluded and strip(8).track==oldSlot)
reload.set(strip(3),'stereo',false)
assert(strip(4).track==4 and strip(7).track==1)
reload.set(strip(8),'machine',1)
assert(strip(8).track==1)
for i=9,27 do reload.set(strip(i),'group',2)end
for i=10,15 do reload.set(strip(i),'stereo',true)end
assert(strip(27).bank==24 and strip(27).track==2 and tracks[27].fx[28]>=192)
assert(strip(7).bank==4 and strip(7).bias==2.5)
reload.set(strip(10),'machine',9)
assert(strip(10).stereo and strip(10).bank==2 and strip(10).track==1 and strip(27).bank>2)
reload.set(strip(10),'machine',1)
assert(strip(10).stereo and strip(27).bank==24)
reload.set(strip(2),'stereo',true)
reload.set(strip(4),'stereo',true)
for profile=1,22 do
 reload.set(master(),'machine',profile)
 assert(strip(2).stereo and strip(4).stereo and not strip(3).stereo)
 assert(strip(2).track<reload.tracks[profile] and strip(4).track<reload.tracks[profile])
 assert(strip(10).group==2 and strip(10).machine==1 and strip(10).stereo)
end
local reopened=dofile(dir..'tape_engine.lua')(fake)
assert(reopened.state(tracks[2].id,tracks[2]).stereo)
assert(reopened.state(tracks[10].id,tracks[10]).stereo)
for i=10,15 do reload.set(strip(i),'stereo',false)end
assert(strip(27).bank==0 and strip(27).track==20)
local blank={id='blank',bits=0}
local withoutFX=reopened.state(blank.id,blank)
reopened.set(withoutFX,'stereo',true)
assert(not blank.fx)
local fromTemplate=dofile(dir..'tape_engine.lua')(fake)
local restored=fromTemplate.state(blank.id,blank)
assert(restored.stereo)
fromTemplate.set(restored,'machine',9)
fromTemplate.set(restored,'enabled',true)
assert(blank.fx[19]==1)
print('PASS: Stereo preselection survives a template before FX insertion')
print('PASS: Stereo reflow on 22 profiles, manual groups, exclusions, overflow and mono compaction')
-- Adding a track must not require choosing the master again, or affect overrides.
local rev,now=0,1
function fake.GetProjectStateChangeCount()return rev end
function fake.GetPlayStateEx()return 0 end
function fake.time_precise()return now end
reopened.maintain(0,tracks)
local originalReel=tracks[2].fx[25]
local fresh={id='fresh',bits=0}
tracks[#tracks+1]=fresh
rev=1;now=2;reopened.maintain(0,tracks)
local added=reopened.state('fresh',fresh)
assert(added.follow and added.group==1 and added.machine==22 and not added.enabled)
assert(tracks[2].fx[25]==originalReel and tracks[10].fx[17]==2)
reopened.set(added,'machine',22)
assert(not added.follow and added.group==0)
reopened.set(reopened.controller(masterTrack),'machine',3)
assert(added.machine==22 and tracks[10].fx[17]==2)
reopened.set(added,'follow',true);assert(added.follow and added.machine==3)
print('PASS: New tracks, same-model overrides, manual group isolation and rejoining')
print('PASS: Master banks, bypass preservation, linked settings, overrides, selected In')
print('PASS: Tape bleed reel identity, linked switches, isolation and scheduling flags')
""")

# Drive each channel independently, including an unavailable FX meter.
lua.execute("""
local transport,now=1,0
local api={GetPlayStateEx=function()return transport end,time_precise=function()return now end,
 TrackFX_GetNumParams=function()return 35 end,
 TrackFX_GetParam=function(t,f,i)assert(f==0 and i==24);return t.vu end}
local ui=dofile(dir..'tape_ui.lua')(dir,api)
local function noop()end
local function needle(s,l,r)
 local tip
 ui.live(s,function(x,y,u,v)assert(not tip and x==100 and y==218);tip=u end,noop,noop,l or -90,r or -90)
 return tip
end
for machine=1,#ui.labels do
 local a={machine=machine,enabled=true,fx=0,t={vu=-16}}
 local b={machine=machine,enabled=true,fx=0,t={vu=2},follow=true}
 local low,high=needle(a),needle(b)
 assert(low<100 and high>100)
 a.t.vu,b.t.vu=2,-16
 now=now+.04
 local up,down=needle(a),needle(b)
 assert(low<up and up<down and down<high)
 now=now+.65
 assert(needle(a)==high and needle(b)==low)
 a.t.vu=-90
 now=now+.65
 local rest=needle(a)
 now=now+.65
 assert(rest<low and needle(a,-90,-16)==high)
 assert(needle(b)==low)
 transport=2;now=now+.04;assert(needle(b)>rest)
 now=now+.65;assert(needle(b)==rest)
 transport=0;assert(needle(b)==rest)
 transport=1
 assert(not needle({master=true}) and not needle({excluded=true}))
end
for _,fps in ipairs({15,30,60,120})do
 local s={enabled=true,fx=0,t={vu=-90}}
 now=0;needle(s)
 s.t.vu=3
 local previous=0
 for i=1,fps do
  now=i/fps;needle(s)
  assert(s.needle>=previous and s.needle<=8)
  if i==fps/5 then assert(math.abs(s.needle/8-(1-5*math.exp(-4)))<1e-6)end
  previous=s.needle
 end
 assert(s.needle==8)
end
print('PASS: Independent Tape needles, peak fallback, pause, stop and static master')
-- Same audio, two independently scheduled render pipelines.
local cursor=0
api.GetPlayPositionEx=function()return cursor end
api.TrackFX_GetNumParams=function()return 41 end
api.TrackFX_GetParam=function(t,f,i)
 local stamp=cursor+t.lead
 if i==35 then return stamp end
 if i==36 then return stamp-.20 end
 if i==37 then stamp=stamp-.20 else assert(i==24)end
 return stamp>=1 and stamp<2 and 3 or -90
end
local a={t={lead=.40},fx=0,enabled=true}
local b={t={lead=.10},fx=0,enabled=true}
for frame=0,140 do
 cursor=frame*.02;now=now+.02
 local x,y=needle(a),needle(b)
 if frame<50 then assert(x<40 and y<40,'premature rise')end
 if frame==52 then assert(x>50 and y>50,'late rise')end
 if frame>=80 and frame<100 then assert(x>159 and y>159,'premature fall')end
 if frame==102 then assert(x<150 and y<150,'late fall')end
 if frame==140 then assert(x<40 and y<40)end
end
transport=2;needle(a);assert(not a.vuHistory)
b.enabled=false;needle(b);assert(not b.vuHistory)
print('PASS: Per-track VU timing, independent buffering, pause and bypass')
""")
