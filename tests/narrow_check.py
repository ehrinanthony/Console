"""Drive the real Console frame and compare input, narrow, Sends and master strips in every renderer."""
from pathlib import Path
import sys, struct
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
master.D_VOL=1
gfx.getpixel=function()return .2,.2,.2 end
local hits,channels
function observe(items,strips)
 hits={};channels=strips
 for _,v in ipairs(items)do if v.key then hits[v.key:lower()]=v end end
end
assert(load(script,'@'..dir..'Ehrin Stage Mixer.lua'))()
engine.sync_classic_tracks=noop;engine.pending_tracks=zero
engine.meter_read=function()return {m=-12,s=-18,i=-20,peak=-1}end
engine.narrow=function(t)return t==tracks[2] or t==master end
engine.toggleSends(tracks[3])
local originalColor=engine.color
engine.color=function(t)if t==master then return {48,160,212}end return originalColor(t)end
local peak,meters,gradient,scales,rails
local soloImage,lenses,keys610
-- Capture full-height painted columns. Compare actual edge pixels across roles.
local edges,ink={},nil
local outputText
-- The 737 tests use bus colours for both narrow tracks. A Range keeps
-- dark pan lettering but uses a light level value on its dark inset.
local panInk={Drums=0xb6b9bb,['610']=0xebebde,Avalon=0xeeeef0,['80']=0xefe6cd,
 API=0xebebde,['4000']=0xa6acac,['A-Range']=0x292621,Abbey=0x212025,ATB=0xece9dc,ISA=0xebebde}
local levelInk={['A-Range']=0xebebde,['80']=0x161a1d,Abbey=0x1e1c19}
-- Abbey uses a condensed readout on the cap at small resolutions.
local measure=gfx.measurestr
gfx.measurestr=function(s)
 if outputText and outputText.mode=='Abbey' and s=='-8.6' then return 18,9 end
 return measure(s)
end
local drawstr=gfx.drawstr
gfx.drawstr=function(s,...)
 if outputText and gfx.dest==-1 and (s=='37R' or (outputText.mode=='80' or outputText.mode=='4000') and s=='37' or outputText.mode=='ATB' and s=='PAN') then
  local m=outputText.mode
  local expected=panInk[m]
  if outputText.pan==2 then
   if m=='Avalon' then expected=0x1c1817 end
  end
  assert(ink==expected,m..' pan colour '..ink)
  outputText.pan=outputText.pan+1
 end
 if outputText and gfx.dest==-1 and (s=='-8.6 dB' or s=='-8.6') then
  local m=outputText.mode
  assert(ink==(levelInk[m] or panInk[m]),m..' level colour '..ink)
  outputText.level=outputText.level+1
 end
 if outputText and outputText.mode=='610' and gfx.dest==-1 then
  if s=='37R' or s=='-8.6' then
   assert(ink==0xebebde,s)
   outputText.values=outputText.values+1
  end
 end
 return drawstr(s,...)
end
local edgeSamples={['80']={0x59636a,0x2c3034},['4000']={nil,0x0a0c0e},
 ISA={0x8a9fc3,0x1b273d},ATB={0x939493,0x101012},Abbey={0x393634,0x393634},
 ['A-Range']={0x302830,0x302830},['610']={0x65735e,0x65735e},API={0x121317,nil},Drums={0x606365,0x606365}}
local function byte(v)return math.floor(255*v+.5)end
gfx.set=function(r,g,b)if b then ink=byte(r)*65536+byte(g)*256+byte(b) end end
gfx.rect=function(x,y,w,h)
 if y==27 and h>=gfx.h-43-10 and w>0 and w<15 then
  for i=math.floor(x+.5),math.floor(x+w+.5)-1 do edges[i]=ink end
 end
end
local trims={}
local isBus=engine.is_bus
engine.is_bus=function(t)
 if engine.track_mode(t)=='Avalon' then return t==tracks[2] or t==tracks[3] end
 return isBus(t)
