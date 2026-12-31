"""Exercise the generated Custom Stressor using the project's numeric host."""
from pathlib import Path
import os,sys,tempfile,time
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'research/classic-consoles'))
from verify_audio import Host,Effect,np,compile_host

work=tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
path=Path(work.name)
effects=root/'Package/Effects/Ehrin'
for name,file in [('newfx','custom_comp_Stressor'),('legacy','drums_comp')]:
    src=(effects/(file+'.jsfx')).read_text().replace('sliderchange(slider9);','')
    if name=='newfx':
        (path/'raw.jsfx').write_text(src)
        src=src.split('@gfx')[0].replace('@init','slider15:0<0,3,1>Test only\n@init')
        src+='\nslider15==1 ? spl1=gr : slider15==2 ? (spl0=slider10;spl1=slider11;) : slider15==3 ? spl1=target;\n'
    (path/(name+'.jsfx')).write_text(src)
if '--reference' in sys.argv:
    ref=Path(sys.argv[sys.argv.index('--reference')+1]).read_text()
    ref=ref.replace('sliderchange(slider9);','')
    # The offline translator binds instance arguments by position, EEL by name.
    ref=ref.replace('clearBell() instance(u,v)','clearBell() instance(z,u,v)')
    (path/'reference.jsfx').write_text(ref)
    for name in ('reference','raw'):
        source=(path/(name+'.jsfx')).read_text()
        source+='\nspl0=gr;spl1=slider9+64*slider10+128*slider11;\n'
        (path/(name+'meters.jsfx')).write_text(source)
host=Host(*compile_host(path,os.environ.get('CONSOLE_ZIG','zig'),path))

