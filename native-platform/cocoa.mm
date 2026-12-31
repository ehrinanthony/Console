#import <Cocoa/Cocoa.h>
#include "window.hpp"

@interface EhrinConsoleFXPanel : NSView {
 @public PanelWindow *panel;
 unsigned buttons;
 NSTimer *timer;
 NSTrackingArea *tracking;
}
@end
@implementation EhrinConsoleFXPanel
-(BOOL)isFlipped{return YES;}
-(BOOL)acceptsFirstResponder{return YES;}
-(BOOL)acceptsFirstMouse:(NSEvent*)event{return YES;}
-(void)updateTrackingAreas{
 [super updateTrackingAreas];
 if(tracking)[self removeTrackingArea:tracking];
 tracking=[[NSTrackingArea alloc] initWithRect:NSZeroRect options:NSTrackingActiveAlways|NSTrackingInVisibleRect|NSTrackingMouseEnteredAndExited|NSTrackingMouseMoved owner:self userInfo:nil];
 [self addTrackingArea:tracking];
}
-(void)send:(NSEvent*)e wheel:(int)wheel{
 if(!panel)return;
 NSPoint p=[self convertPoint:e.locationInWindow fromView:nil];
 auto f=e.modifierFlags;
 unsigned m=(f&(NSEventModifierFlagCommand|NSEventModifierFlagControl)?4:0)|
   (f&NSEventModifierFlagShift?8:0)|(f&NSEventModifierFlagOption?16:0);
 panel->pointer(p.x,p.y,buttons,m,wheel);
}
-(void)mouseDown:(NSEvent*)e{[self.window makeFirstResponder:self];buttons|=1;[self send:e wheel:0];}
-(void)mouseUp:(NSEvent*)e{buttons&=~1u;[self send:e wheel:0];}
-(void)rightMouseDown:(NSEvent*)e{buttons|=2;[self send:e wheel:0];}
-(void)rightMouseUp:(NSEvent*)e{buttons&=~2u;[self send:e wheel:0];}
-(void)mouseMoved:(NSEvent*)e{[self send:e wheel:0];}
-(void)mouseDragged:(NSEvent*)e{[self send:e wheel:0];}
-(void)rightMouseDragged:(NSEvent*)e{[self send:e wheel:0];}
-(void)mouseExited:(NSEvent*)e{if(panel&&!buttons)panel->pointer(-1,-1,0,0);}
-(void)scrollWheel:(NSEvent*)e{if(e.deltaY)[self send:e wheel:e.deltaY>0?120:-120];}
-(void)keyDown:(NSEvent*)e{
 NSString* s=e.characters;
 for(NSUInteger i=0;panel&&i<s.length;i++){
  int k=[s characterAtIndex:i];
  panel->character(k==127?8:k==NSDeleteFunctionKey?0x64656c:k==NSEnterCharacter?13:k);
 }
}
-(void)refresh:(NSTimer*)t{if(panel)panel->tick();}
-(void)drawRect:(NSRect)dirty{
 auto p=panel;
 if(!p||!p->pixels)return;
 auto space=CGColorSpaceCreateDeviceRGB();
 auto bitmap=CGBitmapContextCreate((void*)p->pixels,p->width,p->height,8,p->stride*4,space,
          (uint32_t)kCGImageAlphaNoneSkipFirst|(uint32_t)kCGBitmapByteOrder32Little);
 CGColorSpaceRelease(space);
 if(!bitmap)return;
 auto image=CGBitmapContextCreateImage(bitmap);
 CGContextRelease(bitmap);
 if(!image)return;
 auto ctx=NSGraphicsContext.currentContext.CGContext;
 CGContextSaveGState(ctx);
 CGContextTranslateCTM(ctx,0,p->height);
 CGContextScaleCTM(ctx,1,-1);
 CGContextDrawImage(ctx,CGRectMake(0,0,p->width,p->height),image);
 CGContextRestoreGState(ctx);
 CGImageRelease(image);
}
@end
const char* PanelWindow::api(){return CLAP_WINDOW_API_COCOA;}
bool PanelWindow::attach(const clap_window_t* w){
 if(handle||!w->cocoa)return false;
 auto v=[[EhrinConsoleFXPanel alloc] initWithFrame:NSMakeRect(0,0,width,height)];
 if(!v)return false;
 v->panel=this;v.hidden=YES;
 handle=(__bridge_retained void*)v;
 [(__bridge NSView*)w->cocoa addSubview:v];
 return true;
}
void PanelWindow::detach(){
 if(!handle)return;
 show(false);
 auto v=(__bridge_transfer EhrinConsoleFXPanel*)handle;
 handle=nullptr;v->panel=nullptr;[v removeFromSuperview];
}
bool PanelWindow::resize(unsigned w,unsigned h){
 if(width!=w||height!=h)pixels=nullptr;
 width=w;height=h;
 [(__bridge EhrinConsoleFXPanel*)handle setFrameSize:NSMakeSize(w,h)];
 if(visible)draw();
 return true;
}
void PanelWindow::show(bool on){
 if(!handle||on==visible)return;
 visible=on;
 auto v=(__bridge EhrinConsoleFXPanel*)handle;
 v.hidden=!on;
 if(on){
  v->timer=[NSTimer timerWithTimeInterval:1.0/30 target:v selector:@selector(refresh:) userInfo:nil repeats:YES];
  [NSRunLoop.mainRunLoop addTimer:v->timer forMode:NSRunLoopCommonModes];
 }else{
  [v->timer invalidate];v->timer=nil;v->buttons=0;
 }
}
void PanelWindow::present(){[(__bridge EhrinConsoleFXPanel*)handle setNeedsDisplay:YES];}
void PanelWindow::tick(){if(visible)draw();}
