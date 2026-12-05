from circuit_reference import np,pink_lf,pink_hf,pink_mid
from pink_transfer import lf_coeff,hf_coeff,mid_coeff,response
from spice_reference import Spice
from pathlib import Path
import json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

root=Path(__file__).parent
spice=Spice();rows=[]
for band in ('lf','hf','lmf','hmf'):
 for pos in (-1,-.5,0,.5,1):
  for r in (0,10000,47000):
   for q in ((0,.5,1) if 'mf' in band else (.5,)):
    if band=='lf':c=pink_lf(pos,r,False);coeff=lf_coeff(pos,r)
    elif band=='hf':c=pink_hf(pos,r,False);coeff=hf_coeff(pos,r)
    else:
     c=pink_mid(pos,r,q,band=='hmf',False,True)
     c.parts=[part for part in c.parts if part[0]!='42']
     coeff=mid_coeff(pos,r,q,band=='hmf')
    f,h=spice.ac(c,'out');a=response(coeff,f);m=-c.solve(f,'out')
    error=float(np.max(abs(a+h)));mna_error=float(np.max(abs(m+h)))
    db_error=float(np.max(abs(20*np.log10(abs(a/h)))))
    assert db_error<.001,(band,pos,r,q,error,db_error)
    rows.append(dict(band=band,position=pos,resistance=r,q=q,max_complex_error=error,max_db_error=db_error,mna_error=mna_error))
(root/'pink-reference-validation.json').write_text(json.dumps(rows,indent=2))
print('PASS:',len(rows),'Pink reference settings; max dB error',max(r['max_db_error'] for r in rows))

f=np.geomspace(10,30000,1000)
fig,axes=plt.subplots(2,2,figsize=(12,8),layout='constrained')
for band,ax in zip(('lf','hf','lmf','hmf'),axes.flat):
 for pos in (-1,-.7,-.35,0,.35,.7,1):
  if band=='lf':coeff=lf_coeff(-pos,10000)
  elif band=='hf':coeff=hf_coeff(-pos,10000)
  else:coeff=mid_coeff(pos,10000,.7,band=='hmf')
  ax.semilogx(f,20*np.log10(abs(response(coeff,f))),label=f'{pos:+.2f}')
 ax.set(title=band.upper()+' circuit response',xlabel='Frequency (Hz)',ylabel='Gain (dB)',xlim=(10,30000),ylim=(-25,25))
 ax.grid(True,alpha=.25)
axes[0,0].legend(title='Physical gain position',fontsize=8,ncol=2)
fig.suptitle('Original 82E292 Pink EQ: reduced circuit equations\nChecked against ngspice; ideal opamps, no hardware measurement claim',fontsize=14)
fig.savefig(root/'pink-original-circuit-curves.png',dpi=150)
