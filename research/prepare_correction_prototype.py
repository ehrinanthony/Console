"""Create an isolated research JSFX. Production files are never changed."""
from pathlib import Path
root=Path(__file__).parent
text=(root.parent/'Package/Effects/Ehrin/console_eq.jsfx').read_text()
text=text.replace('desc:Ehrin - Console EQ','desc:Ehrin Research - Correction Prototype')
text=text.replace('function prewarp(f) local(w) (w=', 'function prewarp(f) local(w) (corr_reference?1:(w=')
text=text.replace('w/tan(w););','w/tan(w);););')
text=text.replace('function bank_setup(base)', 'function bank_setup_core(base)')
text=text.replace('function process_bank(x,ch,base)',(root/'eq_correction.eel').read_text()+'\nfunction process_bank(x,ch,base)')
text=text.replace('active=0;nextbank=500;bank_setup(active);','correction_prepare();active=0;nextbank=500;bank_setup(active);')
text=text.replace('pdc_delay=os_latency;','pdc_delay=os_latency+24;')
text+='\ncorr_pos=(corr_pos-1)&127;spl0=correction_sample(spl0,0);spl1=correction_sample(spl1,1);\n'
text=text.replace('in_pin:Left','options:gmem=EhrinCorrectionResearch\nin_pin:Left')
text=text.replace('slider23=gr;', 'i=0;loop(49,gmem[i]=active[400+i];i+=1;);gmem[49]=active[394];gmem[50]=active[393];gmem[51]=100000[394];gmem[52]=100000[393];i=0;loop(40,gmem[100+i]=active[300+i];gmem[200+i]=100000[300+i];i+=1;);slider23=gr;')
text=text.replace('slider23=gr;', 'i=0;loop(49,gmem[300+i]=134000[i];j=0;loop(49,gmem[500+i*49+j]=120000[i*98+49+j];j+=1;);i+=1;);i=0;loop(1026,gmem[3000+i]=135000[i];i+=1;);slider23=gr;')
target=root.parent/'tests/runtime/Effects/Ehrin/console_correction.jsfx'
target.write_text(text)
fixture=(root.parent/'tests/render_df2t_eq.lua').read_text().replace('console_df2t.jsfx','console_correction.jsfx').replace('df2t-eq-files.tsv','correction-eq-files.tsv').replace('DF2T EQ','Correction EQ')
(root.parent/'tests/render_correction_eq.lua').write_text(fixture)
fixture=fixture.replace('local rows={}',"local rows={};R.gmem_attach('EhrinCorrectionResearch')")
fixture=fixture.replace('for model=-1,2 do','for model=0,0 do').replace('for shift=1,3 do','for shift=1,1 do')
fixture=fixture.replace('R.SetMediaItemLength(item,15,false)','R.SetMediaItemLength(item,.3,false)')
fixture=fixture.replace("rows[#rows+1]=model..','..shape..','..shift..'\\t'..R.GetMediaSourceFileName(R.GetMediaItemTake_Source(R.GetActiveTake(item)),'')", "local rr={tostring(shape)};for i=0,239 do rr[#rr+1]=string.format('%.17g',R.gmem_read(i)) end;rows[#rows+1]=table.concat(rr,'\\t')")
fixture=fixture.replace('correction-eq-files.tsv','correction-coefficients.tsv')
(root.parent/'tests/export_correction_coefficients.lua').write_text(fixture.replace('i=0,239','i=0,4025'))
print('Prepared isolated correction prototype',len(text))
