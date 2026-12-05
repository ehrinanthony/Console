from reaeq_model import *
from scipy.signal import correlate,correlation_lags
refs=list(csv.DictReader((out/'characterization.tsv').open(),delimiter='\t'))
natives=list(csv.DictReader((out/'native-validation.tsv').open(),delimiter='\t'))
r=next(r for r in refs if r['kind']=='reference' and r['key']=='9' and r['rate']=='48000')
n=next(r for r in natives if r['id']=='9' and r['rate']=='48000')
sr,a=wavfile.read(r['file']);_,b=wavfile.read(n['file'])
a=a[:,0].astype(float);b=b[:,0].astype(float)
N=262144;A=np.fft.rfft(a,N);B=np.fft.rfft(b,N);freq=np.fft.rfftfreq(N,1/sr)
sel=(freq>=40)&(freq<=10000)
phase=np.unwrap(np.angle(A/B));slope,offset=np.polyfit(freq[sel],phase[sel],1)
delay=-slope*sr/(2*np.pi)
phase_residual=phase-(slope*freq+offset)
report=dict(reference_peak_sample=int(abs(a).argmax()),native_peak_sample=int(abs(b).argmax()),estimated_delay_samples=float(delay),phase_offset_degrees=float(offset*180/np.pi),max_phase_residual_degrees_40_10000=float(abs(phase_residual[sel]).max()*180/np.pi))
bench=list(csv.DictReader((out/'benchmark.tsv').open(),delimiter='\t'))
ra=next(x for x in bench if x['id']=='9' and x['kind']=='Reference')
rb=next(x for x in bench if x['id']=='9' and x['kind']=='ReaEQ')
_,x=wavfile.read(ra['file']);_,y=wavfile.read(rb['file']);x=x.astype(float);y=y.astype(float)
length=min(len(x),len(y));x=x[:length];y=y[:length]
report['benchmark_audio']=dict(reference_peak=float(abs(x).max()),native_peak=float(abs(y).max()),reference_rms=float(np.sqrt(np.mean(x*x))),native_rms=float(np.sqrt(np.mean(y*y))),unaligned_difference_rms_db=float(20*np.log10(np.sqrt(np.mean((x-y)**2))/np.sqrt(np.mean(x*x)))))
# Compare steady-state spectra using exactly one second, avoiding start/end transients.
xx=x[sr*5:sr*6,0];yy=y[sr*5:sr*6,0]
X=np.fft.rfft(xx);Y=np.fft.rfft(yy)
peaks=np.argsort(abs(X))[-12:]
report['largest_reference_bins']=[dict(hz=int(i),reference_db=float(20*np.log10(max(abs(X[i])*2/sr,1e-15))),native_db=float(20*np.log10(max(abs(Y[i])*2/sr,1e-15)))) for i in peaks]
(out/'Harshness Investigation.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
