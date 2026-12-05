"""All slow-attack settings: frozen calibrated circuit, no further fitting."""
from pathlib import Path
import json,re
root=Path(__file__).parent
ids=json.loads((root/'hardware-data/extended-validation-selection.json').read_text())['permutations']
source=(root/'validate_hardware_compressor.py').read_text()
source=source.replace('hardware-calibration.json','hardware-fir-calibration.json')
source=source.replace('from compare_hardware_dynamics import *','from compare_hardware_dynamics import *\nfrom compressor_fir_reference import simulate_stereo')
source=re.sub(r'^ids=\([^\n]+\)',f'ids={tuple(ids)!r}',source,flags=re.M)
source=source.replace('simulate_diodes(x,sr,','simulate_stereo(np.column_stack((x,x)),sr,')
source=source.replace('VCA_DB_PER_V)',"frozen['sidechain_db_per_v'],control_tau=frozen['control_filter_tau_s'])")
source=source.replace('hardware-heldout-validation.json','hardware-extended-heldout-validation.json').replace('validation-{pid}.npz','extended-validation-{pid}.npz')
source+='\nassert len(rows)==45\n'
exec(compile(source,str(root/'validate_hardware_compressor.py'),'exec'),{'__file__':str(root/'validate_hardware_compressor.py')})
