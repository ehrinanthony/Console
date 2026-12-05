from circuit_reference import *
from scipy.io import wavfile
root=Path(__file__).parent;tests=root.parent/'tests';runtime=tests/'runtime'
for sr in (32000,44100,48000,88200,96000,176400,192000,352800,384000):
 file=runtime/f'impulse_{sr}.wav'
 if not file.exists():
  x=np.zeros((sr*2,2),dtype='float32');x[round(sr*.1)]=(.25,.125);wavfile.write(file,sr,x)
text=(tests/'render_final_filters.lua').read_text()
text=text.replace("R.GetSetProjectInfo(0,'PROJECT_SRATE',176400,true)","R.GetSetProjectInfo(0,'PROJECT_SRATE',44100,true)")
text=text.replace('for model=0,2 do','for _,sr in ipairs({44100,48000}) do\n R.GetSetProjectInfo(0,\'PROJECT_SRATE\',sr,true)\nfor model=0,2 do')
text=text.replace("path..'impulse_176400.wav'","path..'impulse_'..sr..'.wav'")
text=text.replace('table.concat({model,setting[1],setting[2]}','table.concat({sr,model,setting[1],setting[2]}')
text=text.replace('final-filter-files.tsv','internal-filter-files.tsv').replace('Final Filters','Internal Filters').replace("return 'Rendered 18 native filter cases'","end\nreturn 'Rendered 36 internal filter cases'")
(tests/'render_internal_filters.lua').write_text(text)
print('Prepared 36 full-path filter renders and sample-rate impulses')
