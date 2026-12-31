#include "ns-eel-int.h"
#include "eel_fft.h"
#include <stdio.h>
void NSEEL_HOSTSTUB_EnterMutex(void){}
void NSEEL_HOSTSTUB_LeaveMutex(void){}
static NSEEL_VMCTX vm;
static NSEEL_CODEHANDLE init,slider,sample;
__declspec(dllexport) void start(void){NSEEL_init();EEL_fft_register();}
__declspec(dllexport) void clearvm(void){
 if(sample) NSEEL_code_free(sample);
 if(slider) NSEEL_code_free(slider);
 if(init) NSEEL_code_free(init);
 if(vm) NSEEL_VM_free(vm);
 vm=NSEEL_VM_alloc();NSEEL_VM_setramsize(vm,33554432);
 init=slider=sample=NULL;
}
__declspec(dllexport) const char *build(char *s,int i){
 NSEEL_CODEHANDLE h=NSEEL_code_compile_ex(vm,s,0,i==0?NSEEL_CODE_COMPILE_FLAG_COMMONFUNCS:0);
 if(!h)return NSEEL_code_getcodeerror(vm);
 if(i==0)init=h;else if(i==1)slider=h;else sample=h;
 return NULL;
}
__declspec(dllexport) double *param(char *n){return NSEEL_VM_regvar(vm,n);}
__declspec(dllexport) void setup(int full){if(full)NSEEL_code_execute(init);NSEEL_code_execute(slider);}
__declspec(dllexport) void render(double *l,double *r,int n){
 double *a=param("spl0"),*b=param("spl1");
 for(int i=0;i<n;i++){*a=l[i];*b=r[i];NSEEL_code_execute(sample);l[i]=*a;r[i]=*b;}
}

__declspec(dllexport) double *ram(int offset){
 int count;
 return NSEEL_VM_getramptr(vm,offset,&count);
}
