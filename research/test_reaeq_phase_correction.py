from reaeq_model import *
folder=root/'ReaEQ Investigation'
rows=list(csv.DictReader((folder/'corrected-validation.tsv').open(),delimiter='\t'))
ir=[r for r in rows if r['source'].startswith('Padded')]
sr,x=wavfile.read(ir[0]['file']);_,y=wavfile.read(ir[1]['file'])
N=262144;A=np.fft.rfft(x[:,0].astype(float),N);B=np.fft.rfft(y[:,0].astype(float),N)
freq=np.fft.rfftfreq(N,1/sr);sel=(freq>=20)&(freq<=20000)
w=2*np.pi*freq/sr;ratio=A/B
phase=np.unwrap(np.angle(B/A));d=np.dot(w[sel],phase[sel])/np.dot(w[sel],w[sel])
report=dict(sample_rate=sr,case='Black Warmth',estimated_delay_samples=float(d),estimated_delay_microseconds=float(d/sr*1e6),residual_after_ideal_delay_degrees=float(abs(phase[sel]-w[sel]*d).max()*180/np.pi),candidates=[])
# Fit real FIR coefficients against the measured complex response. An integer
# delay makes the filter causal; REAPER PDC would compensate that integer delay.
train=np.linspace(20,20000,2500);wt=2*np.pi*train/sr
target=np.interp(train,freq,ratio.real)+1j*np.interp(train,freq,ratio.imag)
for taps in (5,9,17,25,33):
 delay=(taps-1)//2
 E=np.exp(-1j*wt[:,None]*np.arange(taps));T=target*np.exp(-1j*wt*delay)
 h=np.linalg.lstsq(np.vstack((E.real,E.imag)),np.r_[T.real,T.imag],rcond=None)[0]
 H=np.fft.rfft(h,N)*np.exp(1j*w*delay)
 combined=B/A*H
 phase_error=np.angle(combined[sel])*180/np.pi
 magnitude_error=20*np.log10(abs(combined[sel]))
 record=dict(taps=taps,pdc_samples=delay,max_phase_error_degrees=float(abs(phase_error).max()),max_magnitude_error_db=float(abs(magnitude_error).max()),max_filter_gain_db=float(20*np.log10(abs(H).max())),coefficients=h.tolist())
 report['candidates'].append(record)
(folder/'Phase Correction Study.json').write_text(json.dumps(report,indent=2))
print(json.dumps({**report,'candidates':[{k:v for k,v in r.items() if k!='coefficients'} for r in report['candidates']]},indent=2))
