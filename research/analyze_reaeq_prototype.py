from reaeq_model import *
from statistics import median
grid=np.geomspace(20,20000,4000)
refs={(int(r['key']),int(r['rate'])):r['file'] for r in csv.DictReader((out/'characterization.tsv').open(),delimiter='\t') if r['kind']=='reference'}
fits=json.loads((out/'fits.json').read_text());results=[]
for r in csv.DictReader((out/'native-validation.tsv').open(),delimiter='\t'):
    key=int(r['id']),int(r['rate']);fit=next(v for v in fits if (v['id'],v['sample_rate'])==key)
    actual=response_file(r['file'],grid);reference=response_file(refs[key],grid)
    model=np.full(len(grid),fit['global_gain_db'])
    for b in fit['bands']:model+=band_db(b['type'],b['frequency'],b['gain_db'],b['bandwidth'],key[1],grid)
    assert np.isfinite(actual).all()
    error=actual-reference;model_error=float(abs(actual-model).max())
    assert model_error<.003,(key,model_error)
    results.append(dict(id=key[0],name=fit['name'],sample_rate=key[1],rms_db=float(np.sqrt(np.mean(error**2))),max_db=float(abs(error).max()),worst_frequency_hz=float(grid[np.argmax(abs(error))]),native_model_error_db=model_error))
assert len(results)==32
bench=list(csv.DictReader((out/'benchmark.tsv').open(),delimiter='\t'));cpu=[]
for id in (1,9):
    a=median(float(r['seconds']) for r in bench if int(r['id'])==id and r['kind']=='Reference')
    b=median(float(r['seconds']) for r in bench if int(r['id'])==id and r['kind']=='ReaEQ')
    cpu.append(dict(model='Brown' if id==1 else 'Black',reference_seconds=a,reaeq_seconds=b,reduction_percent=100*(1-b/a),speedup=a/b))
report=dict(method='Native stereo impulse renders; 4,000 logarithmic frequencies, 20 Hz–20 kHz; reference is current installed circuit JSFX, not original hardware. Offline CPU: four alternating 30-second stereo renders per engine per model, 48 kHz.',curves=results,offline_benchmark=cpu)
(out/'Results.json').write_text(json.dumps(report,indent=2))
print(json.dumps(dict(worst=max(results,key=lambda v:v['max_db']),offline_benchmark=cpu),indent=2))
try:
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(2,2,figsize=(11,6),sharex=True)
    for col,id in enumerate((1,9)):
        key=(id,48000);r=next(r for r in csv.DictReader((out/'native-validation.tsv').open(),delimiter='\t') if (int(r['id']),int(r['rate']))==key)
        a=response_file(refs[key],grid);b=response_file(r['file'],grid)
        axes[0,col].semilogx(grid,a,label='Current Circuit EQ',lw=2);axes[0,col].semilogx(grid,b,'--',label='Native ReaEQ',lw=1.5)
        axes[0,col].set_title(('Brown' if id==1 else 'Black')+' — Warmth, 48 kHz');axes[0,col].set_ylabel('Response (dB)');axes[0,col].legend()
        axes[1,col].semilogx(grid,b-a);axes[1,col].set_ylabel('ReaEQ − Reference (dB)');axes[1,col].set_xlabel('Frequency (Hz)')
        for ax in axes[:,col]:ax.grid(True,alpha=.25)
    fig.tight_layout();fig.savefig(out/'Curve Comparison.png',dpi=150)
except ImportError:pass
