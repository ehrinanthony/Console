"""Exercise the compiled REAPER extension against real Win32 menu objects."""
import ctypes as C
from pathlib import Path

root=Path(__file__).resolve().parents[1]
user=C.WinDLL('user32',use_last_error=True)
user.CreatePopupMenu.restype=C.c_void_p
user.AppendMenuW.argtypes=[C.c_void_p,C.c_uint,C.c_size_t,C.c_wchar_p]
user.GetMenuItemCount.argtypes=[C.c_void_p]
user.GetSubMenu.argtypes=[C.c_void_p,C.c_int];user.GetSubMenu.restype=C.c_void_p
user.GetMenuItemID.argtypes=[C.c_void_p,C.c_int];user.GetMenuItemID.restype=C.c_uint
user.GetMenuState.argtypes=[C.c_void_p,C.c_uint,C.c_uint];user.GetMenuState.restype=C.c_uint
user.GetMenuStringW.argtypes=[C.c_void_p,C.c_uint,C.c_wchar_p,C.c_int,C.c_uint]
user.DestroyMenu.argtypes=[C.c_void_p]
Register=C.CFUNCTYPE(C.c_int,C.c_char_p,C.c_void_p)
GetFunc=C.CFUNCTYPE(C.c_void_p,C.c_char_p)
Popup=C.CFUNCTYPE(None,C.c_char_p,C.c_int,C.c_int,C.c_void_p,C.c_void_p,C.c_int,C.c_int)
Validate=C.CFUNCTYPE(C.c_bool,C.c_void_p,C.c_void_p,C.c_char_p)
Master=C.CFUNCTYPE(C.c_void_p,C.c_void_p)
MenuHook=C.CFUNCTYPE(None,C.c_char_p,C.c_void_p,C.c_int)
CommandHook=C.CFUNCTYPE(C.c_bool,C.c_int,C.c_int)
Show=C.CFUNCTYPE(C.c_int,C.c_void_p,C.c_int,C.c_int,C.c_bool)
class Info(C.Structure):
    _fields_=[('version',C.c_int),('hwnd',C.c_void_p),('register',Register),('getfunc',GetFunc)]
narrow_menu=narrow_on=False;effect_menu=False;effect_on=False
registered={};errors=[];expected_bus=False;choose=0;calls=0;command_ids={};active_mode=b'';project_mode=b'4000'
def capture(fn):
    try: fn()
    except Exception as e: errors.append(e)
@Register
def register(name,pointer):
    name=name.decode()
    if name=='command_id':
        key=C.string_at(pointer).decode();command_ids.setdefault(key,53001+len(command_ids));return command_ids[key]
    if name.startswith('-'): registered.pop(name[1:],None)
    else: registered[name]=pointer
    return 1
@Validate
def validate(project,track,kind): return track in (1,2) and kind==b'MediaTrack*'
@Master
def master(project): return 2
@Popup
def popup(name,x,y,parent,track,ctx2,ctx3):
    global calls
    calls+=1
    def test():
        assert name==b'track_panel' and (x,y)==(120,240)
        menu=user.CreatePopupMenu();sub=user.CreatePopupMenu()
        try:
            assert user.AppendMenuW(menu,0,40001,'Insert New Track')
            assert user.AppendMenuW(menu,8,40002,'Existing Checked Option')
            assert user.AppendMenuW(sub,0,40003,'Native Child Option')
            assert user.AppendMenuW(menu,16,sub,'Native Submenu')
            hook=MenuHook(registered['hookcustommenu'])
            hook(b'Track control panel context',menu,0)
            assert user.GetMenuItemCount(menu)==3
            if narrow_menu:
                assert user.AppendMenuW(menu,0,53013,'Narrow Fader')
            hook(b'Track control panel context',menu,1)
            has_bus=track!=2
            mode_index=4+int(effect_menu) if has_bus else 3
            if narrow_menu:
                caption=C.create_unicode_buffer(50)
                user.GetMenuStringW(menu,mode_index+1,caption,50,0x400)
                assert caption.value=='Narrow Fader'
                assert bool(user.GetMenuState(menu,53013,0)&8)==narrow_on
            assert user.GetMenuItemCount(menu)==mode_index+1+int(narrow_menu)
            label=C.create_unicode_buffer(50)
            if has_bus:
                assert user.GetMenuItemID(menu,3)==53001
                user.GetMenuStringW(menu,3,label,50,0x400)
                assert label.value=='Bus'
                assert bool(user.GetMenuState(menu,53001,0)&8)==expected_bus
            if effect_menu:
                user.GetMenuStringW(menu,4,label,50,0x400)
                assert label.value=='Effect'
                assert bool(user.GetMenuState(menu,53012,0)&8)==effect_on
            user.GetMenuStringW(menu,mode_index,label,50,0x400)
            assert label.value=='Mode'
            modes=user.GetSubMenu(menu,mode_index)

            assert user.GetMenuItemCount(modes)==10
            ids=[b'4000',b'80',b'610',b'API',b'A-Range',b'ISA',b'Avalon',b'Drums',b'Abbey',b'ATB']
            expected=9 if preview==3 else 8 if preview==2 else 6 if preview else ids.index(active_mode or project_mode or b'Drums')
            for i,text in enumerate(['Custom','610','737','1073','2448','4000','A-Range','Abbey','ATB','ISA']):
                user.GetMenuStringW(modes,i,label,50,0x400)
                assert label.value==text
                index=[7,2,6,1,3,0,4,8,9,5][i]
                assert user.GetMenuItemID(modes,i)==53002+index
                assert bool(user.GetMenuState(modes,53002+index,0)&8)==(index==expected)
            assert user.GetMenuState(menu,40002,0)&8
            assert user.GetMenuItemCount(sub)==1
            hook(b'Track control panel context',menu,1)
            assert user.GetMenuItemCount(menu)==mode_index+1+int(narrow_menu),'Duplicate menu item'
            command=CommandHook(registered['hookcommand'])
            assert not command(40001,0),'Native menu command swallowed'
            if choose: assert command(53000+choose,0)
        finally: user.DestroyMenu(menu)
    capture(test)
