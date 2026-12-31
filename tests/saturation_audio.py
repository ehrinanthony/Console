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
    shutil.copy(root/'Package/Effects/Ehrin/console_saturation.jsfx-inc',fx)
    def render(key,params,probe=False):
        source=(root/'Package/Effects/Ehrin'/('custom_'+key+'.jsfx')).read_text()
        for n,value in params.items():
            source=re.sub('^slider'+str(n)+':[^<]+',f'slider{n}:{value}',source,flags=re.M)
        if probe:
            source=source.replace('@sample','@sample\nprobe+=1;slider1=probe>12000 && probe<24000 ? 60 : 0;')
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
        t=np.arange(sr//2)/sr
        x=np.column_stack([.06*np.sin(2*np.pi*t*f) for f in (150,7500)])
        sf.write(p/'in.wav',x,sr,subtype='PCM_24')
        def rms(y):return np.sqrt(np.mean(y[sr//4:]**2,axis=0))
        auto=render('gain_Color',{1:12})
        manual=render('gain_Color',{1:12,2:-12,3:0})
        assert np.max(abs(auto-manual))<.00001
        assert np.all(rms(auto-x)>.0001) and np.all(abs(rms(auto)/rms(x)-1)<.12)
        assert np.max(abs(render('tape_Vintage_Exciter',{})-x))<.00001
        normal=render('tape_Vintage_Exciter',{3:5})
        heavy=render('tape_Vintage_Exciter',{3:5,4:1})
        assert rms(normal-x)[1]>10*rms(normal-x)[0]
        assert rms(normal-heavy)[1]>.005
        print('PASS',sr,'Color Auto vs manual, Vintage unity, Normal and Heavy',flush=True)



    sr=48000
    t=np.arange(sr)/sr
    x=np.column_stack([.01*np.sin(2*np.pi*t*f) for f in (150,7500)])
    sf.write(p/'in.wav',x,sr,subtype='PCM_24')
    auto=render('gain_Color',{},probe=True)
    print('60dB automation peak',np.max(abs(auto)))
    assert np.max(abs(auto))<.025
