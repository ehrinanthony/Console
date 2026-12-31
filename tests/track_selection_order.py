from pathlib import Path
import sys
root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root/'tests/python-deps'))
from lupa.lua54 import LuaRuntime
lua = LuaRuntime()
scripts = root/'Package/Scripts/Ehrin Stage Mixer'
lua.globals().factory = lua.execute((scripts/'native.lua').read_text('utf-8'))
source = (scripts/'Ehrin Stage Mixer.lua').read_text('utf-8')
assert 'Main_OnCommand(40078' not in source
assert 'Native.selection_matches(nativeSelection)' in source
def section(start, end):
    return source[source.index(start):source.index(end, source.index(start))]
lua.execute("""
local a,b,c,d,master={},{},{},{},{}
local tracks={a,b,c,d}
local sel={a,b}
local mixer,tcp,undos,drop,opened=0,0,0,nil,false
local under,where
local R={}
local masterSelected=false
function R.GetMasterTrack() return master end
function R.GetTrack(_,i) return tracks[i+1] end
function R.CountTracks() return #tracks end
function R.GetSelectedTrack(_,i) return sel[i+1] end
function R.CountSelectedTracks() return #sel end
function R.IsTrackSelected(t) if t==master then return masterSelected end;for _,v in ipairs(sel)do if t==v then return true end end return false end
function R.SetOnlyTrackSelected(t) sel={t} end
function R.GetMediaTrackInfo_Value(t,k)
 if k=='I_FOLDERDEPTH' then return t.depth or 0 end
 assert(k=='IP_TRACKNUMBER')
 for i,v in ipairs(tracks)do if t==v then return i end end
end
function R.GetParentTrack(t) return t.parent end
function R.GetTrackGUID(t) return t==b and 'parent' or tostring(t) end
local ext={}
function R.GetExtState(_,k)return ext[k] or '' end
function R.SetExtState(_,k,v) ext[k]=v;opened=k=='folder:parent' and v=='0' end
function R.GetThingFromPoint() return under,where end
function R.GetMousePosition() return 0,0 end
function R.IsTrackVisible(t,mcp) return not (mcp and t.hidden) end
function R.SetMixerScroll(t) mixer=mixer+1 end
function R.Main_OnCommandEx(id) assert(id==40913);tcp=tcp+1 end
function R.TrackList_AdjustWindows() end
function R.UpdateArrange() end
function R.ReorderSelectedTracks(i,flag) assert(flag==0);drop=i;return true end
local Native=factory(R)
local state,focus=Native.follow_selection({},nil,'test')
assert(focus==b and mixer==1 and tcp==1)
state,focus=Native.follow_selection(state,nil,'test')
assert(not focus and mixer==1 and tcp==1)
sel={a};under=a;where='mcp'
state,focus=Native.follow_selection(state,nil,'test')
assert(focus==a and mixer==1 and tcp==2)
sel={c};c.parent=b;under=c;where='tcp.name'
state,focus=Native.follow_selection(state,nil,'test')
assert(focus==c and mixer==2 and tcp==2 and opened)
sel={b};b.hidden=true
state,focus=Native.follow_selection(state,nil,'test')
assert(focus==b and mixer==2 and tcp==3)
local E={is_sub=function(t)return t.pin end,valid=function()return true end}
b.depth=1;c.depth=-1
assert(Native.drop_index(b,true,{[a]=true},E.is_sub)==3)
assert(not Native.drop_index(c,false,{[b]=true},E.is_sub))
b.depth=nil;c.depth=nil;c.parent=nil
local gfx={mouse_cap=1,mouse_x=30,mouse_y=100,h=300}
local channels={{track=a,x=0,w=100},{track=c,x=100,w=100},{track=d,x=200,w=100}}
local viewW,headerH,dpi,zoom,scrollX=400,20,1,1,0
local requestedTrack,selectionAnchor,trackDrag,lastKey
local function single(_,fn) undos=undos+1;fn() end
local function rect() end
local function clamp(x,a,b) return math.max(a,math.min(b,x)) end
""" + section('local function select_track(', 'local function input_selector(')
    + section('local function is_pinned(', 'local function interact()') + """
-- A stock mixer click changes identity without changing selection count.
assert(Native.selection_matches(state))
sel={d};under=d;where='mcp.name'
assert(not Native.selection_matches(state))
state,focus=Native.follow_selection(state,nil,'test')
assert(focus==d and mixer==2 and Native.selection_matches(state))
masterSelected=true
assert(not Native.selection_matches(state))
state,focus=Native.follow_selection(state,nil,'test')
assert(not focus and Native.selection_matches(state))
masterSelected=false
under=nil;where=nil
press_track(a)
assert(#sel==1 and sel[1]==a and requestedTrack==a)
state,focus=Native.follow_selection(state,requestedTrack,'test')
assert(focus==a and mixer==3 and Native.selection_matches(state))
sel={};assert(not Native.selection_matches(state))
sel={a};gfx.mouse_x=190;move_tracks(trackDrag,true)
assert(not drop and undos==0)
move_tracks(trackDrag,false)
assert(drop==3 and undos==1 and requestedTrack==a and not trackDrag)
sel={c,d};press_track(c);gfx.mouse_x=10;move_tracks(trackDrag,false)
assert(drop==0 and undos==2 and #sel==2)
press_track(c);move_tracks(trackDrag,false)
assert(#sel==1 and sel[1]==c and undos==2)
press_track(c);gfx.mouse_x=450;move_tracks(trackDrag,false)
assert(undos==2)
press_track(c);gfx.mouse_x=10;sel={a};move_tracks(trackDrag,false)
assert(undos==2)
d.pin=true;press_track(d);assert(not trackDrag)
-- A visible Sub-Master owns all visible descendants in project order.
local nested,leaf,other={parent=b,depth=1},{depth=-2},{pin=true}
leaf.parent=nested
b.depth=1;b.pin=true;d.pin=nil;c.parent=b
tracks={a,b,c,nested,leaf,d,other}
local visible=tracks
local revision,grouping=1,0
function R.GetProjectStateChangeCount()return revision end
function R.GetToggleCommandState()return grouping end
function E.tracks()return visible,master end
function E.is_bus(t)return t.pin or false end
""" + section('local function track_bank(', 'local function resume_frame(') + """
local function verify(expected,ordinary)
 local layout=track_bank()
 assert(#layout.pinned==#expected and #layout.tracks==#ordinary)
 for i,t in ipairs(expected)do assert(layout.pinned[i]==t and is_pinned(t))end
 for i,t in ipairs(ordinary)do assert(layout.tracks[i]==t and not is_pinned(t))end
end
verify({other,b,c,nested,leaf},{a,d})
ext['foldSub:parent']='1';revision=revision+1
verify({other,b},{a,d})
assert(bank.folded[b] and bank.pinnedSet[leaf] and not bank.folded[other])
ext['foldSub:parent']='0';revision=revision+1
verify({other,b,c,nested,leaf},{a,d})
press_track(c);assert(not trackDrag and sel[1]==c)
assert(not Native.drop_index(d,false,{[a]=true,[leaf]=true},is_pinned))
grouping=1;visible={b,nested,a,c,leaf,d,other}
verify({other,b,c,nested,leaf},{a,d})
visible={b,a,d,other};revision=revision+1
verify({other,b},{a,d})
visible={a,b,c,d,other};revision=revision+1;grouping=0;c.parent=nil;b.depth=0
verify({other,b},{a,c,d})
print('PASS: Sub-Master children, nested folders, collapse, grouping and drag protection.')
print('PASS: selection sync, folder reveal, hidden tracks, single/group moves, click, cancellation and pinned tracks.')
""")

