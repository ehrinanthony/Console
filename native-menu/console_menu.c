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
static int bus_command, effect_command, narrow_command;
static bool offer_narrow, narrow_checked;
static bool offer_effect, effect_checked;
static int mode_commands[10], chosen, current_mode;
static const char *mode_ids[]={"4000","80","610","API","A-Range","ISA","Avalon","Drums","Abbey","ATB"};
static const wchar_t *mode_labels[]={L"4000",L"1073",L"610",L"2448",L"A-Range",L"ISA",L"737",L"Custom",L"Abbey",L"ATB"};
// Indices into the stable command list. Match the Lua mixer display order.
static const int display_order[]={7,2,6,1,3,0,4,8,9,5};
static bool active, checked, attached, master_track;

static void remove_modes(HMENU menu) {
    for (int i=GetMenuItemCount(menu)-1;i>=0;--i) {
        HMENU sub=GetSubMenu(menu,i);
        if (sub && GetMenuItemID(sub,0)==(UINT)mode_commands[display_order[0]]) DeleteMenu(menu,i,MF_BYPOSITION);
    }
}

static void menu_hook(const char *name, void *raw_menu, int flag) {
    (void)name;
    if (flag != 1 || !raw_menu) return;
    HMENU menu=(HMENU)raw_menu;
    UINT state=GetMenuState(menu, (UINT)bus_command, MF_BYCOMMAND);
    if ((!active || !offer_effect) && GetMenuState(menu,effect_command,MF_BYCOMMAND)!=(UINT)-1)
        DeleteMenu(menu,effect_command,MF_BYCOMMAND);
    if ((!active || !offer_narrow) && GetMenuState(menu,narrow_command,MF_BYCOMMAND)!=(UINT)-1)
        DeleteMenu(menu,narrow_command,MF_BYCOMMAND);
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
    if (offer_effect && !master_track) {
        if (GetMenuState(menu,effect_command,MF_BYCOMMAND)==(UINT)-1)
            AppendMenuW(menu,MF_STRING,effect_command,L"Effect");
        CheckMenuItem(menu,effect_command,MF_BYCOMMAND | (effect_checked ? MF_CHECKED : MF_UNCHECKED));
    }
    remove_modes(menu);
    HMENU modes=CreatePopupMenu();
    if (!modes) return;
    for (int pos=0;pos<10;++pos) {
        int i=display_order[pos];
        AppendMenuW(modes,MF_STRING | (i==current_mode ? MF_CHECKED : 0),mode_commands[i],mode_labels[i]);
    }
    if (!AppendMenuW(menu,MF_POPUP,(UINT_PTR)modes,L"Mode")) { DestroyMenu(modes);return; }
    if (offer_narrow) {
        // REAPER can reuse the popup. Move the old item after the rebuilt Mode submenu.
        while (DeleteMenu(menu,narrow_command,MF_BYCOMMAND)) {}
        AppendMenuW(menu,MF_STRING,narrow_command,L"Narrow Fader");
        CheckMenuItem(menu,narrow_command,MF_BYCOMMAND | (narrow_checked ? MF_CHECKED : MF_UNCHECKED));
    }
    attached=true;
}
static bool command_hook(int command, int flag) {
    (void)flag;
    if (!active) return false;
    if (command == narrow_command && offer_narrow) { chosen=13;return true; }
    if (command == effect_command && offer_effect && !master_track) { chosen=12;return true; }
    if (command == bus_command && !master_track) { chosen=1;return true; }
    for (int i=0;i<10;++i) if (command==mode_commands[i]) { chosen=i+2;return true; }
    return false;
}
static int Console_ShowTrackMenu(void *track, int x, int y, bool is_bus) {
    if (active || !track || !validate(NULL,track,"MediaTrack*")) return -1;
    char mode[512]={0};
    track_string(track,"P_EXT:EhrinStageMixer.active_mode",mode,false);
    if (!mode[0]) project_string(NULL,"EhrinStageMixer","console_mode",mode,sizeof(mode));
    current_mode=display_order[0];
    for (int i=0;i<10;++i) if (!lstrcmpA(mode,mode_ids[i])) current_mode=i;
    master_track=track==get_master(NULL);
    {
        char view[512]={0};
        track_string(track,"P_EXT:EhrinStageMixer.avalon_view",view,false);
        if (!view[0]) project_string(NULL,"EhrinStageMixer","avalon_view",view,sizeof(view));
        if (!lstrcmpA(view,"1")) current_mode=6;
        else if (!lstrcmpA(view,"Abbey")) current_mode=8;
        else if (!lstrcmpA(view,"ATB")) current_mode=9;
    }
    active=true;checked=is_bus;attached=false;chosen=0;
    show_popup("track_panel",x,y,main_window,track,0,0);
    int result=attached ? chosen : -1;
    active=false;
    return result;
}
// The separate entry point preserves the old ABI and lets Lua detect older bridges.
static int Console_ShowEffectMenu(void *track, int x, int y, bool is_bus) {
    if (active || !track || !validate(NULL,track,"MediaTrack*")) return -1;
    char role[512]={0};
    track_string(track,"P_EXT:EhrinStageMixer.role",role,false);
    offer_effect=true;
    effect_checked=!lstrcmpA(role,"effect");
    int result=Console_ShowTrackMenu(track,x,y,is_bus && !effect_checked);
    offer_effect=false;
    return result;
}
// Preserve both earlier entry points for installed versions of Console.
static int Console_ShowNarrowMenu(void *track,int x,int y,bool is_bus,bool include_effect) {
    if (active || !track || !validate(NULL,track,"MediaTrack*")) return -1;
    char state[512]={0};
    track_string(track,"P_EXT:EhrinStageMixer.narrow",state,false);
    narrow_checked=!lstrcmpA(state,"1");
    offer_narrow=true;
    int result=include_effect ? Console_ShowEffectMenu(track,x,y,is_bus)
                              : Console_ShowTrackMenu(track,x,y,is_bus);
    offer_narrow=false;
    return result;
}
static void *narrow_vararg(void **args,int count) {
    if (count!=5) return (void *)(intptr_t)-1;
    return (void *)(intptr_t)Console_ShowNarrowMenu(args[0],(int)(intptr_t)args[1],(int)(intptr_t)args[2],
        (bool)(intptr_t)args[3],(bool)(intptr_t)args[4]);
}
static const char narrow_def[]="int\0MediaTrack*,int,int,bool,bool\0track,x,y,isBus,includeEffect\0Open the Console track menu. Returns 13 for Narrow Fader, 12 for Effect, 1 for Bus, 2-11 for modes, 0 for other actions, -1 on failure.";
static void *effect_vararg(void **args, int count) {
    if (count != 4) return (void *)(intptr_t)-1;
    return (void *)(intptr_t)Console_ShowEffectMenu(args[0],(int)(intptr_t)args[1],(int)(intptr_t)args[2],(bool)(intptr_t)args[3]);
}
static void *menu_vararg(void **args, int count) {
    if (count != 4) return (void *)(intptr_t)-1;
    return (void *)(intptr_t)Console_ShowTrackMenu(args[0],(int)(intptr_t)args[1],(int)(intptr_t)args[2],(bool)(intptr_t)args[3]);
}
static const char api_def[]="int\0MediaTrack*,int,int,bool\0track,x,y,isBus\0Open the native track menu with Bus and Mode. Returns 1 for Bus; 2-11 for 4000,1073,610,2448,A-Range,ISA,737,Custom,Abbey,ATB; 12 for Effect on Custom channels; 0 otherwise; -1 on failure.";

