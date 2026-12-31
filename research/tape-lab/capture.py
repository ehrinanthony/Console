"""Generate a stepped-tone capture reel or compare its return with an offline model."""
import tape as T
from scipy import signal
import numpy as np
import argparse,csv
from pathlib import Path
fs=48000
steps=[(f,-20) for f in (25,35,50,80,100,140,250,400,1000,2000,4000,6000,8000,10000,12500,15000,18000,20000)]+[(f,d) for f in (315,400,1000,6000) for d in (-10,-8,-4,0,3,4,6,9,12)]
t=np.arange(fs)/fs
tag=.06*signal.chirp(t[:12000],550,.25,3400)*np.hanning(12000)
def source():
    x=np.zeros((len(steps)+5)*fs)
    x[fs:fs+len(tag)]=tag
    x[-2*fs:-2*fs+len(tag)]=tag
    for i,(f,d) in enumerate(steps):
        x[(i+2)*fs:(i+3)*fs]=T.ref*T.amp(d)*np.sin(2*np.pi*f*t)*signal.windows.tukey(fs,.14)
    return x
def locate(y):
    c=abs(signal.correlate(y,tag,mode='valid',method='fft'))
    i=np.argmax(c[:len(y)//4]);j=np.argmax(c[3*len(y)//4:])+3*len(y)//4
    scale=(j-i)/((len(steps)+2)*fs)
    if abs(scale-1)>.025 or min(c[i],c[j])<.03*np.dot(tag,tag):
        raise ValueError('Sync failed. Check tag levels, speed and leading silence.')
    return i,scale
def spectrum(x,hz):
    window=signal.windows.blackmanharris(len(x))
    spec=abs(np.fft.rfft(window*x,fs*2))*2/sum(window)
    width=max(1,hz*.006)
    def peak(f,n):
        i=max(1,int((f-width*n)*2));j=int((f+width*n)*2)+1
        k=np.argmax(spec[i:j])+i
        return k/2,float(spec[k])
    f,a=peak(hz,1)
    return [f,T.db(a/T.ref),*[100*peak(n*f,n)[1]/max(a,1e-12) if n*f+width*n<fs/2 else None for n in (2,3)]]
def measure(y):
    offset,speed=locate(y)
    rv=[]
    for i,(hz,d) in enumerate(steps):
        j=offset+round((i+1.2)*fs*speed)
        f,level,h2,h3=spectrum(y[j:j+int(fs*.6)],hz/speed)
        rv.append([hz,d,f,level-d,h2,h3])
    return rv
def compare(y,key,file):
    predicted=measure(T.process(source(),fs,key))
    actual=measure(y)
    idx=steps.index((1000,-20))
    delta=actual[idx][3]-predicted[idx][3]
    with file.open('x',newline='') as out:
        w=csv.writer(out)
        w.writerow(['Hz','dB_ref','observed_Hz','capture_gain_dB','capture_H2_pct','capture_H3_pct','model_gain_dB','model_H2_pct','model_H3_pct','aligned_gain_difference_dB'])
        for a,b in zip(actual,predicted):w.writerow(a+b[3:]+[a[3]-b[3]-delta])
if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('output',type=Path)
    cli.add_argument('--recording',type=Path)
    cli.add_argument('--machine',choices=T.models)
    args=cli.parse_args()
    if args.recording:
        if not args.machine:cli.error('Choose --machine')
        sr,y=T.loadwav(args.recording)
        if y.ndim==2:y=y[:,0]
        if sr!=fs:y=signal.resample_poly(y,fs,sr)
        compare(y,args.machine,args.output)
    else:
        with args.output.open('xb') as out:T.wavfile.write(out,fs,source().astype('float32'))
