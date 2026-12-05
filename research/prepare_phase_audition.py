from pathlib import Path
import json,shutil
root=Path(__file__).resolve().parent.parent;out=root/'ReaEQ Phase Audition';out.mkdir(exist_ok=True)
study=json.loads((root/'ReaEQ Investigation/Phase Correction Study.json').read_text())
c=next(c for c in study['candidates'] if c['taps']==25)
lines=['desc:Ehrin Black Warmth Phase Correction (48 kHz)','// Fixed correction for the fitted Black / Warmth preset only.','// 25-tap FIR; 12 samples of reported latency; bypass at other rates.','in_pin:Left','in_pin:Right','out_pin:Left','out_pin:Right','@init','ext_nodenorm=1;','pdc_bot_ch=0;pdc_top_ch=2;pdc_delay=srate==48000?12:0;']
for ch in ('l','r'):
 for i in range(24):lines.append(f'{ch}{i}=0;')
lines += ['@block','pdc_delay=srate==48000?12:0;','@sample','srate==48000 ? (']
for ch,inp,outp in (('l','spl0','ol'),('r','spl1','or')):
 terms=[f'({v:.17g})*'+(inp if i==0 else f'{ch}{i-1}') for i,v in enumerate(c['coefficients'])]
 lines.append(outp+'='+'+'.join(terms)+';')
 for i in range(23,0,-1):lines.append(f'{ch}{i}={ch}{i-1};')
 lines.append(f'{ch}0={inp};')
lines += ['spl0=ol;spl1=or;',');','@gfx 480 100','gfx_set(0.12,0.14,0.15,1);gfx_rect(0,0,gfx_w,gfx_h);gfx_set(0.9,0.9,0.9,1);gfx_x=12;gfx_y=18;','gfx_drawstr("Black / Warmth Phase Correction");gfx_x=12;gfx_y=48;','srate==48000 ? gfx_drawstr("48 kHz | 25 Taps | 12 Samples Latency") : gfx_drawstr("Bypassed: Requires 48 kHz");']
(out/'black_warmth_phase.jsfx').write_text('\n'.join(lines)+'\n')
shutil.copyfile(out/'black_warmth_phase.jsfx',root/'tests/runtime/Effects/Ehrin/black_warmth_phase.jsfx')
shutil.copyfile(root/'ReaEQ Investigation/audition-data.lua',out/'audition-data.lua')
s=(root/'ReaEQ Investigation/Open Black Warmth Retest.lua').read_text()
s=s.replace('Black Warmth Retest','Black Warmth Phase Audition')
old="local fx={R.TrackFX_AddByName(track,'JS: Ehrin/console_eq.jsfx',false,-1),R.TrackFX_AddByName(track,'ReaEQ (Cockos)',false,-1),R.TrackFX_AddByName(track,'ReaEQ (Cockos)',false,-1)}"
new="local fx={R.TrackFX_AddByName(track,'JS: Ehrin/console_eq.jsfx',false,-1),R.TrackFX_AddByName(track,'ReaEQ (Cockos)',false,-1),R.TrackFX_AddByName(track,'JS: Ehrin/black_warmth_phase.jsfx',false,-1)}"
s=s.replace(old,new).replace("Requires Ehrin Console EQ And Native ReaEQ.","Requires Ehrin Console EQ, Native ReaEQ, And The Included Phase Correction JSFX.")
s=s.replace("assert(R.TrackFX_SetNamedConfigParm(track,fx[3],'vst_chunk',data.previous))",'')
s=s.replace("local labels={'Circuit Reference','Corrected ReaEQ','Previous ReaEQ'}","local labels={'Circuit Reference','ReaEQ Only','ReaEQ + Phase'}")
s=s.replace("for i,v in ipairs(fx)do R.TrackFX_SetEnabled(track,v,i==active)end","R.TrackFX_SetEnabled(track,fx[1],active==1)\n R.TrackFX_SetEnabled(track,fx[2],active~=1)\n R.TrackFX_SetEnabled(track,fx[3],active==3)")
s=s.replace('EHRIN_BLACK_RETEST','EHRIN_PHASE_AUDITION').replace('Corrected Measurement','Magnitude And Phase')
(out/'Open Black Warmth Phase Audition.lua').write_text(s,encoding='utf-8')
# Native render validation: same padded stimuli and reference, add a third engine.
s=(root/'tests/reaeq_corrected_validation.lua').read_text()
s=s.replace("local fit=dofile(out..'corrected-fit.lua')","local results=root..'ReaEQ Phase Audition/';local fit=dofile(out..'corrected-fit.lua')")
s=s.replace('assert(ref==0 and eq==1)',"assert(ref==0 and eq==1);local phasefx=R.TrackFX_AddByName(t,'JS: Ehrin/black_warmth_phase.jsfx',false,-1);assert(phasefx==2)")
s=s.replace("{'Reference','ReaEQ'}","{'Reference','ReaEQ','Phase'}")
s=s.replace("R.TrackFX_SetEnabled(t,eq,task.kind=='ReaEQ')","R.TrackFX_SetEnabled(t,eq,task.kind~='Reference');R.TrackFX_SetEnabled(t,phasefx,task.kind=='Phase')")
for name in ('corrected-validation.tsv','corrected-error.txt','corrected-done.txt'):s=s.replace("out..'"+name,"results..'"+name)
(root/'tests/reaeq_phase_validation.lua').write_text(s)
