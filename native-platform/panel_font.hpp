#pragma once
// Only reads the two trusted embedded Lato fonts. Glyphs live in each UI's cache.
#define STB_TRUETYPE_IMPLEMENTATION
#define STBTT_STATIC
#include "stb_truetype.h"
extern "C" const unsigned char regularFont[],boldFont[];
struct LICE_IFont {
 struct Glyph {int code=-1,advance=0,w=0,h=0,x=0,y=0; unsigned char *mask=nullptr;};
 Glyph cache[256];
 stbtt_fontinfo info{};
 int height=0,baseline=0,mode=0;
 bool bold=false;
 float scale=1,alpha=1;
 LICE_pixel color=0;
 void clear(){
  for(auto& g:cache){if(g.mask)stbtt_FreeBitmap(g.mask,nullptr);g=Glyph{};}
 }
 ~LICE_IFont(){clear();}
 int configure(int px,bool heavy){
  px=px<1?1:px>512?512:px;
  if(height==px&&heavy==bold)return height;
  clear();bold=heavy;
  if(!stbtt_InitFont(&info,bold?boldFont:regularFont,0))return height=0;
  scale=stbtt_ScaleForPixelHeight(&info,px);
  int a,d,g;stbtt_GetFontVMetrics(&info,&a,&d,&g);
  baseline=int(a*scale+.5f);return height=px;
 }
 LICE_pixel SetTextColor(LICE_pixel c){auto old=color;color=c;return old;}
 void SetCombineMode(int m,float a){mode=m;alpha=a;}
 Glyph& glyph(int cp){
  auto& g=cache[cp&255];
  if(g.code!=cp){
   if(g.mask)stbtt_FreeBitmap(g.mask,nullptr);
   int advance,bearing;
   stbtt_GetCodepointHMetrics(&info,cp,&advance,&bearing);
   g.code=cp;g.advance=int(advance*scale+.5f);
   g.mask=stbtt_GetCodepointBitmap(&info,scale,scale,cp,&g.w,&g.h,&g.x,&g.y);
  }
  return g;
 }
 static int next(const char*& s,const char* end){
  unsigned c=(unsigned char)*s++;
  if(c<128)return c;
  int n=c>=240?3:c>=224?2:1;
  c&=127>>(n+1);
  while(n--){if(s==end||(*s&192)!=128)return '?';c=c*64+(*s++&63);}
  return int(c);
 }
 int DrawText(LICE_IBitmap* bmp,const char* text,int len,RECT* r,UINT f){
  const char* end=text+len;
  int width=0;
  for(auto s=text;s<end;)width+=glyph(next(s,end)).advance;
  if(f&DT_CALCRECT){r->right=r->left+width;r->bottom=r->top+height;return height;}
  int x=r->left,y=r->top;
  if(f&DT_CENTER)x+=(r->right-x-width)/2;else if(f&DT_RIGHT)x=r->right-width;
  if(f&DT_VCENTER)y+=(r->bottom-y-height)/2;else if(f&DT_BOTTOM)y=r->bottom-height;
  for(auto s=text;s<end;){
   auto& g=glyph(next(s,end));
   if(g.mask)for(int j=0;j<g.h;j++)for(int i=0;i<g.w;i++){
    int px=x+g.x+i,py=y+baseline+g.y+j;
    if(!(f&DT_NOCLIP)&&(px<r->left||px>=r->right||py<r->top||py>=r->bottom))continue;
    auto v=g.mask[j*g.w+i];
    if(v)LICE_PutPixel(bmp,px,py,color,alpha*(v/255.f),mode);
   }
   x+=g.advance;
  }
  return height;
 }
};
