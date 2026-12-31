#define NOMINMAX
#include <windows.h>
#include <windowsx.h>
#include "window.hpp"
static unsigned modifiers(){
 return (GetKeyState(VK_CONTROL)<0?4:0)|(GetKeyState(VK_SHIFT)<0?8:0)|(GetKeyState(VK_MENU)<0?16:0);
}
struct Child {
 PanelWindow* view;
 HWND hwnd;
 WNDPROC original;
 unsigned buttons=0;
 static LRESULT CALLBACK proc(HWND h,UINT msg,WPARAM wp,LPARAM lp){
  auto c=(Child*)GetWindowLongPtrW(h,GWLP_USERDATA);
  if(!c)return DefWindowProcW(h,msg,wp,lp);
  auto v=c->view;
  switch(msg){
   case WM_GETDLGCODE:return DLGC_WANTCHARS|DLGC_WANTALLKEYS|DLGC_WANTARROWS;
   case WM_ERASEBKGND:return 1;
   case WM_PAINT:{
    PAINTSTRUCT ps;auto dc=BeginPaint(h,&ps);
    if(v->pixels){
     BITMAPINFO info{};auto& b=info.bmiHeader;b.biSize=sizeof(b);
     b.biWidth=v->stride;b.biHeight=-int(v->height);b.biPlanes=1;b.biBitCount=32;
     SetDIBitsToDevice(dc,0,0,v->width,v->height,0,0,0,v->height,v->pixels,&info,DIB_RGB_COLORS);
    }
    EndPaint(h,&ps);return 0;
   }
   case WM_MOUSEMOVE:case WM_LBUTTONDOWN:case WM_RBUTTONDOWN:case WM_LBUTTONUP:case WM_RBUTTONUP:
   case WM_LBUTTONDBLCLK:case WM_RBUTTONDBLCLK:{
    if(msg==WM_LBUTTONDOWN||msg==WM_LBUTTONDBLCLK||msg==WM_RBUTTONDOWN||msg==WM_RBUTTONDBLCLK){
     SetFocus(h);SetCapture(h);c->buttons|=(msg==WM_LBUTTONDOWN||msg==WM_LBUTTONDBLCLK)?1:2;
    }
    if(msg==WM_LBUTTONUP)c->buttons&=~1u;
    if(msg==WM_RBUTTONUP)c->buttons&=~2u;
    v->pointer(GET_X_LPARAM(lp),GET_Y_LPARAM(lp),c->buttons,modifiers());
    if(msg==WM_MOUSEMOVE){TRACKMOUSEEVENT tm={sizeof(tm),TME_LEAVE,h,0};TrackMouseEvent(&tm);}
    if(!c->buttons&&GetCapture()==h)ReleaseCapture();
    return 0;
   }
   case WM_MOUSELEAVE:if(!c->buttons)v->pointer(-1,-1,0,0);return 0;
   case WM_MOUSEWHEEL:{
    POINT pt{GET_X_LPARAM(lp),GET_Y_LPARAM(lp)};ScreenToClient(h,&pt);
    v->pointer(pt.x,pt.y,c->buttons,modifiers(),GET_WHEEL_DELTA_WPARAM(wp));return 0;
   }
   case WM_KEYDOWN:if(wp==VK_DELETE){v->character(0x64656c);return 0;}break;
   case WM_CHAR:v->character(int(wp));return 0;
   case WM_CAPTURECHANGED:if(c->buttons){c->buttons=0;v->pointer(-1,-1,0,0);}return 0;
   case WM_TIMER:if(wp==1){v->tick();return 0;}break;
   case WM_NCDESTROY:c->hwnd=nullptr;SetWindowLongPtrW(h,GWLP_USERDATA,0);break;
  }
  return CallWindowProcW(c->original,h,msg,wp,lp);
 }
};
const char* PanelWindow::api(){return CLAP_WINDOW_API_WIN32;}
bool PanelWindow::attach(const clap_window_t* w){
 if(!w->win32||handle)return false;
 auto h=CreateWindowExW(0,L"STATIC",L"Console Editor",WS_CHILD|WS_CLIPSIBLINGS|WS_TABSTOP|SS_NOTIFY,
                        0,0,width,height,(HWND)w->win32,nullptr,GetModuleHandleW(nullptr),nullptr);
 if(!h)return false;
 auto c=new Child{this,h,nullptr};
 handle=c;
 SetWindowLongPtrW(h,GWLP_USERDATA,LONG_PTR(c));
 c->original=(WNDPROC)SetWindowLongPtrW(h,GWLP_WNDPROC,LONG_PTR(Child::proc));
 return c->original!=nullptr;
}
void PanelWindow::detach(){
 auto c=(Child*)handle;if(!c)return;
 if(c->hwnd)DestroyWindow(c->hwnd);
 delete c;handle=nullptr;
}
bool PanelWindow::resize(unsigned w,unsigned h){
 if(w!=width||h!=height)pixels=nullptr;
 width=w;height=h;
 auto c=(Child*)handle;
 if(!c)return true;
 if(!SetWindowPos(c->hwnd,nullptr,0,0,w,h,SWP_NOMOVE|SWP_NOACTIVATE|SWP_NOZORDER))return false;
 draw();return true;
}
void PanelWindow::show(bool on){
 auto c=(Child*)handle;visible=on;
 ShowWindow(c->hwnd,on?SW_SHOWNOACTIVATE:SW_HIDE);
 if(on)SetTimer(c->hwnd,1,33,nullptr);else{KillTimer(c->hwnd,1);c->buttons=0;}
}
void PanelWindow::present(){auto c=(Child*)handle;if(c&&c->hwnd)InvalidateRect(c->hwnd,nullptr,FALSE);}
void PanelWindow::tick(){auto c=(Child*)handle;if(c&&c->hwnd&&IsWindowVisible(c->hwnd))draw();}
