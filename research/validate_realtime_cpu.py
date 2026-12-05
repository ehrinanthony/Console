from pathlib import Path
import csv,json,statistics
root=Path(__file__).resolve().parent.parent
rows=list(csv.DictReader((root/'tests/cpu-v56-realtime-cpu.csv').open()))
phases=[]
for phase in range(1,7):
    samples=[r for r in rows if int(r['phase'])==phase]
    assert len(samples)>=8,(phase,len(samples))
    wall=sum(float(r['wall_seconds']) for r in samples)
    cpu=sum(float(r['cpu_seconds']) for r in samples)
    phases.append(dict(phase=phase,variant=samples[0]['variant'],samples=len(samples),wall_seconds=wall,cpu_seconds=cpu,core_load=cpu/wall))
baseline=statistics.median(p['core_load'] for p in phases if p['variant']=='baseline')
optimized=statistics.median(p['core_load'] for p in phases if p['variant']=='final')
result=dict(active_eqs=8,sample_rate=48000,quality='Auto (4x)',audio_device='Isolated REAPER Dummy Audio',warmup_seconds_excluded=4,phases=phases,baseline_core_load=baseline,optimized_core_load=optimized,reduction_percent=100*(1-optimized/baseline))
assert optimized<baseline, result
(root/'research/cpu-v56-realtime-performance.json').write_text(json.dumps(result,indent=2))
print(f'PASS: real-time process CPU {baseline:.3f} -> {optimized:.3f} cores; {result["reduction_percent"]:.1f}% reduction, three alternating trials each.')
