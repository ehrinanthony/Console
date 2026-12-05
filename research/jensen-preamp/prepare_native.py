"""Stage only isolated native test assets, never the installed user Effects."""
from model import HERE,np
from scipy.io import wavfile
import shutil

def main():
    native=HERE/'native';fx=native/'Effects/Jensen';fx.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(HERE/'reference/4000-Jensen-Input.jsfx',fx/'Reference.jsfx')
    if not (fx/'Optimized.jsfx').exists():
        shutil.copyfile(HERE/'Effects/4000-Jensen-Input.jsfx',fx/'Optimized.jsfx')
    rng=np.random.default_rng(4000)
    wavfile.write(native/'zero.wav',48000,np.zeros((48000,2),dtype='float32'))
    t=np.arange(48000*12)/48000
    x=.15*np.sin(2*np.pi*41*t)+.03*np.sin(2*np.pi*997*t)
    x[(t<.25)|((t>1.5)&(t<10))|(t>11.5)]=0
    wavfile.write(native/'wake-48000.wav',48000,np.column_stack((x,x*.73)).astype('float32'))
    for sr in [44100,48000,96000,192000]:
        t=np.arange(sr*3)/sr
        l=sum(.025*np.sin(2*np.pi*f*t+f*.0123) for f in [27,109,271,601,1301,2707,5303,11003,17011])
        r=.18*np.sin(2*np.pi*43*t)+.03*rng.normal(size=len(t))
        l[:sr//4]=0;r[:sr//4]=0
        l[2*sr:]=0;r[2*sr:]=0
        l[sr:sr+sr//4]+=.6*np.exp(-np.arange(sr//4)/sr*50)*np.sin(2*np.pi*70*np.arange(sr//4)/sr)
        if not (native/f'input-{sr}.wav').exists():
            wavfile.write(native/f'input-{sr}.wav',sr,np.column_stack((l,r)).astype('float32'))
    print('Prepared isolated sources and four stereo test files. No installed effects changed.')

if __name__=='__main__':main()
