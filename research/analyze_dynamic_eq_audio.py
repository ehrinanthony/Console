from reaeq_model import *
folder=root/'research/dynamic-eq';rows=list(csv.DictReader((folder/'audio.tsv').open(),delimiter='\t'))
results=[]
for r in rows:
 if r['kind']!='Efficient':continue
 old=next(v for v in rows if v['id']==r['id'] and v['rate']==r['rate'] and v['kind']=='Reference')
 sr,a=wavfile.read(old['file']);_,b=wavfile.read(r['file']);N=262144;f=np.fft.rfftfreq(N,1/sr);sel=(f>=20)&(f<=20000)
 assert np.isfinite(b).all()
 A=np.fft.rfft(a[:,0].astype(float),N);B=np.fft.rfft(b[:,0].astype(float),N);ratio=B[sel]/A[sel]
 v=dict(id=int(r['id']),sr=sr,max_db=float(abs(20*np.log10(abs(ratio))).max()),max_phase_degrees=float(abs(np.angle(ratio)).max()*180/np.pi),fast=int(float(r['fast'])),sos_ok=int(float(r['sos_ok'])),taps=int(float(r['taps'])),l1=float(r['coef_l1']))
 results.append(v)
(folder/'audio-analysis.json').write_text(json.dumps(results,indent=2))
print('Completed pairs:',len(results))
for sr in (44100,48000):
 r=[x for x in results if x['sr']==sr]
 if r:print(sr,'worst magnitude',max(r,key=lambda x:x['max_db']),'worst phase',max(r,key=lambda x:x['max_phase_degrees']))
