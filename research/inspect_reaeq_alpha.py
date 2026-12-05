from reaeq_model import *
fs=json.loads((out/'fits.json').read_text())[0]['bands']
rs=list(csv.DictReader((out/'diagnostic.tsv').open(),delimiter='\t'))
for i in (2,4,5,7):
 b=fs[i];sr,a=wavfile.read(rs[i]['file']);y=a[:1024,0].astype(float)/np.float32(.01)
 a1,a2=np.linalg.lstsq(np.column_stack((-y[2:-1],-y[1:-2])),y[3:],rcond=None)[0]
 A=10**(b['gain_db']/40);w=2*np.pi*b['frequency']/sr;alpha=(1-a2)/(1+a2)*A
 print(i,alpha/np.sin(w),np.arcsinh(alpha/np.sin(w))/(np.log(2)/2*b['bandwidth']),w/np.sin(w))
