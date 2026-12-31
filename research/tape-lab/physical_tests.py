"""Offline physical-path regression plus optional measured timing replay."""
import json,sys
import numpy as np
from scipy import signal
import tape as T
import mechanics as M
from timing import metrics

def rms(x):return np.sqrt(np.mean(x*x))
def report(path=None):
    fs=48000
    t=np.arange(fs*2)/fs
    rng=np.random.default_rng(6)
    noise=rng.normal(size=(len(t),1))*.001
    x=np.sin(2*np.pi*1000*t[:,None])
    report={'codec':{},'transport':{},'memory':{},'signal':{}}
    for mode in ['dbx1','dbx','b','c']:
        stereo=np.c_[x[:,0],noise[:,0]]*np.linspace(.0001,1,len(x))[:,None]
        rt=M.codec(M.codec(stereo,fs,mode),fs,mode,True)
        residual=float(np.max(abs(stereo-rt)))
        assert residual<1e-10
        def level(g):
            return float(T.db(rms(M.codec(x*T.amp(g),fs,mode)[fs:])))
        ratio=40/(level(-10)-level(-50))
        if mode.startswith('dbx'):assert abs(ratio-2)<.02
        quiet=M.codec(noise,fs,mode,True)[fs:]
        reduction=float(T.db(rms(noise[fs:])/rms(quiet)))
        assert reduction>0
        report['codec'][mode]=dict(roundtrip_peak=residual,ratio=ratio,quiet_noise_reduction_dB=reduction)
    a=np.linspace(0,1,500)
    loop=np.r_[a,a[::-1],-a,-a[::-1]][:,None]
    for key,m in T.models.items():
        def memory(u,s):return M.magnetic(u,key,1.,M.default_memory(key),s)
        state=np.zeros((1,4))
        l=memory(loop,state)
        assert l[999]>0 and l[-1]<0
        state*=0
        assert np.array_equal(l,np.vstack([memory(loop[:873],state),memory(loop[873:],state)]))
        report['memory'][key]=dict(remanent_fraction=float(l[999,0]),area=float(abs(np.trapezoid(l[:,0],loop[:,0]))))
        s=M.velocity(key,m,len(t),fs,7)
        assert np.all(1+s>0)
        test=np.sin(2*np.pi*3150*t)
        out=M.transport(np.c_[test,test],m,fs,key,7,.35,0)
        assert np.array_equal(out[:,0],out[:,1])
        r=np.unwrap(np.angle(signal.hilbert(out[:,0])))
        observed=np.diff(r)*fs/(2*np.pi*3150)-1
        corr=np.corrcoef(observed[4000:-4000],s[4001:-4000])[0,1]
        assert corr>.98,(key,corr)
        report['transport'][key]=dict(percent_std=float(np.std(s)*100),carrier_correlation=float(corr))
        # Test actual chain including codec and motion after a silent leader.
        probe=T.ref*x[:,0].copy()
        probe[:fs//2]=0
        probe[-fs//2:]=0
        wet=T.process(probe,fs,key,physical=True)
        assert np.isfinite(wet).all() and np.max(abs(wet))<2
        report['signal'][key]=dict(level_dBFS=float(T.db(rms(wet[fs:fs+12000]))),tail_dBFS=float(T.db(rms(wet[-4800:]))))
    def tone(key,f,d):
        y=T.process(T.ref*T.amp(d)*np.sin(2*np.pi*f*t),fs,key,physical=True,steady=True,hiss=False)
        h=abs(np.fft.rfft(y[-fs:]))[f:10*f:f]/(fs*.5*T.ref)
        return [float(T.db(h[0])),float(100*h[2]/h[0]),float(100*np.linalg.norm(h[1:])/h[0])]
    cal={'388_dbx':[tone('388_dbx',1000,d) for d in (0,15)],
         'b77':[tone('b77',1000,0)],
         'b215':[tone('b215',400,d) for d in (-9.86259,.36996,5.08016)]}
    assert abs(cal['b77'][0][2]-.07)<.01
    for row,target in zip(cal['388_dbx'],[.5,3]):assert abs(row[2]-target)<.02
    for row,target in zip(cal['b215'],[.14,1.1,3]):assert abs(row[1]/target-1)<.1
    report['steady_output_dB_H3_THD']=cal
    if path:
        time,lag=np.loadtxt(path,delimiter=',').T
        recorded=time+lag-lag[0]
        # A ramp's value is its input time. Read at the measured output peaks.
        n=30*fs
        y=M.transport(np.arange(n)[:,None]/fs,{},fs,'test',7,.35,0,(time,lag))[:,0]
        take=(time>.1)&(time<29.9)
        err=(np.interp(recorded[take],np.arange(n)/fs,y)-time[take])*fs
        assert np.max(abs(err))<.01
        report['timing']=dict(pairs=len(time),check_points=int(take.sum()),rms_samples=float(rms(err)),max_samples=float(np.max(abs(err))),thirds=[metrics(d) for d in np.array_split(lag,3)])
    result='physical-results.json' if path else 'simulation-results.json'
    (T.ROOT/result).write_text(json.dumps(report,indent=2))
    print(report['codec'],report.get('timing',''),min(v['carrier_correlation'] for v in report['transport'].values()))
if __name__=='__main__':report(sys.argv[1] if len(sys.argv)>1 else None)
