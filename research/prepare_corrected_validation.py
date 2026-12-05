from reaeq_model import *
folder=root/'ReaEQ Investigation';sr=48000
t=np.arange(sr*3)/sr
a=np.column_stack((.28*np.sin(2*np.pi*997*t)+.14*np.sin(2*np.pi*7001*t),.24*np.sin(2*np.pi*1301*t)+.12*np.sin(2*np.pi*9001*t))).astype(np.float32)
a[:sr//2]=0;a[-sr//2:]=0
wavfile.write(folder/'Two Tone.wav',sr,a)
refs=list(csv.DictReader((out/'characterization.tsv').open(),delimiter='\t'))
old=next(r for r in refs if r['kind']=='reference' and r['key']=='9' and r['rate']=='48000')
new=list(csv.DictReader((folder/'preroll.tsv').open(),delimiter='\t'))[0]
_,x=wavfile.read(old['file']);_,y=wavfile.read(new['file'])
length=min(len(x),len(y)-sr//2)
print('Old impulse vs padded impulse after trimmed start: max sample delta',float(abs(x[:length]-y[sr//2:sr//2+length]).max()))
print('Reference precursor peak:',float(abs(y[:sr//2]).max()))
