from reaeq_model import *
folder=root/'research/live-reaeq';rows=list(csv.DictReader((folder/'corrected-validation.tsv').open(),delimiter='\t'))
result=[]
for r in rows:
 sr,a=wavfile.read(r['file']);y=a[sr//2:sr//2+4096,0].astype(float)/np.float32(.01)
 a1,a2=np.linalg.lstsq(np.column_stack((-y[2:-1],-y[1:-2])),y[3:],rcond=None)[0]
 b=np.array([y[0],y[1]+a1*y[0],y[2]+a1*y[1]+a2*y[0]])
 den=np.array([1.,a1,a2]);p=np.array([1-a1+a2,2*(1-a2),1+a1+a2]);z=np.array([b[0]-b[1]+b[2],2*(b[0]-b[2]),sum(b)])
 Qp=float(np.sqrt(p[0]*p[2])/p[1]);Qz=float(np.sqrt(z[0]*z[2])/z[1])
 record={**r,'pole_Q':Qp,'zero_Q':Qz};result.append(record)
 print(r['typ'],r['freq'],r['bw'],'Qp',Qp,'Qz',Qz,'params',[(r['p'+str(i)],r['n'+str(i)]) for i in range(3)])
(folder/'probe-analysis.json').write_text(json.dumps(result,indent=2))
