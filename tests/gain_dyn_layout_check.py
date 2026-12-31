"""Render both production SSL faces with the mixer geometry, including 1920x1080."""
from pathlib import Path
import runpy
root=Path(__file__).resolve().parents[1]
lua=runpy.run_path(str(root/'tests/input4000_integration.py'))['lua']
g=lua.globals()
source=(root/'Package/Scripts/Ehrin Stage Mixer/Ehrin Stage Mixer.lua').read_text('utf8')
g.fixed=lua.eval(source.split('local fixedHeight=')[1].splitlines()[0])
assert 'hover.sslMenu' not in source and 'edit_control(hover)' in source
g.modelKeySource=source[source.index('function panelCache.modelKey'):source.index('local function draw_meter(')]
lua.execute("""
local t=channel
function R.GetTrackGUID(t)return 'test:'end
M.mode_step(M.mode_begin('4000',0,t))
M.dyn_write(t,0,1)
M.dyn_write(t,1,4)
M.dyn_write(t,3,.4)
M.dyn_write(t,7,.4)
local noop=function()end
gfx={circle=noop,drawstr=noop,texth=10,measurestr=function(s)return #s*gfx.texth*.52 end}
local function check(a,b,w,h)
 assert(a>=-1 and b>=-1 and a+w<=width+1 and b+h<=height+1, a..' '..b)
end
local function hit(i,x,y,w,h)
 check(x,y,w,h)
 assert(not items[i.key],i.key)
 for key,other in pairs(items)do
  assert(x+w<=other.x+.25 or other.x+other.w<=x+.25 or y+h<=other.y+.25 or other.y+other.h<=y+.25,key..' overlaps '..i.key)
 end
 items[i.key]={x=x,y=y,w=w,h=h,i=i}
 return i
end
local muted,pen,readouts={166,172,172}
function gfx.drawstr(str)
 if str:match('^[%d.+-]') or str=='∞' or str=='Limit' or str:match('Hz$') or str=='Q' or str:match(' dB$') then
  assert(pen==muted or M.model(t)==3 and pen[1]==255 and pen[2]==218,'4000 value is not grey: '..str)
  readouts=readouts+1
 end
end
local A={E=M,R=R,colors={muted=muted,red={140,36,33},blue={},brown={},gray={},green={}},
 cache={read=function(f,...)return f(...)end,draw=function(t,x,y,w,h,s,f)f(x,y)end},
 setfont=function(i,n,h)gfx.texth=h end,color=function(c)pen=c end,rect=check,gradient=check,line=noop,hit=hit,
 knob=function(key,label,x,y,r,c,n,lo,hi,d,set)
  if key=='test:input4000' then assert(c[1]>2*c[2])end
  return hit({key=key,label=label,set=set},x-r-6*z,y-r-6*z,2*r+12*z,2*r+12*z)
 end,
 value_hit=function(i,x,y,w,h)hit({key=i.key..'Value'},x,y,w,h)end}
local env=setmetatable({panelCache=A.cache,E=M,R=R,clamp=function(x,a,b)return math.min(b,math.max(a,x))end,
 knob=A.knob,text=noop,colors=A.colors,zoom=1,color=noop,button=function(label,x,y,w,h,on,fn,key)
  hit({key=key,label=label,click=fn,on=on},x,y,w,h)
 end},{__index=_G})
gfx.rect=check
assert(load(modelKeySource,'modelKey','t',env))()
A.line=A.cache.rule
local draw=dofile(dir..'ssl4000.lua')(A)
for _,screen in ipairs({{1280,720},{1366,768},{1368,864},{1920,1040},{1920,1080},{2560,1440},{3840,2160}})do
 for _,dpi in ipairs({1,1.25,1.5,2})do
  local available=screen[2]-24-27*dpi
  z=math.min(dpi,available/(fixed+332))
  local travel=available-fixed*z
  width=168*z-2
  height=176*z/346*1190+math.min(120*z,travel*.25)-29*z
  for _,dyn in ipairs({true,false})do
   readouts=0
   items={};draw(t,0,0,width,height,dyn)
   assert(readouts==(dyn and 24 or 36),readouts)
   local function at(k)return assert(items['test:'..k],k)end
   for _,key in ipairs(dyn and {'ssl_chin','ssl_chout'} or {'ssl_ch','dyntoggle_13'})do
    local face=at(key);assert(face.h>face.w*1.6,key)
   end
   for _,k in ipairs({'ssl_insp','ssl_ins','ssl_link','ssl_dynmon' ,'ssl_eqmon'})do assert(not items['test:'..k])end
   for _,face in pairs(items)do
    if face.i.set then assert(math.abs(face.w-12*z-36*width/166)<.001)end
   end
   if dyn then
    assert(not items['test:eqBlack'] and not items['test:eqBrown'])
    at('input4000').i.set(16);assert(M.input4000_read(t)==16)
    assert(at('dyn_5').x>at('dyn_6').x and at('dyn_5').y<at('dyn_6').y and at('dyn_6').y<at('dyn_7').y)
    at('dyntoggle_4');at('dyntoggle_8');at('dyntoggle_9')
    assert(at('ssl_chin').x<at('ssl_chout').x)
    assert(at('ssl_chin').i.label=='In' and at('ssl_chout').i.label=='Out')
    at('ssl_chout').i.click();assert(M.ssl_state(t).chout)
    at('ssl_chin').i.click();assert(M.ssl_state(t).chin)
   else
    assert(at('filters00').x>at('filters10').x and at('filters00').y<at('filters10').y)
    assert(at('ssl_ch').x<at('dyntoggle_13').x)
    assert(at('dyntoggle_13').i.label=='SC')
    local switch,brown,pink=at('eqBlack'),at('eqBrown'),at('eqPink')
    assert(switch.x+switch.w<pink.x and pink.y==switch.y)
    assert(brown.x+brown.w<switch.x and brown.y==switch.y)
    for _,key in ipairs({'hfBell','lfBell'})do
     local bell=at(key)
     assert(math.floor(pink.x+pink.w+.5)==math.floor(bell.x+bell.w+.5),'EQ switch edge')
    end
    assert(switch.y>at('eq20').y+at('eq20').h and switch.y+switch.h<at('eq10').y)
    assert(not at('eq00').i.sslMenu and not at('eq01').i.sslMenu)
    local before=M.model(t)
    assert(switch.i.on==(before==1))
    assert(brown.i.on==(before==0))
    assert(at('hfBell').i.label==(before==2 and '×3' or 'Bell'))
    assert(pink.i.on==(before==2))
    if before==0 then switch.i.click() else (before==1 and pink or brown).i.click() end
    assert(M.model(t)==(before+1)%3)
    at('hfBell');at('lfBell');at('ssl_split')
    local current=M.model(t)
    M.set_model(t,3)
    for _,bus in ipairs({false,true})do
     items={}
     if bus then
      local saved=height
      height=width*1190/346
      env.zoom=z
      local function layout(model)
       M.set_model(t,model);items={}
       A.cache.eq(t,0,0,width,height)
       return items
      end
      local ref=layout(0)
      layout(3)
      for key,other in pairs({uv4000_0='eq31',uv4000_1='eq30',uv4000_2='eq21',uv4000_3='eq22',
        uv4000_4='eq20',uv4000_6='eq11',uv4000_7='eq12',uv4000_8='eq10',uv4000_10='eq01',
        uv4000_11='eq00',uvHMF='hfBell',uvLMF='lfBell',eqIn='eqIn',filters00='filters00',filters10='filters10'})do
       local a,b=at(key),ref['test:'..other]
       assert(a.x==b.x and a.y==b.y and a.w==b.w and a.h==b.h,key)
      end
      height=saved
     else draw(t,0,0,width,height,false)end
     for _,k in ipairs({'eqBlack','eqBrown','eqPink'})do assert(not at(k).i.on)end
     for _,p in ipairs({0,1,2,3,4,6,7,8,10,11})do at('uv4000_'..p)end
     at('uvHMF');at('uvLMF');assert(not items['test:uvHPF'] and not items['test:uv4000_13'])
     if bus then assert(at('eqIn').x>width*.43 and at('eqIn').y==at('eqBrown').y) else at('ssl_split');at('ssl_ch');at('dyntoggle_13')end
    end
    M.set_model(t,current)
    items={};draw(t,0,0,width,height,false)
    for b=0,3 do for p=0,(b==1 or b==2) and 2 or 1 do at('eq'..b..p)end end
   end
  end
 end
end
""")
print('PASS: both 4000 pages at 7 resolutions including 1920x1080, four DPI scales, switch placement, bounds, no overlapping hits')
lua.execute("""
E={};colors={ink={}}
function line()end
function text()end
function rect()end
""")
header=source[source.index('local function draw_header()'):source.index('local function draw_bulk_progress()')]
lua.execute('''
gfx.blit=function()end
function background()end
hits={}; switched=nil; project=0; active='4000'
gfx.mouse_x=0;gfx.mouse_y=0;mixerWindow=true
E.mode_bar_view=function()return active end
E.track_views={'Drums','610','Avalon','80','API','4000','A-Range','Abbey','ATB','ISA'}
E.mode_label=function(mode)return ({['80']='1073',API='2448',Avalon='737',Drums='Custom'})[mode] or mode end
function hit(item,x,y,w,h)item.x=x;item.y=y;item.w=w;item.h=h;hits[#hits+1]=item end
function start_mode(target)switched=target end
function toggle_window()end
''')
draw_header=lua.execute(header+'\nreturn draw_header')
for dpi in (1,1.5,2):
    for width in (320,640,1280,1920):
        g.dpi=dpi;g.headerH=27*dpi;g.gfx.w=width*dpi;g.hits=lua.table()
        draw_header()
        buttons=[h for h in g.hits.values() if str(h['key']).startswith('modelSelect:')]
        assert [h['label'] for h in buttons]==['Custom','610','737','1073','2448','4000','A-Range','Abbey','ATB','ISA']
        for i,b in enumerate(buttons):
            assert b['x']>=0 and b['x']+b['w']<g.gfx.w-108*dpi
            if i: assert buttons[i-1]['x']+buttons[i-1]['w']<b['x']
            g.switched=None;b['click']()
            assert g.switched=={'1073':'80','2448':'API','737':'Avalon','Custom':'Drums'}.get(b['label'],b['label'])
print('PASS: model labels, 12 window-bar sizes, window-control clearance and all ten selection callbacks.')
