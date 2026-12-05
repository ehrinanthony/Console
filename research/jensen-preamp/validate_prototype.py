"""Exercise the generated JSFX numeric code, not a separate reimplementation.
The test translator does not emulate REAPER GUI or scheduler. Native tests
are separate and must never be inferred from these results.
"""
from model import HERE,RESEARCH,np,signal,optimize,load_core,measure,DATA
import sys,json,time,hashlib
sys.path.insert(0,str(RESEARCH/'classic-consoles'))
from offline_host import compile_host
from verify_audio import Host,Effect

def host():
    ir,files=compile_host(HERE/'tests',str(RESEARCH.parent/'tools/zig/ziglang/zig.exe'),HERE/'Effects')
    return Host(ir,files)

def render(h,x,rate=48000,drive=0,quality=1,right=None,color=1):
    fx=Effect(h,'4000-Jensen-Input',rate)
    fx.set('Processing Quality',quality);fx.set('Saturation (dB)',drive);fx.set('Color',color)
    fx.run(np.zeros(rate//4),np.zeros(rate//4))
    l=np.asarray(x,dtype='float64').copy();r=l.copy() if right is None else np.asarray(right,dtype='float64').copy()
    fx.run(l,r);fx.close();return l,r

def tone(h,f,db=-18,drive=0,quality=1,rate=48000):
    t=np.arange(rate)/rate;x=10**(db/20)*np.sqrt(2)*np.sin(2*np.pi*f*t)
    y,_=render(h,x,rate,drive,quality)
    a=np.abs(np.fft.rfft(y[rate//2:]))*2/(rate//2);k=int(f/2)
    thd=100*np.linalg.norm(a[2*k:min(len(a),21*k):k])/a[k]
    return {'thd_percent':float(thd),'gain_db':float(20*np.log10(a[k]/(10**(db/20)*np.sqrt(2)))),'peak':float(max(abs(y)))}

def main():
    h=host();results={'kind':'Offline execution of translated JSFX numeric sections; not native REAPER performance','tests':{}}
    # Cold startup, silence, stereo, DC and peak safety at supported rates.
    for sr in [44100,48000,88200,96000,192000]:
        for q in [0,1,2]:
            zero,_=render(h,np.zeros(sr//8),sr,36,q)
            assert np.max(abs(zero))==0
            t=np.arange(sr//3)/sr
            x=.2*np.sin(2*np.pi*997*t)+.05*np.sin(2*np.pi*43*t)
            y,r=render(h,x,sr,36,q,right=np.zeros_like(x))
            assert np.all(np.isfinite(y)) and max(abs(y))<2 and max(abs(r))==0
    results['tests']['silence_stereo_finite_15_configurations']='passed'
    # Color bypass retains sample-accurate latency at every quality setting.
    for q in [0,1,2]:
        x=np.zeros(2048);x[100]=.1
        y,r=render(h,x,color=0,quality=q)
        expected=np.roll(x,32)
        assert max(abs(y-expected))<1e-12
    results['tests']['bypass_latency_samples']=32
    fx=Effect(h,'4000-Jensen-Input',48000);fx.set('Color',0)
    fx.run(np.zeros(24000),np.zeros(24000))
    x=.1*np.sin(2*np.pi*997*np.arange(8192)/48000);parts=[]
    for i,q in enumerate([0,1,2,.6,1.4,0,2,1]):
        fx.set('Processing Quality',q)
        l=x[i*1024:(i+1)*1024].copy();r=l.copy();fx.run(l,r);parts.append(l)
    fx.close();y=np.concatenate(parts);expected=np.r_[np.zeros(32),x[:-32]]
    assert max(abs(y-expected))<1e-12
    results['tests']['bypassed_quality_switch_continuity']='passed, including fractional automation'
    # Opposite polarities at low levels; independent channels must not crossfeed.
    x=.03*np.sin(2*np.pi*60*np.arange(48000)/48000)
    l,r=render(h,x,right=-x)
    assert max(abs(l+r))<1e-9
    results['tests']['stereo_polarity']='passed at unsaturated amplifier level'
    # Changing drive/quality during processing, then returning to digital silence.
    fx=Effect(h,'4000-Jensen-Input',48000);rng=np.random.default_rng(4000)
    max_peak=0
    for block in range(150):
        if block%15==0:fx.set('Saturation (dB)',[0,12,36,6][(block//15)%4])
        if block in [30,75,120]:fx.set('Processing Quality',(block//30)%3)
        x=rng.normal(0,.12,1024);y=x.copy();fx.run(x,y)
        assert np.all(np.isfinite(x)) and max(abs(x))<2;max_peak=max(max_peak,max(abs(x)))
    l=np.zeros(48000*7);r=l.copy();fx.run(l,r);fx.close()
    assert max(abs(l[-48000:]))<1e-5
    results['tests']['automation_and_silence_tail']={'peak':float(max_peak),'last_second_peak':float(max(abs(l[-48000:])))}
    # Full preamp grid includes amplifier clipping; core-only datasheet fit is
    # tested separately so the two sources of distortion are not conflated.
    results['tone_grid']=[dict(frequency=f,drive_db=d,**tone(h,f,drive=d)) for f in [20,50,1000,10000] for d in [0,6,12,18,24,30,36]]
    print('DSP safety and tone grid passed',flush=True)
    core=load_core();p=np.array(json.loads((HERE/'results/core-fit.json').read_text())['parameters'])
    results['core_1percent_thresholds']=[]
    for f,target in [(20,-7),(30,-1.5),(50,5)]:
        root=optimize.brentq(lambda db:measure(core,p,f,db,96000)[0]-1,target-3,target+3)
        results['core_1percent_thresholds'].append(dict(frequency=f,published_dbu=target,model_dbu=root,error_db=root-target))
        assert abs(root-target)<.5
    # Oversampling convergence on a deterministic, band-limited broadband signal.
    sr=48000;t=np.arange(sr)/sr
    x=sum(.02*np.sin(2*np.pi*f*t+f*.0123) for f in [41,109,271,601,1301,2707,5303,11003,17011])
    ref,_=render(h,x,drive=24,quality=2)
    quality=[]
    for q in [0,1]:
        y,_=render(h,x,drive=24,quality=q)
        d=y[sr//2:]-ref[sr//2:]
        quality.append(dict(quality=q,residual_dbfs=float(20*np.log10(np.sqrt(np.mean(d*d))+1e-20))))
    results['quality_vs_8x']=quality
    # JIT numeric-kernel throughput is a lower-bound proxy, not REAPER RT CPU.
    cpu=[]
    for q in [0,1,2]:
        fx=Effect(h,'4000-Jensen-Input',48000);fx.set('Processing Quality',q);fx.set('Saturation (dB)',18)
        x=.2*np.sin(2*np.pi*100*np.arange(1024)/48000)
        for _ in range(3):fx.run(x.copy(),x.copy())
        times=[]
        for _ in range(3):
            start=time.perf_counter()
            for channel in range(168):fx.run(x.copy(),x.copy())
            times.append((time.perf_counter()-start)*1000)
        fx.close();cpu.append(dict(quality=q,stereo_tracks=168,block_samples=1024,median_ms=float(np.median(times)),block_deadline_ms=1024/48))
    results['offline_cpu']=cpu
    results['source_sha256']=hashlib.sha256((HERE/'Effects/4000-Jensen-Input.jsfx').read_bytes()).hexdigest()
    (HERE/'results/validation.json').write_text(json.dumps(results,indent=2))
    print(json.dumps(results,indent=2))

if __name__=='__main__':main()
