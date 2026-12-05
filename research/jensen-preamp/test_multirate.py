from validate_prototype import HERE,RESEARCH,np,compile_host,Host,Effect
import json,shutil,time,sys

def main():
    both=HERE/'tests/multirate';both.mkdir(exist_ok=True)
    candidate='console' if '--console' in sys.argv else 'fast'
    for name,path in [('Full',HERE/'Effects/4000-Jensen-Input.jsfx'),('Fast',HERE/f'tests/{candidate}-effects/4000-Jensen-Input.jsfx')]:shutil.copyfile(path,both/(name+'.jsfx'))
    ir,files=compile_host(HERE/'tests',str(RESEARCH.parent/'tools/zig/ziglang/zig.exe'),both)
    host=Host(ir,files);rows=[];cpu=[]
    for name in ['Full','Fast']:
        for sr in [44100,48000,96000,192000]:
            for q in [0,1,2]:
                fx=Effect(host,name,sr);fx.set('Processing Quality',q);fx.set('Saturation (dB)',36)
                t=np.arange(sr//4)/sr;x=.6*np.sin(2*np.pi*97*t)+.1*np.sin(2*np.pi*10001*t);r=np.zeros_like(x)
                fx.run(x,r);assert np.isfinite(x).all() and max(abs(x))<2 and max(abs(r))==0
                fx.close()
        for d in [0,12,24,36]:
            for f in [20,50,100,1000,10000]:
                sr=48000;t=np.arange(sr)/sr;x=10**(-18/20)*np.sqrt(2)*np.sin(2*np.pi*f*t)
                fx=Effect(host,name,sr);fx.set('Processing Quality',0 if candidate=='console' else 1);fx.set('Saturation (dB)',d);fx.run(np.zeros(sr//4),np.zeros(sr//4))
                fx.run(x,x.copy());fx.close()
                a=abs(np.fft.rfft(x[sr//2:]))*2/(sr//2);k=f//2
                rows.append(dict(name=name,drive=d,frequency=f,thd=100*float(np.linalg.norm(a[2*k:min(len(a),21*k):k])/a[k]),gain=20*float(np.log10(a[k]/(10**(-18/20)*np.sqrt(2))))))
        for q in [0,1,2]:
            fx=Effect(host,name,48000);fx.set('Processing Quality',q);fx.set('Saturation (dB)',18)
            x=.2*np.sin(2*np.pi*100*np.arange(1024)/48000);times=[]
            for rep in range(3):
                started=time.perf_counter()
                for i in range(168):fx.run(x.copy(),x.copy())
                times.append(1000*(time.perf_counter()-started))
            fx.close();cpu.append(dict(name=name,quality=q,ms=float(np.median(times))))
        print('Finished',name,flush=True)
    result=dict(tones=rows,cpu=cpu)
    (HERE/f'results/multirate-{candidate}.json').write_text(json.dumps(result,indent=2))
    print(json.dumps(result,indent=2))

if __name__=='__main__':main()
