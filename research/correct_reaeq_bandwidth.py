from fit_reaeq_prototype import *
fits=json.loads((out/'fits.json').read_text())
for f in fits:
 if f.get('native_bandwidth_corrected'):continue
 for b in f['bands']:
  if b['type']==8:
   w=2*np.pi*b['frequency']/f['sample_rate'];warp=w/np.sin(w)
   b['bandwidth']*=warp/min(warp,np.pi/2)
 f['native_bandwidth_corrected']=True;f['chunk']=encode(f['bands'],f['global_gain_db'])
(out/'fits.json').write_text(json.dumps(fits,indent=2))
(out/'fits.lua').write_text('return {\n'+''.join('{id='+str(v['id'])+',name='+json.dumps(v['name'])+',sr='+str(v['sample_rate'])+',chunk='+json.dumps(v['chunk'])+'},\n' for v in fits)+'}\n')
print('Largest Native Bandwidth:',max(b['bandwidth'] for f in fits for b in f['bands']))
