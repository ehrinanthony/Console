"""Publication-style plots of native audio and independent reference measurements."""
from circuit_reference import *
from e_series_reference import e_pair
from scipy.io import wavfile
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import json
root=Path(__file__).parent
out=root/'figures';out.mkdir(exist_ok=True)
cal=json.loads((root/'e-calibration.json').read_text())
pc=json.loads((root/'pink-calibration.json').read_text())
def trim(b,h,o):return next(v['trim_ohms'] for v in cal if v['black']==b and v['high']==h and v['outer']==o)
def pot(f,lo,hi,total):return np.clip(total*(hi/f-1)/(hi/lo-1),0,total)
def reference(model,shape,f):
 q=(1-10**(-1.3*.68))/(1-10**(-1.3));total=47000 if model==2 else 50000
 lr,mr,hr,fr=[pot(*a,total) for a in ((200,30,450),(1000,200,2500),(3000,600,7000),(8000,1500,16000))]
 if model==2:
  circuits=[pink_lf(-.7,lr),pink_mid(-.5,mr,q,False,bool(shape),trim=pc['LMF']),pink_mid(-.5,hr,q,True,bool(shape),trim=pc['HMF']),pink_hf(-.7,fr)]
 else:
  circuits=[e_pair(bool(model),False,.7,-.5,lr,mr,q,bool(shape),trim(bool(model),False,True),trim(bool(model),False,False)),e_pair(bool(model),True,.7,-.5,fr,hr,q,bool(shape),trim(bool(model),True,True),trim(bool(model),True,False))]
 return np.prod([c.solve(f,'out') for c in circuits],axis=0)
def read_tsv(name):return dict(line.split('\t') for line in (root.parent/'tests'/name).read_text().splitlines())
def native(file):
 sr,y=wavfile.read(file);bins=np.unique(np.rint(np.geomspace(20,20000,1500)*len(y)/sr).astype(int))
 f=bins*sr/len(y);h=np.fft.rfft(y[:,0])[bins]/.25*np.exp(2j*np.pi*f*.1)
 return f,h
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False,'axes.grid':True,'grid.alpha':.2,'figure.facecolor':'white'})
old=read_tsv('v41-eq-files.tsv');new=read_tsv('correction-eq-files.tsv')
fig,axes=plt.subplots(3,2,figsize=(12,11),sharex=True,sharey=True)
rows=[]
for model in range(3):
 for shape in range(2):
  shift=3 if model==2 else 2
  f,h=native(new[f'{model},{shape},{shift}']);fo,ho=native(old[f'{model},{shape},0']);assert np.array_equal(f,fo)
  target=reference(model,shape,f);ax=axes[model,shape]
  ax.semilogx(f,20*np.log10(abs(ho)),color='#a0a5ad',lw=1.7,label='Previous v4.1')
  ax.semilogx(f,20*np.log10(abs(target)),color='#172a3a',lw=2.8,label='Original schematic (ideal analog)')
  ax.semilogx(f,20*np.log10(abs(h)),color='#009b83',lw=1.35,ls='--',label='New native audio, including FIR')
  title=('Brown','Black','Pink')[model]+' — '+(('Shelves','Bells')[shape] if model<2 else ('Normal Mids','LMF ÷3 / HMF ×3')[shape])
  ax.set_title(title,loc='left',weight='bold');ax.set_ylim(-20,25);ax.set_xlim(20,20000)
  err=float(np.max(abs(20*np.log10(abs(h/target)))))
  rows.append(dict(model=model,shape=shape,internal_factor=2**shift,old_max_magnitude_error_db=float(np.max(abs(20*np.log10(abs(ho/target))))),new_max_magnitude_error_db=err))
  ax.text(.02,.04,f'New vs analog: {err:.4f} dB maximum (rounded)',transform=ax.transAxes,fontsize=9)
