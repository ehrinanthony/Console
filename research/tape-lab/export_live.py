import tape as T,mechanics as M
from pathlib import Path
out=T.ROOT.parents[1]/'Package/Effects/Ehrin/Console_Tape.jsfx'
names=[];data=[]
for i,row in enumerate(T.read('live_fit.json')):
    key=row['key'];m=T.models[key]
    model=m['name'].split(' ',1)[-1].replace('MKIII','MkIII')
    suffix={'388':' 8 Trk','388_dbx':' dbx','dragon':' ZX Metal','dragon_I':' EX-II','dragon_II':' SX'}
    names.append(f"{model} {m['ips']} IPS"+suffix.get(key,''))
    base=M.family(key)
    nr={'388_dbx':2,'244':2,'b215':4}.get(key,0)
    _,cap,roller,core,outer,gauge,*_=M.geometry[base]
    k,p=T.fit(key)
    if key=='388_dbx':k,p=T.fit('388')
    # Live record EQ changes harmonic ratios. Trim against the calibration tones.
    k*=dict(a800=1.096,a820=1.009,j37=1.027,mm1200=1.094,
            b77=1.008,b77_7=1.023,dragon=1.068,dragon_I=1.077,
            dragon_II=1.07,d6c=1.098).get(key,1.105 if base in ('388','424') else 1)
    vals=dict(k0=k,p0=p,even=.0037 if key=='j37' else 0,tilt=T.tilt(key)/(1-T.tilt(key)),amount=M.default_memory(key),width=M.pinning(key),tapevel=m['ips']*25.4,capstan=cap,roller=roller,core=core,outer=outer,thickness=gauge,sep=55 if base=='388' else m['sep'],snr={'388_dbx':56,'244':54,'b215':52}.get(key,m['snr']),native=nr,dbx_ok=int(base in ['388','424','244']),dolby_ok=int(base in ['dragon','b215','d6c']))
    models=T.read('circuits.json')
    constants=models[key] if key in models else models[base]
    vals.update(zip(('hfus','lfus','shelfdB','recdB','repdB','fringe','fringegain','hfbleed','sepHz','slots'),constants))
    a=row['curve']
    if key=='b215':a=[8.4,25500]+[100,.7071,0]*6
    code=f'id=={i} ? (\n  '+''.join(f'{n}={v:.9g};' for n,v in vals.items())
    code+=f'\n  section(0,{a[0]},.70710678,0,-1);section(1,{a[1]},.88,0,1);'
    for j in range(6):
        c,q,g=a[2+3*j:5+3*j]
        code+=f'\n  section({j+2},{c},{q},{g:.7f},0);'
    data.append(code+'\n );')
# The portable circuit in live.jsfx.in shares four operating presets.
assert len(names)==18
names.extend('The Mic '+v for v in ('Normal','Chrome','Concert Master','Concert Copy'))
out.write_text((T.ROOT/'live.jsfx.in').read_text().replace('CONFIGS',','.join(names)).replace('MODELDATA','\n '.join(data)),encoding='utf-8')
