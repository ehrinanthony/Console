"""Offline tape lab. Arrays are frames x tracks. One process call per recording."""
import argparse,json
import mechanics as M
from functools import lru_cache
from pathlib import Path
import numpy as np
from scipy import signal,ndimage,optimize
from scipy.io import wavfile
ROOT=Path(__file__).resolve().parent
def read(name):return json.loads((ROOT/name).read_bytes())
base=read('profiles.json')
models={p['id']:p for p in base}
for key,parent,params in [
 ('mm1200_30','mm1200',dict(ips=30,low=50,high=18000)),
 ('388_dbx','388',dict(pct=.5,sep=75,snr=75,format='¼″ • eight tracks • dbx net approximation')),
 ('424_normal','424',dict(ips=1.875,high=10000,snr=54,motion=.044)),
 ('dragon_I','dragon',dict(level=5.8,snr=44.9,high=20000,format='Cassette • ferric')),
 ('dragon_II','dragon',dict(level=3.8,snr=48.2,high=20000,format='Cassette • chrome equivalent')),
 ('b77_7','b77',dict(ips=7.5,pct=3,hz=333,level=11.4,motion=.04,snr=59,high=18000))]:
    models[key]=dict(models[parent],**params,id=key)
traces=read('traces.json')
ref=10**(-18/20)
def amp(db):return 10**(db/20)
def db(a):return 20*np.log10(np.maximum(np.abs(a),1e-12))
def response(key,f,hot=False):
    p=models[key.removesuffix("_raw")]
    f=np.maximum(f,0.01)
    if key in traces:
        # Reserve odd samples for a reconstruction check.
        h,v=np.array(traces[key][::2]).T
        return (np.interp(np.log(f),np.log(h),v)+12*np.minimum(0,np.log2(f/h[0]))
                -18*np.maximum(0,np.log2(f/h[-1])))
    if key=='j37':
        # Approximate readings from Magic Vinyl Digital's J37 bandpass plot.
        freq=[4,10,20,30,40,60,100,200,300,500,1000,2000,4000,10000,12000,14000,15000,16000,17000,18000,19000,20000,25000,30000,40000]
        vals=[-28,-17.6,-5.9,-2,-.3,-.8,0,0,0,-.3,0,0,.17,0,.34,.5,.5,0,-.34,-1,-2.18,-3.52,-15.35,-31,-55]
        return np.interp(np.log(f),np.log(freq),vals)+12*np.minimum(0,np.log2(f/4))
    lo,hi=p['low'],p['high']
    if key=='b215_raw':
        lo,hi=(23,16000) if hot else (8.6,25500)
        return -10*np.log10((1+(lo/f)**2)*(1+(f/hi)**8))
    if key=='b215':
        if hot:lo,hi=22,22700
        return -10*np.log10((1+(lo/f)**2)*(1+(f/hi)**8))
    # Passband limits are not cutoff measurements.
    edge={'dragon':.65,'d6c':.82,'b77':.55,'a800':1.0}.get(key,1.4)
    ratio=10**(edge/10)-1
    shape=-10*np.log10((1+ratio*(lo/f)**4)*(1+ratio*(f/hi)**6))
    if key=='b77' and hot:shape-=.84*(f/16000)**2
    if key in ('388','388_dbx','a800','244','424','424_normal'):
        shape+=.72*np.exp(-.5*(np.log2(f/(lo*1.85))/.55)**2)
    return shape
