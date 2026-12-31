"""Regenerate numerical report from renders, including unfitted points."""
import tape as T
import numpy as np
from scipy.io import wavfile
from io import BytesIO
import json
def meter(key,hz,level,fs=48000):
    n=fs
    x=T.ref*T.amp(level)*np.sin(np.arange(n*2)*2*np.pi*hz/fs)
    y=T.process(x,fs,key)
    buf=BytesIO()
    wavfile.write(buf,fs,y.astype('float32'))
    buf.seek(0)
    z=wavfile.read(buf)[1][-n:]
    fft=abs(np.fft.rfft(z.astype(float)))*2/n/T.ref
    h=fft[hz::hz][:9]
    return dict(gain=float(T.db(h[0])-level),H2=float(100*h[1]/h[0]) if len(h)>1 else None,H3=float(100*h[2]/h[0]) if len(h)>2 else None,THD=float(100*np.linalg.norm(h[1:])/h[0]))
def fixed(key,hz,level):
    drive=level
    for i in range(5):
        row=meter(key,hz,drive)
        drive=level-row['gain']
    return row
def run():
    rng=np.random.default_rng(13)
    result={}
    for key,p in T.models.items():
        for fs in (44100,48000,96000):
            x=rng.normal(size=(fs//3,2))*.25
            x[:,1]=0
            clean=T.process(x,fs,key)
            a=T.process(x,fs,key,9,True)
            b=T.process(x,fs,key,9,True)
            assert np.isfinite(a).all() and np.isfinite(clean).all() and a.shape==x.shape
            assert np.array_equal(a,b) and not clean[:,1].any() and np.any(a[:,1])
            assert not T.process(x[:,1],fs,key).any()
        mode=fixed if key in ('b77','b77_7','b215') else meter
        pt=mode(key,p['hz'],p['level'])
        metric='H3' if key.startswith(('dragon','b77','b215','atr102','mm1200')) else 'THD'
        data=dict(target=p['pct'],metric=metric,actual=pt[metric],knee=list(T.fit(key)))
        print(key,metric,round(pt[metric],4),p['pct'],flush=True)
        assert abs(pt[metric]/p['pct']-1)<.08
        for level in (-20,0,6,12):
            data[str(level)]=meter(key,1000,level)
        if key in T.traces:
            f,d=np.array(T.traces[key][1::2]).T
            # Stimulus below the compression knee
            x=np.zeros(96000);x[0]=.00001
            # Oversampling filter boundary at frame zero is avoided by delaying the pulse.
            x=np.roll(x,1000)
            gain=T.db(np.fft.rfft(T.process(x,96000,key))/.00001)
            err=np.interp(f,np.arange(len(gain)),gain)-d
            data['trace_rms']=float(np.sqrt(np.mean(err**2)))
            data['trace_max']=float(np.max(abs(err)))
            data['trace_points']=len(f)
            print('trace',data['trace_rms'],data['trace_max'])
            assert data['trace_rms']<.1
        result[key]=data
    result['checks']={
     'j37_spectrum':meter('j37',1000,2.5),
     'b215_table_IV':{f:fixed('b215',f,-10)['H3'] for f in [50,100,400,1000,2000,4000,6000]},
     'b215_400_output':{l:fixed('b215',400,l)['H3'] for l in [-10,-8,-4,0,4,4.2]},
     'b77_333_MOL':fixed('b77',333,12.7)['H3'],
     'b77_16k':meter('b77',16000,8,96000)['gain']-meter('b77',1000,8,96000)['gain'],
     'dragon_315':{k:meter(k,315,0)['H3'] for k in ('dragon','dragon_I','dragon_II')},
     '388_dbx_15':meter('388_dbx',1000,15)['THD'],
     'dragon_400_nominal':meter('dragon',400,0)['THD'],
     'b215_edges':[[level,f,meter('b215',f,level,96000)['gain']-meter('b215',400,level,96000)['gain']] for level,f in [(-20,24500),(0,22),(0,22700)]],
     'mm1200_35Hz':[meter(k,35,-30)['gain'] for k in ('mm1200','mm1200_30')]}
    c=result['checks']
    assert abs(c['b77_333_MOL']-3)<.02 and abs(c['b77_16k']+1)<.08
    assert abs(c['b215_table_IV'][100]-.17)<.02
    assert abs(c['388_dbx_15']-3)<.05 and c['dragon_400_nominal']<.8
    assert all(abs(e[2]+3)<.12 for e in c['b215_edges'])
    print(c)
    (T.ROOT/'verification.json').write_text(json.dumps(result,indent=2))
if __name__=='__main__':run()
