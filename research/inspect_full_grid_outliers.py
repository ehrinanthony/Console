"""Describe hardware-only decay outliers; never silently exclude or refit them."""
from compare_hardware_dynamics import *
from scipy.stats import linregress
rows=[]
for m in meta:
 if m['release_mode']!='single':continue
 pid=m['permutation_id'];d=np.load(data/f'full-grid-{pid}.npz');t=d['time'];gr=d['measured']
 mask=(t>1.205)&(gr>.5)&(gr<8)
 fit=linregress(t[mask],np.log(gr[mask]));tau=-1/fit.slope
 row=dict(permutation=pid,ratio=m['ratio'],attack_ms=m['attack_time_nom_sec']*1000,release_label=m['release_time_nom_sec'],measured_decay_tau_s=tau,fit_r2=fit.rvalue**2,peak_reduction_db=float(gr.max()))
 rows.append(row)
(root/'hardware-full-grid-decays.json').write_text(json.dumps(rows,indent=2))
for row in rows:
 if row['permutation'] in ('p010','p013','p016','p058','p059','p060','p079','p080','p081'):print(row,flush=True)
fig,axes=plt.subplots(1,3,figsize=(12,4))
for ax,pid in zip(axes,('p058','p059','p060')):
 d=np.load(data/f'full-grid-{pid}.npz');ax.plot(d['time'],d['measured'],label='Measured');ax.plot(d['time'],d['predicted'],label='Frozen Model');ax.set(title=pid,xlim=(1.1,3),xlabel='Time (s)',ylabel='Reduction (dB)');ax.legend();ax.grid(alpha=.2)
fig.tight_layout();fig.savefig(root/'figures/hardware-grid-outlier.png',dpi=160)
