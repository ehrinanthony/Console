from pathlib import Path
root=Path(__file__).resolve().parent.parent
s=(root/'tests/reaeq_benchmark.lua').read_text()
s=s.replace("local fits=dofile(out..'fits.lua');local cases=dofile(out..'cases.lua')","local fits={dofile(runtime..'../../ReaEQ Investigation/corrected-fit.lua')};local cases=dofile(out..'cases.lua');out=runtime..'../../ReaEQ Phase Audition/'")
s=s.replace('assert(ref==0 and eq==1)',"assert(ref==0 and eq==1);local phasefx=R.TrackFX_AddByName(t,'JS: Ehrin/black_warmth_phase.jsfx',false,-1);assert(phasefx==2)")
s=s.replace('for round=1,4 do for _,id in ipairs({1,9})do','for round=1,3 do for _,id in ipairs({9})do')
s=s.replace("round%2==1 and {'Reference','ReaEQ'} or {'ReaEQ','Reference'}","round==1 and {'Reference','ReaEQ','Phase'} or round==2 and {'Phase','Reference','ReaEQ'} or {'ReaEQ','Phase','Reference'}")
s=s.replace("R.TrackFX_SetEnabled(t,eq,task.kind=='ReaEQ')","R.TrackFX_SetEnabled(t,eq,task.kind~='Reference');R.TrackFX_SetEnabled(t,phasefx,task.kind=='Phase')")
s=s.replace('16 alternating native benchmark renders','9 three-engine native benchmark renders')
(root/'tests/reaeq_phase_offline.lua').write_text(s)
