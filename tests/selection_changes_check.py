"""Run the actual header and channel menu handlers with changing host selection."""
from pathlib import Path
import runpy

ctx=runpy.run_path(str(Path(__file__).with_name('channel_modes_check.py')))
lua=ctx['lua']
s=(ctx['scripts']/'Ehrin Stage Mixer.lua').read_text(encoding='utf8')
lua.execute("""
local E,project=M,0
local a,b,c={fx={},ext={}},{fx={},ext={}},{fx={},ext={}}
tracks={a,b,c}
local selection={a,b}
function R.IsTrackSelected(t)for _,v in ipairs(selection)do if t==v then return true end end return false end
function R.CountSelectedTracks()return #selection end
function R.GetSelectedTrack(_,i)return selection[i+1] end
function R.SetOnlyTrackSelected(t)selection={t}end
function R.Undo_BeginBlock2()end
function R.Undo_EndBlock2()end
local function single(_,fn)fn()end
local function finish_drag()end
local modeJob
local Native={}
gfx={mouse_x=0,mouse_y=0,clienttoscreen=function()return 0,0 end}
""" + s[s.index('local function start_mode('):s.index('local function clean_unused()')] +
s[s.index('local function track_context_menu('):s.index('-- Keep a multi-selection intact')] + """
local function finish()while modeJob do process_mode() end end
local previous=M.mode(0)
start_mode('Abbey',{a,b})
selection={c}
finish()
assert(M.mode(0)==previous and M.view(0,master)==previous and M.view(0,c)==previous and #c.fx==0)
assert(M.view(0,a)=='Abbey' and M.view(0,b)=='Abbey')
selection={a,b};assert(M.mode_bar_view(0)==previous)
selection={a,c};assert(M.mode_bar_view(0)==previous)
selection={b,a};M.set_bus(b,true)
-- Simulate a native menu that changes the live selection before returning.
R.Console_ShowNarrowMenu=true;R.Console_ShowTrackMenu=true;R.Console_ShowEffectMenu=true
local choice=1
function Native.track_menu(t,x,y,bus,offer)assert(offer);selection={c};return choice end
choice=12;track_context_menu(a)
assert(M.is_effect(a) and M.is_effect(b) and not M.is_effect(c))
assert(M.view(0,a)=='Abbey' and M.drum_fx(a).busEQ)
selection={a,b};choice=13
track_context_menu(a)
assert(M.narrow(a) and M.narrow(b) and not M.narrow(c) and M.is_effect(a))
selection={a,b};choice=1
track_context_menu(a)
assert(M.narrow(a) and M.narrow(b))
selection={a,b};choice=13;track_context_menu(a)
assert(not M.narrow(a) and not M.narrow(b))
assert(M.is_bus(a) and M.is_bus(b) and not M.is_bus(c))
selection={b,a};choice=1;track_context_menu(b)
assert(not M.is_bus(a) and not M.is_bus(b))
selection={a,b};choice=9;track_context_menu(b);finish()
assert(M.view(0,a)=='Drums' and M.view(0,b)=='Drums' and #c.fx==0)
selection={a,b,c}
gfx.showmenu=function()selection={c};return 1 end
M.custom_menu(a,'comp')
local model=M.drum_fx(a).models.comp
assert(model and M.drum_fx(b).models.comp==model and #c.fx==0)
selection={a,b,c}
gfx.showmenu=function(menu)return 1+select(2,menu:gsub('|',''))end
M.custom_menu(b,'comp')
assert(not M.drum_fx(a).models.comp and not M.drum_fx(b).models.comp and #c.fx==0)
-- Fallback track menu, including a right-click outside the selection.
R.Console_ShowNarrowMenu=nil;R.Console_ShowTrackMenu=nil
selection={a,b}
gfx.showmenu=function(menu)assert(menu:find('Bus|Effect|>Mode',1,true));assert(menu:match('<[^|]+|Narrow Fader$'));selection={c};return 4+#M.track_views end
track_context_menu(a)
assert(M.narrow(a) and M.narrow(b) and not M.narrow(c) and not M.is_effect(a))
selection={a,b}
gfx.showmenu=function(menu)assert(menu:find('!Narrow Fader',1,true));return 4+#M.track_views end
track_context_menu(a)
assert(not M.narrow(a) and not M.narrow(b))
selection={a,b,c}
gfx.showmenu=function(menu)assert(menu:find('Bus|Effect|>Mode',1,true));selection={c};return 3 end
track_context_menu(a)
assert(M.is_effect(a) and M.is_effect(b) and M.is_effect(c))
selection={a,b,c}
gfx.showmenu=function(menu)assert(menu:find('Bus|!Effect|>Mode',1,true));return 3 end
track_context_menu(a)
assert(not M.is_effect(a) and not M.is_effect(b) and not M.is_effect(c))
gfx.showmenu=function(menu)selection={c};return menu:find('Effect',1,true) and 5 or 4 end
selection={a,b};track_context_menu(a);finish()
assert(M.view(0,a)=='610' and M.view(0,b)=='610' and M.view(0,c)==previous)
selection={a,b};track_context_menu(c);finish()
assert(M.view(0,c)=='610' and M.mode(0)==previous)
for _,v in ipairs({{a},{},{a,b},{a,b,c}}) do
 selection=v
 for _,target in ipairs({'Drums','4000'})do
  start_mode(target)
  assert(not modeJob.channel and #modeJob.tracks==4)
  finish()
  assert(M.mode_bar_view(0)==target and M.mode(0)==target)
  local fresh={fx={},ext={}}
  for _,t in ipairs({a,b,c,master,fresh})do assert(M.view(0,t)==target)end
 end
end
print('PASS: mode bar, native and fallback menus, Bus, Custom module and No Module, mixed selections and global fallback')
""")
# Exercise the real hit registration and mouse dispatch, including the saved
# selection, arm independence, monitor menu, output flags and cancel.
lua.execute("""
local E=M
local a,b,c={I_RECARM=0,I_RECMON=0,I_RECMODE_FLAGS=16},{I_RECARM=1,I_RECMON=2,I_RECMODE_FLAGS=32},{}
local selection={a,b}
function R.IsTrackSelected(t)for _,v in ipairs(selection)do if t==v then return true end end return false end
function R.CountSelectedTracks()return #selection end
function R.GetSelectedTrack(_,i)return selection[i+1]end
function R.GetMediaTrackInfo_Value(t,k)return t[k] or 0 end
function R.SetMediaTrackInfo_Value(t,k,v)
 assert(k~='I_RECARM' and k~='I_RECMON' and k~='B_MUTE' and k~='B_PHASE' and k~='I_SOLO')
 t[k]=v
end
for api,field in pairs{RecArm='I_RECARM',InputMonitor='I_RECMON',Mute='B_MUTE',Polarity='B_PHASE',Solo='I_SOLO'} do
 R['SetTrackUI'..api]=function(t,v,flags)assert(flags==3);t[field]=v end
end
function R.TrackList_AdjustWindows()end
function R.TrackList_UpdateAllExternalSurfaces()end
local mode='Drums'
function E.track_mode()return mode end
local project,headerH,zoom,hitLimit,previousCap,channels,viewW=0,0,1,1920,0,{},1920
local controlTrack,controlGUID,hits,hover
local count=0
local function single(label,fn)count=count+1;fn()end
gfx={w=1920,h=1080,mouse_x=20,mouse_y=25,mouse_wheel=0,mouse_hwheel=0}
E.record=dofile(dir..'record_controls.lua')(E,R)
""" + s[s.index('local panelCache\n'):s.index('local function begin_undo(')] +
s[s.index('local function interact()'):s.index('local render80=')] + """
local function choose(track,choice,check)
 controlTrack=track;controlGUID=nil;hits={}
 local button=hit({key=R.GetTrackGUID(track)..'record',kind='button',click=function()error('arm changed')end},10,15,30,30)
 assert(button.recordTrack==track)
 local calls=0
 gfx.showmenu=function(str)
  calls=calls+1
  assert(str:find(check,1,true),str)
  selection={c}
  return choice
 end
 previousCap=0;gfx.mouse_cap=2;interact();interact()
 assert(calls==1)
end
choose(a,1,'!Record Input')
assert(a.I_RECMODE==2 and b.I_RECMODE==2 and not c.I_RECMODE and a.I_RECARM==0 and a.I_RECMON==1)
choose(a,0,'!Record Disabled (Monitor Only)')
assert(count==1)
assert(b.I_RECARM==0 and b.I_RECMON==1 and not c.I_RECARM and not c.I_RECMON)
assert(hits[1].recordLocked)
gfx.mouse_cap=1;R.time_precise=function()return 1 end
interact()
assert(count==1 and a.I_RECARM==0)
-- Draw precedes interaction. An earlier click must never light while the
-- pointer lands on a different button, even if lastKey still holds its ID.
do
 local saved=hits
 local state={}
 hits={}
 for i,k in ipairs{'A','B'}do
  hits[i]={key=k,x=(i-1)*40,y=10,w=30,h=30,kind='button',navigation=true,
   click=function()state[k]=not state[k]end}
 end
 for _,x in ipairs{15,15,55}do
  gfx.mouse_cap=0;interact()
  gfx.mouse_x=x;gfx.mouse_cap=1
  assert(not panelCache.held('A') and not panelCache.held('B'))
  interact()
  assert(panelCache.held(x==15 and 'A' or 'B'))
  gfx.mouse_cap=0
  assert(not panelCache.held('A') and not panelCache.held('B'))
  interact()
 end
 assert(not state.A and state.B)
 hits=saved;gfx.mouse_x=20
end
selection={a,b}
assert(E.control_button(a,'record') and a.I_RECARM==0 and b.I_RECARM==0)
a.I_RECMON=0
choose(a,1,'!Record Disabled')
assert(a.I_RECARM==0 and a.I_RECMON==1)
selection={a,b};choose(a,11,'!Post-Fader')
assert(a.I_RECMODE_FLAGS==18 and b.I_RECMODE_FLAGS==34)
choose(a,14,'Input Monitoring')
assert(a.I_RECMON==1 and b.I_RECMON==1)
choose(a,2,'!Record Disabled')
assert(a.I_RECMODE==0 and b.I_RECMODE==2 and a.I_RECARM==0 and a.I_RECMON==1)
selection={a,b}
assert(E.control_button(a,'record') and a.I_RECARM==1 and b.I_RECARM==0)
for key,field in pairs{mute='B_MUTE',polarity='B_PHASE',solo='I_SOLO'}do
 a[field]=0;b[field]=1
 assert(E.control_button(a,key) and a[field]==1 and b[field]==1 and not c[field])
 assert(E.control_button(b,key) and a[field]==0 and b[field]==0 and not c[field])
end
-- Menu detents use the same selection as cycling the monitor button.
for _,n in ipairs{0,2,1}do
 assert(E.control_button(b,'monitor'..n))
 assert(a.I_RECMON==n and b.I_RECMON==n and c.I_RECMON==nil)
end
-- Exercise real Shift + Click dispatch with a mixed selection. One undo
-- block covers all writes, including when an empty channel leads the click.
do
 local oldCount,oldValid=R.TrackFX_GetCount,E.valid
 local empty={I_FXEN=1}
 selection={a,b,empty}
 R.TrackFX_GetCount=function(t)return t==empty and 0 or 2 end
 E.valid=function()return true end
 a.I_FXEN,b.I_FXEN,c.I_FXEN=0,1,1
 local function shift(t,expected)
  local before=count
  controlTrack=t;controlGUID=nil;hits={}
  hit({key=R.GetTrackGUID(t)..'Plugins',kind='button',navigation=true,click=function()error('opened window')end},10,15,30,30)
  gfx.mouse_x=16;gfx.mouse_y=20;gfx.mouse_cap=9;previousCap=0
  interact();interact();gfx.mouse_cap=0;interact()
  assert(count==before+expected and empty.I_FXEN==1)
 end
 shift(b,1);assert(a.I_FXEN==0 and b.I_FXEN==0 and c.I_FXEN==1)
 shift(empty,1);assert(a.I_FXEN==1 and b.I_FXEN==1)
 shift(c,1);assert(c.I_FXEN==0 and a.I_FXEN==1 and b.I_FXEN==1)
 selection={empty};shift(empty,0)
 R.TrackFX_GetCount,E.valid=oldCount,oldValid
end
selection={c}
for _,m in ipairs(E.native_views)do
 mode=m
 choose(a,1,'!Record Input')
 local grey=0
 gfx.getpixel=function()return .95,.18,.08 end
 gfx.setimgdim=function()end
 gfx.set=function(r,g,b)assert(r==g and g==b);grey=grey+1 end
 gfx.rect=function()end
 gfx.blit=function()end
 choose(a,2,'!Record Disabled')
 assert((mode=='Drums' or mode=='Abbey')==(grey==0),mode)
end
print('PASS: Record menus, grey masks, selection, monitor-only disarm, flags and arm lock')
""")
