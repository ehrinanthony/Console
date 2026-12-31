"""Compare a saved Package with current DSP under block-boundary automation."""
from pathlib import Path
import os, re, sys, tempfile, time
root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root/'research/classic-consoles'))
from verify_audio import Host, Effect, np, compile_host

old = Path(sys.argv[1])/'Effects'
current = root/'Package/Effects'
names = ['custom_comp_'+n for n in ('130','176','2254','2500','9146','Abbey')]
names += ['custom_comp_1176','custom_comp_LA-2A','custom_comp_160','custom_eq_EQP-1A',
          'custom_eq_Abbey','custom_gain_Abbey','custom_eq_ATB','custom_eq_550A',
          'custom_eq_550B','console80_sub']
rng = np.random.default_rng(6248)
with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
    work = Path(tmp)
    controls = {}
    for name in names:
        for tag, folder in [('old',old),('new',current)]:
            source = (folder/'Ehrin'/(name+'.jsfx')).read_text()
            (work/(tag+name+'.jsfx')).write_text(source)
        controls[name] = [(int(n),float(lo),float(hi),float(step)) for n,lo,hi,step
            in re.findall(r'^slider(\d+):[^<]+<([^,]+),([^,]+),([\d.]+).*?>(?!-)',source,re.M)]
    host = Host(*compile_host(work,os.environ.get('CONSOLE_ZIG','zig'),work))
    for rate in (44100,48000,96000):
        for name in names:
            pair = [Effect(host,tag+name,rate) for tag in ('old','new')]
            worst = 0
            for k in range(240):
                if k%3==0:
                    for n,lo,hi,step in controls[name]:
                        v = lo+step*int(rng.integers(round((hi-lo)/step)+1))
                        for fx in pair:
                            host.param(fx.id,fx.h,n,v)
                samples = rng.normal(0, [0,.02,.6,2][(k//5)%4], (2,[32,127,256,1024][k%4]))
                outputs = []
                for fx in pair:
                    x = samples.copy()
                    fx.run(*x)
                    assert np.isfinite(x).all(), (name,rate,k)
                    outputs.append(x)
                worst = max(worst,np.max(np.abs(outputs[0]-outputs[1])))
            if rate==48000 and '--time' in sys.argv:
                # Paired, interleaved measurements on the translated kernels.
                # Exclude compilation, allocation and input preparation.
                times = [[],[]]
                tone = rng.normal(0,.12,(2,rate))
                for j in range(25):
                    for m in (j%2,1-j%2):
                        block = tone.copy()
                        start = time.perf_counter_ns()
                        pair[m].run(*block)
                        times[m].append(time.perf_counter_ns()-start)
                print('Timing',name,*[np.median(t[1:]) for t in times])
            for fx in pair:
                fx.close()
            print(rate,name,worst,flush=True)
            assert worst<1e-10,(rate,name,worst)
