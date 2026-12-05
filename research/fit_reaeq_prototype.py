from reaeq_model import *
from scipy.optimize import least_squares
import base64,struct,time

def encode(bands,global_db=0):
    tail=bytearray((out/'chunk-tail.bin').read_bytes())
    struct.pack_into('<d',tail,8,10**(global_db/20))
    chunk=struct.pack('<II',33,len(bands))
    for b in bands:chunk+=struct.pack('<IIdddB',b['type'],1,b['frequency'],10**(b['gain_db']/20),b['bandwidth'],1)
    return base64.b64encode(chunk+tail).decode()

def unpack(p,types):
    bands=[];i=1
    for typ in types:
        f,g=p[i:i+2];i+=2
        bw=np.exp(p[i]) if typ==8 else 1
        i+=int(typ==8)
        bands.append(dict(type=typ,frequency=float(np.exp(f)),gain_db=float(g),bandwidth=float(bw)))
    return bands,float(p[0])

def predict(p,types,sr,grid):
    bands,gain=unpack(p,types)
    y=np.full(len(grid),gain)
    for b in bands:y+=band_db(b['type'],b['frequency'],b['gain_db'],b['bandwidth'],sr,grid)
    return y

def fit_case(c,sr,target,grid):
    s=c['settings'];types=[8 if s[13] else 0,8,8,8 if s[14] else 1]
    p=[0.];lo=[-18.];hi=[18.]
    for typ,idx in zip(types,(0,3,6,9)):
        p += [np.log(s[idx]),s[idx+1]*15]
        lo += [np.log(10),-24];hi += [np.log(min(22000,sr*.48)),24]
        if typ==8:p += [np.log(.8)];lo += [np.log(.08)];hi += [np.log(4)]
    stages=[]
    for n in range(4,9):
        result=least_squares(lambda v:predict(v,types,sr,grid)-target,p,bounds=(lo,hi),max_nfev=450,ftol=1e-8,xtol=1e-8,gtol=1e-8)
        p=result.x;residual=target-predict(p,types,sr,grid)
        stages.append(dict(bands=n,rms_db=float(np.sqrt(np.mean(residual**2))),max_db=float(abs(residual).max())))
        if n==8:break
        j=np.argmax(abs(residual));freq=np.clip(grid[j],15,min(21000,sr*.47))
        types.append(8);p=list(p)+[np.log(freq),float(np.clip(residual[j],-18,18)),np.log(.7)]
        lo += [np.log(10),-24,np.log(.08)];hi += [np.log(min(22000,sr*.48)),24,np.log(4)]
    bands,gain=unpack(p,types)
    return dict(id=c['id'],name=c['name'],sample_rate=sr,bands=bands,global_gain_db=gain,stages=stages,chunk=encode(bands,gain))

if __name__=='__main__':
    rows=list(csv.DictReader((out/'characterization.tsv').open(),delimiter='\t'))
    grid=np.geomspace(20,20000,500)
    calibration=[]
    for r in rows:
        if r['kind']!='cal':continue
        typ,f=map(int,r['key'].split(','))
        if typ not in (0,1,8):continue
        measured=response_file(r['file'],grid);modeled=band_db(typ,f,12,1,48000,grid)
        error=float(abs(measured-modeled).max());assert error<.002,(typ,f,error)
        calibration.append(dict(type=typ,frequency=f,max_db_error=error))
    (out/'native-model-validation.json').write_text(json.dumps(calibration,indent=2))
    cases=json.loads((out/'cases.json').read_text());fitted=[];start=time.perf_counter()
    for sr in (48000,44100):
        for c in cases:
            r=next(r for r in rows if r['kind']=='reference' and int(r['key'])==c['id'] and int(r['rate'])==sr)
            target=response_file(r['file'],grid)
            fit=fit_case(c,sr,target,grid);fitted.append(fit)
            (out/'fits.json').write_text(json.dumps(fitted,indent=2))
            lua='return {\n'+''.join('{id='+str(v['id'])+',name='+json.dumps(v['name'])+',sr='+str(v['sample_rate'])+',chunk='+json.dumps(v['chunk'])+'},\n' for v in fitted)+'}\n'
            (out/'fits.lua').write_text(lua)
            print(sr,c['name'],fit['stages'][-1],flush=True)
    print('Fitted',len(fitted),'cases in',time.perf_counter()-start,'seconds')
