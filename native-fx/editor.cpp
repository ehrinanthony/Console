// Shared CLAP child editor. WDL evaluates only bundled drawing and input
// programs, on the UI thread. Audio processing remains in generated C++.
#include "runtime.hpp"
#include "editor.hpp"
#define NOMINMAX
#include "../native-platform/window.hpp"
#ifdef _WIN32
#include <windows.h>
#else
#include "swell/swell-types.h"
#endif
#include "ptrlist.h"
#include "wdlstring.h"
#include "assocarray.h"
#include "mutex.h"
#include "wdlatomic.h"
#ifdef _WIN32
#include "win32_utf8.h"
#endif
#include "eel2/ns-eel-int.h"
class eel_string_context_state;
class eel_lice_state;
struct Context { eel_string_context_state *strings;eel_lice_state *gfx;int key; };
#define EEL_STRING_GET_CONTEXT_POINTER(x) ((Context*)x)->strings
#include "eel2/eel_strings.h"
#include "eel2/eel_fft.h"
#define EEL_MISC_NO_SLEEP
#include "eel2/eel_misc.h"
#define EEL_LICE_GET_CONTEXT(x) ((Context*)x)->gfx
#define EEL_LICE_GET_FILENAME_FOR_STRING(idx,fs,p) false
#include "panel_lice.hpp"
#include "panels.inc"
#include "capture.inc"

