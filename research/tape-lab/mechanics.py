"""Experimental offline magnetic, compander and transport stages. All levels relative to nominal sine peak."""
import math
import numpy as np
from scipy import signal,ndimage
try:
    from numba import njit
except ImportError:
    def njit(**options):return lambda f:f

# Guessed effective pinning scale, capstan radius, pinch radius, pack core/full radii,
# tape thickness (all geometry in mm), relative reel, shaft and random components.
geometry={
'a800':(1,6,16,57,132,.050,.45,.8,.30),
'a820':(.94,6,15,57,132,.050,.35,.8,.22),
'atr102':(.93,8,0,57,132,.050,.32,.84,.25),
'j37':(1.25,5,14,57,132,.050,.75,.8,.40),
'mm1200':(1.02,6,16,57,132,.050,.56,.84,.32),
'b77':(1,4.5,13,57,132,.050,.5,.82,.32),
'388':(1.12,3,10,30,87,.035,.65,.88,.47),
'dragon':(.86,1.25,6,11,24,.016,.42,.82,.26),
'b215':(.97,1.25,6,11,24,.016,.45,.83,.29),
'244':(1.16,1.25,6,11,24,.016,.78,.89,.52),
'424':(1.11,1.25,6,11,24,.016,.72,.86,.47),
'd6c':(.91,1,5,11,24,.016,.70,.84,.40)}
def family(key):return key.split('_')[0]
def default_memory(key):
    # Keep the contribution small on machines with low measured nominal THD.
    return {'b77':.002,'a820':.005,'atr102':.007,'a800':.007,
            'dragon':.006,'j37':.019,'mm1200':.009}.get(family(key),.01)
def pinning(key):
    return {'dragon_I':1.21,'dragon_II':1.02}.get(key,geometry[family(key)][0])

@njit(cache=True)
def domains(x,k,width,amount,state):
    # A bank of play operators in bounded magnetization coordinates.
    # Each pinned component moves only when its threshold is crossed.
    result=np.empty_like(x)
    thresholds=(.025,.075,.18,.35)
    weights=(.35,.32,.22,.11)
    for ch in range(x.shape[1]):
        for n in range(len(x)):
            field=x[n,ch]*k
            change=0.
            for j in range(4):
                r=width*thresholds[j]
                old=state[ch,j]
                new=max(field-r,min(field+r,old))
                state[ch,j]=new
                change+=weights[j]*(new-field)
            result[n,ch]=(field+amount*change)/k
    return result

def magnetic(x,key,k,amount,state):
    return domains(x,k,pinning(key),amount,state)

@njit(cache=True)
def dbx(a,fs,decode,type_i):
    # Feedback compressor and feedforward expander share the encoded RMS history.
    y=np.empty_like(a)
    attack=math.exp(-1/(.004*fs));release=math.exp(-1/(.075*fs))
    hp=math.exp(-2*math.pi*(22 if type_i else 65)/fs);lp=math.exp(-2*math.pi*(18500 if type_i else 9500)/fs)
    for ch in range(a.shape[1]):
        power=.04;bottom=0.;band=0.
        for i in range(len(a)):
            gain=max(.034,min(8.,math.sqrt(2*power)))
            out=a[i,ch]*gain if decode else a[i,ch]/gain
            y[i,ch]=out
            sensed=a[i,ch] if decode else out
            bottom=hp*bottom+(1-hp)*sensed
            band=lp*band+(1-lp)*(sensed-bottom)
            q=attack if band*band>power else release
            power=q*power+(1-q)*band*band
    return y

@njit(cache=True)
def sliding(a,fs,decode,corner,threshold):
    # Variable high-pass side path. The decoder algebraically undoes the
    # instantaneous transfer, then updates its state with the recovered input.
    y=np.empty_like(a)
    attack=math.exp(-1/(.0015*fs));release=math.exp(-1/(.065*fs))
    for ch in range(a.shape[1]):
        env=0.;low=0.
        for i in range(len(a)):
            ratio=env/threshold
            alpha=math.exp(-2*math.pi*min(fs*.42,corner*(1+ratio))/fs)
            boost=2.16227766/(1+ratio*ratio)
            g=alpha*boost
            src=(a[i,ch]+g*low)/(1+g) if decode else a[i,ch]
            high=alpha*(src-low)
            low=src-high
            y[i,ch]=src if decode else src+boost*high
            q=attack if abs(high)>env else release
            env=q*env+(1-q)*abs(high)
    return y

