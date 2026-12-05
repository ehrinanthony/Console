from validate_prototype import HERE,RESEARCH,np,compile_host,Host,Effect
from scipy.io import wavfile
import shutil,json

def main():
    folder=HERE/'tests/sleep';folder.mkdir(exist_ok=True)
    shutil.copyfile(HERE/'native/Effects/Jensen/Dot.jsfx',folder/'Full.jsfx')
    shutil.copyfile(HERE/'Effects/4000-Jensen-Input.jsfx',folder/'Final.jsfx')
    ir,files=compile_host(HERE/'tests',str(RESEARCH.parent/'tools/zig/ziglang/zig.exe'),folder)
    host=Host(ir,files);sr=48000;t=np.arange(sr*26)/sr
    x=.15*np.sin(2*np.pi*41*t)+.03*np.sin(2*np.pi*997*t)
    x[(t<.25)|((t>1.5)&(t<24))|(t>25.5)]=0
    wavfile.write(HERE/'native/wake-long.wav',sr,np.column_stack((x,x*.73)).astype('float32'))
    outputs={}
    for name in ['Full','Final']:
        fx=Effect(host,name,sr);fx.set('Saturation (dB)',36)
        l=x.copy();r=x*.73
        fx.run(l[:22*sr],r[:22*sr]);fx.set('Saturation (dB)',18);fx.run(l[22*sr:],r[22*sr:]);fx.close()
        outputs[name]=np.column_stack((l,r))
    difference=outputs['Final']-outputs['Full']
    assert np.max(abs(difference))<1e-8
    assert np.max(abs(outputs['Final'][21*sr:23*sr]))==0,'Did not enter sleep'
    fx=Effect(host,'Final',sr);tiny=np.full(2048,1e-16);fx.run(tiny,tiny.copy());fx.close()
    assert np.max(abs(tiny))==0,'Anti-denormal sized noise woke the solver'
    result=dict(max_error=float(np.max(abs(difference))),wake_max_error=float(np.max(abs(difference[24*sr:]))),sleep_output_exact_zero=True,ignores_sub_minus_300dbfs_noise=True)
    (HERE/'results/sleep-validation.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))

if __name__=='__main__':main()
