from pathlib import Path
import csv,json,statistics
root=Path(__file__).resolve().parent.parent
device=(root/'research/dynamic-eq/cpu-device-rate.txt').read_text().strip().split()
assert device[0]=='true' and int(device[1]) in (44100,48000)
rows=list(csv.DictReader((root/'research/dynamic-eq/realtime-cpu.csv').open()))
trials=[]
for phase in sorted(set(r['phase'] for r in rows),key=int):
    group=[r for r in rows if r['phase']==phase];assert len(group)>=10
    trials.append(dict(phase=int(phase),variant=group[0]['variant'],core_load=sum(float(r['cpu_seconds']) for r in group)/sum(float(r['wall_seconds']) for r in group),samples=len(group)))
assert len(trials)==6
averages={kind:statistics.median(t['core_load'] for t in trials if t['variant']==kind) for kind in ('Reference','Efficient')}
result=dict(trials=trials,median_core_load=averages,reduction_percent=100*(1-averages['Efficient']/averages['Reference']),tracks=8,rate=int(device[1]),requested_project_rate=48000,device='Isolated Dummy Audio',metric='REAPER process CPU seconds per wall second; not an ASIO underrun test')
(root/'research/dynamic-eq/cpu-analysis.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
