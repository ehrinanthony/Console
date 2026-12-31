"""Windows REAPER batch-converter checks. Uses temporary FX and WAVs only."""
from pathlib import Path
import os, subprocess, tempfile, re
import numpy as np
import soundfile as sf

root=Path(__file__).resolve().parents[1]
portable=Path(os.environ['LOCALAPPDATA'])/'Console-REAPER-Test'
effects=portable/'Effects'
exe=portable/'reaper.exe'
assert (portable/'reaper.ini').is_file()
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
        subprocess.run([str(exe),'-newinst','-batchconvert',str(job)],creationflags=subprocess.CREATE_NO_WINDOW,check=True,timeout=45)
        log=Path(str(job)+'.log').read_text()
        assert 'OK' in log,log
        y,rate=sf.read(out)
        assert rate==sr and y.shape==x.shape and np.isfinite(y).all()
        return y
    for sr in (48000,44100,96000):
        t=np.arange(sr*2)/sr
        x=np.column_stack([.3*np.sin(2*np.pi*t*f) for f in [1000,12000]])
        x[sr:]=0
        sf.write(p/'in.wav',x,sr,subtype='PCM_24')
        region=slice(sr//2,sr)
        def rms(y):return np.mean(y[region]**2,axis=0)**.5
        sine=render('filters_Sine_Kick',{})-x
        tone=render('filters_Sine_Kick',{9:0})
        assert np.max(abs(tone-sine))<.0002
        assert np.max(abs(sine[:,0]-sine[:,1]))<.0002
        assert np.max(abs(sine[-1000:]))<.0002
        freq=np.argmax(abs(np.fft.rfft(sine[region,0],n=sr)))
        assert freq==45 and .085<rms(sine)[0]<.092,(freq,rms(sine))
        de=render('comp_De-Esser',{})
        assert rms(de)[1]<.85*rms(x)[1] and rms(de)[0]>.95*rms(x)[0],rms(de)
        solo=render('comp_De-Esser',{4:1})
        assert np.max(abs(solo+de-x))<.0002
        sat='gain_Transformer_Saturation'
        assert np.max(abs(render(sat,{})-x))<.0002
        wet=render(sat,{1:65,2:65,3:35,4:1})
        assert min(rms(wet-x))>.005 and np.max(abs(wet[-1000:]))<.0002
        eq='eq_7-Band_Parametric_EQ'
        assert np.max(abs(render(eq,{})-x))<.0002
        boost=render(eq,{17:6})
        db=20*np.log10(rms(boost)/rms(x))
        assert abs(db[0]-6)<.02 and abs(db[1])<.1,db
        lp=render(eq,{19:2})
        assert rms(lp)[1]<.001 and abs(rms(lp)[0]/rms(x)[0]-1)<.002,rms(lp)
        print('PASS',sr,'Hz, Sine Kick',freq,'Hz, De-Esser dB',20*np.log10(rms(de)/rms(x)),'EQ dB',db,flush=True)
