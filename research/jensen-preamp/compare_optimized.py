from validate_prototype import HERE,np,signal,compile_host,Host,Effect,RESEARCH
import json,time,shutil

def main():
    both=HERE/'tests/comparison';both.mkdir(exist_ok=True)
    shutil.copyfile(HERE/'reference/4000-Jensen-Input.jsfx',both/'Reference.jsfx')
    shutil.copyfile(HERE/'Effects/4000-Jensen-Input.jsfx',both/'Optimized.jsfx')
    ir,files=compile_host(HERE/'tests',str(RESEARCH.parent/'tools/zig/ziglang/zig.exe'),both)
    h=Host(ir,files);rows=[];rng=np.random.default_rng(4000)
    for sr in [44100,48000,96000,192000]:
        t=np.arange(sr//8)/sr
        signals={
            'bass':.18*np.sin(2*np.pi*27*t),
            'multitone':sum(.03*np.sin(2*np.pi*f*t+f*.0123) for f in [41,109,271,601,1301,2707,5303,11003,17011]),
            'noise':rng.normal(0,.15,len(t)),
            'transients':.8*np.exp(-((t%.1)*65))*np.sin(2*np.pi*75*t),
            'overload':4*np.sin(2*np.pi*99*t),
        }
        for q in [0,1,2]:
            for drive in [0,12,24,36]:
                for name,x in signals.items():
                    output=[]
                    for variant in ['Reference','Optimized']:
                        fx=Effect(h,variant,sr);fx.set('Processing Quality',q);fx.set('Saturation (dB)',drive)
                        fx.run(np.zeros(sr//40),np.zeros(sr//40))
                        l=x.copy();r=x[::-1].copy();fx.run(l,r);fx.close();output.append(np.column_stack((l,r)))
                    d=output[1]-output[0]
                    error=float(np.max(abs(d)));assert error<1e-9,(sr,q,drive,name,error)
                    rows.append(dict(rate=sr,quality=q,drive=drive,signal=name,max_error=error,rms_error_dbfs=float(20*np.log10(np.sqrt(np.mean(d*d))+1e-30))))
        print('Compared sample rate',sr,flush=True)
    cpu=[]
    for variant in ['Reference','Optimized']:
        for q in [0,1,2]:
            fx=Effect(h,variant,48000);fx.set('Processing Quality',q);fx.set('Saturation (dB)',18)
            x=.2*np.sin(2*np.pi*100*np.arange(1024)/48000);times=[]
            for repeat in range(4):
                start=time.perf_counter()
                for i in range(168):fx.run(x.copy(),x.copy())
                times.append(1000*(time.perf_counter()-start))
            fx.close();cpu.append(dict(variant=variant,quality=q,ms_per_168_blocks=float(np.median(times[1:]))))
    result=dict(cases=len(rows),worst_error=max(r['max_error'] for r in rows),cpu=cpu,comparisons=rows)
    (HERE/'results/optimized-comparison.json').write_text(json.dumps(result,indent=2))
    print(json.dumps({k:v for k,v in result.items() if k!='comparisons'},indent=2))

if __name__=='__main__':main()