__declspec(dllexport) int ReaperPluginEntry(HINSTANCE instance, ReaperInfo *info) {
    (void)instance;
    if (!info) {
        if (reg) {
            reg("-hookcustommenu",(void *)menu_hook);
            reg("-hookcommand",(void *)command_hook);
            reg("-API_Console_ShowTrackMenu",(void *)Console_ShowTrackMenu);
            reg("-API_Console_ShowNarrowMenu",(void *)Console_ShowNarrowMenu);
            reg("-API_Console_ShowEffectMenu",(void *)Console_ShowEffectMenu);
            reg("-APIdef_Console_ShowTrackMenu",(void *)api_def);
            reg("-APIdef_Console_ShowNarrowMenu",(void *)narrow_def);
            reg("-APIdef_Console_ShowEffectMenu",(void *)api_def);
            reg("-APIvararg_Console_ShowTrackMenu",(void *)menu_vararg);
            reg("-APIvararg_Console_ShowNarrowMenu",(void *)narrow_vararg);
            reg("-APIvararg_Console_ShowEffectMenu",(void *)effect_vararg);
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
    static const char *commands[]={"ConsoleMode4000","ConsoleMode80","ConsoleMode610","ConsoleMode2448","ConsoleModeARange","ConsoleModeISA","ConsoleModeAvalon","ConsoleModeDrums","ConsoleModeAbbey","ConsoleModeATB"};
    for (int i=0;i<10;++i) {
        mode_commands[i]=reg("command_id",(void *)commands[i]);
        if (!mode_commands[i]) { reg=NULL;return 0; }
    }
    effect_command=reg("command_id","ConsoleNativeEffectToggle");
    if (!effect_command) { reg=NULL;return 0; }
    narrow_command=reg("command_id","ConsoleNativeNarrowToggle");
    if (!narrow_command) { reg=NULL;return 0; }
    reg("ext_name","Console Native Menu");
    reg("ext_vendor","Shadow Studios");
    reg("hookcustommenu",(void *)menu_hook);
    reg("hookcommand",(void *)command_hook);
    reg("API_Console_ShowTrackMenu",(void *)Console_ShowTrackMenu);
    reg("API_Console_ShowNarrowMenu",(void *)Console_ShowNarrowMenu);
    reg("API_Console_ShowEffectMenu",(void *)Console_ShowEffectMenu);
    reg("APIvararg_Console_ShowTrackMenu",(void *)menu_vararg);
    reg("APIvararg_Console_ShowNarrowMenu",(void *)narrow_vararg);
    reg("APIvararg_Console_ShowEffectMenu",(void *)effect_vararg);
    reg("APIdef_Console_ShowTrackMenu",(void *)api_def);
    reg("APIdef_Console_ShowNarrowMenu",(void *)narrow_def);
    reg("APIdef_Console_ShowEffectMenu",(void *)api_def);
    return 1;
}