# Exercise the mouse-down dispatch before the individual control handlers.
lua.execute("""
local R,gfx,hits,channels={}, {mouse_cap=1}, {}, {}
local headerH,previousCap=32,0
local selectionAnchor,requestedTrack,centerOnRelease=1,1,1
local selected,pressed
function R.CountSelectedTracks2(_,includeMaster) assert(includeMaster);return #selected end
function R.GetSelectedTrack2(_,i,includeMaster) assert(includeMaster);return selected[i+1] end
function R.CSurf_OnSelectedChange(t,state)
 assert(t and state==0 and table.remove(selected)==t)
end
function R.TrackList_AdjustWindows()end
function R.UpdateArrange()end
local function press_track(t) pressed=t end
""" + section('local function interact()', ' if down and not was and hover then') + """
end
for _,size in ipairs({{1920,1080},{1280,720}}) do
 gfx.w,gfx.h=size[1],size[2]
 channels={{x=0,w=100.3,track=1},{x=112.3,w=100,track=2},{x=gfx.w-100,w=100,track='master'}}
 local function click(x,y)
  selected={1,2,'master'};pressed=nil
  gfx.mouse_x,gfx.mouse_y=x,y;interact()
  return #selected
 end
 assert(click(99,100)==3 and pressed==1)
 assert(click(100,100)==0 and not selectionAnchor and not requestedTrack and not centerOnRelease)
 assert(click(111,100)==0 and click(112,100)==3 and pressed==2)
 assert(click(gfx.w/2,gfx.h/2)==0)
 assert(click(-1,100)==3 and click(300,10)==3 and click(300,gfx.h)==3)
 previousCap=1;assert(click(300,100)==3);previousCap=0
 channels[1].mode='Drums';channels[1].z=1
 function R.GetMasterTrack()return 'master' end
 local removed
 E={channelSection=function(t,u,v,shortcut)
  assert(t==1 and u==50 and v==68 and shortcut);return 'gain'
 end,custom_shortcut=function(t,k,r)assert(t==1 and k=='gain');removed=r end}
 hits={{x=40,y=90,w=20,h=20,kind='knob'}}
 gfx.mouse_cap=9;assert(click(50,100)==3 and removed==false and not pressed)
 previousCap=0;gfx.mouse_cap=17;assert(click(50,100)==3 and removed and not pressed)
 gfx.mouse_cap=1;previousCap=0;hits={}
 editor={};assert(click(300,100)==3);editor=nil
 hits={{x=290,y=90,w=20,h=20}};assert(click(300,100)==3);hits={}
end
print('PASS: empty mixer area, spacer boundaries, master deselection and protected clicks.')
""")