@lru_cache(None)
def impulse(key,fs,hot):
    # Minimum-phase spectral factor, with a tapered tail and bounded DC floor.
    n=2**int(np.ceil(np.log2(fs*2)))
    f=np.fft.rfftfreq(n,1/fs)
    levels=np.maximum(response(key,f,hot),-90)
    c=np.fft.irfft(levels*np.log(10)/20)
    c[1:n//2]*=2
    c[n//2+1:]=0
    h=np.fft.irfft(np.exp(np.fft.rfft(c)))[:n//4]
    h[n//8:]*=np.cos(np.linspace(0,np.pi/2,n//8))**2
    return h[:,None]
def shape(x,k,p,even):
    z=x*k
    y=x/(1+np.abs(z)**p)**(1/p)
    return y+even*k*y*y
def tilt(key):
    return 0 if key in ('b215','b77') else .18 if models[key]['ips']>=15 else .4
def emphasis(key,f):
    return abs(1-tilt(key)*np.exp(-2j*np.pi*f/48000))/(1-tilt(key))
def harmonic(key,k,p,f,level):
    t=np.arange(1024)*2*np.pi/1024
    s=np.sin(t)
    g=emphasis(key,f)
    def spec(x):
        y=shape(x*g*s,k,p,.0037 if key=='j37' else 0)
        return abs(np.fft.rfft(y)[:10])/512
    order=np.arange(1,10)
    gain=amp(response(key,order*f))/emphasis(key,order*f)
    x=amp(level)
    if key in ('b215','b77','b77_7'):
        for _ in range(9):
            x*=amp(level)/max(spec(x)[1]*gain[0],1e-8)
            x=min(x,12)
    h=spec(x)[1:]*gain
    return 100*(h[2] if key.startswith('dragon') or key in ('atr102','mm1200','mm1200_30','b215','b77','b77_7') else np.linalg.norm(h[1:]))/h[0]
@lru_cache(None)
def fit(key):
    m=models[key]
    if key.startswith('dragon') or key in ('b77','b215','388_dbx'):
        if key.startswith('dragon'):
            pts=[(315,0,{'dragon':.4,'dragon_I':.35,'dragon_II':.88}[key]),(315,m['level'],3)]
        elif key=='388_dbx':pts=[(1000,0,.5),(1000,15,3)]
        else:pts=[(1000,0,.07),(333,12.7,3)] if key=='b77' else [(400,l,d) for l,d in [(-10,.14),(-4,.46),(0,1.1),(4.2,3)]]
        def errors(q):return [np.log(harmonic(key,*q,f,l)/v) for f,l,v in pts]
        return optimize.least_squares(errors,[.13 if key=='b77' else .31,2.2],bounds=([.001,.8],[1,5])).x
    return optimize.brentq(lambda k:harmonic(key,k,2,m['hz'],m['level'])-m['pct'],.001,1.5),2
def b215_eq(a,fs,inverse=False):
    # Complementary offline EQ estimated from table IV. Solve approximately
    # W(f)^(p+1)/W(3f) for the observed change in H3. 100 Hz held back.
    n=2**int(np.ceil(np.log2(fs)))
    f=np.fft.rfftfreq(n,1/fs)
    w=np.interp(np.log(np.maximum(f,1)),np.log([25,50,150,400,1000,1200,2000,3000,4000,6000,12000]),
                [1,1.165,1.015,1,1.063,1,.90,1,.903,1.25,1])
    h=np.roll(np.fft.irfft(1/w if inverse else w),n//2)
    return signal.oaconvolve(a,h[:,None],axes=0)[n//2:n//2+len(a)]
def process(x,fs,key,drive=0,physical=False,seed=7,oversample=4,*,nr="auto",memory=None,position=.35,wear=0.,trajectory=None,hiss=True,steady=False):
    if not 0<=position<=1 or not 0<=wear<=3:raise ValueError("Position 0..1 and wear 0..3")
    if memory is None:
        memory=M.default_memory(key) if physical else 0.
    if not 0<=memory<=.3:raise ValueError("Memory fraction must be 0..0.3")
    if not physical and (nr!="auto" or trajectory is not None):raise ValueError("Use Physical for NR or timing")
    mode=M.nr_mode(key,nr) if physical else 'off'
    if physical and key=='388_dbx':key='388'
    spectral='b215_raw' if physical and key=='b215' else key
    if not 32000<=fs<=192000 or not -30<=drive<=30:raise ValueError('Use 32–192 kHz and ±30 dB drive')
    m=models[key]
    mono=x.ndim==1
    a=np.asarray(x,dtype=float).reshape(len(x),-1)/ref*amp(drive)
    if not np.isfinite(a).all():raise ValueError('Nonfinite audio')
    a=M.codec(a,fs,mode)
    state=np.zeros((a.shape[1],4))
    k,p=fit(key)
    if spectral=='b215_raw':
        k,p=(.271484,1.86933) if mode=='c' else (.23,2.0)
    if key=='388' and mode=='dbx1':
        # Effective tape knee in this compressed level domain. Fit at 0 and +15 VU.
        k,p=.317458,2.31953
    b=tilt(key)
    # First-order matched record/playback shelves via bilinear transform.
    r=fs/48000
    num=np.array([1+r*(1+b)/(1-b),1-r*(1+b)/(1-b)])
    den=np.array([1+r,1-r])
    y=signal.lfilter(num,den,a,axis=0)
    if spectral=='b215':y=b215_eq(y,fs)
    # Work in overlapping chunks to bound temporary oversampling memory.
    for start in range(0,len(y),65536):
        if start==0:out=np.empty_like(y)
        i=max(start-64,0);j=min(start+65536,len(y))
        u=signal.resample_poly(y[i:j+64],oversample,1,axis=0,window=('kaiser',10))
        v=shape(u,k,p,.0037 if key=='j37' else 0)
        if memory:
            # Save the domain state at the start of the next left overlap.
            cut=(65536-64+start-i)*oversample
            v[:cut]=M.magnetic(v[:cut],key,k,memory,state)
            if len(v)>cut:v[cut:]=M.magnetic(v[cut:],key,k,memory,state.copy())
        out[start:j]=signal.resample_poly(v,1,oversample,axis=0,window=('kaiser',10))[start-i:j-i]
    y=signal.lfilter(den,num,out,axis=0)
    if spectral=='b215':y=b215_eq(y,fs,True)
    def filt(hot):return signal.oaconvolve(y,impulse(spectral,fs,hot),axes=0)[:len(a)]
    z=filt(False)
    if key in ('b215','b77'):
        rms=np.sqrt(np.maximum(ndimage.uniform_filter1d(2*a*a,max(1,fs//10),axis=0,origin=(fs//10-1)//2,mode='constant'),0))
        w=np.clip((db(rms)+20)/(20 if key=='b215' else 28),0,1)
        z+=(filt(True)-z)*w
    if physical and key=='b215':z=-z  # Tape output polarity observed by Audio
    if physical:
        rng=np.random.default_rng(seed)
        if not steady:z=M.transport(z,m,fs,key,seed,position,wear,trajectory)
        leak=amp(-m['sep'])
        mix=z.copy()
        mix[1:,:-1]+=leak*z[:-1,1:]
        mix[1:,1:]+=leak*z[:-1,:-1]
        raw_noise={'b215':52,'244':54}.get(key,m['snr'])
        if hiss:
            noise=rng.normal(size=z.shape)
            mix+=noise*amp(-raw_noise)/np.sqrt(2)
        z=M.codec(mix,fs,mode,decode=True)
    return (z[:,0] if mono else z)*ref/amp(drive)
def loadwav(file):
    fs,x=wavfile.read(file)
    if x.dtype.kind=='u':x=(x.astype(float)-128)/128
    if x.dtype.kind=='i':x=x.astype(float)/2**(8*x.dtype.itemsize-1)
    return fs,x
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('machine',choices=models)
    parser.add_argument('src',type=Path)
    parser.add_argument('dst',type=Path)
    parser.add_argument('--drive',type=float,default=0)
    parser.add_argument('--physical',action='store_true')
    parser.add_argument('--seed',type=int,default=7)
    parser.add_argument('--nr',choices=['auto','off','dbx','b','c'],default='auto')
    parser.add_argument('--memory',type=float)
    parser.add_argument('--position',type=float,default=.35)
    parser.add_argument('--wear',type=float,default=0.)
    parser.add_argument('--steady',action='store_true')
    parser.add_argument('--no-hiss',action='store_true')
    parser.add_argument('--timing',type=Path)
    a=parser.parse_args()
    fs,x=loadwav(a.src)
    out=process(x,fs,a.machine,a.drive,a.physical,a.seed,nr=a.nr,memory=a.memory,
                position=a.position,wear=a.wear,hiss=not a.no_hiss,steady=a.steady,
                trajectory=np.loadtxt(a.timing,delimiter=',').T if a.timing else None)
    with a.dst.open('xb') as file:wavfile.write(file,fs,out.astype('float32'))
    print('Peak %.2f dBFS'%db(np.max(abs(out))))