extern "C" const unsigned char paneldata[];
extern "C" void NSEEL_HOSTSTUB_EnterMutex(){}
extern "C" void NSEEL_HOSTSTUB_LeaveMutex(){}
static double NSEEL_CGEN_CALL nextKey(void*ctx,double*){
 auto c=(Context*)ctx;int k=c->key;c->key=0;return k;
}
static double NSEEL_CGEN_CALL stub(void*,INT_PTR,double**){return 0;}
static bool boot(){
 if(NSEEL_init())return false;
 EEL_string_register();EEL_fft_register();EEL_misc_register();eel_lice_register();
 NSEEL_addfunc_retval("gfx_getchar",1,NSEEL_PProc_THIS,&nextKey);
 NSEEL_addfunc_varparm("slider_automate",1,NSEEL_PProc_THIS,&stub);
 NSEEL_addfunc_varparm("slider_show",1,NSEEL_PProc_THIS,&stub);
 return true;
}
const Panel *panelFor(const char *id){
 for(const auto& p:panels)if(!strcmp(id,p.id))return &p;
 return nullptr;
}
struct Editor:Context{
 Bridge& b;const Panel& p;
 NSEEL_VMCTX vm;
 NSEEL_CODEHANDLE code;
 double *param,*rate,*listen,*fields[16],*history;
 PanelWindow window;
 unsigned buttons=0,mods=0;
 bool drawing=false,dragging[65]{};
 int mx,my;
 explicit Editor(Bridge& bridge):Context{},b(bridge),p(*b.panel),vm(nullptr),code(nullptr),
  window{this,b.host,nullptr,p.width,p.height},mx(-1),my(-1){}
 ~Editor(){
  window.detach();
  if(code)NSEEL_code_free(code);
  delete gfx;delete strings;
  if(vm)NSEEL_VM_free(vm);
 }
 bool open(){
  static const bool initialized=boot();
  if(!initialized)return false;
  vm=NSEEL_VM_alloc();if(!vm)return false;
  NSEEL_VM_SetCustomFuncThis(vm,(Context*)this);
  strings=new eel_string_context_state;eel_string_initvm(vm);
  gfx=new eel_lice_state(vm,(Context*)this,32,32);gfx->resetVarsToStock();
  int n=0;param=NSEEL_VM_getramptr(vm,60000,&n);
  if(!param||n<65)return false;
  rate=NSEEL_VM_regvar(vm,"srate");listen=NSEEL_VM_regvar(vm,"listen");
  for(unsigned j=0;j<p.nfields;++j)fields[j]=NSEEL_VM_regvar(vm,p.fields[j]);
  if(p.words){
   history=NSEEL_VM_getramptr(vm,p.base,&n);if(!history||n<int(p.words))return false;
  }
  if((p.nfields||p.words)&&!b.display)b.display=new(std::nothrow) DisplayData{};
  if(p.size){
   auto image=LICE_LoadPNGFromMemory(paneldata+p.offset,p.size,NULL);
   if(!image)return false;
   gfx->m_gfx_images.Get()[0].clear(image);
  }
  code=NSEEL_code_compile(vm,(const char*)paneldata+p.offset+p.size,0);
  if(code)strings->update_named_vars(vm);
  if(!code){
   auto log=(const clap_host_log_t*)b.host->get_extension(b.host,CLAP_EXT_LOG);
   if(log)log->log(b.host,CLAP_LOG_ERROR,NSEEL_code_getcodeerror(vm));
  }
  return code!=nullptr;
 }
 void receive(){
  if(!b.display)return;
  int state=__atomic_load_n(&b.meterState,__ATOMIC_ACQUIRE);
  if(state==1)return;
  if(state==2){
   for(unsigned j=0;j<p.nfields;j++)*fields[j]=b.display->scalar[j];
   if(p.words)memcpy(history,b.display->history,p.words*8);
  }
  __atomic_store_n(&b.meterState,1,__ATOMIC_RELEASE);
 }
 void notify(){
  auto host=(const clap_host_params_t*)b.host->get_extension(b.host,CLAP_EXT_PARAMS);
  if(host)host->request_flush(b.host);
 }
 void stop(){
  bool changed=false;
  for(unsigned j=1;j<=b.model->count;++j)if(dragging[j]){
   b.push(j,CLAP_EVENT_PARAM_GESTURE_END);dragging[j]=false;changed=true;
  }
  __atomic_store_n(&b.solo,0u,__ATOMIC_RELEASE);
  buttons=0;
  if(changed)notify();
 }
 void draw(){
  if(drawing||!window.visible||!window.width||!window.height)return;
  RECT r={0,0,int(window.width),int(window.height)};
  drawing=true;
  if(gfx->setup_frame(NULL,r,mx,my)<0){drawing=false;return;}
  *gfx->m_mouse_cap=buttons|mods;
  *rate=b.rate;
  double before[65];
  for(unsigned j=1;j<=b.model->count;++j)before[j]=param[p.slider[j]]=b.values[j].get();
  receive();
  NSEEL_code_execute(code);
  *gfx->m_mouse_wheel=0;
  bool dirty=false;
  for(unsigned j=1;j<=b.model->count;++j){
   auto &s=b.model->spec[j];double val=param[p.slider[j]];
   if(!s.meter&&isfinite(val)&&before[j]!=val){
    val=clip(val,s.lo,s.hi);if(s.step==1)val=round(val);
    if(!dragging[j])dragging[j]=b.push(j,CLAP_EVENT_PARAM_GESTURE_BEGIN);
    if(b.push(j,CLAP_EVENT_PARAM_VALUE,val))b.values[j].set(val);
    dirty=true;
   }
   if(dragging[j]&&!(buttons&1)){
    if(b.push(j,CLAP_EVENT_PARAM_GESTURE_END))dragging[j]=false;
    dirty=true;
   }
  }
  __atomic_store_n(&b.solo,unsigned(clip(*listen,0,4)),__ATOMIC_RELEASE);
  if(gfx->m_framebuffer_dirty){
   auto f=gfx->m_framebuffer;
   if(f&&f->getWidth()==int(window.width)&&f->getHeight()==int(window.height)){
    window.pixels=f->getBits();window.stride=f->getRowSpan();window.present();
   }
  }
  drawing=false;
  if(dirty)notify();
 }
};
void PanelWindow::draw(){owner->draw();}
void PanelWindow::character(int code){owner->key=code;draw();}
void PanelWindow::pointer(int x,int y,unsigned down,unsigned modifiers,int wheel){
 auto& e=*owner;
 e.mx=x;e.my=y;e.mods=modifiers;
 if(e.buttons&~down)draw();
 bool changed=down!=e.buttons;
 e.buttons=down;
 *e.gfx->m_mouse_wheel+=wheel;
 if(changed||wheel)draw();
}
using P=const clap_plugin_t*;
static Editor* gui(P p){return editorBridge(p).editor;}
void editorTick(P p){if(auto e=gui(p))e->window.tick();}
void closeEditor(P p){
 auto& b=editorBridge(p);
 if(auto e=b.editor){e->stop();b.editor=nullptr;delete e;}
}
static bool supported(P,const char*api,bool floating){return !floating&&api&&!strcmp(api,PanelWindow::api());}
const clap_plugin_gui_t editorAPI={
 supported,
 [](P,const char**api,bool*fl){*api=PanelWindow::api();*fl=false;return true;},
 [](P p,const char*api,bool fl){
  if(!supported(p,api,fl)||gui(p))return false;
  auto e=new(std::nothrow) Editor(editorBridge(p));
  if(!e||!e->open()){delete e;return false;}
  editorBridge(p).editor=e;return true;
 },
 closeEditor,
 [](P p,double scale){auto e=gui(p);if(!e||scale<.25||scale>6)return false;
  return e->window.resize(unsigned(fmax(e->p.width,434.5*scale)+.5),e->p.height);},
 [](P p,uint32_t*w,uint32_t*h){auto e=gui(p);if(!e)return false;*w=e->window.width;*h=e->window.height;return true;},
 [](P){return true;},
 [](P,clap_gui_resize_hints_t*h){*h={true,true,false,0,0};return true;},
 [](P,uint32_t*w,uint32_t*h){*w=unsigned(clip(*w,120,8192));*h=unsigned(clip(*h,90,8192));return true;},
 [](P p,uint32_t w,uint32_t h){return gui(p)&&w&&h&&w<=8192&&h<=8192&&gui(p)->window.resize(w,h);},
 [](P p,const clap_window_t*w){return gui(p)&&w&&supported(p,w->api,false)&&gui(p)->window.attach(w);},
 [](P,const clap_window_t*){return false;},[](P,const char*){},
 [](P p){auto e=gui(p);if(!e||!e->window.handle)return false;e->window.show(true);e->draw();return true;},
 [](P p){auto e=gui(p);if(!e||!e->window.handle)return false;e->window.show(false);e->stop();return true;}
};
