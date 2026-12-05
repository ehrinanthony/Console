from model import HERE,np
from scipy.io import wavfile
import csv,json,sys

def read(path):
    sr,y=wavfile.read(path)
    if np.issubdtype(y.dtype,np.integer):y=y.astype(float)/(2**(y.dtype.itemsize*8-1))
    return sr,np.asarray(y,dtype=float)

def main():
    tag=sys.argv[1] if len(sys.argv)>1 else 'native'
    rows=list(csv.DictReader((HERE/f'results/{tag}-renders.tsv').open(),delimiter='\t'))
    pairs={};result=[]
    for row in rows:
        key=tuple(row[k] for k in ['rate','quality','drive'])
        pairs.setdefault(key,{})[row['variant']]=row
    for key,variants in pairs.items():
        base='Reference' if 'Reference' in variants else 'Dot'
        candidates=[v for v in variants if v!=base]
        if base not in variants or not candidates:continue
        candidate=candidates[0]
        a,b=variants[base],variants[candidate]
        sr,x=read(a['file']);sr2,y=read(b['file']);assert sr==sr2,(key,sr,sr2)
        lengths=[len(x),len(y)];common=min(lengths)
        tail_peak=max(float(np.max(abs(z[common:]))) if len(z)>common else 0 for z in [x,y])
        assert tail_peak<1e-5,(key,'Non-silent unmatched render tail',tail_peak)
        x=x[:common];y=y[:common]
        assert np.isfinite(x).all() and np.isfinite(y).all()
        assert np.max(abs(y))>.001,'Silent or missing DSP output'
        d=y-x
        result.append(dict(rate=sr,quality=int(key[1]),drive=int(key[2]),samples=len(x),render_lengths=lengths,unmatched_tail_peak=tail_peak,max_error=float(np.max(abs(d))),rms_error_dbfs=float(20*np.log10(np.sqrt(np.mean(d*d))+1e-30)),reference_seconds=float(a['seconds']),optimized_seconds=float(b['seconds'])))
    (HERE/f'results/{tag}-comparison.json').write_text(json.dumps(result,indent=2))
    print('Native paired cases',len(result))
    if result:print(json.dumps(dict(worst_error=max(r['max_error'] for r in result),worst_rms_dbfs=max(r['rms_error_dbfs'] for r in result),median_speedup=float(np.median([r['reference_seconds']/r['optimized_seconds'] for r in result]))),indent=2))

if __name__=='__main__':main()
