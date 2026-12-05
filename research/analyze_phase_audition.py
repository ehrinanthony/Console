from reaeq_model import *
folder=root/'ReaEQ Phase Audition';rows=list(csv.DictReader((folder/'corrected-validation.tsv').open(),delimiter='\t'))
assert len(rows)==6
def read(source,kind):
 r=next(r for r in rows if r['source']==source and r['kind']==kind)
 return wavfile.read(r['file'])[1].astype(float)
a=read('Padded Impulse 48000.wav','Reference');n=read('Padded Impulse 48000.wav','ReaEQ');b=read('Padded Impulse 48000.wav','Phase')
N=262144;sr=48000;freq=np.fft.rfftfreq(N,1/sr);sel=(freq>=20)&(freq<=20000)
result=dict(case='Black / Warmth, 48 kHz',channels=[])
for ch in (0,1):
 A=np.fft.rfft(a[:,ch],N);B=np.fft.rfft(b[:,ch],N);C=np.fft.rfft(n[:,ch],N)
 ratio=B[sel]/A[sel];p=np.angle(ratio)*180/np.pi;m=20*np.log10(abs(ratio))
 result['channels'].append(dict(channel=ch,max_phase_error_degrees=float(abs(p).max()),max_magnitude_error_db=float(abs(m).max()),uncorrected_max_phase_error_degrees=float(abs(np.angle(C[sel]/A[sel])).max()*180/np.pi)))
 assert abs(p).max()<.04 and abs(m).max()<.002
result['two_tone']=[]
ref=read('Two Tone.wav','Reference')[sr:sr*2]
for kind in ('ReaEQ','Phase'):
 audio=read('Two Tone.wav',kind)[sr:sr*2]
 residual=audio-ref
 result['two_tone'].append(dict(kind=kind,null_db_relative_to_reference=float(20*np.log10(np.sqrt(np.mean(residual**2))/np.sqrt(np.mean(ref**2)))),peak=float(abs(audio).max())))
(folder/'Audio Validation.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
