"""Diagnostic full switch grid; includes calibration examples, no refitting."""
from pathlib import Path
import json,re
root=Path(__file__).parent
ids=[m['permutation_id'] for m in json.loads((root/'hardware-data/metadata/metadata_permutation.json').read_text())]
source=(root/'validate_hardware_compressor.py').read_text()
source=source.replace('hardware-calibration.json','hardware-fir-calibration.json')
source=source.replace('from compare_hardware_dynamics import *','from compare_hardware_dynamics import *\nfrom compressor_fir_reference import simulate_stereo')
source=re.sub(r'^ids=\([^\n]+\)',f'ids={tuple(ids)!r}',source,flags=re.M)
source=source.replace('for duration in (.01,.1,1):','for duration in (1,):')
source=source.replace('simulate_diodes(x,sr,','simulate_stereo(np.column_stack((x,x)),sr,')
source=source.replace('VCA_DB_PER_V)',"frozen['sidechain_db_per_v'],control_tau=frozen['control_filter_tau_s'])")
source=source.replace('hardware-heldout-validation.json','hardware-full-grid-validation.json')
source=source.replace('if duration==.1:','if True:').replace('validation-{pid}.npz','full-grid-{pid}.npz')
source=source.replace("training='Frozen shared ramp calibration and physical release fits; see module docstring'","training='Diagnostic full 90-setting grid includes designated calibration examples; constants frozen, no refitting'")
source+='\nassert len(rows)==90\n'
exec(compile(source,str(root/'validate_hardware_compressor.py'),'exec'),{'__file__':str(root/'validate_hardware_compressor.py')})
