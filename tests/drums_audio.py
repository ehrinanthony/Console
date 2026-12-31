"""Offline render of the Drums compressor's audio kernel with the existing numeric host."""
from pathlib import Path
import os,sys,tempfile
root=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(root/'research/classic-consoles'),str(root/'research/libs')]
from verify_audio import Host,Effect,compile_host,np
with tempfile.TemporaryDirectory() as tmp:
    out=Path(tmp)
    source=(root/'Package/Effects/Ehrin/drums_comp.jsfx').read_text()
    # Expose the previous block's lamp states on the test host only.
    source=source.replace('in_pin:Left','slider12:0<0,1,1>Probe\nin_pin:Left')
    source+='\nslider12 ? (spl0=slider10;spl1=slider11;);\n'
    (out/'comp.jsfx').write_text(source.replace('sliderchange(slider9);',''))
    (out/'gain.jsfx').write_bytes((root/'Package/Effects/Ehrin/drums_gain.jsfx').read_bytes())
    host=Host(*compile_host(out,os.environ.get('CONSOLE_ZIG','zig'),out))
    for sr in (44100,48000,96000):
        def drive(level,frequency,amp,color=1):
            e=Effect(host,'gain',sr)
            host.param(e.id,e.h,1,level)
            host.param(e.id,e.h,2,color)
            left=amp*np.sin(np.arange(sr)*2*np.pi*frequency/sr)
            right=-left.copy()
            e.run(left,right)
            assert np.allclose(left,-right) and np.isfinite(left).all()
            return left[sr//2:]
        low=drive(0,80,.15)
        high=drive(20,80,.15)
        def third(signal):
            spectrum=abs(np.fft.rfft(signal))
            return spectrum[120]/spectrum[40]
        assert third(high)>third(low)*5
        assert np.allclose(drive(20,80,.15,0),.15*np.sin(np.arange(sr//2)*2*np.pi*80/sr))
        diff=20*np.log10(np.std(high)/np.std(low))
        assert abs(diff)<1
        print('PASS',sr,'Hz, 0 to 20 dB drive, 80 Hz level shift %.3f dB, third harmonic %.4f%% to %.4f%%'%(diff,100*third(low),100*third(high)))
        tone=.65*np.sin(np.arange(sr)*2*np.pi*997/sr)
        def render(ratio=3,hp=0,color=0,on=1):
            e=Effect(host,'comp',sr)
            for p,v in [(5,ratio),(6,hp),(7,color),(8,on)]:
                host.param(e.id,e.h,p,v)
            left=tone.copy()
            right=left.copy()*.5
            e.run(left,right)
            assert np.isfinite(left).all() and np.isfinite(right).all()
            if not color: assert np.allclose(right,left*.5)
            return left[sr//2:]
        dry=tone[sr//2:]
        assert np.allclose(render(0),dry) and np.allclose(render(on=0),dry)
        levels=[np.std(render(i)) for i in range(8)]
        assert all(a>b for a,b in zip(levels,levels[1:])),levels
        assert not np.allclose(render(color=1),render(color=2))
        both=render(color=3)
        assert all(not np.allclose(both,render(color=n)) for n in (0,1,2))
        def lamps(mode,amp,on=1):
            e=Effect(host,'comp',sr)
            for p,v in [(5,0),(7,mode),(8,on)]:
                host.param(e.id,e.h,p,v)
            sig=amp*np.sin(np.arange(sr)*2*np.pi*1000/sr)
            e.run(sig,np.zeros(sr))
            spectrum=abs(np.fft.rfft(sig[sr//2:]))
            thd=np.linalg.norm(spectrum[1000::500])/spectrum[500]
            host.param(e.id,e.h,12,1)
            a,b=np.zeros(1),np.zeros(1)
            e.run(a,b)
            result=(a[0],b[0])
            e.run(np.zeros(sr//4),np.zeros(sr//4))
            e.run(a,b)
            assert not a[0] and not b[0]
            return result,thd
        for mode,low,high in [(1,.112518,.382264),(2,.204605,.37151),(3,.108493,.290577)]:
            for amp in (low*.95,low*1.05,high*.95,high*1.05):
                state,thd=lamps(mode,amp)
                assert state==(thd>=.01,thd>=.03),(mode,amp,thd,state)
        assert lamps(0,1.1)[0]==(0,1) and lamps(3,1.1,0)[0]==(0,0)
        print('PASS',sr,'Hz, combined color, 1%/3% sine calibration, output clip, bypass and lamp release')
        tone[:]=.65*np.sin(np.arange(sr)*2*np.pi*40/sr)
        assert np.std(render(hp=1))>np.std(render())
        print('PASS',sr,'Hz stereo link, 8 ratios, bypass, color, detector HP')
