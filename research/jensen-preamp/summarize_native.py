from model import HERE,np
import csv,json,hashlib

def cpu(tag):
    path=HERE/f'results/{tag}-cpu.csv'
    rows=list(csv.DictReader(path.open())) if path.exists() else []
    result={}
    for phase in dict.fromkeys(r['phase'] for r in rows):
        values=[float(r['core_load']) for r in rows if r['phase']==phase and 5<=float(r['elapsed'])<=11.5]
        if values:result[phase]=dict(samples=len(values),median_core_equivalents=float(np.median(values)),median_total_cpu_percent=float(np.median(values)*100/8))
    return result

def main():
    effects={name:hashlib.sha256((HERE/path).read_bytes()).hexdigest() for name,path in {
        'original':'reference/4000-Jensen-Input.jsfx',
        'native_dot_without_sleep':'native/Effects/Jensen/Dot.jsfx',
        'final':'Effects/4000-Jensen-Input.jsfx',
        'native_final':'native/Effects/Jensen/FinalV2.jsfx',
    }.items()}
    assert effects['final']==effects['native_final']
    result=dict(reaper='7.86/x64',cpu='Intel Core i7-1065G7, 4 cores / 8 logical processors',rate=48000,buffer_samples=1024,device='WaveOut; muted master hardware output for corrected idle tests',target_active_instances=162,target_all_active_met=False,full_load='168 routed instances overloaded playback and were aborted; samples after forced-offline recovery are invalid',source_sha256=effects,idle8=cpu('idle8v2'),idle162=cpu('idle162'),lighter_candidate=cpu('progressive'),sleep=json.loads((HERE/'results/sleep-validation.json').read_text()),deployment='Research source and isolated test profile only; normal REAPER profile and Console build/layout unchanged')
    for tag in ['native','native-dot','native-final']:
        path=HERE/f'results/{tag}-comparison.json'
        if path.exists():
            rows=json.loads(path.read_text())
            result[tag]=dict(pairs=len(rows),max_sample_error=max(r['max_error'] for r in rows),worst_rms_dbfs=max(r['rms_error_dbfs'] for r in rows),median_render_speedup=float(np.median([r['reference_seconds']/r['optimized_seconds'] for r in rows])))
    (HERE/'results/final-native-report.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))

if __name__=='__main__':main()
