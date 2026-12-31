#pragma once
#include <math.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <new>
#include "../native-platform/float_mode.hpp"
#include <stdio.h>
#include <clap/clap.h>
constexpr int maxParams=64;
struct Spec {double def,lo,hi,step;const char *name,*labels;bool meter;};
struct Model;
struct Processor {
 double p[maxParams+1],srate,samplesblock,num_ch,pdc_delay,spl0,spl1,play_state,play_position,ext_tail_size;
 double channels[128];
 double *mem;
 unsigned capacity,high;
 bool fault;
};
struct Model {
 clap_plugin_descriptor_t desc;
 const Spec *spec;
 unsigned count,detector,monitor,words,bytes;
 void (*init)(Processor*),(*slider)(Processor*),(*block)(Processor*);
 void (*run)(Processor*,const clap_process_t*,int,int);
};
static const char* const features[]={CLAP_PLUGIN_FEATURE_AUDIO_EFFECT,CLAP_PLUGIN_FEATURE_STEREO,nullptr};
static constexpr double pi=3.141592653589793;
static inline bool yes(double x){return fabs(x)>=1.e-5;}
static inline int integer(double x){return x>=-2147483647.&&x<=2147483647.?int(x):0;}
static inline double modulo(double x,double y){int a=abs(integer(x)),b=abs(integer(y));return b?a%b:0;}
static inline int limitCount(double x){int n=integer(x);return n>1000000?1000000:n;}
static inline double sqr(double x){return x*x;}
static inline double sign(double x){return (x>0)-(x<0);}
static inline double root(double x){return sqrt(fabs(x));}
static inline double logSafe(double x){return log(x);}
static inline double minimum(double a,double b){return a<b?a:b;}
static inline double maximum(double a,double b){return a>b?a:b;}
static inline double clip(double x,double lo,double hi){return fmax(lo,fmin(x,hi));}
extern "C" const double fxdata[];
#include "tables.inc"
// All transforms share immutable twiddles. Natural order in and out, unscaled.
constexpr int FFTSize=32768;
static double cosine[FFTSize],sine[FFTSize];
static void prepareFFT(){
 for(int i=0;i<FFTSize;++i){cosine[i]=cos(2*pi*i/FFTSize);sine[i]=sin(2*pi*i/FFTSize);}
}
// One atomic sequence/float pair per controller endpoint.
static uint64_t links[1999968];
struct Base:Processor {
 uint64_t prior;
 double exchange(unsigned endpoint,double level){
  if(endpoint<2||endpoint>=1999968)return 0;
  uint64_t seq=__atomic_load_n(&links[endpoint],__ATOMIC_RELAXED)>>32;
  float f=float(level);uint32_t bits;memcpy(&bits,&f,4);
  __atomic_store_n(&links[endpoint],((seq+1)<<32)|bits,__ATOMIC_RELEASE);
  auto peer=__atomic_load_n(&links[endpoint^1],__ATOMIC_ACQUIRE);
  if(peer==prior)return 0;
  prior=peer;bits=uint32_t(peer);memcpy(&f,&bits,4);return f;
 }
 double fft_real(unsigned at,unsigned n){
  if(n>FFTSize||!valid(at,n*2))return 0;
  for(int i=int(n)-1;i>=0;--i){mem[at+2*i]=mem[at+i];mem[at+2*i+1]=0;}
  return transform(at,n,false);
 }
 bool valid(unsigned idx,unsigned n){
  if(idx>capacity||n>capacity-idx){fault=true;return false;}
  return true;
 }
 double &word(double x){
  unsigned idx=unsigned(integer(x+.00001));
  if(idx>=capacity){fault=true;idx=0;}
  return mem[idx];
 }
 double &param(double x){unsigned k=integer(x);return p[k<=maxParams?k:0];}
 double &spl(double x){unsigned k=integer(x);return k==0?spl0:k==1?spl1:channels[k&127];}
 double fill(unsigned at,double v,unsigned n){
  if(valid(at,n)){if(v==0)memset(mem+at,0,8*n);else for(unsigned i=0;i<n;i++)mem[at+i]=v;}
  return at;
 }
 double copy(unsigned dest,unsigned src,unsigned n){
  if(valid(dest,n)&&valid(src,n))memmove(mem+dest,mem+src,8*n);
  return dest;
 }
 double put(unsigned dest,const double *data,unsigned n){
  if(valid(dest,n))memcpy(mem+dest,data,8*n);
  return n;
 }
 double file_mem(unsigned id,unsigned dest,unsigned n){
  if(id>=5||n>offsets[id+1]-offsets[id]){fault=true;return 0;}
  return put(dest,fxdata+offsets[id],n);
 }
 double dot(unsigned a,unsigned b,unsigned n){
  if(!valid(a,n)||!valid(b,n))return 0;
  if(n==32||n==64||n==16){
#if defined(__aarch64__)
   auto l=vdupq_n_f64(0),r=l;
   for(unsigned k=0;k<n;k+=4){
    l=vaddq_f64(l,vmulq_f64(vld1q_f64(mem+a+k),vld1q_f64(mem+b+k)));
    r=vaddq_f64(r,vmulq_f64(vld1q_f64(mem+a+k+2),vld1q_f64(mem+b+k+2)));
   }
   return vaddvq_f64(vaddq_f64(l,r));
#elif defined(__SSE2__)
   __m128d l=_mm_setzero_pd(),r=l;
   for(unsigned k=0;k<n;k+=4){
    l=_mm_add_pd(l,_mm_mul_pd(_mm_loadu_pd(mem+a+k),_mm_loadu_pd(mem+b+k)));
    r=_mm_add_pd(r,_mm_mul_pd(_mm_loadu_pd(mem+a+k+2),_mm_loadu_pd(mem+b+k+2)));
   }
   auto z=_mm_add_pd(l,r);return _mm_cvtsd_f64(z)+_mm_cvtsd_f64(_mm_unpackhi_pd(z,z));
#endif
  }
  double x=0,y=0,z=0,w=0;
  unsigned j=0;
  for(;j+3<n;j+=4){x+=mem[a+j]*mem[b+j];y+=mem[a+j+1]*mem[b+j+1];z+=mem[a+j+2]*mem[b+j+2];w+=mem[a+j+3]*mem[b+j+3];}
  for(;j<n;j++)x+=mem[a+j]*mem[b+j];
  return (x+y)+(z+w);
 }
 double transform(unsigned addr,unsigned n,bool inv){
  if(!n||n>FFTSize||(n&(n-1))||!valid(addr,2*n)){fault=true;return 0;}
  auto x=mem+addr;
  for(unsigned i=1,j=0;i<n;++i){
   unsigned k=n>>1;while(j&k){j^=k;k>>=1;}j^=k;
   if(i<j)for(int h=0;h<2;h++){double v=x[2*i+h];x[2*i+h]=x[2*j+h];x[2*j+h]=v;}
  }
  for(unsigned w=1;w<n;w*=2){
   unsigned step=FFTSize/(2*w);
   for(unsigned j=0;j<n;j+=2*w)for(unsigned k=0;k<w;++k){
    auto a=x+2*(j+k),b=a+2*w;
    double c=cosine[k*step],s=inv?sine[k*step]:-sine[k*step];
    double u=c*b[0]-s*b[1],v=c*b[1]+s*b[0];
    b[0]=a[0]-u;b[1]=a[1]-v;a[0]+=u;a[1]+=v;
   }
  }
  return addr;
 }
 double forward(unsigned addr,unsigned n){return transform(addr,n,false);}
 double inverse(unsigned addr,unsigned n){return transform(addr,n,true);}
 double convolve_c(unsigned a,unsigned b,unsigned n){
  if(n<=FFTSize&&valid(a,2*n)&&valid(b,2*n))for(unsigned i=0;i<2*n;i+=2){
   double u=mem[a+i],v=mem[a+i+1],c=mem[b+i],s=mem[b+i+1];
   mem[a+i]=u*c-v*s;mem[a+i+1]=u*s+v*c;
  }
  return a;
 }
};
template<class T> static T** data(const clap_audio_buffer_t& bus){
 if constexpr(sizeof(T)==8)return bus.data64;else return bus.data32;
}
template<class Effect,class T,int detector,int monitor>
static void render(Effect& x,const clap_process_t *b,int start,int end){
 auto in=data<T>(b->audio_inputs[0]),out=data<T>(b->audio_outputs[0]);
 auto key=b->audio_inputs_count>1?data<T>(b->audio_inputs[1]):nullptr;
 auto aux=b->audio_outputs_count>1?data<T>(b->audio_outputs[1]):nullptr;
 unsigned pair=detector?int(x.p[detector]):0;
 if(monitor&&x.p[monitor]>=2)pair=int(x.p[monitor]);
 bool routed=pair>=2&&pair<=126;
 x.num_ch=routed?pair+2:2;
 for(int i=start;i<end;i++){
  x.spl0=in[0][i];x.spl1=in[1][i];
  if constexpr(detector||monitor){
   if(routed){x.channels[pair]=key?key[0][i]:0;x.channels[pair+1]=key?key[1][i]:0;}
  }
  x.sample();
  out[0][i]=T(x.spl0);out[1][i]=T(x.spl1);
  if constexpr(detector||monitor){
   if(aux){aux[0][i]=routed?T(x.channels[pair]):key?key[0][i]:0;aux[1][i]=routed?T(x.channels[pair+1]):key?key[1][i]:0;}
  }
 }
}
template<class E,int D,int M>
static Model model(const char *id,const char *name,const Spec *spec,unsigned count,unsigned words){
 return {{CLAP_VERSION,id,name,"Ehrin","","","","1.1.0","Console native processing",features},spec,count,D,M,words,sizeof(E),
 [](Processor*p){static_cast<E*>(p)->init();},[](Processor*p){static_cast<E*>(p)->slider();},[](Processor*p){static_cast<E*>(p)->block();},
 [](Processor*p,const clap_process_t*b,int i,int j){
  auto& e=*static_cast<E*>(p);
  if(b->audio_inputs[0].data64)render<E,double,D,M>(e,b,i,j);else render<E,float,D,M>(e,b,i,j);
 }};
}
