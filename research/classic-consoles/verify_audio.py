"""Render the translated numeric kernels, independently compare AC/tones, and time blocks."""
import argparse
import ctypes as ct
import json
from pathlib import Path
import re
import sys
import time

from offline_host import compile_host, FX
from neve_b211 import Presence,TAPS,np
from llvmlite import binding as llvm

ROOT=Path(__file__).resolve().parent
RATE=48000
PAIR={"2448-EQ":"2500-Bus","8024-EQ":"2254-Bus","610A-EQ":"176-Bus",
      "A-Range-EQ":"CB9146-Bus","ISA110-EQ":"ISA130-Bus"}


class Host:
    def __init__(self, ir, files):
        llvm.initialize_native_target(); llvm.initialize_native_asmprinter()
        self.crt=ct.CDLL("ucrtbase.dll")
        module=llvm.parse_assembly(ir.read_text()); module.verify()
        for f in module.functions:
            if f.is_declaration and not f.name.startswith("llvm."):
                func=getattr(self.crt,f.name)
                llvm.add_symbol(f.name,ct.cast(func,ct.c_void_p).value)
        for name in ("memset","memcpy","memmove","sin","cos","pow","exp","log10","tan","sqrt","fmod","floor","ceil","fabs","fmin","fmax"):
            llvm.add_symbol(name,ct.cast(getattr(self.crt,name),ct.c_void_p).value)
        target=llvm.Target.from_default_triple().create_target_machine()
        module.data_layout=str(target.target_data)
        module.triple=llvm.get_default_triple()
        self.engine=llvm.create_mcjit_compiler(module,target)
        self.engine.finalize_object()
        ptr=ct.c_void_p; idx=ct.c_int; num=ct.c_double
        for n,types in {"create":(ptr,idx,num),"param":(None,idx,ptr,idx,num),
                        "render":(None,idx,ptr,ptr,ptr,idx),"destroy":(None,idx,ptr)}.items():
            setattr(self,n,ct.CFUNCTYPE(*types)(self.engine.get_function_address(n)))
        self.names=[p.stem for p in files]
        self.labels={p.stem:{m[1]:int(m[0]) for m in re.findall(r'^slider(\d+):.*?>([^\n]+)',p.read_text(),re.M)} for p in files}


class Effect:
    def __init__(self,h,name,rate=RATE):
        self.host=h; self.id=h.names.index(name); self.h=h.create(self.id,rate)
        self.labels=h.labels[name]
    def set(self,label,value): self.host.param(self.id,self.h,self.labels[label],value)
    def run(self,left,right):
        self.host.render(self.id,self.h,left.ctypes.data,right.ctypes.data,len(left))
    def close(self):
        if self.h: self.host.destroy(self.id,self.h); self.h=None
    def __del__(self): self.close()


def impulse(fx,sr):
    pre=sr//2; n=2**int(np.ceil(np.log2(sr*1.5)))
    fx.run(np.zeros(sr),np.zeros(sr))
    l=np.zeros(n); r=l.copy(); l[pre]=.01; r[pre]=-.005
    fx.run(l,r)
    assert np.max(abs(l+2*r))<1e-10
    return np.fft.rfft(np.roll(l,-pre))/.01


def check_eq(h):
    rows=[]
    for sr in (44100,48000,96000):
        for name in PAIR:
            e=Effect(h,name,sr); e.set("Input transformer",0)
            flat=impulse(e,sr)
            expected_flat=np.exp(-1j*np.linspace(0,np.pi,len(flat))*(8 if name=="2448-EQ" else 0))
            assert np.max(abs(flat-expected_flat))<1e-8,(name,sr)
            if name=="8024-EQ":
                e.set("Presence gain (dB)",12); e.set("Presence (Hz)",2)
            elif name=="2448-EQ":
                e.set("550A Mid frequency (Hz)",2); e.set("550A Mid gain (dB)",10)
            elif name=="610A-EQ": e.set("10 kHz shelf (dB)",3)
            elif name=="ISA110-EQ": e.set("Low mid gain (dB)",8)
            else: e.set("Low mid gain (dB)",8)
            ir=impulse(e,sr); f=np.linspace(0,sr/2,len(ir))
            assert np.max(abs(ir))>1.4 and np.all(np.isfinite(ir))
            # Independent stereo two-tone, using a whole second to avoid leakage.
            tt=np.arange(sr*2)/sr; tones=((997,7001),(1301,9001))
            stereo=[sum(.04*np.sin(2*np.pi*t*tt) for t in pair) for pair in tones]
            e.run(*stereo); mag_err=[]; phase_err=[]
            for data,pair in zip(stereo,tones):
                spec=np.fft.rfft(data[-sr:])/(sr*.02)
                for hz in pair:
                    tone=spec[hz]*1j
                    expected=np.interp(hz,f,ir.real)+1j*np.interp(hz,f,ir.imag)
                    mag_err.append(abs(20*np.log10(abs(tone/expected))))
                    phase_err.append(abs(np.angle(tone/expected,deg=True)))
            assert max(mag_err)<.003 and max(phase_err)<.03,(name,sr,mag_err,phase_err)
            rows.append(dict(effect=name,rate=sr,max_tone_vs_impulse_db=max(mag_err),
                             max_tone_vs_impulse_degrees=max(phase_err)))
            if name=="2448-EQ":
                e.set("Module",1); e.set("550B High mid gain (dB)",0)
                b=impulse(e,sr); e.set("Module",0); a2=impulse(e,sr)
                assert max(abs(ir-a2))<1e-8 and max(abs(b-ir))>.5
            e.close()
    return rows


