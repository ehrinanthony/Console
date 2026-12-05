"""Frozen 270-burst diagnostic grid; not a wholly held-out score."""
from pathlib import Path
import json,re
root=Path(__file__).parent
ids=[m['permutation_id'] for m in json.loads((root/'hardware-data/metadata/metadata_permutation.json').read_text())]
source=(root/'validate_hardware_compressor.py').read_text()
source=source.replace('hardware-calibration.json','hardware-fir-calibration.json')
source=source.replace('from compare_hardware_dynamics import *','from compare_hardware_dynamics import *\nfrom compressor_fir_reference import simulate_stereo\nmeta=[dict(m, R_fast_ohms=560000.) if m["permutation_id"]=="p059" else m for m in meta]')
source=re.sub(r'^ids=\([^\n]+\)',f'ids={tuple(ids)!r}',source,flags=re.M)
source=source.replace('simulate_diodes(x,sr,','simulate_stereo(np.column_stack((x,x)),sr,')
source=source.replace('VCA_DB_PER_V)',"frozen['sidechain_db_per_v'],control_tau=frozen['control_filter_tau_s'])")
source=source.replace('hardware-heldout-validation.json','hardware-complete-bursts-validation.json')
source=source.replace('if duration==.1:','if True:').replace('validation-{pid}.npz','complete-burst-{pid}-{duration:g}.npz')
source=source.replace("training='Frozen shared ramp calibration and physical release fits; see module docstring'","training='Diagnostic 270-burst grid includes designated calibration examples; frozen constants. Explicit schematic-derived p059 R_fast=560k metadata correction; untouched source retained.'")
source+='\nassert len(rows)==270\n'
exec(compile(source,str(root/'validate_hardware_compressor.py'),'exec'),{'__file__':str(root/'validate_hardware_compressor.py')})
