from fit_reaeq_prototype import *
fits=json.loads((out/'fits.json').read_text())
rows=list(csv.DictReader((out/'characterization.tsv').open(),delimiter='\t'))
grid=np.geomspace(20,20000,700)
for fit in fits:
    if fit['stages'][-1]['max_db']<.02:continue
    seed=next(x for x in fits if x['id']==fit['id'] and x['sample_rate']==48000)
    types=[b['type'] for b in seed['bands']];p=[seed['global_gain_db']];lo=[-18];hi=[18]
    sr=fit['sample_rate']
    for b in seed['bands']:
        p += [np.log(min(b['frequency'],sr*.479)),b['gain_db']];lo += [np.log(10),-24];hi += [np.log(sr*.48),24]
        if b['type']==8:p += [np.log(b['bandwidth'])];lo += [np.log(.08)];hi += [np.log(4)]
    r=next(r for r in rows if r['kind']=='reference' and int(r['key'])==fit['id'] and int(r['rate'])==sr)
    target=response_file(r['file'],grid)
    result=least_squares(lambda v:predict(v,types,sr,grid)-target,p,bounds=(lo,hi),max_nfev=1000,ftol=1e-10,xtol=1e-10,gtol=1e-10)
    residual=predict(result.x,types,sr,grid)-target
    score=dict(bands=8,rms_db=float(np.sqrt(np.mean(residual**2))),max_db=float(abs(residual).max()))
    print(fit['name'],sr,score,flush=True)
    if score['rms_db']<fit['stages'][-1]['rms_db']:
        bands,gain=unpack(result.x,types);fit.update(bands=bands,global_gain_db=gain,chunk=encode(bands,gain));fit['stages'].append(score)
(out/'fits.json').write_text(json.dumps(fits,indent=2))
(out/'fits.lua').write_text('return {\n'+''.join('{id='+str(v['id'])+',name='+json.dumps(v['name'])+',sr='+str(v['sample_rate'])+',chunk='+json.dumps(v['chunk'])+'},\n' for v in fits)+'}\n')
