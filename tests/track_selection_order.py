from pathlib import Path
import sys
root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root/'tests/python-deps'))
from lupa.lua54 import LuaRuntime
lua = LuaRuntime()
scripts = root/'Package/Scripts/Ehrin Stage Mixer'
lua.globals().factory = lua.execute((scripts/'native.lua').read_text('utf-8'))
source = (scripts/'Ehrin Stage Mixer.lua').read_text('utf-8')
def section(start, end):
    return source[source.index(start):source.index(end, source.index(start))]
lua.execute("""
local a,b,c,d,master={},{},{},{},{}
local tracks={a,b,c,d}
local sel={a,b}
local mixer,tcp,undos,drop,opened=0,0,0,nil,false
local under,where
local R={}
function R.GetMasterTrack() return master end
function R.GetTrack(_,i) return tracks[i+1] end
function R.CountTracks() return #tracks end
function R.GetSelectedTrack(_,i) return sel[i+1] end
function R.CountSelectedTracks() return #sel end
function R.IsTrackSelected(t) for _,v in ipairs(sel)do if t==v then return true end end return false end
function R.SetOnlyTrackSelected(t) sel={t} end
function R.GetMediaTrackInfo_Value(t,k)
 if k=='I_FOLDERDEPTH' then return t.depth or 0 end
 assert(k=='IP_TRACKNUMBER')
 for i,v in ipairs(tracks)do if t==v then return i end end
end
function R.GetParentTrack(t) return t.parent end
function R.GetTrackGUID(t) return 'parent' end
function R.SetExtState(_,k,v) opened=k=='folder:parent' and v=='0' end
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
    + section('local function press_track(', 'local function interact()') + """
press_track(a);gfx.mouse_x=190;move_tracks(trackDrag,true)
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
print('PASS: selection sync, folder reveal, hidden tracks, single/group moves, click, cancellation and pinned tracks.')
""")
