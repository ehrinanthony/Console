#pragma once
#include <clap/clap.h>
struct Editor;
// Pixels are top-down BGRA. Only the main thread touches the editor.
struct PanelWindow {
 Editor* owner;
 const clap_host_t* host;
 void* handle=nullptr;
 unsigned width,height;
 const uint32_t* pixels=nullptr;
 int stride=0;
 bool visible=false;
 static const char* api();
 bool attach(const clap_window_t*);
 void detach();
 bool resize(unsigned w,unsigned h);
 void show(bool);
 void present();
 void tick();
 void draw();
 void pointer(int x,int y,unsigned buttons,unsigned mods,int wheel=0);
 void character(int code);
};
void editorTick(const clap_plugin_t*);
