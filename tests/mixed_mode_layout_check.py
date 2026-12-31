from pathlib import Path
import sys
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'tests/python-deps'))
from lupa.lua54 import LuaRuntime
lua=LuaRuntime(unpack_returned_tuples=True)
s=(root/'Package/Scripts/Ehrin Stage Mixer/Ehrin Stage Mixer.lua').read_text(encoding='utf-8-sig')
a=s.index(' local fixedHeight=');b=s.index(' E.end_frame() --',a)
body="local layoutBank={}\nlocal nativeSelection=setmetatable({},{__index=function(_,t)return R.IsTrackSelected(t)end})\n"+s[a:b]
lua.execute('''
R={GetMediaTrackInfo_Value=function(t,k)assert(k=='I_SPACER');return t.gap or 0 end,IsTrackSelected=function()return true end,GetTrackGUID=function(t)return t.mode..t.id end}
E={view=function(_,t)return t.mode end,classics={['610']=true,API=true,['A-Range']=true,ISA=true},track_mode=function(t)return t.mode end,is_bus=function(t)return t.bus end,color=function()return {}end}
classics={layout=function(mode)return {w=mode=='ISA' and 140 or 110,h=mode=='610' and 980 or 940}end}
local function record(t,x,y,z,master,family)
 assert(family==t.mode,'Wrong renderer for '..t.mode)
 assert(z>0 and x==x and y==y)
 assert(not drawn[t], 'Duplicate strip');drawn[t]={x=x,z=z,master=master}
 return 940*z
end
classics.atb=function(t,x,y,z,m)return record(t,x,y,z,m,'ATB')end
classics.draw=function(mode,t,x,y,z)return record(t,x,y,z,false,mode)end
classics.master=function(mode,t,x,y,z)return record(t,x,y,z,true,mode)end
function render80(t,x,y,w,z,master)assert(w>0);return record(t,x,y,z,master,'80')end
function draw_strip(t,x,w,master)
 channels[#channels+1]={track=t,x=x,w=math.min(w,hitLimit-x)}
 return record(t,x,headerH,zoom,master,'4000')
end
E.drum_width=function()return 164 end
classics.drums=function(t,x,y,z,m,left,right)
 if t.gap==1 then assert(left and left[1]==0)else assert(not left)end
 if t.expectRight then assert(right and right[1]==0)end
 return record(t,x,y,z,m,'Drums')
end
function rect(x,y,w,h,c)
 if gaps and y==headerH and w>0 and w<=12 then
  if c[1]==0 then
   local t=tracks[2].mode=='Drums' and tracks[2] or pinned[2]
   assert(y+h==math.floor(headerH+997*t.expectedZoom+.5) and y+h<=gfx.h-16)
  else assert(y+h==gfx.h)end
  gaps[#gaps+1]=table.concat(c,',')
 end
end
function background()end;function color()end;function draw_header()end
function draw_bulk_progress()end
function clamp(v,lo,hi)return math.max(lo,math.min(hi,v))end
gfx={blit=function()end,rect=function()end}
tracks={};pinned={}
for i,mode in ipairs({'4000','80','610','API','A-Range','ISA','ATB'})do tracks[i]={mode=mode,id=i};pinned[i]={mode=mode,id=i+10,bus=true}end
master={mode='ISA',id=99};project=0;dpi=1;zoomFactor=1;headerH=27;previousSelection={};scrollX=0
''')
frame=lua.execute('return function()\n'+body+'\nend')
for width,height in [(3840,2160),(1920,1080),(950,700),(480,330)]:
 lua.execute('gfx.w,gfx.h=...;drawn={};scrollX=0;previousSelection={}',width,height)
 frame()
 lua.execute('''
 for _,t in ipairs(pinned)do assert(drawn[t], 'Missing pinned mode '..t.mode)end
 assert(drawn[master] and drawn[master].master)
 for i=2,#pinned do assert(drawn[pinned[i]].x>drawn[pinned[i-1]].x)end
 assert(viewW>=0 and contentW>0)
 ''')