def check_bus(h):
    result=[]
    for name in PAIR.values():
        e=Effect(h,name); t=np.arange(RATE*3)/RATE
        l=.85*np.sin(2*np.pi*997*t); r=-.25*l.copy()
        l[:RATE//2]=0; r[:RATE//2]=0; original=l.copy()
        e.run(l,r); gr=-20*np.log10(np.linalg.norm(l[-RATE:])/np.linalg.norm(original[-RATE:]))
        assert gr>1 and np.all(np.isfinite(l)) and np.max(abs(l+4*r))<1e-9,(name,gr)
        e.set("Compressor",0)
        dry=original.copy(); dry_right=-.25*dry.copy()
        e.run(dry,dry_right)
        assert np.max(abs(dry[-RATE:]-original[-RATE:]))<1e-9,(name,"bypass")
        e.set("Compressor",1)
        wet=original.copy(); wet_right=-.25*wet.copy()
        e.run(wet,wet_right)
        after=-20*np.log10(np.linalg.norm(wet[-RATE:])/np.linalg.norm(original[-RATE:]))
        assert abs(after-gr)<.25,(name,"re-engage",gr,after)
        result.append(dict(effect=name,steady_reduction_db=gr,reengaged_reduction_db=after))
        e.close()
    return result


def check_economy(h):
    rows=[]
    t=np.arange(2*RATE)/RATE
    for name in PAIR:
        full=Effect(h,name); fast=Effect(h,name)
        configure(full,name); configure(fast,name); fast.set("Transformer solver",1)
        l=(.32*np.sin(2*np.pi*37*t)+.21*np.sin(2*np.pi*997*t)+.08*np.sin(2*np.pi*7001*t))
        r=(.26*np.sin(2*np.pi*53*t)+.17*np.sin(2*np.pi*1301*t)+.08*np.sin(2*np.pi*9001*t))
        for drive in (0,12,24):
            full.set("Input drive (dB)",drive); fast.set("Input drive (dB)",drive)
            ref=np.stack([l,r]); eco=ref.copy()
            full.run(*ref); fast.run(*eco)
            tail=ref[:,RATE:]; delta=eco[:,RATE:]-tail
            err=20*np.log10(np.linalg.norm(delta)/np.linalg.norm(tail)+1e-20)
            assert err<-48,(name,drive,err)
            rows.append(dict(console=name,drive_db=drive,error_db_relative=float(err)))
    return rows


def check_isa_thd(h):
    rows=[]
    for dbu,target in ((0,.2),(10,1.)):
        fx=Effect(h,"ISA110-EQ")
        t=np.arange(2*RATE)/RATE
        l=10**((dbu-22)/20)*np.sin(2*np.pi*50*t); r=l.copy(); fx.run(l,r)
        s=abs(np.fft.rfft(l[RATE:])); thd=100*np.linalg.norm(s[100:1550:50])/s[50]
        assert abs(thd-target)<.002
        rows.append(dict(dbu=dbu,target_percent=target,rendered_percent=float(thd)))
    return rows


def check_api_grid(h):
    # Exercise every non-flat detent and both end-band shapes. A scanned
    # vendor curve is not a calibrated transfer measurement; compare against
    # our explicit analog prototype, and report its digital discrepancy.
    files=(FX/"2448-EQ.jsfx").read_text()
    fx=Effect(h,"2448-EQ"); fx.set("Input transformer",0)
    outcomes=[]
    n=65536; pre=RATE//2
    freqs=np.fft.rfftfreq(n,1/RATE); pick=np.unique(np.searchsorted(freqs,np.geomspace(20,20000,600)))
    for model in ("550A","550B"):
        fx.set("Module",int(model=="550B"))
        bands=("Low","Mid","High") if model=="550A" else ("Low","Low mid","High mid","High")
        for band in bands:
            label=f"{model} {band} frequency (Hz)"
            line=next(s for s in files.splitlines() if s.endswith(">"+label))
            centers=list(map(int,re.search(r'\{([^}]+)\}',line)[1].split(",")))
            for shape in range(2 if band in ("Low","High") else 1):
                if band in ("Low","High"): fx.set(f"{model} {band} shape",shape)
                for k,hz in enumerate(centers):
                    fx.set(label,k)
                    for idx,db in enumerate((-12,-9,-6,-4,-2,0,2,4,6,9,12)):
                        if db==0: continue
                        fx.set(f"{model} {band} gain (dB)",idx)
                        l=np.zeros(n); r=l.copy(); l[pre]=.01; fx.run(l,r)
                        a=np.fft.rfft(np.roll(l,-pre))[pick]/.01
                        assert np.all(np.isfinite(a)) and not np.any(r)
                        s=1j*freqs[pick]/hz; g=10**(db/20)
                        if model=="550A" and shape:
                            magnitude=abs(db)
                            pole=(hz/(50*(.002387+.0007859*magnitude)) if band=="Low"
                                  else hz*(435.361+213.105*magnitude)/5000)
                            v=1j*freqs[pick]/pole
                            boost=10**(magnitude/20)
                            curve=(boost+v)/(1+v) if band=="Low" else (1+boost*v)/(1+v)
                            target=curve if db>0 else 1/curve
                        elif shape:
                            dc,hi=(g,1) if band=="Low" else (1,g)
                            z=s*np.sqrt(dc/hi); target=(dc+hi*z)/(1+z)
                        else:
                            q=np.sqrt(2)*np.sqrt((abs(db)+2)/8); root=np.sqrt(g)
                            if model=="550A":
                                q=.256+.05026*abs(db)-.002014*db**2
                            target=(s*s+s*root/q+1)/(s*s+s/(q*root)+1)
                        ratio=a*np.exp(2j*np.pi*freqs[pick]*8/RATE)/target
                        outcomes.append((float(max(abs(20*np.log10(abs(ratio))))),
                                         float(max(abs(np.angle(ratio,deg=True)))),model,band,hz,db,shape))
            fx.set(f"{model} {band} gain (dB)",5)
    return dict(cases=len(outcomes),worst_magnitude=max(outcomes),worst_phase=max(outcomes,key=lambda row:row[1]),
                by_module={m:max(o for o in outcomes if o[2]==m) for m in ("550A","550B")}, reference="550A published Tokyo Dawn analog fit; 550B nominal design. Single bands, not hardware errors.")


def configure(e,name):
    for label in e.labels:
        if "gain (dB)" in label and "shelf" in label and name=="610A-EQ": continue
        if name=="2448-EQ" and "550B" in label and "gain (dB)" in label: e.set(label,7)
        elif name not in ("2448-EQ","610A-EQ") and "gain (dB)" in label: e.set(label,3)
    if name=="2448-EQ": e.set("Module",1)
    if name=="610A-EQ": e.set("100 Hz shelf (dB)",2); e.set("10 kHz shelf (dB)",2)


def performance(h,name,quality,blocks):
    strips=[Effect(h,name) for _ in range(168)]
    comps=[Effect(h,PAIR[name]) for _ in range(8)]
    for e in strips:
        configure(e,name); e.set("Transformer solver",quality)
    rng=np.random.default_rng(610)
    seed=rng.normal(0,.07,(160,2,1024)); work=np.empty_like(seed)
    buses=np.empty((8,2,1024)); elapsed=[]
    for k in range(blocks+8):
        if k==8: cpu_start=time.process_time_ns()
        start=time.perf_counter_ns()
        np.copyto(work,seed)
        for fx,(l,r) in zip(strips,work): fx.run(l,r)
        np.sum(work.reshape(8,20,2,1024),axis=1,out=buses); buses*=.25
        for eq,comp,(l,r) in zip(strips[160:],comps,buses):
            eq.run(l,r); comp.run(l,r)
        span=(time.perf_counter_ns()-start)/1e6
        if k>=8: elapsed.append(span)
    cpu_ms=(time.process_time_ns()-cpu_start)/(blocks*1e6)
    assert np.all(np.isfinite(buses))
    return dict(console=name,solver=("reference","economy")[quality],blocks=blocks,
                cpu_ms_per_block=cpu_ms,median_ms=float(np.median(elapsed)),p95_ms=float(np.percentile(elapsed,95)),
                max_ms=max(elapsed),blocks_over_21_333_ms=sum(t>1024/48 for t in elapsed))


def main():
    parser=argparse.ArgumentParser(); parser.add_argument("zig"); parser.add_argument("--blocks",type=int,default=64)
    args=parser.parse_args(); temp=ROOT/"__pycache__"; temp.mkdir(exist_ok=True)
    ir,files=compile_host(temp,args.zig); host=Host(ir,files)
    report={"test_host":"Offline numerical translation of JSFX. Single thread. Excludes REAPER and ASIO.",
            "eq":check_eq(host),"dynamics":check_bus(host),"isa_component":check_isa_thd(host),
            "economy_difference":check_economy(host),"api_detents":check_api_grid(host),"performance":[]}
    for name in PAIR:
        for q in (0,1):
            row=performance(host,name,q,args.blocks); print(row,flush=True); report["performance"].append(row)
    (ROOT/"offline-results.json").write_text(json.dumps(report,indent=2)+"\n")


if __name__=="__main__": main()
