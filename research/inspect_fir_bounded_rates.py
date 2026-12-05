"""Research-only cross-rate check; never writes installed DSP."""
from inspect_weighted_fir_correction import transfer, circuits, root, np
from scipy.signal import freqz
import json

cases=json.loads((root/'final-stress-settings.json').read_text())
rows=[]
for fs in (44100.,48000.,96000.,192000.,384000.):
    cutoff=min(20000.,fs*.45)
    grid=np.linspace(0,fs/2,513);grid[0]=.0001
    verify=np.geomspace(20,cutoff,1000)
    weights=np.where(grid<=cutoff,1.,.03)
    fitters={}
    for taps in (33,49):
        a=np.exp(-2j*np.pi*grid[:,None]/fs*np.arange(taps))
        fitters[taps]=np.linalg.pinv(np.vstack((a.real*weights[:,None],a.imag*weights[:,None],np.eye(taps)*.002)))
    for ci,case in enumerate(cases):
        s=case['settings'];nets=circuits(s)
        factor=1
        target=352800 if s[12]==2 else 176400
        while fs*factor<target and factor<8:factor*=2
        rate=fs*factor
        # transfer() includes FIR stages using its module's base rate.
        transfer.__globals__['fs']=fs
        a,d=transfer(nets,s,grid,rate);ratio=a/d
        boundary=np.interp(cutoff,grid,ratio.real)+1j*np.interp(cutoff,grid,ratio.imag)
        ratio[grid>cutoff]=boundary
        blend=np.clip((fs/2-grid)/(fs/2-cutoff),0,1);blend=blend*blend*(3-2*blend)
        ratio=1+(ratio-1)*blend
        av,dv=transfer(nets,s,verify,rate)
        for taps,inv in fitters.items():
            delay=(taps-1)//2;target_response=(ratio-1)*np.exp(-2j*np.pi*grid/fs*delay)
            correction=inv@np.r_[target_response.real*weights,target_response.imag*weights,np.zeros(taps)]
            correction[delay]+=1
            _,h=freqz(correction,worN=verify,fs=fs);h*=np.exp(2j*np.pi*verify/fs*delay)
            e=h*dv/av
            row=dict(case=ci,model=s[12],sample_rate=fs,factor=factor,taps=taps,
                     baseline_db=float(abs(20*np.log10(abs(dv/av))).max()),
                     max_db=float(abs(20*np.log10(abs(e))).max()),
                     max_phase_degrees=float(abs(np.angle(e)*180/np.pi).max()),
                     coefficient_l1=float(abs(correction).sum()),dc_gain=float(correction.sum()))
            assert all(np.isfinite(v) for v in row.values()),row
            rows.append(row)
    (root/'fir-correction-bounded-rates-inspection.json').write_text(json.dumps(rows,indent=2))
    for taps in fitters:
        r=[x for x in rows if x['sample_rate']==fs and x['taps']==taps]
        print(fs,taps,'baseline',max(x['baseline_db'] for x in r),'corrected',max(x['max_db'] for x in r),'phase',max(x['max_phase_degrees'] for x in r),'L1',max(x['coefficient_l1'] for x in r),flush=True)
