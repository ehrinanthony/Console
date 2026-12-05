from pathlib import Path
root=Path(__file__).resolve().parent.parent
p=root/'tests/cpu_v56_realtime.lua'
s=p.read_text();s=s.replace("local reuse=...;",'local reuse=false;')
s=s.replace("local tracks={}","local fits=dofile(path..'../../ReaEQ Prototype/fits.lua');local cases=dofile(path..'../../ReaEQ Prototype/cases.lua')\nlocal tracks={}")
s=s.replace('cpu-v56-realtime-state.txt','reaeq-realtime-state.txt')
s=s.replace("local fx=R.TrackFX_AddByName(tr,'JS: Ehrin/console_eq_'..kind..'.jsfx',false,-1);assert(fx==0)","local fx=R.TrackFX_AddByName(tr,kind=='baseline' and 'JS: Ehrin/reaeq_reference.jsfx' or 'ReaEQ (Cockos)',false,-1);assert(fx==0)")
s=s.replace("for p,v in pairs({[1]=.5,[4]=-.5,[7]=.7,[10]=-.8,[12]=index%2,[15]=1,[21]=0,[23]=0})do R.TrackFX_SetParam(tr,fx,p,v)end", "local id=index%2==0 and 1 or 9\n   if kind=='baseline' then for p,v in ipairs(cases[id+1].settings)do R.TrackFX_SetParam(tr,fx,p-1,v)end\n   else for _,fit in ipairs(fits)do if fit.id==id and fit.sr==48000 then assert(R.TrackFX_SetNamedConfigParm(tr,fx,'vst_chunk',fit.chunk))end end end")
(root/'tests/reaeq_realtime.lua').write_text(s)
s=(root/'research/measure_realtime_cpu.ps1').read_text().replace('cpu-v56-realtime-state.txt','reaeq-realtime-state.txt').replace('tests\\cpu-v56-realtime-cpu.csv','ReaEQ Prototype\\Realtime CPU.csv')
(root/'research/measure_reaeq_cpu.ps1').write_text(s)
