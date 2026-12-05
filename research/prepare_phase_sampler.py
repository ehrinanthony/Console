from pathlib import Path
root=Path(__file__).resolve().parent.parent
s=(root/'research/measure_reaeq_cpu.ps1').read_text().replace('reaeq-realtime-state.txt','reaeq-phase-state.txt').replace('ReaEQ Prototype\\Realtime CPU.csv','ReaEQ Phase Audition\\Realtime CPU.csv').replace("@('baseline','final')","@('Reference','ReaEQ','Phase')").replace('six real-time','nine real-time')
(root/'research/measure_phase_cpu.ps1').write_text(s)