for ax in axes[:,0]:ax.set_ylabel('Gain (dB)')
for ax in axes[-1]:ax.set_xlabel('Frequency (Hz)');ax.set_xticks([20,100,1000,10000,20000],['20','100','1k','10k','20k'])
handles,labels=axes[0,0].get_legend_handles_labels();fig.legend(handles,labels,loc='upper center',ncol=3,bbox_to_anchor=(.5,.955))
fig.suptitle('Original SSL EQ Circuits: Previous And Updated Processing',fontsize=17,weight='bold',y=.99)
fig.text(.5,.018,'Same saved knob positions; gain is not normalized. 44.1 kHz project; Brown/Black 4×, Pink 8×.\nThese are schematic-derived references, not physical EQ measurements. Settings and exact errors accompany the figure.',ha='center',fontsize=10)
fig.tight_layout(rect=(0,.055,1,.93));fig.savefig(out/'eq-circuit-comparison.png',dpi=170);fig.savefig(out/'eq-circuit-comparison.pdf');plt.close(fig)
(root/'v41-v51-eq-comparison.json').write_text(json.dumps(rows,indent=2))

fig,axes=plt.subplots(2,3,figsize=(12,7.5))
for ax,pid,title in zip(axes.flat,('p003','p012','p021','p071','p078','p082'),('2:1 / 1 ms','4:1 / 1 ms','10:1 / 1 ms','10:1 / 0.3 ms — onset detail','10:1 / 3 ms','10:1 / Auto release')):
 d=np.load(root/f'hardware-data/fir-validation-{pid}.npz');t=d['time']-.2
 ax.plot(t*1000,d['measured'],color='#172a3a',lw=1.6,label='Measured G384')
 ax.plot(t*1000,d['predicted'],color='#009b83',ls='--',lw=1.3,label='Circuit model (G384 revision)')
 ax.set_title(title,loc='left',weight='bold');ax.set_xlabel('Time From Burst Start (ms)');ax.set_ylabel('Gain Reduction (dB)')
 ax.set_xlim((-1,8) if pid=='p071' else (-10,1000) if pid=='p082' else (-10,400));ax.set_ylim(bottom=-.3)
handles,labels=axes[0,0].get_legend_handles_labels();fig.legend(handles,labels,loc='upper center',ncol=2,bbox_to_anchor=(.5,.95))
fig.suptitle('Reserved Hardware Measurements: 100 ms Tone Bursts',fontsize=16,weight='bold',y=.99)
fig.text(.5,.018,'Frozen calibration; no fitting to these examples. Shared 3.423-sample hardware capture alignment.\nSource: Thompson & Heilemann (2026), serviced 1991 SSL G384, CC BY 4.0. Console production uses original 202X control loading.',ha='center',fontsize=9)
fig.tight_layout(rect=(0,.07,1,.91));fig.savefig(out/'compressor-hardware-comparison.png',dpi=170);fig.savefig(out/'compressor-hardware-comparison.pdf');plt.close(fig)

fig,axes=plt.subplots(3,1,figsize=(11,8),sharex=True)
for ax,pid in zip(axes,('p000','p012','p082')):
 d=np.load(root/f'hardware-data/fir-music-clip_00109-{pid}-1.npz')
 ax.plot(d['time'],d['measured'],color='#172a3a',lw=1.4,label='Measured G384')
 ax.plot(d['time'],d['predicted'],color='#009b83',ls='--',lw=1.1,label='Frozen circuit model')
 ax.set_title({'p000':'2:1 / 0.1 ms / 0.1 s','p012':'4:1 / 1 ms / 0.1 s','p082':'10:1 / 3 ms / Auto'}[pid],loc='left');ax.set_ylabel('Reduction (dB)')
axes[-1].set_xlabel('Time (s)');axes[0].legend(loc='upper right',ncol=2)
fig.suptitle('Reserved Stereo Music: Measured And Predicted Gain Reduction',fontsize=15,weight='bold')
fig.text(.5,.015,'Clip 00109; never used for calibration. Source: Thompson & Heilemann (2026), SSL G384 dataset, CC BY 4.0.',ha='center',fontsize=9)
fig.tight_layout(rect=(0,.04,1,.95));fig.savefig(out/'compressor-music-comparison.png',dpi=170);fig.savefig(out/'compressor-music-comparison.pdf');plt.close(fig)
print(json.dumps(rows,indent=2))
