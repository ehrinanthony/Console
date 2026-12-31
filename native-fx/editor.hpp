#pragma once
#include <clap/clap.h>
struct Processor;
struct Model;
struct Editor;
struct Value{
 double v;
 double get()const{double x;__atomic_load(&v,&x,__ATOMIC_RELAXED);return x;}
 void set(double x){__atomic_store(&v,&x,__ATOMIC_RELAXED);}
};
struct Panel{
 const char *id;
 unsigned index,width,height,offset,size;
 unsigned slider[65],nfields;
 const char* fields[16];
 unsigned base,words;
};
struct DisplayData{double scalar[16],history[4096];};
void capture(Processor*,DisplayData&,int);
void syncTempo(Processor*,double);
void listenBand(Processor*,unsigned);
const Panel *panelFor(const char*);
struct Bridge{
 const clap_host_t *host;
 const Panel *panel;
 const Model *model;
 Value *values;
 Editor *editor;
 DisplayData *display;
 // Single outstanding meter request. No waiting on either thread.
 int meterState;
 unsigned solo;
 double rate;
 struct Event {unsigned id,type;double value;};
 Event events[256];
 unsigned head,tail;
 bool push(unsigned id,unsigned type,double v=0){
  unsigned next=(head+1)&255;
  if(next==__atomic_load_n(&tail,__ATOMIC_ACQUIRE))return false;
  events[head]={id,type,v};__atomic_store_n(&head,next,__ATOMIC_RELEASE);return true;
 }
 void publish(Processor*x){
  if(__atomic_load_n(&meterState,__ATOMIC_ACQUIRE)==1){
   capture(x,*display,panel->index);
   __atomic_store_n(&meterState,2,__ATOMIC_RELEASE);
  }
 }
};
Bridge& editorBridge(const clap_plugin_t*);
extern const clap_plugin_gui_t editorAPI;
void closeEditor(const clap_plugin_t*);