def create(params,name='newfx'):
    fx=Effect(host,name,sr)
    for k,v in params.items():host.param(fx.id,fx.h,k,v)
    fx.run(np.zeros(sr//4),np.zeros(sr//4))
    return fx

def render(x,params,right=None):
    fx=create(params)
    l=x.copy()
    r=x.copy() if right is None else right.copy()
    fx.run(l,r)
    assert np.isfinite(l).all() and np.isfinite(r).all()
    return l,r

def gain(x,mode=3,attack=1,release=100,params={}):
    return render(x,{2:attack,3:release,5:mode,15:1,**params})[1]

def spectrum(freq,amp,mode,settings={}):
    fx=create({5:0,7:mode,**settings})
    x=amp*np.sin(2*np.pi*freq*np.arange(sr)/sr)
    fx.run(x,np.zeros(sr))
    f=np.abs(np.fft.rfft(x[sr//2:]))
    u=f[freq//2]
    host.param(fx.id,fx.h,15,2)
    a,b=np.zeros(1),np.zeros(1)
    fx.run(a,b)
    return f[freq]/u,f[3*freq//2]/u,np.linalg.norm(f[freq::freq//2])/u,(a[0],b[0])

for sr in [44100,48000,96000]:
    levels=np.repeat(10.**(np.arange(-40,1,4)/20),sr//4)
    curves=np.array([gain(levels,m).reshape(-1,sr//4)[:,-1] for m in range(8)])
    print(sr,'GR at -40 to 0 dBFS, 4 dB steps',np.round(curves,2),flush=True)
    assert np.all(np.diff(curves)>=-1e-6)
    assert np.max(abs(curves[0]))==0
    assert np.allclose((curves[:,-1]-curves[:,-2])/4,[0,.5,2/3,.75,5/6,.9,.95,1],atol=.001)
    for mode in (1,2,3):
        for amp in (.08,.16,.25,.42,.61):
            h2,h3,thd,led=spectrum(1000,amp,mode)
            print(mode,amp,round(100*h2,3),round(100*h3,3),round(100*thd,3),led)
            assert led==(thd>=.01,thd>=.03)
            if mode==1:assert h2>h3*5
            if mode==2 and amp>.16:assert h3>h2>0
    step=np.r_[np.full(sr,.7),np.zeros(4*sr)]
    for attack,release in [(.05,50),(30,3500)]:
        g=gain(step,3,attack,release)
        rise=(np.argmax(g>=g[sr-1]*(1-np.exp(-1)))+1)*1000/sr
        fall=(np.argmax(g[sr:]<=g[sr-1]/np.e)+1)*1000/sr
        print('rise/fall ms',rise,fall)
        assert abs(rise-(.025 if attack==.05 else attack))<.15 and abs(fall-release)<5
    for m in (1,2,3,4):
        g=gain(step[:sr//4],m,.05,50)
        assert g[0]>0 and g[-1]>g[0]
    tails=[]
    for dur in (.15,3):
        n=round(sr*dur)
        g=gain(np.r_[np.full(n,.7),np.zeros(3*sr)],5,30,50)
        tails.append(g[n+int(.3*sr)])
        assert np.all(np.diff(g[n+sr//100:])<=1e-7)
    print('Opto residual GR at 300 ms',tails)
    assert tails[1]>tails[0]+3
    nuke=gain(step,7,1,500)[sr:]
    assert nuke[0]>gain(step[:sr],6,1,500)[-1]
    assert nuke[int(.1*sr)]/nuke[0]<nuke[int(.9*sr)]/nuke[int(.8*sr)]
    tone=lambda f:.55*np.sin(2*np.pi*f*np.arange(sr)/sr)
    def rms(x):return np.mean(x[sr//2:]**2)**.5
    for f,expected in [(30,-12),(60,-3),(1000,0)]:
        x=tone(f)
        loss=20*np.log10(rms(render(x,{5:0,13:1})[0])/rms(x))
        print('audio HP',f,loss)
        assert abs(loss-expected)<1
    for f,k in [(50,6),(6000,12)]:
        x=tone(f)
        change=np.mean((gain(x,params={k:1})-gain(x))[sr//2:])
        print('detector GR change',f,change)
        assert abs(change-(-5.24 if k==6 else 4.5))<.4
        assert np.array_equal(render(x,{5:0,k:1})[0],render(x,{5:0})[0])
    x=tone(1000)
    assert np.allclose(render(x,{8:0,7:2})[0][19:],x[:-19],atol=1e-12)
    for m in range(8):
        a,b=render(x,{5:m,7:2},np.zeros(sr))
        assert np.max(abs(b))==0
        assert np.array_equal(a,render(x,{5:m,7:2})[0])
    # Compare a delayed stereo split to an independent right-channel pass.
    # A common 1:1 setting keeps gain equal even after the split.
    for split in (127,128,129,1024):
        y=x.copy()
        y[split:]*=-.47
        for color in (0,1,2):
            settings={5:0,7:color,13:1}
            a,b=render(x,settings,y)
            assert np.array_equal(a,render(x,settings)[0])
            assert np.array_equal(b,render(y,settings)[0])
    fx=create({1:24,4:24})
    for i in range(80):
        for k,v in [(5,i%8),(6,i%2),(7,i%4),(12,i%2),(13,i%2),(8,i%2)]:
            host.param(fx.id,fx.h,k,v)
        a=np.full(257,1.9)
        b=-a
        fx.run(a,b)
        assert max(abs(a).max(),abs(b).max())<=1.91
    a=np.zeros(3*sr)
    fx.run(a,a.copy())
    assert not a[-sr//4:].any()
    if sr==48000:
        # A sustained drive fills the optical cell. Check late release through sleep.
        g=gain(np.r_[np.full(4*sr,.7),np.zeros(30*sr)],5,30,3500)
        tau=20/np.log(g[14*sr]/g[34*sr-1])
        print('late optical time constant (s)',tau)
        assert 19<tau<21
        # 15 kHz third harmonic folds to 3 kHz without oversampling.
        x=tone(15000)
        out=render(x,{5:0,7:2})[0]
        spec=abs(np.fft.rfft(out[sr//2:]))
        alias=20*np.log10(spec[1500]/spec[7500])
        print('3 kHz foldback dBc',alias)
        assert alias < -60
    print('passed',sr)

    if '--reference' in sys.argv:
        rng=np.random.default_rng(122)
        for split in (0,1,18,19,31,32,127,128,129,256,1025,8101,1000000):
            pair=[create({5:5,6:1,7:2,12:1,13:1},name) for name in ('reference','raw','referencemeters','rawmeters')]
            count=0
            for i in range(108):
                n=(257,512,128,19,2048,63)[i%6]
                x=rng.normal(0,.29,n)
                y=x.copy()
                offset=max(0,split-count)
                if offset<n:
                    y[offset:]=rng.normal(0,.29,n-offset)
                    if split==count+offset:y[offset]=x[offset]+1e-12
                if i==25:x=y=np.zeros(3*sr)
                if i==26:count=0
                results=[]
                for fx in pair:
                    if i%4==0:
                        for k,v in {1:i%32-12,4:i%20-6,5:(i//4)%8,6:(i//12)%2,
                                    7:0 if 32<=i<=60 else (i//4)%4,8:(i//8)%2,
                                    12:(i//8)%2,13:(i//16)%2}.items():
                            host.param(fx.id,fx.h,k,v)
                    l,r=x.copy(),y.copy()
                    fx.run(l,r)
                    results.append(np.array([l,r]))
                for a,b in ((0,1),(2,3)):
                    assert np.array_equal(results[a],results[b]),(sr,split,i,a,np.max(abs(results[a]-results[b])))
                count+=len(x)
        print('Reference matched sample for sample',sr)

if '--bench' in sys.argv:
    sr=48000
    baseline='reference' if '--reference' in sys.argv else 'legacy'
    print('Median ms per second:',baseline,'vs optimized')
    cases=[('Clean',{}),('Out',{8:0}),('Nuke',{5:7}),('Dist 2',{7:1}),('Dist 3',{7:2}),('Opto',{5:5}),('Idle',{})]
    for label,settings in cases:
        x=tone(997) if label!='Idle' else np.zeros(sr)
        for kind in (['dual mono','stereo'] if label!='Idle' else ['silent']):
            y=tone(331) if kind=='stereo' else x
            runs=[(create(settings,name),[]) for name in (baseline,'raw')]
            for j in range(24):
                for fx,times in runs[::1 if j%2 else -1]:
                    l,r=x.copy(),y.copy()
                    start=time.perf_counter_ns()
                    fx.run(l,r)
                    times.append((time.perf_counter_ns()-start)/1e6)
            print(label,kind,*[round(float(np.median(v[3:])),3) for _,v in runs])
