"""Compare matched local WAVs. Descriptive measurements only, no automatic fitting."""
import argparse,csv,math
from pathlib import Path
import numpy as np
from scipy import signal
import tape as T

def load(file,channel,fs=48000):
    rate,y=T.loadwav(file)
    if y.ndim==1:y=y[:,None]
    if not 1<=channel<=y.shape[1]:raise ValueError('Select an available channel')
    x=y[:,channel-1].astype(float)
    if not np.isfinite(x).all():raise ValueError('Nonfinite audio')
    return signal.resample_poly(x,fs,rate) if rate!=fs else x

def compare(x,y,fs=48000):
    # Normalized, polarity-insensitive local cross correlation tracks bulk drift.
    if min(len(x),len(y))<2*fs:raise ValueError('Need at least two seconds')
    sos=signal.butter(3,[100,4500],fs=fs,btype='bandpass',output='sos')
    a,b=[signal.sosfilt(sos,v) for v in (x,y)]
    n=fs//4
    w=signal.windows.hann(n)
    last=0;locked=False
    bands=1000*2.**np.arange(-5,5)
    f=np.fft.rfftfreq(n,1/fs)
    for i in range(0,min(len(x),len(y)),n):
        if i+n>len(x):break
        ref=a[i:i+n]
        if np.mean(ref*ref)<1.e-10:continue
        margin=int(.025*fs) if locked else 2*fs
        start=max(0,i+last-margin);end=min(i+last+n+margin,len(b))
        if end-start<n:break
        seg=b[start:end]
        energy=np.r_[0.,np.cumsum(seg*seg)]
        norm=np.sqrt(np.maximum(1e-24,(energy[n:]-energy[:-n])*np.dot(ref,ref)))
        score=signal.correlate(seg,ref,'valid',method='fft')/norm
        j=int(np.argmax(abs(score)))
        if abs(score[j])<.35:
            locked=False
            continue
        last=j+start-i
        locked=True
        dry=x[i:i+n];wet=y[i+last:i+last+n]
        levels=abs(np.fft.rfft([dry*w,wet*w],axis=1))**2
        gains=[]
        for c in bands:
            lo,hi=levels[:,(f>=c/np.sqrt(2))&(f<c*np.sqrt(2))].sum(axis=1)
            gains.append(float(T.db(np.sqrt(hi/lo))) if lo>1e-5*levels[0].sum() else '')
        yield [(i+n/2)/fs,last/fs*1000,float(score[j]),float(T.db(np.linalg.norm(wet)/np.linalg.norm(dry))),*gains]

if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('dry',type=Path)
    cli.add_argument('tape',type=Path)
    cli.add_argument('report',type=Path)
    cli.add_argument('--channel',type=int,default=1)
    args=cli.parse_args()
    rows=list(compare(load(args.dry,args.channel),load(args.tape,args.channel)))
    if len(rows)<3:cli.error('Too few matched windows. Check offset, material and channel.')
    with args.report.open('x',newline='') as out:
        w=csv.writer(out)
        w.writerow(['seconds','lag_ms','signed_correlation','gain_dB']+[str(h)+'Hz_dB' for h in 1000*2.**np.arange(-5,5)])
        w.writerows(rows)
    print(len(rows),'matched windows. Median correlation magnitude',np.median([abs(r[2]) for r in rows]))

