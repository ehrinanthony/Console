"""Windows REAPER batch-converter checks. Uses temporary FX and WAVs only."""
from pathlib import Path
import os, subprocess, tempfile, re
import numpy as np
import soundfile as sf

root=Path(__file__).resolve().parents[1]
effects=Path(os.environ['APPDATA'])/'REAPER/Effects'
exe=Path(os.environ['ProgramFiles'])/'REAPER (x64)/reaper.exe'
if 'reaper.exe' in subprocess.check_output(['tasklist','/FI','IMAGENAME eq reaper.exe']).decode(errors='ignore').lower():
    raise SystemExit('Close REAPER before batch tests.')
with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory(dir=effects,prefix='ConsolePhaseTest_') as fx:
    p=Path(tmp)
    import shutil
    shutil.copy(root/'Package/Effects/Ehrin/console_entry.jsfx-inc',fx)
    shutil.copy(root/'Package/Effects/Ehrin/console_studio.jsfx-inc',fx)
    def render(key,params):
        source=(root/'Package/Effects/Ehrin'/('custom_'+key+'.jsfx')).read_text()
        for n,value in params.items():
            source=re.sub('^slider'+str(n)+':[^<]+',f'slider{n}:{value}',source,flags=re.M)
        effect=Path(fx)/(key+'.jsfx')
        effect.write_text(source)
        chain=p/'test.RfxChain'
        chain.write_text('BYPASS 0 0 0\n<JS "'+effect.relative_to(effects).as_posix()+'" ""\n'+'- '*64+'\n>\nWAK 0 0\n')
        job=p/(str(len(list(p.glob('*.job'))))+'.job')
        out=job.with_suffix('.wav')
        job.write_text(f'{p/"in.wav"}\t{out}\n<CONFIG\n  FXCHAIN "{chain}"\n>\n')
        subprocess.run([str(exe),'-batchconvert',str(job)],creationflags=subprocess.CREATE_NO_WINDOW,check=True,timeout=45)
        log=Path(str(job)+'.log').read_text()
        assert 'OK' in log,log
        y,rate=sf.read(out)
        assert rate==sr and y.shape==x.shape and np.isfinite(y).all()
        return y
    for sr in (48000,44100,96000):
        t=np.arange(sr)/sr
        x=np.column_stack([.36*np.sin(2*np.pi*t*f) for f in [1000,5100]])
        sf.write(p/'in.wav',x,sr,subtype='PCM_24')
        def close(a,b,tolerance=.00001):
            err=np.max(abs(a-b))
            assert err<tolerance,err
        close(render('gain_Clipper',{1:12,2:-6}),np.clip(x*10**.6,-10**-.3,10**-.3))
        mid=x.mean(axis=1)[:,None]
        close(render('filters_Stereo_Width',{1:0}),np.repeat(mid,2,axis=1))
        close(render('filters_Mid_Side',{1:-6,2:3}),mid*10**-.3+(x-mid)*10**.15)
        print('PASS: Clipper, Stereo Width and Mid/Side',sr,flush=True)
        mb='comp_5-Band_Comp'
        rms=lambda y:np.mean(y[sr//2:]**2,axis=0)**.5
        flat=render(mb,{})
        close(rms(flat),rms(x),.0001)
        band3=render(mb,{25:1})
        print('Band 3 solo',rms(band3),flush=True)
        assert rms(band3)[0]>.20 and rms(band3)[1]<.09
        comp=render(mb,{19:-40,20:5,21:2})
        assert rms(comp)[0]<.12 and rms(comp)[1]>.15
        close(render(mb,{19:-40,20:5,24:1}),flat)
        print('PASS: multiband alignment, solo, compression, bypass',sr,flush=True)
        limit=render('comp_True_Peak_Limit',{1:-15,2:-3})
        print('Limiter peak',abs(limit).max(),flush=True)
        assert .55<abs(limit).max()<10**(-3/20)+.0001
        close(render('comp_True_Peak_Limit',{}),x,.0001)
        eq=render('eq_7-Band_Parametric_EQ',{17:6})
        close(rms(eq)[0],rms(x)[0]*10**.3,.001)
        print('PASS: true peak ceiling, host delay compensation, EQ boost',sr,flush=True)