TrackString=C.CFUNCTYPE(C.c_bool,C.c_void_p,C.c_char_p,C.c_void_p,C.c_bool)
ProjectString=C.CFUNCTYPE(C.c_int,C.c_void_p,C.c_char_p,C.c_char_p,C.c_void_p,C.c_int)
@TrackString
def track_string(track,key,buffer,write):
    if key.endswith(b".narrow"):
        C.memmove(buffer,b'1\0' if narrow_on else b'\0\0',2);return True
    if key.endswith(b".role"):
        C.memmove(buffer,b'effect\0' if effect_on else b'normal\0',7);return True
    if key.endswith(b"avalon_view"):
        C.memmove(buffer,b"ATB\0" if preview==3 else b"Abbey\0" if preview==2 else b"1\0" if preview else b"\0",4 if preview==3 else 6 if preview==2 else 2);return True
    C.memmove(buffer,active_mode+b'\0',len(active_mode)+1);return True
@ProjectString
def project_string(project,section,key,buffer,size):
    C.memmove(buffer,project_mode+b'\0',len(project_mode)+1);return 1
functions={'ShowPopupMenu':popup,'ValidatePtr2':validate,'GetMasterTrack':master,'GetSetMediaTrackInfo_String':track_string,'GetProjExtState':project_string}
@GetFunc
def getfunc(name):
    fn=functions.get(name.decode())
    return C.cast(fn,C.c_void_p).value if fn else 0
dll=C.CDLL(str(root/'Package/UserPlugins/reaper_console_menu64.dll'))
entry=dll.ReaperPluginEntry;entry.argtypes=[C.c_void_p,C.POINTER(Info)];entry.restype=C.c_int
info=Info(0x20E,None,register,getfunc)
assert entry(None,C.byref(info))==1
show=Show(registered['API_Console_ShowTrackMenu'])
for active_mode in (b'',b'4000',b'80',b'610',b'API',b'A-Range',b'ISA',b'Drums'):
    preview=3 if active_mode==b"API" else 2 if active_mode==b"80" else active_mode==b"ISA"
    for expected_bus in (False,True):
        for choose in range(12):
            assert show(1,120,240,expected_bus)==choose
            assert not errors,errors
    for choose in [0,2,3,4,5,6,7,8,9,10,11]:
        assert show(2,120,240,False)==choose
        assert not errors,errors
active_mode=project_mode=b'';preview=False;choose=9;expected_bus=False
assert show(1,120,240,False)==9 and not errors,errors
effect_menu=True
effect_show=Show(registered['API_Console_ShowEffectMenu'])
for effect_on in (False,True):
    expected_bus=not effect_on
    for choose in (0,1,9,12):
        assert effect_show(1,120,240,True)==choose and not errors,errors
narrow_menu=True
narrow=C.CFUNCTYPE(C.c_int,C.c_void_p,C.c_int,C.c_int,C.c_bool,C.c_bool)(registered['API_Console_ShowNarrowMenu'])
for track,effect_menu in [(1,True),(1,False),(2,False)]:
    for narrow_on in (False,True):
        expected_bus=False
        choose=13
        assert narrow(track,120,240,False,effect_menu)==13 and not errors,errors
effect_menu=narrow_menu=False
before=calls
assert show(3,120,240,False)==-1 and calls==before
assert not errors,errors
entry(None,None)
assert 'hookcustommenu' not in registered
print('PASS: compiled extension, actual Win32 menu/submenu preservation, Bus and all ten input, bus and master Mode choices/check states, channel/master command returns, native-command pass-through, master Bus exclusion, invalid-track rejection, and unload.')