print('PASS: mixed per-channel renderer dispatch, distinct widths/scales, pinned bank, master and selection outlines at four window sizes.')
lua.execute('gfx.w,gfx.h=4200,1043;drawn={};scrollX=0;focus=tracks[1]')
frame()
lua.execute('gaps={};before=drawn;oldWidth=contentW;drawn={};tracks[2].gap=1;pinned[2].gap=1')
frame()
lua.execute('''
assert(#gaps==2 and gaps[1]=="10,12,14" and gaps[2]=="10,12,14");local gap=contentW-oldWidth
assert(gap>0 and drawn[tracks[1]].x==before[tracks[1]].x)
assert(math.abs(drawn[tracks[2]].x-before[tracks[2]].x-gap)<.001)
assert(math.abs(before[pinned[1]].x-drawn[pinned[1]].x-gap)<.001)
assert(math.abs(before[pinned[2]].x-drawn[pinned[2]].x)<.001)
assert(before[master].x==drawn[master].x)
''')
lua.execute("drawn={};gaps={};tracks[1].mode='Drums';tracks[1].expectRight=true;tracks[2].mode='Drums';tracks[2].expectedZoom=1")
frame()
lua.execute("assert(gaps[1]=='0,0,0' and gaps[2]=='10,12,14');drawn={};gaps={};tracks[1].mode='4000';tracks[1].expectRight=nil;tracks[2].mode='80';pinned[2].mode='Drums';gfx.h=917;pinned[2].expectedZoom=.874")
frame()
lua.execute("assert(gaps[1]=='10,12,14' and gaps[2]=='0,0,0');pinned[2].mode='80';gaps=nil;gfx.h=1043")
print('PASS: mode-specific spacers in scrolling and pinned banks.')
lua.execute('tracks[2].gap=nil;pinned[2].gap=nil;focus=nil')

lua.execute('''
gfx.w,gfx.h=1920,1080
tracks={};pinned={pinned[1]};previousSelection={}
for i=1,50 do tracks[i]={mode=i%2==0 and '80' or '4000',id=i} end
R.IsTrackSelected=function(t)return t==selected end
''')
for index in (27,28,1,50):
 lua.execute('drawn={};selected=tracks[...];focus=selected',index)
 frame()
 lua.execute('''
 if selected==tracks[1] then assert(scrollX==0)
 elseif selected==tracks[50] then assert(scrollX==contentW-viewW)
 else assert(math.abs(drawn[selected].x+(selected.mode=="80" and 140*drawn[selected].z or 170*drawn[selected].z-2)/2-viewW/2)<.001) end
 ''')
lua.execute('drawn={};focus=nil;scrollX=125')
frame()
lua.execute('assert(scrollX==125);drawn={};trackDrag={};focus=tracks[27];selected=focus')
frame()
lua.execute('assert(scrollX==125);drawn={};trackDrag=nil;centerOnRelease=selected;focus=nil')
frame()
lua.execute('assert(math.abs(drawn[selected].x+(170*drawn[selected].z-2)/2-viewW/2)<.001)')
print('PASS: centered selections, edge limits, manual scroll and drag stability.')

