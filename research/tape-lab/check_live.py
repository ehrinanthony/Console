"""Validate and summarize REAPER level logs from two test runs."""
import sys,math,json
from pathlib import Path
root=Path(__file__).resolve().parent
def load(path):
    lines=Path(path).read_text(encoding='utf-8-sig').splitlines()
    assert 'flags restored' in lines and 'done' in lines
    return {w[0]:w[1:] for l in lines if (w:=l.split())}
def db(v):return 20*math.log10(v)
a,b=map(load,sys.argv[1:3])
assert a['rate']==b['rate']
results={'sampleRate':int(float(a['rate'][0])),'routing':{},'machines':{}}
for k in ['On','Off','Low','High','Reverse','Empty','Pair','OnlyLeft','Bypass']:
    row=a[k]
    pdc=int(row[0])
    v=list(map(float,row[1:13]))
    assert all(math.isfinite(x) for x in v)
    assert v[2]>.01 and max(v[6:])<1e-10,k
    if k in ('Empty','Off','Bypass'):assert max(v[:2]+v[4:])<1e-10
    elif k=='OnlyLeft':assert v[0]>1e-6 and v[4]<1e-10
    else:assert abs(v[0]-v[4])<1e-7 and v[0]>1e-6
    results['routing'][k]={'pdc':pdc,'rms':v}
v=results['routing']['On']['rms']
assert abs(db(v[0]/v[2])+46)<.1
for i,p in enumerate(json.loads((root/'live_fit.json').read_bytes())):
    sep,h3,out,_=map(float,b['raw'+str(i)])
    nominal=list(map(float,b['nom'+str(i)]))
    goal=[46,60,60,45,50,50,55,40,59,45,55,36,50,55,55,40,40,50][i]
    assert abs(sep+goal)<.1 and 0<h3<5 and abs(out)<2
    results['machines'][p['key']]={'raw_dB':sep,'test_Hz':500 if i in (4,12) else 1000,
        'auto_dB':nominal[0],'auto_H3_pct':nominal[1],'auto_Hz':315 if i in (7,15,16) else 400 if i==8 else 1000}
assert abs(float(b['nom13'][0])+75)<.25
results['extra']={k:list(map(float,row[:3])) for k,row in b.items() if k.startswith(('hot','b77','b215'))}
for k,target in [('b215hot',-3),('b77hot',-1)]:
    change=float(b[k+'16000'][2])-float(b[k+'1000'][2])
    assert abs(change-target)<.1
    print(k,change)
(root/'live-results.json').write_text(json.dumps(results,indent=2))
print('PASS: 18 setups, 9 routing tests, dbx and upper band checks')
