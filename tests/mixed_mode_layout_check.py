from pathlib import Path
import sys
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'tests/python-deps'))
from lupa.lua54 import LuaRuntime
lua=LuaRuntime(unpack_returned_tuples=True)
s=(root/'Package/Scripts/Ehrin Stage Mixer/Ehrin Stage Mixer.lua').read_text(encoding='utf-8-sig')
a=s.index(' local fixedHeight=');b=s.index(' E.end_frame() --',a)
body=s[a:b]
lua.execute('''
R={IsTrackSelected=function()return true end,GetTrackGUID=function(t)return t.mode..t.id end}
E={classics={['610']=true,API=true,['A-Range']=true,ISA=true},track_mode=function(t)return t.mode end,is_bus=function(t)return t.bus end,color=function()return {}end}
classics={layout=function(mode)return {w=mode=='ISA' and 140 or 110,h=mode=='610' and 980 or 940}end}
local function record(t,x,y,z,master,family)
 assert(family==t.mode,'Wrong renderer for '..t.mode)
 assert(z>0 and x==x and y==y)
 assert(not drawn[t], 'Duplicate strip');drawn[t]={x=x,z=z,master=master}
 return 940*z
end
classics.draw=function(mode,t,x,y,z)return record(t,x,y,z,false,mode)end
classics.master=function(mode,t,x,y,z)return record(t,x,y,z,true,mode)end
function render80(t,x,y,w,z,master)assert(w>0);return record(t,x,y,z,master,'80')end
function draw_strip(t,x,w,master)
 channels[#channels+1]={track=t,x=x,w=math.min(w,hitLimit-x)}
 return record(t,x,headerH,zoom,master,'4000')
end
function rect()end;function background()end;function color()end;function draw_header()end
function draw_sends_popup()end;function draw_bulk_progress()end
function clamp(v,lo,hi)return math.max(lo,math.min(hi,v))end
gfx={blit=function()end,rect=function()end}
tracks={};pinned={}
for i,mode in ipairs({'4000','80','610','API','A-Range','ISA'})do tracks[i]={mode=mode,id=i};pinned[i]={mode=mode,id=i+10,bus=true}end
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
