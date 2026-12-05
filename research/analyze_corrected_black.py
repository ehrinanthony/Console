from reaeq_model import *
folder=root/'ReaEQ Investigation';rows=list(csv.DictReader((folder/'corrected-validation.tsv').open(),delimiter='\t'))
g=np.geomspace(20,20000,4000)
ir=[r for r in rows if r['source'].startswith('Padded')]
a=response_file(ir[0]['file'],g);b=response_file(ir[1]['file'],g)
report=dict(max_magnitude_error_db=float(abs(a-b).max()),rms_magnitude_error_db=float(np.sqrt(np.mean((a-b)**2))))
sr,x=wavfile.read(ir[0]['file']);_,y=wavfile.read(ir[1]['file'])
N=262144;A=np.fft.rfft(x[:,0].astype(float),N);B=np.fft.rfft(y[:,0].astype(float),N);freq=np.fft.rfftfreq(N,1/sr)
p=np.unwrap(np.angle(B/A));sel=(freq>=20)&(freq<=20000)
report['phase_difference_degrees']={str(f):float(np.interp(f,freq,p)*180/np.pi) for f in (100,997,7001,10000,16000,20000)}
report['two_tone']=[]
for r in rows:
 if r['source']!='Two Tone.wav':continue
 sr,audio=wavfile.read(r['file']);steady=audio[sr:sr*2].astype(float)
 row=dict(kind=r['kind'],peak=float(abs(audio).max()),channels=[])
 for ch,tones in enumerate(((997,7001),(1301,9001))):
  spec=np.fft.rfft(steady[:,ch]);mask=np.ones(len(spec),bool)
  for f in tones:mask[f]=False
  row['channels'].append(dict(tone_dbfs=[float(20*np.log10(abs(spec[f])*2/sr)) for f in tones],largest_other_bin_dbfs=float(20*np.log10(max(abs(spec[mask]).max()*2/sr,1e-15)))))
 report['two_tone'].append(row)
assert report['max_magnitude_error_db']<.005
for ch in range(2):
 for i in range(2):assert abs(report['two_tone'][0]['channels'][ch]['tone_dbfs'][i]-report['two_tone'][1]['channels'][ch]['tone_dbfs'][i])<.005
(folder/'Corrected Results.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