lua.execute('''
tracks={{mode='Avalon',id=1}};pinned={};previousSelection={};drawn={};scrollX=0

actions={};controls={};peak=0;now=0
gfx.dest=-1
local textures={}
function gfx.setimgdim(slot,w,h)textures[slot]={w,h}end
function gfx.getimgdim(slot)
 if slot==708 and not inputLoaded or slot==711 and not busLoaded then return 0,0 end
 if slot==708 or slot==711 then return 375,2036 end
 assert(slot==0);return 54,117
end
function gfx.loadimg(slot,path)
 if slot==708 then assert(path:match('classic/Avalon%-input.png$'));inputLoaded=true;return slot end
 assert(slot==711 and path:match('classic/Avalon%-bus.png$'))
 busLoaded=true;return slot
end
function gfx.blit(slot,_,_,_,_,w,h,dx,dy,dw,dh)
 if (slot==708 or slot==711) and w==87 then
  assert(slot==plateSlot)
  assert(h==65 and math.abs(dw-92.8*scale)<.001 and math.abs(dh-65*2172*scale/2036)<.001)
  extraButton=true
 elseif slot==709 and (w==190 or w==135.25) then
  assert(plateSlot==709 and dw>0 and dh>0 and (h==39 or h==40 or h==70))
 elseif slot==708 or slot==709 or slot==711 then
  plateSlot=slot
  assert(w==375 and h==2036 and dw>0 and dh>0)
  plateX,plateY=dx,dy;scale=dh/2172;assert(math.abs(dw-400*scale)<.001);plate=true
 elseif slot==667 then
  assert(w==96 and h==96 and dw==dh)
  chromeCount=(chromeCount or 0)+1
 elseif slot==668 then
  assert(math.abs(dw-66*scale)<.001 and math.abs(dh-110*scale)<.001)
  silverFader=true
 end
end
function gfx.set(r,g,b,a)
 blackIndex=r==0 and g==0 and b==0 and a==1
 tinting=a==.42
 if tinting then assert(r==1 and g==0 and b==0)end
end
function gfx.rect(x,y,w,h)
 if tinting then
  local sx,sy=400*scale/375,2172*scale/2036
  local left,right=(x-plateX)/sx,(x+w-plateX)/sx
  local dy=math.abs((y+.5-plateY)/sy-1966)
  assert(h==1 and w>0 and dy<=34 and left>=41-.51/sx and right<=334+.51/sx)
  for _,cx in ipairs({62.5,312.5})do
   local dx=math.max(0,left+.5/sx-cx,cx-right+.5/sx)
   assert(dx*dx+dy*dy>=144-.001,'Tint covers metal')
  end
  if dy<.6/sy then
   if right<62.5 then leftEdge=true end
   if left>312.5 then rightEdge=true end
  elseif dy>15 and left<62.5 and right>312.5 then fullWidth=true end
  tinted=true
 end
end
function gfx.line(x,y,a,b)
 if math.abs(y-headerH-177*scale)<.01 then needle=a end
 local dx,dy=(a-plateX)/scale-106,(b-plateY)/scale-515
 if math.abs(dx)<33 and math.abs(dy)<33 then thresholdPointer=dx end
end
function gfx.triangle(_,_,_,_,a,b,c,d)
 local dx,dy=((a+c)/2-plateX)/scale-106,((b+d)/2-plateY)/scale-515
 if math.abs(dx)<33 and math.abs(dy)<33 then
  assert(blackIndex,'737 indicator must be opaque black without an outline')
  local width=math.sqrt((a-c)^2+(b-d)^2)
  assert(math.abs(width-math.max(1.9,66*scale*.089))<.001)
  thresholdPointer=dx
 end
end
function gfx.circle()error('Unexpected monitor dot')end
function gfx.gradrect(x,y,w,h,r,g,b)
 if math.abs(h-54*scale)<.01 then monitorRGB={r,g,b} end
end
function gfx.measurestr(s)return #s*10*scale end
legends={}
function gfx.drawstr(s,flags)
 assert(flags==5 or (legendFont and flags==nil and gfx.x and gfx.y))
 if legendFont then legends[s]=true else named=s end
end
function R.GetMediaTrackInfo_Value(t,key)return key=='I_RECMON' and monitorMode or 0 end
function R.Track_GetPeakInfo(t,i)return i==1 and peak or 0 end
function R.time_precise()return now end
function R.TrackFX_Show(t,i,v)assert(t==tracks[1] and i==0 and v==1);opened=true end
function E.color()return {255,0,0}end
function E.name(t)return 'Input' end
function E.amp_db(v)return v==0 and -90 or 0 end
function E.plugin_lamp()return true end
function E.control_binding(t,k)
 assert(k=='pan' or k=='volume')
 return {get=function()return 0 end,set=function(n)actions[k]=n end,lo=-90,hi=12}
end
function E.control_button(t,k)actions[k]=true end
function E.open_routing(t)routed=true end
function E.response_write(t,p,v)R.TrackFX_SetParam(t,0,p,v);R.TrackFX_EndParamEdit(t,0,p)end
function E.response_read(t,p)return R.TrackFX_GetParam(t,0,p)end
function E.response_find(t)return 0 end
function E.view(_,t)return t.mode end
local params={}
function R.TrackFX_GetParam(t,i,p)return params[p] or 0 end
function R.TrackFX_SetParam(t,i,p,v)params[p]=v end
function R.TrackFX_EndParamEdit()end
function register(item,x,y,w,h)
 assert((item.key:find('response_') or y>=headerH+1373*channels[1].z-.001) and w>0 and h>0)
 item.x=x;item.y=y;item.w=w;item.h=h;controls[item.key:sub(8)]=item
end
A={R=R,E=E,hit=register,setfont=function(_,face,size,flags)
 legendFont=face=='Segoe UI'
 if legendFont then assert(flags==98 and size>=7);return end
 assert(face=='Segoe Print' and size==math.max(10,math.floor(46*scale+.5))) end,
 sends=function(t)sendTarget=t end,sendsOpen=function(t)return sendTarget==t end,
 icon=function()end,monitor=function()end,routing=function()return false end}
''')
lua.globals().E.center_caption=lua.execute((root/'Package/Scripts/Ehrin Stage Mixer/button_center.lua').read_text(encoding='utf8'))
lua.globals().classics.avalon=lua.execute('return assert(load(...))()', (root/'Package/Scripts/Ehrin Stage Mixer/avalon_ui.lua').read_text(encoding='utf8'))(lua.globals().A,(root/'Package/Scripts/Ehrin Stage Mixer').as_posix()+'/')
frame()
lua.execute('''
assert(gfx.dest==-1 and chromeCount==15 and silverFader)
assert(plate and plateSlot==708 and named=='Input' and tinted and monitorRGB[1]<.4)
for _,s in ipairs({'Filter In','In','EQ>Comp','SC<Mids','Hi Q','×10','Rec','Solo','Mute'})do assert(legends[s],s)end
local c=controls
assert(c.response_7.tooltip and c.response_7.help:find("Threshold"));assert(thresholdPointer<0);thresholdPointer=nil
c.response_7.set(8);c.response_15.click()
assert(R.TrackFX_GetParam(nil,0,7)==8 and R.TrackFX_GetParam(nil,0,15)==1)
for _,k in ipairs({'record','solo','mute','monitor','polarity'})do c[k].click();assert(actions[k])end
c.plugins.click();c.routing.click();assert(opened and routed and c.routing.kind=='routing')
assert(extraButton and c.sends.label=='Sends' and c.sends.navigation)
c.sends.click();assert(sendTarget==tracks[1])
assert(c.plugins.y+c.plugins.h<c.sends.y and c.sends.y+c.sends.h<c.routing.y and c.routing.y<c.monitor.y and c.monitor.y<c.polarity.y)
assert(c.polarity.y+c.polarity.h<c.select.y)
assert(math.abs(c.plugins.w-84*scale)<.01 and math.abs(c.plugins.h-60*scale)<.01)
assert(c.volume.x+c.volume.w<c.plugins.x and c.volume.y+c.volume.h<c.select.y)
assert(c.pan.resetOnDoubleClick);c.pan.set(.5);c.volume.set(-6)
assert(actions.pan==.5 and actions.volume==-6)
for i=-900,120 do assert(math.abs(c.volume.fromFraction(c.volume.toFraction(i/10))-i/10)<1e-6)end
assert(math.abs(c.volume.travel-426*scale)<.001)
assert(math.abs(c.volume.y-plateY-1519*scale)<.001)
assert(c.pan.y+c.pan.h<c.record.y and c.record.y+c.record.h<c.volume.y)
assert(math.abs(c.volume.toFraction(0)-202/302)<1e-6)
old=needle;needle=nil;peak=1;now=1;drawn={}
''')
frame()
lua.execute('assert(needle>old and thresholdPointer>0)')
for mode in [1,2]:
 lua.execute('monitorMode=...;drawn={}',mode)
 frame()
 lua.execute('assert(monitorMode==1 and monitorRGB[1]>.9 or monitorMode==2 and monitorRGB[2]>.8)')
