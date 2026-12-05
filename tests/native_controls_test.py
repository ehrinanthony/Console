from pathlib import Path
import sys
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root.parent/'Shadow Track Helper/.test-libs'))
from lupa import LuaRuntime
lua=LuaRuntime(unpack_returned_tuples=True)
scripts=root/'Package/Scripts/Ehrin Stage Mixer'
for file in scripts.glob('*.lua'):
    lua.execute('assert(load(...))',file.read_text(encoding='utf-8-sig'))
lua.execute('factory=assert(load(...))()', (scripts/'native.lua').read_text())
lua.execute(r'''
local tracks={{selected=true},{selected=false},{selected=false,hidden=true}}
local master={selected=true}
local assigned={{id=100,keys={'Ctrl+T'}},{id=101,keys={'Ctrl+Shift+Z'}},{id=102,keys={'Delete'}},{id=103,keys={'F2'}},{id=104,keys={'Ctrl+Shift+Alt+P'}}}
local calls={}
local R={
 GetMasterTrack=function()return master end,
 CountTracks=function()return #tracks end,
 GetTrack=function(_,i)return tracks[i+1]end,
 SetTrackSelected=function(t,on)t.selected=on end,
 CSurf_OnSelectedChange=function(t,v)t.selected=v==1 end,
 SetCursorContext=function(ctx)assert(ctx==0);calls.context=ctx end,
 TrackList_AdjustWindows=function()end,UpdateArrange=function()end,
 SectionFromUniqueID=function(id)assert(id==0);return id end,
 kbd_enumerateActions=function(_,i)return assigned[i+1] and assigned[i+1].id or 0 end,
 CountActionShortcuts=function(_,id)for _,a in ipairs(assigned)do if a.id==id then return #a.keys end end end,
 GetActionShortcutDesc=function(_,id,i)for _,a in ipairs(assigned)do if a.id==id then return true,a.keys[i+1] end end end,
 Main_OnCommandEx=function(cmd)calls.command=cmd end,
 IsTrackSelected=function(t)return t.selected end,
 SetOnlyTrackSelected=function(t)for _,tr in ipairs(tracks)do tr.selected=tr==t end;master.selected=master==t end,
 GetMainHwnd=function()return 'main' end,
 Console_ShowTrackMenu=function(t,x,y,bus)calls.menu={'track_panel',x,y,'main',t};calls.bus=bus;return 1 end
}
local N=factory(R)
assert(N.key(1,4));for _,t in ipairs(tracks)do assert(t.selected)end;assert(not master.selected)
assert(N.key(20,4) and calls.command==100,'Custom Ctrl+T lost')
assert(N.key(26,12) and calls.command==101,'Redo modifiers')
assert(N.key(6579564,0) and calls.command==102,'Delete')
assert(N.key(26162,0) and calls.command==103,'F2')
assert(N.key(272,28) and calls.command==104,'Ctrl Alt Shift ordering')
assigned[1].id=200;assert(N.key(20,4) and calls.command==200,'Changed shortcut was cached')
assert(not N.key(string.byte('Q'),0),'Unassigned key dispatched')
assert(N.track_menu(tracks[1],25.5,44.8,true))
assert(calls.bus==true,'Bus checkbox state not passed to native menu')
assert(tracks[2].selected,'Context menu destroyed multi-selection')
assert(calls.menu[1]=='track_panel' and calls.menu[2]==25 and calls.menu[3]==44 and calls.menu[5]==tracks[1])
tracks[3].selected=false;N.track_menu(tracks[3],0,0)
assert(tracks[3].selected and not tracks[1].selected,'Right-click target not selected')
print('PASS: Lua compilation, Ctrl+A including hidden tracks, configured shortcuts and changes, modifiers, function/delete keys, native menu targeting, and multiselection preservation.')
''')
