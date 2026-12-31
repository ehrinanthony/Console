"""Exercise the actual JSFX sections with WDL's EEL2 VM and FFT primitives."""
import ctypes as c
import os, sys, re, subprocess, wave
from pathlib import Path
import numpy as np
import math
root=Path(__file__).resolve().parents[1]
# Set CONSOLE_WDL to WDL's root. Compile the test VM once per source update.
wdl=Path(os.environ.get('CONSOLE_WDL',root/'.cache/fxwdl/WDL'))
zig=os.environ.get('CONSOLE_ZIG',str(root/'.cache/zigtest/ziglang/zig.exe'))
lib=root/'.cache/returns_eel.dll'
driver=root/'tests/returns_eel.c'
if not lib.exists() or driver.stat().st_mtime>lib.stat().st_mtime:
    files=['nseel-'+v+'.c' for v in ('caltab','compiler','eval','lextab','ram','yylex','cfunc')]
    subprocess.run([zig,'cc','-O2','-shared','-DNDEBUG','-DWDL_FFT_REALSIZE=8','-Wno-multichar',
                    '-I.',str(driver),*files,'../fft.c','asm-nseel-x64.obj','-o',str(lib)],
                   cwd=wdl/'eel2',check=True)
host=c.CDLL(str(lib))
host.start()
host.ram.restype=c.c_void_p
# Supply JSFX's file_mem data to the bare EEL VM.
def read_pcm(name):
  with wave.open(str(root/'Package/Effects/Ehrin'/name),'rb') as ir:
    assert (ir.getnchannels(),ir.getframerate(),ir.getsampwidth())==(2,48000,3)
    raw=np.frombuffer(ir.readframes(ir.getnframes()),dtype=np.uint8).reshape(-1,3)
    pcm=(raw.astype(np.int32) @ [1,256,65536]).astype(np.int32)
    return (pcm<<8)/2**31
plate_data=read_pcm('Hopkins_EMT140.wav')
hall_data=read_pcm('OpenAIR_Hall.wav')
assert hall_data.size==925600
room_data=read_pcm('OpenAIR_Room.wav')
assert plate_data.size==1158144 and room_data.size==460800
host.build.restype=c.c_char_p
host.param.restype=c.POINTER(c.c_double)
host.render.argtypes=[c.c_void_p,c.c_void_p,c.c_int]
def put(key,value):
    host.param(key.encode())[0]=value
def get(key):
    return host.param(key.encode())[0]
def init(sr,params,fx=1):
    name=fx if isinstance(fx,str) else ['return_exciter.jsfx','return_space.jsfx','Roominator.jsfx','return_dimension.jsfx'][fx]
    src=(root/'Package/Effects/Ehrin'/name).read_text(encoding='utf8')
    if 'import return_flanger.jsfx-inc' in src:
        shared=(root/'Package/Effects/Ehrin/return_flanger.jsfx-inc').read_text()
        src=src.replace('import return_flanger.jsfx-inc','').replace('@init',shared)
    host.clearvm()
    if fx in (1,2):
        src=re.sub('// Begin host file I/O.*?// End host file I/O',
                   'function loadIR(dest,words) (1);',src,flags=re.S)
        data=room_data if fx==2 else (plate_data,room_data,hall_data)[params[6]]
        base=131072 if fx==2 else 589824
        for pos in range(0,data.size,65536):
            block=data[pos:pos+65536]
            c.memmove(host.ram(base+pos),block.ctypes.data,block.nbytes)
    for i,part in enumerate(re.split('@init|@slider|@block|@sample|@gfx',src)[1:4]):
        err=host.build(part.encode(),i)
        assert not err,err
    put('srate',sr)
    for n,val in enumerate(params,1):put('slider'+str(n),val)
    host.setup(1)
def render(x,y):
    l,r=np.array(x,dtype='d'),np.array(y,dtype='d')
    host.render(l.ctypes.data,r.ctypes.data,len(l))
    assert np.isfinite(l).all() and np.isfinite(r).all()
    return np.column_stack((l,r))
def run(sr,x,y,params,fx=1):
    init(sr,params,fx)
    return render(x,y)
# Modulation returns: isolate delayed paths, exercise control changes, and
# check stereo routing and feedback at the supported project rates.
modulation={
    'ensemble':[5,5], 'rotary':[2,5,5,7,0], 'mistress':[5,5,5,0],
    'grey_flange':[5]*4, 'script_phase':[5], 'univibe':[5,5]}
