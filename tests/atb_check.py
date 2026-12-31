from pathlib import Path
from lupa.lua54 import LuaRuntime

lua=LuaRuntime()
lua.globals().dir=(Path(__file__).resolve().parents[1]/'Package/Scripts/Ehrin Stage Mixer').as_posix()+'/'
lua.execute("""
local hits,actions,cap,zoom,role,labels,armed
local volume=0
local ratio,drawn=0,nil
local menuChoice,dirty,sendCount=0,0,1
local function noop()end
local function action(k)return function()actions[k]=true end end
gfx={dest=-1,circle=noop,triangle=noop,setimgdim=noop,
 muladdrect=function(_,_,w,h,r,g,b)
  assert(w==54 and h==117 and (role=='bus' and r==1 and b<.2 or role=='master' and b==1 and r<.2))
 end,showmenu=function(menu)assert(menu:find('Open Routing'));return menuChoice end,set=noop,rect=noop,line=noop,drawstr=function(s)labels[s]=true end,measurestr=function(s)return #s*9*zoom,12*zoom end,
 getimgdim=function(slot)if slot==0 then return 54,117 end return 1100,1800 end,
 blit=function(slot,_,_,x,y,w,h,l,u,width,height)
  if gfx.dest==670 or gfx.dest==671 then assert(slot==0);return end
  if slot==0 or slot==670 or slot==671 then
   assert(slot==(role=='master' and 671 or role=='bus' and 670 or 0))
   assert(height==70.4*zoom)
   assert(width==38*zoom)
   cap=(u+height/2)/zoom
  else assert(slot==710 and x>=0 and y>=0 and x+w<=1100 and y+h<=1800)end
 end}
local R={GetTrackGUID=function()return '#' end,GetMediaTrackInfo_Value=function(_,k)if k=='I_RECARM' then return armed end return k=='I_RECMON' and 2 or 1 end,
 Track_GetPeakInfo=function(_,ch)return ch==0 and .1 or .5 end,time_precise=os.clock,
 TrackFX_Show=action('plugins'),GetToggleCommandState=function()return 1 end,
 Main_OnCommand=action('mono'),CSurf_OnMuteChange=action('mute')}
R.GetSetMediaTrackInfo_String=function(t,k,v,write)
 if write then t[k]=v end
 return true,t[k] or ''
end
R.MarkProjectDirty=function()dirty=dirty+1 end
R.GetTrackSendInfo_Value=function()return 0 end
R.SetTrackSendInfo_Value=action('tap1')
R.TrackFX_GetEnabled=function()return true end
R.TrackFX_GetOffline=function()return false end
R.TrackFX_GetParam=function(_,_,p)return p==5 and 2 or p==4 and ratio or 0 end
local E={toggleTape=action('viewTape'),is_bus=function()return role=='bus' end,input_name=function()return 'Input 1' end,
 meter_read=function()assert(role=='master');return {i=-15,s=-16,m=-14,peak=-1.2}end,
 sends=function()
  local list={}
  for i=1,sendCount do list[i]={index=i-1,name='Verb '..i,guid='track'..i} end
  return list
 end,send_db=function()return -9 end,
 set_send=action('aux1'),send_valid=function()return true end,
 atb_comp_find=function()return 0 end,
 atb_comp_set=function(_,p,v)if p==4 then ratio=v end;actions[p==nil and 'busIn' or p==4 and 'busRatio' or 'bus1176_'..p]=true end,
 color=function()return {128,128,128}end,name=function()return 'Piano' end,
 control_binding=function(_,k)return {lo=-90,hi=12,get=function()return k=="volume" and volume or 0 end,set=action(k)}end,
 control_button=function(_,k)actions[k]=true end,amp_db=function(v)return math.log(v,10)*20 end,
 plugin_lamp=function()return true end,open_routing=action('routing'),meter_reset=action('RESET')}
E.atb_find=function()assert(role~='master');return -1 end
E.atb_binding=function(_,k)
 return {lo=0,hi=1,default=0,get=function()return 1 end,set=action('atb_'..k)}
end
local A={art={},R=R,E=E,setfont=noop,folder=noop,select=action('select'),
 choose_input=action('input'),sends=action('sends'),sendsOpen=noop,routing=noop,
 hit=function(item,x,y,w,h)
  assert(x>=0 and y>=0 and x+w<=(zoom<.6 and 154 or 140)*zoom+.001 and y+h<=1440*zoom)
  local key=item.key:sub(2);assert(not hits[key]);hits[key]=item
  if key=='volume' then
   assert(x<=16*zoom and x+w>=54*zoom and y<=(cap-35.2+.001)*zoom and y+h>=(cap+35.2-.001)*zoom)
  end
  if key:match('^bus') then
   assert(role=='bus' and y>=675*zoom and y+h<=910*zoom,key)
   if item.kind=='knob' then assert(x+w<=(zoom<.6 and 119 or 105)*zoom,key) end
  end
 end}
local render=dofile(dir..'atb_ui.lua')(A,dir)
for _,r in ipairs({'channel','bus','master'})do
 role=r;local master=r=='master'
 for _,z in ipairs({.33,.6,1,1.5})do
  zoom=z;hits={};actions={};labels={};armed=z==1 and 0 or 1
  assert(render({},0,0,z,master)==1440*z)
  assert(math.abs(cap-(1012+35.2+50*289/241))<.001)
  volume=12;hits={};render({},0,0,z,master)
  assert(math.abs(cap-35.2-1012)<.001)
  volume=-90;hits={};render({},0,0,z,master)
  assert(math.abs(cap-1336.2)<.001)
  volume=0;hits={};render({},0,0,z,master)
  if not master then
   assert(not hits.atb_6.pressed and hits.atb_12.pressed)
   assert(not hits.input and not hits.tap1)
  end
  assert(labels[master and 'MASTER' or role=='channel' and armed==1 and 'Input 1' or 'Piano'])
  if master then assert(labels['-15.0'] and labels['-16.0'] and labels['-14.0'] and labels['-1.2'])end
  if role=='channel' then
   for i=1,4 do hits['assign'..i].click();hits['assign'..i]=nil end
   assert(dirty==0)
   for i=2,4 do
    hits['aux'..i].click();assert(actions.routing);hits['aux'..i]=nil
    assert(not hits['add'..i])
   end
  elseif role=='bus' then assert(labels['2.0'] and not hits.aux1) end
  if role=='bus' then
   for n=0,4 do
    drawn=ratio;assert(labels[({'4:1','8:1','12:1','20:1','All'})[ratio+1]]);labels={}
    hits.busRatio.click()
    assert(ratio==(drawn+1)%5)
    hits={};drawn=nil;render({},0,0,z,false)
   end
  end
  local f=hits.volume
  for v=-90,12 do assert(math.abs(v-f.fromFraction(f.toFraction(v)))<.0001)end
  for k in (((master and '' or 'atb_0 atb_1 atb_3 atb_4 atb_5 atb_6 atb_7 atb_8 atb_9 atb_10 atb_11 atb_12 atb_13 ')..'pan volume select plugins routing sends mute '..(master and 'mono RESET viewTape' or role=='bus' and 'solo record polarity monitor busIn busRatio bus1176_0 bus1176_1 bus1176_2 bus1176_3' or 'solo record monitor polarity aux1'))):gmatch('%S+')do
   local item=assert(hits[k],k);hits[k]=nil
   if item.set then item.set(0)else item.click()end
   assert(actions[k],k)
  end
  assert(hits.volumeText.kind=='value' and hits.volumeText.value==f.value);hits.volumeText=nil
  assert(not next(hits),'Unexpected ATB processing control')
 end
end
role='channel';sendCount=8;zoom=1
local a,b={},{}
local function view(t)
 hits={};render(t,0,0,zoom,false)
end
-- Defeated keys keep one appearance across linked Solo changes and presses.
local originalInfo=R.GetMediaTrackInfo_Value
R.GetMediaTrackInfo_Value=function(t,k)
 if t[k]~=nil then return t[k] end
 return originalInfo(t,k)
end
a.B_SOLO_DEFEAT=1;b.B_SOLO_DEFEAT=0
for _,state in ipairs({0,1,2,5,6,0})do
 a.I_SOLO=state;b.I_SOLO=state
 A.held=function(key)return state==2 and key=='#solo' end
 view(a);assert(not hits.solo.pressed)
 view(b);assert(hits.solo.pressed==(state~=0))
 assert(not A.art.atbKey(5,10,10,1,state~=0,true))
end
A.held=nil;R.GetMediaTrackInfo_Value=originalInfo
view(a)
for i,n in ipairs({2,5,7,8})do
 menuChoice=n;hits['assign'..i].click();view(a)
 if i==1 then assert(hits.aux2.label:find('Verb 1'))end
end
view(b);assert(hits.aux1.label:find('Verb 1'))
-- Defeated keys keep one appearance across linked Solo changes and presses.
local originalInfo=R.GetMediaTrackInfo_Value
R.GetMediaTrackInfo_Value=function(t,k)
 if t[k]~=nil then return t[k] end
 return originalInfo(t,k)
end
a.B_SOLO_DEFEAT=1;b.B_SOLO_DEFEAT=0
for _,state in ipairs({0,1,2,5,6,0})do
 a.I_SOLO=state;b.I_SOLO=state
 A.held=function(key)return state==2 and key=='#solo' end
 view(a);assert(not hits.solo.pressed)
 view(b);assert(hits.solo.pressed==(state~=0))
 assert(not A.art.atbKey(5,10,10,1,state~=0,true))
end
A.held=nil;R.GetMediaTrackInfo_Value=originalInfo
view(a)
for i,n in ipairs({2,5,7,8})do assert(hits['aux'..i].label:find('Verb '..n))end
local dims,paints,lines={},0,0
local blit=gfx.blit
gfx.getimgdim=function(slot)
 if slot==0 then return 54,117 end
 if slot==710 then return 1100,1800 end
 if dims[slot] then return table.unpack(dims[slot]) end
 return 0,0
end
gfx.setimgdim=function(slot,w,h)dims[slot]={w,h}end
gfx.dest=-1
gfx.blit=function(slot,...)
 if slot<864 then blit(slot,...) end
 if gfx.dest>=864 then paints=paints+1 end
end
gfx.line=function()if gfx.dest==-1 then lines=lines+1 end end
local register=A.hit
A.cache=dofile(dir..'panel_cache.lua')(register)
A.hit=function(...)if not A.cache.capture(...)then register(...)end end
local gain=1
local hf,lf,mic=0,1,1
E.atb_binding=function(_,k)
 return {lo=0,hi=1,default=0,get=function()return k==1 and mic or k==5 and gain or k==6 and hf or k==12 and lf or 1 end,set=action('atb_'..k)}
end
view(a)
assert(hits.atb_6.pressed and hits.atb_12.pressed)
assert(not hits.atb_1.pressed and hits.atb_3.label=='Mic Gain')
mic=0
hf,lf=1,0
view(a)
assert(not hits.atb_6.pressed and not hits.atb_12.pressed)
assert(hits.atb_1.pressed and hits.atb_2.label=='Line Gain')
A.held=function(id)return id=='#assign1' end
view(a);assert(hits.assign1.pressed and not hits.assign2.pressed)
A.held=nil
local count=paints
assert(count>0)
view(b);assert(paints==count)
lines=0;view(a)
assert(lines>0 and paints==count and hits.atb_5.value==1)
gain=.5;view(a)
assert(paints==count and hits.atb_5.value==.5)
local original=E.sends
E.sends=function(t)
 local sends=original(t)
 sends[2].name='Plate'
 return sends
end
labels={};view(a)
assert(labels.Plate and not labels['AUX 1'] and hits.assign1.label:find('Plate'))
E.sends=original
sendCount=7;labels={};view(a);assert(hits.aux4.kind=='routing' and labels['AUX 4'] and not labels.Plate)
menuChoice=8;hits.assign1.click();view(a)
assert(hits.aux1.label:find('Verb 1') and hits.aux4.label:find('Verb 4') and dirty==5)
-- Same track, changing colors and names without invalidating the EQ artwork.
local rgb,size,font,flags,ink,folderDark,shown,measures,plate
local trackName='Piano'
E.color=function()return rgb end
E.name=function()return trackName end
A.setfont=function(_,face,n,b)font=face;size=n;flags=b end
A.folder=function(_,_,_,_,_,dark)folderDark=dark end
gfx.set=function(r,g,b,a)ink={r,g,b,a}end
gfx.measurestr=function(str)
 if str==trackName then measures=measures+1 end
 return utf8.len(str)*size*.52,size
end
gfx.rect=function(x,y,w,h)
 if y==math.floor(1389*zoom+.5) and x>0 and h==1 then
  local width=(zoom<.6 and 154 or 140)*zoom
  assert(x>=6*zoom and x+w<=width-6*zoom)
  assert(w>width-28*zoom-2)
  plate=ink
 end
end
gfx.drawstr=function(str,align,right,bottom)
 if math.abs(gfx.y-1389*zoom)<.001 then
  assert(align==5 and font=='Segoe UI Semibold' and not flags and utf8.len(str))
  assert(utf8.len(str)*size*.52<=right-gfx.x+.001 and size<=bottom-gfx.y)
  shown={str,size,ink}
 end
end
armed=0
for _,v in ipairs({{0,0,0,1},{255,255,255,0},{255,0,0,0},{0,255,0,0},{0,0,255,1},{114,114,114,1},{115,115,115,0}})do
 rgb=v;measures=0
 view(a)
 assert(shown[1]=='Piano' and shown[2]==21 and folderDark==(v[4]==0))
 local color=folderDark and {41,43,45} or {182,185,187}
 for j=1,3 do assert(shown[3][j]==color[j]/255 and plate[j]==v[j]/255)end
 local prior=measures;view(a)
 assert(measures==prior and prior>0)
end
trackName='Guitare Électrique 🎸 – Double Tracking'
for _,z in ipairs({.33,.6,1,1.5})do
 zoom=z;view(a)
 local fits=utf8.len(trackName)*8*.52<=((z<.6 and 154 or 140)-45)*z
 assert(hits.select.help==trackName)
 if fits then assert(shown[1]==trackName and not hits.select.tooltip)
 else assert(shown[1]:sub(-3)=='…' and hits.select.tooltip)end
end
""")
print('PASS: ATB native controls, preamp and EQ, Custom cap, fader calibration and atlas bounds.')
