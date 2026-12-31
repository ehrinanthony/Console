"""Build offline self-contained listening and research page."""
import tape as T
import numpy as np,io,base64,json
from scipy import signal
from scipy.io import wavfile
fs=48000
def probe():
    # Nonmusical diagnostic sequence, no external samples.
    rng=np.random.default_rng(88)
    x=np.zeros(fs*6)
    t=np.arange(fs)/fs
    noise=rng.standard_normal(fs)
    for start,hz in [(0,35),(1,80)]:
        x[fs*start:fs*(start+1)]=np.sin(2*np.pi*hz*t)*signal.windows.tukey(fs,.22)*.42
    x[2*fs:3*fs]=np.sin(2*np.pi*(68*t+8*(1-np.exp(-25*t))))*np.exp(-6*t)*.75
    x[3*fs:4*fs]=noise*np.exp(-10*t)*.19
    x[4*fs:5*fs]=.24*(np.sin(2*np.pi*311*t)+np.sin(2*np.pi*370*t))*signal.windows.tukey(fs,.28)
    x[5*fs:]=signal.sosfilt(signal.butter(2,8000,fs=fs,output='sos'),noise)*.15*signal.windows.tukey(fs,.3)
    return x
def encode(y):
    y=y*(.085/np.sqrt(np.mean(y*y)))
    assert np.max(np.abs(y))<1
    b=io.BytesIO()
    wavfile.write(b,fs,np.round(y*32767).astype(np.int16))
    return base64.b64encode(b.getvalue()).decode()
def build():
    x=probe()
    v=T.read('verification.json')
    links=T.read('sources.json')
    audio={'dry':encode(x)}
    data=[]
    for p in T.base:
        for key,m in T.models.items():
            if m['name']!=p['name']:continue
            y=T.process(x,fs,key)
            audio[key]=encode(y)
            audio[key+'_physical']=encode(T.process(x,fs,key,physical=True))
            freq=np.geomspace(20,20000,350)
            data.append(dict(**m,stats=v[key],sources=links[T.base.index(p)],curve=np.round(T.response(key,freq),3).tolist()))
    html=(T.ROOT/'template.html').read_text(encoding='utf-8-sig')
    (T.ROOT/'Tape Lab.html').write_text(html.replace('@@DATA@@',json.dumps(data)).replace('@@AUDIO@@',json.dumps(audio)).replace('@@GENERAL@@',json.dumps(links[-1])),encoding='utf-8')
if __name__=='__main__':build()
