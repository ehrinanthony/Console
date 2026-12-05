from pathlib import Path
from optimize_runtime import scalar_sos,streaming,baseline_source
root=Path(__file__).resolve().parent.parent
for name in ('console_eq','sub_master','console_filters'):
    s=baseline_source(name)
    for suffix,fn in (('scalar',scalar_sos),('scalar_stream',lambda s:scalar_sos(streaming(s)))):
        (root/f'tests/runtime/Effects/Ehrin/{name}_{suffix}.jsfx').write_text(fn(s))
s=(root/'tests/cpu_v56_benchmark.lua').read_text().replace("{'baseline','stream','optimized'}","{'baseline','scalar','scalar_stream'}")
s=s.replace('cpu-v56-benchmark','cpu-v56-scalar').replace('CPU Optimization Benchmark','CPU Scalar Benchmark')
(root/'tests/cpu_v56_scalar.lua').write_text(s)
s=(root/'research/validate_cpu_benchmark.py').read_text().replace('cpu-v56-benchmark','cpu-v56-scalar').replace("('baseline','stream','optimized')","('baseline','scalar','scalar_stream')").replace('cpu-v56-screening.json','cpu-v56-scalar-screening.json')
(root/'research/validate_cpu_scalar.py').write_text(s)
print('Prepared fixed-scalar candidates with and without streaming.')
