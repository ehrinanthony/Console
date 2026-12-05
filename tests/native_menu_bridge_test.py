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
            hook(b'Track control panel context',menu,1)
            mode_index=3 if track==2 else 4
            assert user.GetMenuItemCount(menu)==mode_index+1
            label=C.create_unicode_buffer(50)
            if track!=2:
                assert user.GetMenuItemID(menu,3)==53001
                user.GetMenuStringW(menu,3,label,50,0x400)
                assert label.value=='Bus'
                assert bool(user.GetMenuState(menu,53001,0)&8)==expected_bus
            user.GetMenuStringW(menu,mode_index,label,50,0x400)
            assert label.value=='Mode'
            modes=user.GetSubMenu(menu,mode_index)
            assert user.GetMenuItemCount(modes)==6
            ids=[b'4000',b'80',b'610',b'API',b'A-Range',b'ISA']
            expected=ids.index(active_mode or project_mode)
            for i,text in enumerate(['4000','80','610','2448','A-Range','ISA']):
                user.GetMenuStringW(modes,i,label,50,0x400)
                assert label.value==text
                assert bool(user.GetMenuState(modes,53002+i,0)&8)==(i==expected)
            assert user.GetMenuState(menu,40002,0)&8
            assert user.GetMenuItemCount(sub)==1
            hook(b'Track control panel context',menu,1)
            assert user.GetMenuItemCount(menu)==mode_index+1,'Duplicate menu item'
            command=CommandHook(registered['hookcommand'])
            assert not command(40001,0),'Native menu command swallowed'
            if choose: assert command(53000+choose,0)
        finally: user.DestroyMenu(menu)
    capture(test)
TrackString=C.CFUNCTYPE(C.c_bool,C.c_void_p,C.c_char_p,C.c_void_p,C.c_bool)
ProjectString=C.CFUNCTYPE(C.c_int,C.c_void_p,C.c_char_p,C.c_char_p,C.c_void_p,C.c_int)
@TrackString
def track_string(track,key,buffer,write):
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
for active_mode in (b'',b'4000',b'80',b'610',b'API',b'A-Range',b'ISA'):
    for expected_bus in (False,True):
        for choose in range(8):
            assert show(1,120,240,expected_bus)==choose
            assert not errors,errors
    for choose in [0,2,3,4,5,6,7]:
        assert show(2,120,240,False)==choose
        assert not errors,errors
before=calls
assert show(3,120,240,False)==-1 and calls==before
assert not errors,errors
entry(None,None)
assert 'hookcustommenu' not in registered
print('PASS: compiled extension, actual Win32 menu/submenu preservation, Bus and all six Mode choices/check states, channel/master command returns, native-command pass-through, master Bus exclusion, invalid-track rejection, and unload.')
