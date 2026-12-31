"""Render the actual wet returns in a temporary REAPER batch project."""
from pathlib import Path
import os, subprocess, tempfile, re, shutil
import numpy as np
import soundfile as sf

root=Path(__file__).resolve().parents[1]
effects=Path(os.environ['APPDATA'])/'REAPER/Effects'
exe=Path(os.environ['ProgramFiles'])/'REAPER (x64)/reaper.exe'
if 'reaper.exe' in subprocess.check_output(['tasklist','/FI','IMAGENAME eq reaper.exe']).decode(errors='ignore').lower():
    raise SystemExit('Close REAPER before batch tests.')
with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory(dir=effects,prefix='ConsolePhaseTest_') as fx:
    p=Path(tmp)
    shutil.copy(root/'Package/Effects/Ehrin/return_diffusion.jsfx-inc',fx)
    shutil.copy(root/'Package/Effects/Ehrin/console_entry.jsfx-inc',fx)
    shutil.copy(root/'Package/Effects/Ehrin/console_studio.jsfx-inc',fx)
    def render(key,params):
        source=(root/'Package/Effects/Ehrin'/('return_'+key+'.jsfx')).read_text()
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
        assert 'OK' in Path(str(job)+'.log').read_text()
        y,rate=sf.read(out)
        assert rate==sr and y.shape==x.shape and np.isfinite(y).all()
        return y
    # Wet stereo test-vector energies from the original Shadow Channel
    # Ambience and DarkRoom C++ engines, including their 2.5 send scaling.
    expected={44100:(8.23048,1.16978),48000:(8.01616,1.16749),96000:(5.88921,1.11893)}
    for sr in (48000,44100,96000):
        x=np.zeros((sr,2)); x[:100,0]=.25; x[:50,1]=-.125; x[sr//3,0]=.00390625
        sf.write(p/'in.wav',x,sr,subtype='PCM_24')
        for i,key in enumerate(['drumverb','dark_reverb','duck_delay','adt']):
            y=render(key,{1:0} if i==2 else {})
            energy=np.sum(y*y)
            print(key,sr,'energy',energy,flush=True)
            assert energy>.00001 and np.max(abs(y[:int(sr*.005)]))<.0001
            if i<2:
                assert np.max(abs(y[int(.15*sr):int(.25*sr)]))>.0001
                assert abs(energy-expected[sr][i])<.001
                ref=root/f'.cache/ref{sr}-{i}.bin'
                if ref.exists():
                    error=np.max(abs(y-2.5*np.fromfile(ref).reshape(-1,2)))
                    print('reference max error',error,flush=True)
                    assert error<.000001
            if i==2:assert abs(y[:sr//2]).max()<.0001 and abs(y[sr//2:sr//2+100]).max()>.1
            if i==3:assert abs(y[sr//10:sr//3]).max()<.0001
        x[:]=0;x[:100]=.001
        sf.write(p/'in.wav',x,sr,subtype='PCM_24')
        assert abs(render('drumverb',{})).max()<.0001
        x[:]=.2
        sf.write(p/'in.wav',x,sr,subtype='PCM_24')
        assert abs(render('duck_delay',{1:0})).max()<.0001
        print('PASS',sr,flush=True)
