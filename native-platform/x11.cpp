#include "window.hpp"
#include <X11/Xlib.h>
#include <X11/Xutil.h>
#include <X11/keysym.h>
#include <pthread.h>
#include <unistd.h>
#include <atomic>
#include <new>

// A private connection keeps other plugins' and the DAW's event queues untouched.
// Only request_callback crosses threads. Xlib, EEL and painting run on the host UI thread.
namespace {
struct Child {
 Display* display=nullptr;
 Window window=0;
 GC gc=nullptr;
 Visual* visual=nullptr;
 int depth=0;
 unsigned buttons=0;
 PanelWindow* view;
 pthread_t clock{};
 std::atomic<bool> running{false},pending{false};
 static void* wake(void* ptr){
  auto c=static_cast<Child*>(ptr);
  auto host=c->view->host;
  while(c->running.load()){
   if(!c->pending.exchange(true))host->request_callback(host);
   usleep(33000);
  }
  return nullptr;
 }
 void stop(){
  if(running.exchange(false))pthread_join(clock,nullptr);
  buttons=0;
 }
 ~Child(){
  stop();
  if(gc)XFreeGC(display,gc);
  if(window)XDestroyWindow(display,window);
  if(display)XCloseDisplay(display);
 }
};
unsigned mods(unsigned s){
 return (s&ControlMask?4:0)|(s&ShiftMask?8:0)|(s&Mod1Mask?16:0);
}
}
const char* PanelWindow::api(){return CLAP_WINDOW_API_X11;}
bool PanelWindow::attach(const clap_window_t* parent){
 if(handle||!parent->x11||!host->request_callback)return false;
 auto c=new(std::nothrow) Child;
 if(!c)return false;
 c->view=this;
 auto d=c->display=XOpenDisplay(nullptr);
 XWindowAttributes a{};
 if(!d||!XGetWindowAttributes(d,parent->x11,&a)||a.depth<24){delete c;return false;}
 c->visual=a.visual;c->depth=a.depth;
 auto w=c->window=XCreateSimpleWindow(d,parent->x11,0,0,width,height,0,0,0);
 c->gc=XCreateGC(d,w,0,nullptr);
 auto info=XInternAtom(d,"_XEMBED_INFO",False);
 unsigned long state[2]={0,1};
 XChangeProperty(d,w,info,info,32,PropModeReplace,(unsigned char*)state,2);
 XSelectInput(d,w,ExposureMask|StructureNotifyMask|PointerMotionMask|LeaveWindowMask|
             ButtonPressMask|ButtonReleaseMask|KeyPressMask|FocusChangeMask);
 XFlush(d);
 handle=c;return true;
}
void PanelWindow::detach(){delete static_cast<Child*>(handle);handle=nullptr;}
bool PanelWindow::resize(unsigned w,unsigned h){
 if(w!=width||h!=height)pixels=nullptr;
 width=w;height=h;
 auto c=static_cast<Child*>(handle);
 if(c&&c->window){XResizeWindow(c->display,c->window,w,h);XFlush(c->display);draw();}
 return true;
}
void PanelWindow::show(bool on){
 auto c=static_cast<Child*>(handle);
 if(!c||!c->window||visible==on)return;
 visible=on;
 if(on){
  XMapWindow(c->display,c->window);c->pending=false;c->running=true;
  if(pthread_create(&c->clock,nullptr,Child::wake,c)){c->running=false;visible=false;}
 }else{c->stop();XUnmapWindow(c->display,c->window);}
 XFlush(c->display);
}
void PanelWindow::present(){
 auto c=static_cast<Child*>(handle);
 if(!pixels||!c||!c->window||!visible)return;
 XImage* img=XCreateImage(c->display,c->visual,c->depth,ZPixmap,0,(char*)pixels,width,height,32,stride*4);
 if(!img)return;
 XPutImage(c->display,c->window,c->gc,img,0,0,0,0,width,height);
 img->data=nullptr;XDestroyImage(img);XFlush(c->display);
}
void PanelWindow::tick(){
 auto c=static_cast<Child*>(handle);
 if(!c||!visible||!c->window)return;
 c->pending=false;
 auto d=c->display;
 while(XPending(d)){
  XEvent e;XNextEvent(d,&e);
  switch(e.type){
   case DestroyNotify:c->window=0;c->stop();visible=false;return;
   case MotionNotify:pointer(e.xmotion.x,e.xmotion.y,c->buttons,mods(e.xmotion.state));break;
   case LeaveNotify:if(!c->buttons)pointer(-1,-1,0,0);break;
   case ButtonPress:case ButtonRelease:{
    auto& b=e.xbutton;
    unsigned bit=b.button==1?1:b.button==3?2:0;
    int wheel=0;
    if(e.type==ButtonPress){
     if(bit)XSetInputFocus(d,c->window,RevertToParent,b.time);
     c->buttons|=bit;wheel=b.button==4?120:b.button==5?-120:0;
    }else c->buttons&=~bit;
    pointer(b.x,b.y,c->buttons,mods(b.state),wheel);break;
   }
   case KeyPress:{
    char s[16];KeySym key;
    int n=XLookupString(&e.xkey,s,sizeof(s),&key,nullptr);
    if(key==XK_Delete)character(0x64656c);
    else for(int i=0;i<n;i++)character((unsigned char)s[i]);
    break;
   }
   case Expose:present();break;
  }
 }
 draw();
}
