from fir_resampling import root,np
from scipy.io import wavfile
from scipy.signal import resample_poly
for name in ('low','high'):
 sr,x=wavfile.read(root.parent/f'tests/runtime/stereo-{name}.wav')
 wavfile.write(root.parent/f'tests/runtime/stereo-{name}-48000.wav',48000,resample_poly(x.astype(float),40,147,axis=0).astype('float32'))
text=(root.parent/'tests/render_final_compressor.lua').read_text()
text=text.replace('176400','48000').replace("..name..'.wav'","..name..'-48000.wav'")
text=text.replace('final-compressor-files.tsv','end-to-end-compressor-files.tsv').replace('Candidate1','End To End').replace('Final Compressor','End To End Compressor')
(root.parent/'tests/render_end_to_end_compressor.lua').write_text(text)
print('Prepared six native Auto/8x complete compressor renders')
