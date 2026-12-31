"""Read timing metadata only from Mikkonen et al. Zenodo 8085482 v1.1.0.
No deserialization of object arrays. No archive extraction or audio download.
"""
from pathlib import Path
import argparse,zlib,json,urllib.request
import numpy as np
from scipy import signal
URL='https://zenodo.org/api/records/8085482/files/neural-tape-audio_AKAI.tar/content'
def read_peaks():
    with urllib.request.urlopen(urllib.request.Request(URL,headers={'Range':'bytes=0-524287'}),timeout=25) as f:
        if f.status!=206 or not f.headers.get('Content-Range','').startswith('bytes 0-524287/'):
            raise ValueError('Expected a partial response')
        raw=zlib.decompressobj(31).decompress(f.read(524288),1441900)
    if b'MiniPulse100_AKAI_IPS[7.5]_MAXELL/Test/trajectory_3_.npy' not in raw[1024:1200]:
        raise ValueError('Unexpected archive layout')
    def arr(label):
        start=raw.index(label)
        i=raw.index(bytes.fromhex('42 00 fc 0a 00'),start,start+160)+5
        return np.frombuffer(raw,dtype='<i8',offset=i,count=89984)
    a,b=arr(b'input_peaks'),arr(b'output_peaks')
    if not np.all(np.diff(a)==441) or np.max(abs(np.diff(b)-441))>10:
        raise ValueError('Pulse timing outside expected range')
    return (a-a[0])/44100,(b-a)/44100
def metrics(lag):
    v=signal.savgol_filter(lag,9,3,deriv=1,delta=.01)
    f,p=signal.welch(v,100,nperseg=4096)
    peaks=signal.find_peaks(p,distance=5)[0]
    ranks=peaks[np.argsort(p[peaks])[::-1][:5]]
    return {'rms_percent':float(np.std(v)*100),'peaks_Hz':f[ranks].tolist()}
if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--save',type=Path,help='New CSV of time and delay in seconds')
    args=cli.parse_args()
    t,lag=read_peaks()
    if args.save:
        with args.save.open('x') as f:np.savetxt(f,np.c_[t,lag],delimiter=',')
    print(json.dumps({'pairs':len(t),'thirds':[metrics(a) for a in np.array_split(lag,3)]},indent=2))