end
local lines,closed={},false
tracks[2].I_FOLDERDEPTH=1
reaper.GetExtState=function(_,key)return key=='folder:#2:' and closed and '1' or '' end
gfx.line=function(x,y,u,v)lines[#lines+1]={x,y,u,v}end
local amp=engine.amp_db
engine.amp_db=function(v)if v==777 then return peak elseif v==778 then return peak-7 end return amp(v)end
reaper.Track_GetPeakInfo=function(t,k)if t==tracks[2] then return 777+k end return .2 end
gfx.blit=function(slot,_,_,sx,sy,sw,sh,x,y,w,h)
 if slot==944 and outputText and outputText.mode=='610' then
  assert(sw==160 and sh==44 and (sy==0 or sy==44) and gfx.mode==1)
  outputText.labels=outputText.labels+1
 end
 if slot>=950 and slot<=959 then
  assert(sy<240 or sy>=740,'Legacy narrow pan sprite in '..outputText.mode)
 end
 if slot==301 and sy==420 and keys610 then keys610[#keys610+1]={x+w/2,y+h/2,w,h}end
 if slot==661 and lenses then lenses[#lenses+1]={x=x+w/2,y=y+h/2,sx=sx,sy=sy}end
 if slot>=930 and slot<=935 then soloImage=slot end
 if (slot==708 or slot==711) and (sy==1252 or sy==1418 or sy==1932) then
  trims[#trims+1]={slot=slot,x=x+w/2,row=sy}
 end
 if (slot==708 or slot==711) and sy==1429 and sh==499 then
  scales[#scales+1]={x=x,w=w}
 elseif (slot==708 or slot==711) and sy==13 and sh==2010 then
  rails[x]={w=w,y=y,h=h}
 end
 if slot>=950 and slot<=959 and sy==1020 then
  assert(sx>=0 and sy>=0 and sx+sw<=2048 and sy+sh<=2040 and h>0)
  meters[#meters+1]={x=x,n=math.floor((sx/2-80)/34)}
 end
end
gfx.gradrect=function(x,y,w,h,r,g,b,a,_,_,_,_,dr,dg,db)
 if y==math.floor(27+.621*(gfx.h-43)) then gradient[x]={r,g,b,dr,dg,db,h} end
end
-- Replay printed details at the destination of a cached face, including
-- frames where only meters and caps changed.
local sheets,builds={},0
local resize,blit,grad,line=gfx.setimgdim,gfx.blit,gfx.gradrect,gfx.line
gfx.setimgdim=function(i,w,h)
 if i>=864 and i<=927 then sheets[i]={};if w>0 then builds=builds+1 end end
 return resize(i,w,h)
end
local function record(fn,...)
 local sheet=sheets[gfx.dest]
 if not sheet then return fn(...) end
 local args,mode=table.pack(...),gfx.mode
 sheet[#sheet+1]=function(x,y)
  local a={table.unpack(args,1,args.n)}
  local i=fn==blit and 8 or 1
  a[i],a[i+1]=a[i]+x,a[i+1]+y
  if fn==line then a[3],a[4]=a[3]+x,a[4]+y end
  local old=gfx.mode;gfx.mode=mode;fn(table.unpack(a,1,args.n));gfx.mode=old
 end
end
gfx.line=function(...)record(line,...)end
gfx.gradrect=function(...)record(grad,...)end
gfx.blit=function(i,...)
 if sheets[i] then
  local x,y=select(7,...)
  for _,paint in ipairs(sheets[i])do paint(x,y)end
 else record(blit,i,...)end
end
for _,size in ipairs({{1920,1080},{1366,768},{1280,720},{2560,1440}})do
 gfx.w,gfx.h=size[1],size[2]
 for _,mode in ipairs(engine.track_views)do
  engine.track_mode=function()return mode end
  for _,db in ipairs({-90,-60,-12,-3,0})do
   soloImage=nil;lenses={};keys610={}
   outputText={mode=mode,labels=0,values=0,level=0,pan=0}
   for _,track in ipairs({tracks[2],tracks[3],master})do
    track.D_PAN=.37;track.D_VOL=10^(-8.6/20)
   end
   tracks[2].B_SOLO_DEFEAT=db==-12 and 1 or 0
   tracks[2].I_SOLO=db==-3 and 1 or 0
   edges={};trims={};scales={};rails={};peak=db;meters={};gradient={};lines={};closed=db==-3
   local before=builds
   state=state+1;clock=clock+.3;boundary=nil;nextFrame()
   if db==-60 then assert(builds==before,mode..' rebuilt static faces on peak change')end
   assert(outputText.pan==(3),mode..' pan count '..outputText.pan)
   assert(mode=='Avalon' or outputText.level>=3,mode..' level count '..outputText.level)
   local solo=assert(hits['#2:solo'])
   assert(solo.defeated==(db==-12))
   local redImage=({Abbey=930,['4000']=930,API=932,['80']=934})[mode]
   assert(soloImage==(solo.defeated and redImage or nil),mode..' incorrect Solo face')
   if mode=='610' then
    assert(outputText.labels==6 and outputText.values>=6,outputText.labels..'/'..outputText.values)
    for _,key in ipairs({'record','solo','mute'})do
     local h=assert(hits['#2:'..key])
     local found=false
     for _,v in ipairs(keys610)do
      if math.abs(v[1]-h.x-h.w/2)<1 and math.abs(v[2]-h.y-h.h/2)<1 then
       assert(v[4]<h.h and math.abs(v[3]/v[4]-25/20)<.001)
       found=true
      end
     end
     assert(found,'610 missing normal finish: '..key)
    end
   end
   if mode=='Abbey' then
    for key,col in pairs({routing=5,sends=4,plugins=1,monitor=0,polarity=2,record=3,solo=0,mute=1})do
     local h=assert(hits['#2:'..key])
     local found=false
     for _,l in ipairs(lenses)do
      if math.abs(l.x-h.x-h.w/2)<1.1 and math.abs(l.y-h.y-h.h/2)<1.1 then
       assert(l.sx==180*col or key=='monitor' and l.sx==900,key)
       found=true
      end
     end
     assert(found or key=='solo' and solo.defeated,key..' missing Abbey switch')
    end
   end
   local input=assert(hits['#1:volume'])
   for _,id in ipairs({'#2:','#3:','#0:'})do
    local f=assert(hits[id..'volume'],id..mode)
    assert(math.abs(input.travel*(mode=="610" and id=="#2:" and 55/64 or 1)-f.travel)<.001,mode..id)
    if mode=='A-Range' then
     local read=assert(hits[id..'volumetext'])
     assert(read.x>=f.x and read.x+read.w<f.x+f.w/2 and read.y+read.h<=hits[id..'select'].y,mode..id..' left readout')
    elseif mode=='4000' then
     local function divider(control)
      for _,ln in ipairs(lines)do
       if ln[2]==ln[4] and math.abs(ln[2]-control.y)<4 and ln[1]<=control.x+1 and ln[3]>=control.x+control.w-2 then return ln[2]end
      end
     end
     assert(math.abs(assert(divider(f))-assert(divider(input)))<.001,mode..id..' divider')
    end
    assert(f.kind==(mode=='610' and 'knob' or 'fader'))
    for n=-90,12 do assert(math.abs(f.fromFraction(f.toFraction(n))-n)<.00001)end
    local plate=hits[id..'select']
    local normal=assert(hits['#1:select'])
    assert(math.abs(plate.y-normal.y)<1 and math.abs(plate.h-normal.h)<1,mode..id..' nameplate')
   end
   local folder=assert(hits['#2:folder'],mode)
   if mode=='Drums' then
    local name=hits['#2:select']
    assert(math.abs(name.x+name.w-folder.x)<.01 and folder.h==name.h)
    assert(folder.w>=15 and folder.w>=name.w*.32)
   end
   assert(folder.label==(closed and 'Expand Folder' or 'Collapse Folder'))
   local found=false
   for j=2,#lines do
    local a,b=lines[j-1],lines[j]
    if a[1]>=folder.x and a[1]<folder.x+folder.w and a[2]>=folder.y and a[2]<folder.y+folder.h
     and a[3]==b[1] and a[4]==b[2] and a[1]==b[3] and a[2]<a[4] and b[2]<b[4] then
     found=(closed and a[3]>a[1]) or (not closed and a[3]<a[1])
     if mode=='Drums' then assert(b[4]-a[2]>=8) end
    end
   end
   assert(found,mode..' folder arrow')
   local last=0
   for _,k in ipairs({'routing','sends','plugins','monitor','polarity','record','solo','mute','pan','volume'})do
    local b=assert(hits['#2:'..k],k)
    assert(b.h>0 and b.w>0 and b.y+b.h/2>last and b.y+b.h/2<gfx.h-16,k)
    last=b.y+b.h/2
   end
   for i,strip in ipairs(channels)do
    local expected=edgeSamples[mode]
    if expected then
     local l=math.floor(strip.x+.5)
     -- Full 4000 channels exclude the separator from their hit region.
     local r=math.floor((i==1 and channels[2].x or strip.x+strip.w)+.5)
     if expected[1] then assert(edges[l]==expected[1],mode..' left '..i)end
     if expected[2] then assert(edges[r-1]==expected[2],mode..' right '..i)end
    end
    if mode=='610' and strip.track==master then
     local border=math.max(1,math.floor(2*(gfx.h-43)/544+.5))
     for _,key in ipairs({'routing','plugins','sends','mute','mono'})do
      local b=hits['#0:'..key]
      assert(b.x>=strip.x+border and b.x+b.w<=strip.x+strip.w-border,'610 switch over frame')
     end
    elseif mode=='Avalon' and strip.narrow then
     local l,r=math.floor(strip.x+.5),math.floor(strip.x+strip.w+.5)
     local rows={}
     for _,trim in ipairs(trims)do
      if trim.x>l and trim.x<r then
       assert(trim.slot==(strip.track==master and 708 or 711),'Wrong 737 panel finish')
       rows[trim.row]=true
      end
     end
     assert(rows[1252] and rows[1418] and rows[1932],'Missing 737 divider or plate')
     local left=assert(rails[l],'Missing 737 left rail')
     local right=assert(rails[r-left.w],'Missing 737 right rail')
     assert(left.y==right.y and left.h==right.h and left.h>=(gfx.h-43)*.97)
     local found=false
     for _,scale in ipairs(scales)do
      if scale.x+scale.w/2>l and scale.x+scale.w/2<r then
       assert(scale.x>=l+left.w and scale.x+scale.w<=r-right.w,'737 scale over frame')
       found=true
      end
     end
     assert(found,'Missing 737 scale')
    end
    if mode=='Drums' and strip.track==master then
     local g=assert(gradient[math.floor(strip.x+.5)])
     for i,c in ipairs(engine.color(master))do
      assert(math.abs(g[i]*255-(({47,46,46})[i]*.848+c*.152))<.001,'Master tint')
     end
    end
    if strip.track==tracks[2] then
    local count=0
    for _,meter in ipairs(meters)do if meter.x>=strip.x and meter.x<strip.x+strip.w then
     local expected=0
     for i=0,23 do if db-7*count>=-60+i*60/23 then expected=i+1 end end
     assert(meter.n==expected,mode..meter.n..' expected '..expected)
     count=count+1
    end end
    assert(count==2)
    if mode=='Drums' then
     local g=assert(gradient[math.floor(strip.x+.5)])
     for i,c in ipairs(engine.color(tracks[2]))do
      assert(math.abs(g[i]*255-(({47,46,46})[i]*.848+c*.152))<.001)
      assert(math.abs((g[i]+g[i+3]*g[7])*255-(({25,25,26})[i]*.904+c*.096))<.001)
     end
    end
   end end
  end
 end
 print('PASS: narrow strip comparisons',gfx.w,gfx.h)
end
""")
sheets=list((Path(lua.globals().dir)/'narrow').glob('*.png'))
assert len(sheets)==11
for path in sheets:
    # The master panels include three 128px rows of scaled keys below the faces.
    expected=(1600,1560+3*128) if path.stem=='Masters' else (2048,2040)
    assert struct.unpack(">II",path.read_bytes()[16:24]) == expected