for height in [720,1080,1440,2160]:
 lua.execute('gfx.h=...;drawn={};tinted=false;leftEdge=false;rightEdge=false;fullWidth=false',height)
 frame()
 lua.execute('assert(tinted and leftEdge and rightEdge and fullWidth)')
lua.execute('gfx.h=1080')
lua.execute('tracks[1].bus=true;drawn={}')
frame()
lua.execute('assert(gfx.dest==-1 and chromeCount>=30 and silverFader);assert(busLoaded and plateSlot==711);tracks[1].bus=false;drawn={}')
frame()
lua.execute('assert(plateSlot==708)')
print('PASS: Avalon native controls, vertical button order, tint, fader mapping, stereo needle and 737 processing controls.')
lua.execute("pinned={{mode='Avalon',id=2,bus=true}};drawn={};controls={};peak=0;needle=nil")
frame()
lua.execute("assert(plateSlot==711 and controls.volume and controls.pan and controls.routing and controls.monitor and controls.polarity and controls.sends);controls.sends.click();assert(sendTarget==pinned[1])")
print('PASS: pinned Avalon bus shares the input strip controls.')
# Drive the actual shared meter reader with deliberately reordered Cockos outputs.
engine=(root/'Package/Scripts/Ehrin Stage Mixer/console.lua').read_text(encoding='utf8')
lua.execute("M=E\n"+engine[engine.index('function M.meter_find()'):engine.index('function M.control_targets(')])
lua.execute("""
master={mode='Avalon',id=3};tracks={};pinned={};controls={};drawn={}
function R.GetMasterTrack()return master end
function R.TrackFX_GetRecCount(t)assert(t==master);return 1 end
function R.TrackFX_GetNamedConfigParm(t,f)assert(f==0x1000000);return true,'Ehrin Master Meter'end
function R.TrackFX_GetEnabled()return not disabled end
function R.TrackFX_GetOffline()return false end
local meterId='meter1'
local nameCalls=0
function R.TrackFX_GetFXGUID()return meterId end
function R.TrackFX_GetNumParams()return 5 end
function R.TrackFX_GetParamName(t,f,i)nameCalls=nameCalls+1;return true,({'LUFS-S','Other','LUFS-I','peak dB','LUFS-M'})[i+1]end
local peak=-1
function R.TrackFX_GetParam(t,f,i)return ({-36,0,-14.2,peak,-12})[i+1]end
assert(M.meter_read().peak==-1 and nameCalls==5)
peak=-4;assert(M.meter_read().peak==-4 and nameCalls==5)
meterId='meter2';peak=-1;assert(M.meter_read().peak==-1 and nameCalls==10)
function R.TrackFX_SetParam(t,f,i,v)assert(f==0x1000000 and i==15 and v==1);reset=true end
function R.Track_GetPeakInfo()error('Master must use Cockos loudness outputs')end
function R.GetToggleCommandState(i)assert(i==40917);return 0 end
function R.Main_OnCommand(i)assert(i==40917);mono=true end
function R.CSurf_OnMuteChange(t,v)assert(t==master and v==-1);muted=true end
function R.TrackFX_Show(t,i,v)assert(t==master and i==0 and v==1);fx=true end
function gfx.getimgdim(slot)if slot==709 then return 375,2036 end;assert(slot==0);return 54,117 end
lines={};icons={};labels={}
function gfx.line(x,y,u,v)lines[#lines+1]=u-x end
function A.text(s)labels[#labels+1]=s end
function A.icon(s)icons[#icons+1]=s end
function A.sends(t)assert(t==master);sent=true end
function A.hit(item,x,y,w,h)controls[item.key:sub(8)]=item end
""")
frame()
lua.execute("""
assert(named=='Master')
assert(lines[#lines-1]>0 and lines[#lines]<0 and labels[1]=='-14.2' and labels[2]=='-1.0')
assert(table.concat(icons,',')=='Plugins,Sends,Routing')
assert(controls.volume and controls.pan and controls.routing.kind=='routing')
for _,key in ipairs({'RESET','mono','mute','plugins','sends'})do controls[key].click()end
assert(reset and mono and muted and fx and sent)
disabled=true;labels={};lines={}
""")
frame()
lua.execute("assert(lines[#lines-1]==lines[#lines] and labels[1]=='—' and labels[2]=='—')")
print('PASS: Avalon master uses shared Cockos LUFS-M/S/I and peak outputs, reset, offline state, standard icons and master actions.')