for model,defaults in modulation.items():
    fx='return_'+model+'.jsfx'
    for sr in (44100,48000,96000,192000):
        silence=np.zeros(sr//25)
        pulse=silence.copy();pulse[0]=.1
        y=run(sr,pulse,silence,defaults,fx)
        assert np.max(abs(y[:,0]))>.00001,model
        if model!='rotary':assert not y[:,1].any(),model
        if model not in ('script_phase','univibe'):
            assert not y[:int(sr*.0003)].any(),model
        if model=='rotary':
            assert not run(sr,pulse,-pulse,defaults,fx).any()
        x=.1*np.sin(np.arange(sr//8)*(2*np.pi*440/sr))
        y=run(sr,x,x,defaults,fx)
        assert .0001<np.std(y)<1,model
        if model not in ('grey_flange','mistress'):
            assert np.std(y[:,0]-y[:,1])>.00001,model
        for n in range(1,len(defaults)+1):
            put('slider'+str(n),{('rotary',5):2,('mistress',4):1}.get((model,n),10))
        host.setup(0)
        y=render(x,x)
        assert np.max(abs(y))<4,model
        if model=='mistress':assert abs(get('control')-1)<.00001
        if model=='rotary':
            assert get('horn')>get('drum')>.6
            previous=get('horn')
            put('slider5',1);host.setup(0);render(x,x)
            assert 0<get('horn')<previous
    print('PASS: wet modulation return',model)
# A mono impulse must produce two delayed voices, with no direct component.
for sr in (44100,48000,96000,192000):
    x=np.zeros(sr//20);x[0]=1
    for mask in range(16):
        params=[(mask>>i)&1 for i in range(3)]+[1 if mask&8 else 2]
        y=run(sr,x,x,params,3)
        if not mask:
            assert not y.any()
            continue
        if mask<=8:
            assert np.array_equal(y,run(sr,x,x,params[:3]+[0],3))
        assert not y[:int(.006*sr)].any()
        peaks=np.argmax(abs(y),axis=0)/sr
        assert .006 < peaks[0] < .008 < peaks[1] < .010
        assert .0079 < peaks.mean() < .0083
        assert not run(sr,x,x*0,params,3)[:,1].any()
print('PASS: Dimension stereo, wet isolation and all mode combinations')
presets = [('Plate',2,0,100,20,74),('Room',1,0,100,50,50),('Hall',1,42,100,50,60)]
def wav(name,sr,x):
    path=root.parent/'output'/(name+'.wav')
    with wave.open(str(path),'wb') as w:
        w.setparams((2,2,sr,0,'NONE','NONE'))
        w.writeframes((np.clip(x,-1,1)*32767).astype('<i2').tobytes())
# At both natural damper settings, check every sample against the WAV
# through only the return gain and the two output filter poles.
for seconds,start,length in [(2.9,0,226304),(6,226304,352768)]:
    x=np.zeros(length+4800);x[0]=1
    wet=run(48000,x,x,[seconds,0,72,100,0,100,0])
    raw_ir=plate_data.reshape(-1,2)[start:start+length]
    low=filtered=0
    hp=1-math.exp(-2*math.pi*92/48000)
    tone=1-math.exp(-2*math.pi*17000/48000)
    ref=np.empty_like(raw_ir)
    for j,sample in enumerate(raw_ir):
        low+=hp*(sample-low)
        filtered+=tone*(sample-low-filtered)
        ref[j]=.58385*filtered
    error=np.max(abs(wet[:length]-ref))
    print('Hopkins',seconds,'s, maximum error',error)
    assert error<1e-10 and np.max(abs(wet[length+2400:]))<1e-12
    if seconds==6:
        assert np.array_equal(wet,run(48000,x,x,[12,0,72,100,0,100,0]))
# Independently filter the three stored decodes and check crossfade weights.
def check_room():
    x=np.zeros(72000);x[0]=1
    def room(size,decay=1):
        return run(48000,x,x,[decay,0,size,50,58,100,1])
    captures=[]
    anchors=[0,33,67,100]
    for i,ir in enumerate(room_data.reshape(4,57600,2)):
        wet=room(anchors[i])
        low=filtered=0
        hp=1-math.exp(-2*math.pi*115/48000)
        tone=1-math.exp(-2*math.pi*14000*math.exp(-2.25*.58)/48000)
        ref=np.empty_like(ir)
        for j,sample in enumerate(ir):
            low+=hp*(sample-low)
            filtered+=tone*(sample-low-filtered)
            ref[j]=filtered
        error=np.max(abs(wet[:len(ref)]-ref))
        print('Room size',anchors[i],'maximum error',error)
        assert error<1e-10 and np.max(abs(wet[60000:]))<1e-12
        assert np.max(abs(wet[:96]))<1e-12 and np.corrcoef(wet.T)[0,1]>0
        assert np.array_equal(wet,room(anchors[i],12))
        assert np.linalg.norm(room(anchors[i],.5)[2400:])<.65*np.linalg.norm(wet[2400:])
        captures.append(wet)
    hz=np.fft.rfftfreq(len(x),1/48000)
    for size in (0,16,17,33,50,67,83,84,100):
        response=run(48000,x,x,[1,0,size,50,50,100,1])
        energy=np.mean(abs(np.fft.rfft(response,axis=0))**2,axis=1)
        db=10*np.log10(np.average(energy,weights=((hz>60)&(hz<12000))/np.maximum(hz,1)))
        print('Room size',size,'wet vs bypass',round(db,2),'dB')
        assert abs(db)<.06
    for i,rho in enumerate([-.01715,-.00638,.05112]):
        midpoint=(anchors[i]+anchors[i+1])/2
        target=(captures[i]+captures[i+1])/math.sqrt(2*(1+rho))
        assert np.allclose(room(midpoint),target,atol=1e-11,rtol=0)
    init(48000,[1,0,0,50,58,100,1])
    render(x[:1024],x[:1024])
    put('slider3',100)
    host.setup(0)
    assert np.allclose(render(x[1024:],x[1024:]),captures[0][1024:],atol=1e-11,rtol=0)
check_room()
def check_hall():
    sr=48000
    x=np.zeros(sr*5);x[0]=1
    hz=np.fft.rfftfreq(len(x),1/sr)
    weights=((hz>60)&(hz<12000))/np.maximum(hz,1)
    captures=[]
    offset=0
    for size,length in [(0,104000),(50,142800),(100,216000)]:
        ir=hall_data.reshape(-1,2)[offset:offset+length]
        offset+=length
        wet=run(sr,x,x,[1,42,size,50,60,100,2])
        assert get('bankEnd')<=33554432
        # Compare with the measured stereo file through the two output poles.
        ref=np.zeros_like(wet)
        low=filtered=0
        hp=1-math.exp(-2*math.pi*65/sr)
        tone=1-math.exp(-2*math.pi*15700*math.exp(-2.25*.60)/sr)
        for j,sample in enumerate(np.pad(ir,((0,3600),(0,0)))):
            low+=hp*(sample-low)
            filtered+=tone*(sample-low-filtered)
            ref[j+2016]=filtered
        assert np.max(abs(wet-ref))<1e-10
        assert np.max(abs(wet[:2016+480]))<1e-12
        captures.append(wet)
    for size in (0,25,50,75,100):
        if size%50:
            i=size//50
            wet=run(sr,x,x,[1,42,size,50,60,100,2])
            assert np.max(abs(wet-(captures[i]+captures[i+1])/math.sqrt(2)))<1e-10
        else:
            wet=captures[size//50]
        power=np.mean(abs(np.fft.rfft(wet,axis=0))**2,axis=1)
        db=10*np.log10(np.average(power,weights=weights))
        print('Hall size',size,'wet vs bypass',round(db,3),'dB')
        assert abs(db)<.15
    # A change of space must not cut off the existing room response.
    init(sr,[1,42,100,50,60,100,2])
    render(x[:8192],x[:8192])
    put('slider3',0)
    host.setup(0)
    assert np.max(abs(render(x[8192:],x[8192:])-captures[2][8192:]))<1e-10
check_hall()
for sr in (48000,44100,96000,192000):
    x=np.zeros(6*sr);x[0]=1
    times=[]; levels=[]; pink=[]
    for mode,(name,decay,pre,size,diff,damp) in enumerate(presets):
        params=[decay,pre,size,diff,damp,100,mode]
        wet=run(sr,x,x,params)
        if mode==1:
            assert np.max(abs(wet[:int(sr*.002)-2]))<1e-12
        elif pre>0:
            assert not wet[:int(sr*pre*.001)-1].any()
        else:
            # Zero pre-delay starts on the recorded Plate sample. Check
            # that only the filtered IR is present, with no direct feed.
            hp=math.exp(-2*math.pi*92/sr)
            tone=1-math.exp(-2*math.pi*17000*math.exp(-2.25*damp/100)/sr)
            gain=.58385*(48000/sr)*(1-.85*(1-diff/100))
            assert np.max(abs(wet[0]-plate_data[:2]*gain*hp*tone))<1e-10
        assert np.max(abs(wet))<1
        energy=(wet**2).sum(axis=1)
        edc=np.cumsum(energy[::-1])[::-1]
        t60=2*(np.argmax(edc<edc[0]*10**-3.5)-np.argmax(edc<edc[0]*10**-.5))/sr
        times.append(t60);levels.append(edc[0])
        print(sr,name,'T30 extrapolated',round(t60,2),'s, energy',round(edc[0],4),'correlation',round(np.corrcoef(wet.T)[0,1],2))
        assert abs(np.corrcoef(wet.T)[0,1])<.95
        # Long Decay used to reset a shorter exponential every 8192 samples.
        # Compare both sides of each partition, after the initial buildup.
        if mode!=1 and sr in (44100,48000):
            extended=[12,pre,size,diff,damp,100,mode]
            impulse=x[:sr*3]
            long_ir=run(sr,impulse,impulse,extended)[int(sr*pre*.001):]
            steps=[]
            for pos in range(3*8192,len(long_ir)-1024,8192):
                before=np.mean(long_ir[pos-1024:pos]**2)
                after=np.mean(long_ir[pos:pos+1024]**2)
                steps.append(10*np.log10(after/before))
            print('Median hop rise at maximum decay',round(float(np.median(steps)),2),'dB')
            if mode==2:
                # Elveden has natural level fluctuations. Verify the actual
                # sample sequence across every boundary against the recording.
                frames=np.arange(len(long_ir))*48000/sr
                ir=hall_data.reshape(-1,2)[-216000:]
                a=frames.astype(int)
                raw=ir[a]+(frames-a)[:,None]*(ir[a+1]-ir[a])
                hp=1-math.exp(-2*math.pi*65/sr)
                pole=1-math.exp(-2*math.pi*15700*math.exp(-2.25*damp/100)/sr)
                low=filtered=0
                ref=np.empty_like(raw)
                for j,sample in enumerate(raw):
                    low+=hp*(sample-low)
                    filtered+=pole*(sample-low-filtered)
                    ref[j]=filtered*48000/sr
                # The fractional pre-delay is applied to the input before convolution.
                frac=sr*pre*.001-int(sr*pre*.001)
                ref[1:]=(1-frac)*ref[1:]+frac*ref[:-1]
                assert np.max(abs(long_ir-ref))<1e-9
            else:
                assert np.median(steps)<.45 and max(steps)<2
            # Raising Decay during a fade must not resurrect earlier impulses.
            init(sr,params)
            past=render(x[:sr],x[:sr])
            put('slider1',12)
            host.setup(0)
            future=render(x[sr:2*sr],x[sr:2*sr])
            assert np.mean(future**2)<=1.2*np.mean(past[-sr//10:]**2)+1e-24
        if sr==48000:
            hz=np.fft.rfftfreq(len(wet),1/sr)
            weights=((hz>60)&(hz<12000))/np.maximum(hz,1)
            transfer=np.fft.rfft(wet,axis=0)
            def level_db(h):
                return 10*np.log10(np.average(np.mean(abs(h)**2,axis=1),weights=weights))
            pink.append(level_db(transfer))
            print('Wet / dry + wet, pink-weighted dB',round(pink[-1],2),round(level_db(1+transfer),2))
            assert level_db(1+transfer)>0
            if '--preview' in sys.argv:
                wav('Effect-'+name+'-IR',sr,wet)
            tail=wet[int(.1*sr):int(1.3*sr),0]
            ac=np.fft.irfft(abs(np.fft.rfft(tail,n=4*sr))**2)
            repeat=max(abs(ac[240:4800]))/ac[0]
            print('Peak normalized tail autocorrelation (5–100 ms)',round(repeat,4))
            if mode==1:
                # Guildhall has its own reflection peaks. Require the rendered
                # tail to match the measured recording through the output EQ.
                raw=room_data.reshape(4,57600,2)[3,:,0]
                low=filtered=0
                hp=1-math.exp(-2*math.pi*115/sr)
                tone=1-math.exp(-2*math.pi*14000*math.exp(-2.25*damp/100)/sr)
                reference=np.zeros_like(wet[:,0])
                for j,sample in enumerate(np.pad(raw,(0,2400))):
                    low+=hp*(sample-low)
                    filtered+=tone*(sample-low-filtered)
                    reference[j]=filtered
                assert np.max(abs(reference-wet[:,0]))<1e-10
            else:
                assert repeat<.15
            shifted=np.zeros(sr*2)
            shifted[4417]=1
            # Crossing a hop boundary must not repeat or drop reflection paths.
            response=run(sr,shifted,shifted,params)
            assert np.allclose(response[4417:],wet[:len(response)-4417],atol=1e-11,rtol=0)
            assert np.max(np.abs(response[:4417]))<1e-12
            mono=run(sr,x,x,params[:5]+[0,mode])
            assert np.array_equal(mono[:,0],mono[:,1])
            for n,value in enumerate([.19,12,5,0,95,145]):
                modified=params.copy();modified[n]=value
                assert not np.array_equal(wet[:sr],run(sr,x[:sr],x[:sr],modified))
            if '--preview' in sys.argv:
                if mode in (0,1):
                    # A short, isolated broadband hit exposes pulsating tails.
                    hit=np.zeros(10*sr)
                    hit[:sr//6]=np.random.default_rng(76).normal(0,.16,sr//6)*np.exp(-np.arange(sr//6)/(sr*.013))
                    long_return=run(sr,hit,hit,[9,pre,size,diff,damp,100,mode])
                    wav('Effect-'+name+'-Long',sr,long_return*(.75/np.max(abs(long_return))))
                t=np.arange(len(x))/sr
                dry=np.zeros_like(t)
                for j,hz in enumerate([220,329.63,440,554.37]):
                    u=np.maximum(0,t-.1-j*.33)
                    dry+=sum(np.sin(2*np.pi*hz*k*u)*np.exp(-(5+k)*u)*.19/k for k in range(1,8))
                audio=run(sr,dry,dry,params)
                wav('Effect-'+name,sr,np.column_stack((dry,dry))+audio*.65)
                wav('Effect-'+name+'-Wet',sr,audio)
                for ch in range(2):
                    ref=np.fft.irfft(np.fft.rfft(wet[:,ch],n=2*len(x))*np.fft.rfft(dry,n=2*len(x)))[:len(x)]
                    assert np.max(abs(ref-audio[:,ch]))<1e-9
                if not mode:wav('Effect-Dry',sr,np.column_stack((dry,dry)))
    # Match all three returns to bypass at their default settings.
    if pink:
        assert all(abs(db)<.25 for db in pink)
    assert .1<times[1]<times[0]<times[2]
    # Plate's measured spectrum is bass-rich. Compare it by pink level above.
    assert all(0 < level < 1 for level in levels)
    assert not run(sr,x[:sr],x[:sr],[50,110,3000,20,0,0],0).any()
# Exercise parameter changes on audio that is already buffered.
init(48000,[1,42,100,50,60,100,2])
u=np.zeros(24000);u[0]=1
render(u,-u)
for values in ([.15,0,0,0,100,0],[12,200,100,100,0,150],[1.2,24,50,55,50,100]):
    for n,v in enumerate(values,1):put('slider'+str(n),v)
    host.setup(0)
    assert np.max(abs(render(u,-u)))<2
print('PASS: stereo, wet only, controls, return balance and decay order')


# Independently sum the physical segments to both wall contacts.
def room_paths(d,length):
    x=(length-d)/2
    y=length-x
    h=length/3
    def via(a):return math.hypot(a-x,h)+math.hypot(a-y,h)
    b=length-d/2
    k=h*(length-d)/length
    rear=math.hypot(b-x,h)+math.hypot(length-b,h-k)+math.hypot(length-y,k)
    return [d,via(length/2),rear]

for sr in (44100,48000,96000,192000):
    impulse=np.zeros(sr//8);impulse[0]=1
    # Parallel routing must null against the original stereo input at zero room.
    left,right=np.random.default_rng(42).normal(size=(2,len(impulse)))
    dry=run(sr,left,right,[5.66,30,50,0,0],2)
    assert np.array_equal(dry,np.column_stack((left,right)))
    for d,length in [(10,30),(5,50),(20,20),(20,50),(5,20),(12.7,35.2)]:
        expected=[round(ft*sr/1125) for ft in room_paths(d,length)]
        direct=run(sr,impulse,impulse,[d,length,50,0],2)
        assert np.all(direct[0]==1) and np.count_nonzero(direct)==2
        out=run(sr,impulse,impulse,[d,length,50,25],2)
        assert [get(n+'.pos') for n in ('mic','side','rear')]==expected
        assert np.flatnonzero((out-direct).mean(axis=1))[0]==min(expected[1:])
        if (d,length)==(10,30):
            # The second side-wall contact has no independent mic return.
            # Before the measured ambience, only the two mirror pairs contribute.
            _,primary,secondary=expected
            tone,bass=get('tone'),get('bass')
            low=filtered=rear=0
            for i in range(primary,secondary+1):
                rear+=tone*((get('rear.level') if i==secondary else 0)-rear)
                early=(get('side.level') if i==primary else 0)+rear
                low+=bass*(early-low)
                filtered+=tone*(early-low-filtered)
                assert np.max(abs(out[i]-.25*filtered))<1e-9
    for d,length in [(7,22),(13,48),(20,20)]:
        put('slider1',d);put('slider2',length);host.setup(0)
        render(impulse[:64],impulse[:64])
    render(impulse,impulse)
    assert get('mic.pos')==round(20*sr/1125) and get('mic.fade')==1
print('PASS: Roominator geometry, mono arrivals and rapid placement changes')

def reflection_db(wet,sr):
    hz=np.fft.rfftfreq(len(wet),1/sr)
    power=np.mean(abs(np.fft.rfft(wet,axis=0))**2,axis=1)
    return 10*np.log10(np.average(power,weights=((hz>60)&(hz<12000))/np.maximum(hz,1)))

# Roominator's direct switch must leave the entire wet response untouched.
for sr in (44100,48000,96000,192000):
    x=np.zeros(int(sr*1.35));x[0]=1
    for length in ([20,25,30,35,40,45,50] if sr==48000 else [30,50]):
        params=[10,length,50,100]
        normal=run(sr,x,x,params+[0],2)
        wet=run(sr,x,x,params+[1],2)
        assert get('endptr')+8*get('hop')<=16777216
        pos,primary,rear=[round(ft*sr/1125) for ft in room_paths(10,length)]
        default=run(sr,x,x,[10,length,50,25,0],2)
        db=reflection_db(wet,sr)
        print('Roominator Self Destruct',sr,length,'ft vs bypass',round(db,3),'dB')
        assert abs(db)<.03
        default[0]-=1
        assert np.max(abs(default-.25*wet))<1e-11
        normal[0]-=1
        assert np.max(abs(normal-wet))<1e-11
        assert np.max(abs(wet[:primary]))<1e-12 and np.max(abs(wet[int(.1*sr):]))>1e-5
        assert np.max(abs(wet[int(1.3*sr):]))<1e-10
        if sr==48000:
            # Independently reconstruct the impulse including the two modeled
            # pairs, size crossfade, late gate and both filter poles.
            u=(length-20)/10
            weights=[math.cos((u-j)*math.pi/2) if abs(u-j)<1 else 0 for j in range(4)]
            ir=np.zeros((57600,2))
            gains=[.16401517,.39681489,.92538662,.78521153]
            for w,g,data in zip(weights,gains,room_data.reshape(4,-1,2)):
                ir+=data*w*.5/g
            t=np.clip((np.arange(57600)-2400)/720,0,1)
            ir*=(t*t*(3-2*t))[:,None]
            expected=np.zeros_like(wet)
            expected[pos:pos+len(ir)]=ir*get('side.level')
            expected[primary]+=get('side.level')
            low=filtered=second=0
            tone,bass=get('tone'),get('bass')
            for j,v in enumerate(expected):
                second+=tone*((get('rear.level') if j==rear else 0)-second)
                low+=bass*(v+second-low)
                filtered+=tone*(v+second-low-filtered)
                expected[j]=filtered
            error=np.max(abs(wet-expected))
            print('Roominator',length,'ft maximum error',error)
            assert error<1e-10
    assert not run(sr,x,x,[10,30,50,0,1],2).any()
    for d,length,brightness in [(5,50,0),(20,20,100),(14,31.5,75),(5,20,12),(20,50,95)]:
        wet=run(sr,x,x,[d,length,brightness,100,1],2)
        assert abs(reflection_db(wet,sr))<.03
        half=run(sr,x,x,[d,length,brightness,50,0],2)
        half[0]-=1
        assert np.max(abs(half-.5*wet))<1e-11
# Check live switching on a continuous signal with Room Level at zero.
x=np.ones(4800)
init(48000,[10,30,50,0,0],2)
render(x,x)
for state in (1,0):
    put('slider5',state);host.setup(0)
    y=render(x,x)
    assert np.max(abs(np.diff(y[:,0])))<.005 and abs(y[300:,0]-(1-state)).max()<1e-12
print('PASS: Roominator hybrid responses and Self Destruct isolation')
