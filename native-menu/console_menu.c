/* Console native context-menu bridge, Windows x64.
 * Uses REAPER's documented hookcustommenu and ReaScript API registration ABI:
 * https://github.com/justinfrankel/reaper-sdk/blob/main/reaper-plugins/reaper_plugin.h
 * Only edits menus inside the documented menu callback. No audio/DSP hooks.
 */
#include <windows.h>
#include <stdbool.h>
#include <stdint.h>

typedef struct {
    int caller_version;
    HWND hwnd_main;
    int (*Register)(const char *, void *);
    void *(*GetFunc)(const char *);
} ReaperInfo;
static int (*reg)(const char *, void *);
static void (*show_popup)(const char *, int, int, HWND, void *, int, int);
static bool (*validate)(void *, void *, const char *);
static void *(*get_master)(void *);
static bool (*track_string)(void *, const char *, char *, bool);
static int (*project_string)(void *, const char *, const char *, char *, int);
static HWND main_window;
static int bus_command;
static int mode_commands[6], chosen, current_mode;
static const char *mode_ids[]={"4000","80","610","API","A-Range","ISA"};
static const wchar_t *mode_labels[]={L"4000",L"80",L"610",L"2448",L"A-Range",L"ISA"};
static bool active, checked, attached, master_track;

static void remove_modes(HMENU menu) {
    for (int i=GetMenuItemCount(menu)-1;i>=0;--i) {
        HMENU sub=GetSubMenu(menu,i);
        if (sub && GetMenuItemID(sub,0)==(UINT)mode_commands[0]) DeleteMenu(menu,i,MF_BYPOSITION);
    }
}

static void menu_hook(const char *name, void *raw_menu, int flag) {
    (void)name;
    if (flag != 1 || !raw_menu) return;
    HMENU menu=(HMENU)raw_menu;
    UINT state=GetMenuState(menu, (UINT)bus_command, MF_BYCOMMAND);
    if (!active) {
        if (state != (UINT)-1) DeleteMenu(menu, (UINT)bus_command, MF_BYCOMMAND);
        remove_modes(menu);
        return;
    }
    if (attached) return;
    if (!master_track) {
        if (state == (UINT)-1 && !AppendMenuW(menu, MF_STRING, (UINT_PTR)bus_command, L"Bus")) return;
        CheckMenuItem(menu, (UINT)bus_command, MF_BYCOMMAND | (checked ? MF_CHECKED : MF_UNCHECKED));
    } else if (state != (UINT)-1) DeleteMenu(menu, (UINT)bus_command, MF_BYCOMMAND);
    remove_modes(menu);
    HMENU modes=CreatePopupMenu();
    if (!modes) return;
    for (int i=0;i<6;++i) AppendMenuW(modes,MF_STRING | (i==current_mode ? MF_CHECKED : 0),mode_commands[i],mode_labels[i]);
    if (!AppendMenuW(menu,MF_POPUP,(UINT_PTR)modes,L"Mode")) { DestroyMenu(modes);return; }
    attached=true;
}
static bool command_hook(int command, int flag) {
    (void)flag;
    if (!active) return false;
    if (command == bus_command && !master_track) { chosen=1;return true; }
    for (int i=0;i<6;++i) if (command==mode_commands[i]) { chosen=i+2;return true; }
    return false;
}
static int Console_ShowTrackMenu(void *track, int x, int y, bool is_bus) {
    if (active || !track || !validate(NULL,track,"MediaTrack*")) return -1;
    char mode[512]={0};
    track_string(track,"P_EXT:EhrinStageMixer.active_mode",mode,false);
    if (!mode[0]) project_string(NULL,"EhrinStageMixer","console_mode",mode,sizeof(mode));
    current_mode=0;
    for (int i=0;i<6;++i) if (!lstrcmpA(mode,mode_ids[i])) current_mode=i;
    master_track=track==get_master(NULL);
    active=true;checked=is_bus;attached=false;chosen=0;
    show_popup("track_panel",x,y,main_window,track,0,0);
    int result=attached ? chosen : -1;
    active=false;
    return result;
}
static void *menu_vararg(void **args, int count) {
    if (count != 4) return (void *)(intptr_t)-1;
    return (void *)(intptr_t)Console_ShowTrackMenu(args[0],(int)(intptr_t)args[1],(int)(intptr_t)args[2],(bool)(intptr_t)args[3]);
}
static const char api_def[]="int\0MediaTrack*,int,int,bool\0track,x,y,isBus\0Open the native track menu with Bus and Mode. Returns 1 for Bus; 2-7 for 4000,80,610,2448,A-Range,ISA; 0 otherwise; -1 on failure.";

__declspec(dllexport) int ReaperPluginEntry(HINSTANCE instance, ReaperInfo *info) {
    (void)instance;
    if (!info) {
        if (reg) {
            reg("-hookcustommenu",(void *)menu_hook);
            reg("-hookcommand",(void *)command_hook);
            reg("-API_Console_ShowTrackMenu",(void *)Console_ShowTrackMenu);
            reg("-APIdef_Console_ShowTrackMenu",(void *)api_def);
            reg("-APIvararg_Console_ShowTrackMenu",(void *)menu_vararg);
        }
        reg=NULL;return 0;
    }
    if (info->caller_version!=0x20E || !info->Register || !info->GetFunc) return 0;
    reg=info->Register;main_window=info->hwnd_main;
    show_popup=(void *)info->GetFunc("ShowPopupMenu");
    validate=(void *)info->GetFunc("ValidatePtr2");
    get_master=(void *)info->GetFunc("GetMasterTrack");
    track_string=(void *)info->GetFunc("GetSetMediaTrackInfo_String");
    project_string=(void *)info->GetFunc("GetProjExtState");
    if (!show_popup || !validate || !get_master || !track_string || !project_string) { reg=NULL;return 0; }
    bus_command=reg("command_id","ConsoleNativeBusToggle");
    if (!bus_command) { reg=NULL;return 0; }
    static const char *commands[]={"ConsoleMode4000","ConsoleMode80","ConsoleMode610","ConsoleMode2448","ConsoleModeARange","ConsoleModeISA"};
    for (int i=0;i<6;++i) {
        mode_commands[i]=reg("command_id",(void *)commands[i]);
        if (!mode_commands[i]) { reg=NULL;return 0; }
    }
    reg("ext_name","Console Native Menu");
    reg("ext_vendor","Shadow Studios");
    reg("hookcustommenu",(void *)menu_hook);
    reg("hookcommand",(void *)command_hook);
    reg("API_Console_ShowTrackMenu",(void *)Console_ShowTrackMenu);
    reg("APIvararg_Console_ShowTrackMenu",(void *)menu_vararg);
    reg("APIdef_Console_ShowTrackMenu",(void *)api_def);
    return 1;
}
