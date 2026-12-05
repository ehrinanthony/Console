from circuit_reference import np
from scipy.io import wavfile
from scipy.signal import freqz
from pathlib import Path
import csv,json
root=Path(__file__).resolve().parent.parent
out=root/'ReaEQ Prototype'

def response_file(path,freq):
    sr,a=wavfile.read(path);y=a[:,0].astype(float)/np.float32(.01)
    n=1<<int(np.ceil(np.log2(max(len(y),262144))))
    h=np.fft.rfft(y,n);axis=np.fft.rfftfreq(n,1/sr)
    return np.interp(freq,axis,20*np.log10(np.maximum(abs(h),1e-15)))

def coefficients(typ,freq,gain,bw,sr):
    w=2*np.pi*freq/sr;sn=np.sin(w);cs=np.cos(w);A=10**(gain/40)
    alpha=sn*np.sinh(np.log(2)/2*bw*min(w/sn,np.pi/2))
    if typ==8:
        b=[1+alpha*A,-2*cs,1-alpha*A];a=[1+alpha/A,-2*cs,1-alpha/A]
    elif typ in (0,1):
        alpha=sn/np.sqrt(2) # native shelves, bandwidth fixed at 1 octave
        k=2*np.sqrt(A)*alpha
        if typ==0:
            b=[A*((A+1)-(A-1)*cs+k),2*A*((A-1)-(A+1)*cs),A*((A+1)-(A-1)*cs-k)]
            a=[(A+1)+(A-1)*cs+k,-2*((A-1)+(A+1)*cs),(A+1)+(A-1)*cs-k]
        else:
            b=[A*((A+1)+(A-1)*cs+k),-2*A*((A-1)+(A+1)*cs),A*((A+1)+(A-1)*cs-k)]
            a=[(A+1)-(A-1)*cs+k,2*((A-1)-(A+1)*cs),(A+1)-(A-1)*cs-k]
    else:raise ValueError(typ)
    return np.asarray(b)/a[0],np.asarray(a)/a[0]

def band_db(typ,freq,gain,bw,sr,grid):
    b,a=coefficients(typ,freq,gain,bw,sr)
    z=np.exp(-2j*np.pi*grid/sr)
    h=(b[0]+b[1]*z+b[2]*z*z)/(a[0]+a[1]*z+a[2]*z*z)
    return 20*np.log10(np.maximum(abs(h),1e-15))

if __name__=='__main__':
    rows=list(csv.DictReader((out/'characterization.tsv').open(),delimiter='\t'))
    for r in rows:
        if r['kind']!='cal':continue
        typ,f=map(int,r['key'].split(','));sr,a=wavfile.read(r['file']);y=a[:,0].astype(float)/np.float32(.01)
        first=np.flatnonzero(abs(y)>1e-10)[0];y=y[first:first+512]
        a1,a2=np.linalg.lstsq(np.column_stack((-y[2:-1],-y[1:-2])),y[3:],rcond=None)[0]
        b=np.array([y[0],y[1]+a1*y[0],y[2]+a1*y[1]+a2*y[0]])
        A=10**(12/40);w=2*np.pi*f/sr
        alpha=(1-a2)/(1+a2)*A
        print(typ,f,'b',b,'a',a1,a2,'alpha/sin',alpha/np.sin(w),'standard',np.sinh(np.log(2)/2),'warped',np.sinh(np.log(2)/2*w/np.sin(w)))
