#pragma once
// Restore the host's floating point environment after every audio block.
#if defined(__SSE2__)
#include <emmintrin.h>
struct AudioFloatMode {
 unsigned saved=_mm_getcsr();
 AudioFloatMode(){_mm_setcsr(saved|0x8040);}
 ~AudioFloatMode(){_mm_setcsr(saved);}
};
#elif defined(__aarch64__)
#include <arm_neon.h>
struct AudioFloatMode {
 unsigned long long saved;
 AudioFloatMode(){
  __asm__ volatile("mrs %0, fpcr":"=r"(saved));
  __asm__ volatile("msr fpcr, %0"::"r"(saved|(1ull<<24)):"memory");
 }
 ~AudioFloatMode(){__asm__ volatile("msr fpcr, %0"::"r"(saved):"memory");}
};
#else
struct AudioFloatMode {};
#endif