def codec(a,fs,mode,decode=False):
    if mode=='off':return a
    if mode in ('dbx','dbx1'):
        # Matched shelving network. Sidechain band limiting approximates Type II.
        b,d=signal.bilinear([2,2*np.pi*2200],[1,2*np.pi*2200],fs=fs)
        if decode:return signal.lfilter(d,b,dbx(a,fs,True,mode=='dbx1'),axis=0)
        y=signal.lfilter(b,d,a,axis=0)
        return dbx(y,fs,False,mode=='dbx1')
    stages={'b':[(1250,.042)],'c':[(370,.075),(370,.013)]}[mode]
    for f,t in (reversed(stages) if decode else stages):
        a=sliding(a,fs,decode,f,t)
    return a

def nr_mode(key,mode):
    base=family(key)
    if mode=='auto':
        return {'244':'dbx','388_dbx':'dbx1','b215':'c'}.get(key,'off')
    choices=['off']
    if base in ('244','388','424'):choices+=['dbx']
    if base in ('b215','dragon','d6c'):choices+=['b','c']
    if mode not in choices:raise ValueError('Unsupported NR for '+key)
    return "dbx1" if base=="388" and mode=="dbx" else mode

def velocity(key,m,n,fs,seed,position=.35,wear=0.):
    # Low-rate control path, common to every track. Steering excludes DC drift.
    _,cap,roller,core,outer,gauge,reel,shaft,random=geometry[family(key)]
    rng=np.random.default_rng(seed)
    rate=500
    t=np.arange(int(np.ceil(n*rate/fs))+2)/rate
    speed=m['ips']*25.4
    fill=np.clip(position+speed*t*gauge/(np.pi*(outer**2-core**2)),0,1)
    def wheel(radius):
        turns=np.cumsum(speed/(2*np.pi*radius*rate)*np.ones_like(t))
        phase=2*np.pi*(turns+rng.random())
        return np.sin(phase)+(.09+.07*wear)*np.sin(3*phase+.7)
    def pack(frac):return np.sqrt(core**2+(outer**2-core**2)*frac)
    y=reel*(wheel(pack(fill))+wheel(pack(1-fill)))*.707
    y+=shaft*wheel(cap)
    if roller:y+=.47*wheel(roller)
    if family(key) in ('dragon','b215'):y+=.4*wheel(cap*1.016)
    for fc,scale in [(1.3,.7),(12,.6),(75,.23)]:
        q=np.exp(-2*np.pi*fc/rate)
        r=signal.lfilter([np.sqrt(1-q*q)],[1,-q],rng.normal(size=len(t)+1500))[1500:]
        y+=random*scale*(1+wear)*r
    y-=np.mean(y)
    return np.interp(np.arange(n)/fs,t,y)*(.01*m['motion']*(1+wear)/max(np.std(y),1e-10))

def transport(z,m,fs,key,seed,position,wear,trajectory=None):
    if trajectory is None:
        v=velocity(key,m,len(z),fs,seed,position,wear)
        idx=np.arange(len(z))+np.cumsum(v)
    else:
        # Invert input time + measured propagation delay onto the output clock.
        times,lag=trajectory
        if times[-1]<(len(z)-1)/fs:raise ValueError('Timing trace too short')
        actual=times+lag-lag[0]
        if np.any(np.diff(actual)<=0):raise ValueError('Invalid timing trace')
        idx=np.interp(np.arange(len(z))/fs,actual,times,right=-1)*fs
    return np.column_stack([ndimage.map_coordinates(c,[idx],order=3,mode='constant') for c in z.T])

