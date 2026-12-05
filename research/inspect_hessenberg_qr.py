"""Validate a structured QR eigensolver before any native DSP adoption."""
from circuit_reference import *
from scipy.optimize import linear_sum_assignment
import json
root=Path(__file__).parent
def eigen(matrix):
 a=matrix.astype(complex).copy();n=len(a)
 for k in range(n-2):
  v=a[k+1:,k].copy();norm=np.linalg.norm(v)
  if norm<1e-24:continue
  phase=v[0]/abs(v[0]) if abs(v[0])>1e-24 else 1
  v[0]+=phase*norm;v/=np.linalg.norm(v)
  a[k+1:,k:]-=2*np.outer(v,v.conj()@a[k+1:,k:])
  a[:,k+1:]-=2*np.outer(a[:,k+1:]@v,v.conj())
  a[k+2:,k]=0
 roots=np.zeros(n,complex);m=n;iterations=0
 while m>1:
  if np.linalg.norm(a[m-1,:m-1])<1e-13*(1+abs(a[m-1,m-1])):
   roots[m-1]=a[m-1,m-1];m-=1;continue
  aa=a[m-2,m-2];bb=a[m-2,m-1];cc=a[m-1,m-2];dd=a[m-1,m-1]
  discr=np.sqrt((aa-dd)**2+4*bb*cc);s1=(aa+dd+discr)/2;s2=(aa+dd-discr)/2
  shift=s1 if abs(s1-dd)<abs(s2-dd) else s2
  r=a[:m,:m].copy()-np.eye(m)*shift;rot=[]
  for k in range(m-1):
   aa,bb=r[k,k],r[k+1,k];norm=np.sqrt(abs(aa)**2+abs(bb)**2)
   aa,bb=(aa/norm,bb/norm) if norm>1e-24 else (1+0j,0j)
   top=r[k,k:].copy();bottom=r[k+1,k:].copy()
   r[k,k:]=aa.conjugate()*top+bb.conjugate()*bottom
   r[k+1,k:]=-bb*top+aa*bottom
   r[k+1,k]=0;rot.append((aa,bb))
  for k,(aa,bb) in enumerate(rot):
   left=r[:,k].copy();right=r[:,k+1].copy()
   r[:,k]=aa*left+bb*right
   r[:,k+1]=-bb.conjugate()*left+aa.conjugate()*right
  a[:m,:m]=r+np.eye(m)*shift
  iterations+=1
  if iterations>128:return None,iterations
 roots[0]=a[0,0]
 return roots,iterations
if __name__=='__main__':
 cases=json.loads((root/'final-stress-settings.json').read_text());rows=[]
 lines=(root.parent/'tests/final-stress-coefficients.tsv').read_text().splitlines()
 for line in lines:
  values=np.array(list(map(float,line.split('\t'))));ci=int(values[0])-1;memory=values[44:];model=cases[ci]['settings'][12]
  for bank in range(4 if model==2 else 2):
   pad=4 if model==2 else 8;offset=bank*(30 if model==2 else 100);mm=memory[offset:]
   rank=int(mm[25 if model==2 else 81]);a=mm[:pad*pad].reshape(pad,pad)[:rank,:rank]
   b=mm[pad*pad:pad*pad+rank];c=mm[pad*pad+pad:pad*pad+pad+rank];d=mm[pad*pad+2*pad]
   for kind,matrix in [('poles',a),('zeros',a-np.outer(b,c)/d)]:
    roots,iterations=eigen(matrix);reference=np.linalg.eigvals(matrix)
    if roots is None:err=None
    else:
     ii,jj=linear_sum_assignment(abs(roots[:,None]-reference));err=float(max(abs(roots[ii]-reference[jj])))
    rows.append(dict(case=ci,bank=bank,kind=kind,error=err,iterations=iterations))
 (root/'hessenberg-qr-inspection.json').write_text(json.dumps(rows,indent=2))
 print('matrices',len(rows),'fallbacks',sum(r['error'] is None for r in rows),'max root error',max(r['error'] for r in rows if r['error'] is not None),'max iterations',max(r['iterations'] for r in rows))
