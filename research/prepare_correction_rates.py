"""Sample-rate/PDC and coefficient probes for the correction candidate."""
from pathlib import Path
from eq_correction import wrap
root=Path(__file__).parent;tests=root.parent/'tests'
for name in ('console_eq','console_eq_black','sub_master'):
 source='sub_master' if name=='sub_master' else 'console_eq'
 text=(root.parent/f'Package/Effects/Ehrin/{source}.jsfx').read_text()
 if 'correction_prepare' not in text:text=wrap(text)
 text=text.replace('in_pin:Left','options:gmem=EhrinRateValidation\nin_pin:Left')
 text=text.replace('slider23=gr;', 'gmem[0]=os_factor;gmem[1]=dsp_rate;gmem[2]=pdc_delay;gmem[3]=active[393];gmem[4]=active[394];i=0;loop(49,gmem[10+i]=active[400+i];i+=1;);i=0;loop(40,gmem[100+i]=active[300+i];i+=1;);slider23=gr;')
 (tests/f'runtime/Effects/Ehrin/correction_rate_{name}.jsfx').write_text(text)
fixture=(tests/'render_rates.lua').read_text().replace("{'console_eq','sub_master','console_filters'}","{'console_eq','console_eq_black','sub_master'}")
fixture=fixture.replace("'JS: Ehrin/rate_'","'JS: Ehrin/correction_rate_'")
fixture=fixture.replace("if name~='console_filters' then R.TrackFX_SetParam(tr,fx,15,0);R.TrackFX_SetParam(tr,fx,21,0) end", "local model=name=='sub_master' and 2 or (name=='console_eq_black' and 1 or 0)\n  for p,v in ipairs({200,.7,.5,1000,-.5,.68,3000,-.5,.68,8000,.7,.5,model,1,1,0,0,0,4,4,1,0}) do R.TrackFX_SetParam(tr,fx,p-1,v) end")
fixture=fixture.replace('local rows={}','local rows={};local coefficients={}')
fixture=fixture.replace("R.SetMediaTrackInfo_Value(tr,'B_MUTE',1)","local cr={sr,model};for i=0,139 do cr[#cr+1]=string.format('%.17g',R.gmem_read(i)) end;coefficients[#coefficients+1]=table.concat(cr,'\\t')\n  local cf=assert(io.open(path..'../correction-rate-coefficients.tsv','w'));cf:write(table.concat(coefficients,'\\n'));cf:close()\n  R.SetMediaTrackInfo_Value(tr,'B_MUTE',1)")
fixture=fixture.replace('rate-files.tsv','correction-rate-files.tsv').replace('Final Sample Rates.rpp','Correction Sample Rates.rpp')
(tests/'render_correction_rates.lua').write_text(fixture)
validator=(root/'validate_rates.py').read_text().replace('rate-files.tsv','correction-rate-files.tsv').replace('sample-rate-validation.json','correction-sample-rate-validation.json').replace('pdc=={1:0,2:64,4:80,8:84}[expected]','pdc==24+{1:0,2:64,4:80,8:84}[expected]')
(root/'validate_correction_rates.py').write_text(validator)
print('Prepared 27 Auto/PDC/bypass and native coefficient cases')
