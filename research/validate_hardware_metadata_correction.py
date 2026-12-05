"""Re-evaluate the explicit p059 metadata error without tuning any DSP."""
from pathlib import Path
import json,re
root=Path(__file__).parent
audit=json.loads((root/'hardware-metadata-audit.json').read_text())
assert len(audit['discrepancies'])==1
source=(root/'validate_hardware_compressor.py').read_text()
source=source.replace('hardware-calibration.json','hardware-fir-calibration.json')
source=source.replace('from compare_hardware_dynamics import *','from compare_hardware_dynamics import *\nfrom compressor_fir_reference import simulate_stereo\nmeta=[dict(m, R_fast_ohms=560000.) if m["permutation_id"]=="p059" else m for m in meta]')
source=re.sub(r'^ids=\([^\n]+\)',"ids=('p059',)",source,flags=re.M)
source=source.replace('for duration in (.01,.1,1):','for duration in (1,):')
source=source.replace('simulate_diodes(x,sr,','simulate_stereo(np.column_stack((x,x)),sr,')
source=source.replace('VCA_DB_PER_V)',"frozen['sidechain_db_per_v'],control_tau=frozen['control_filter_tau_s'])")
source=source.replace('hardware-heldout-validation.json','hardware-p059-corrected-validation.json')
source=source.replace('if duration==.1:','if True:').replace('validation-{pid}.npz','corrected-grid-{pid}.npz')
exec(compile(source,str(root/'validate_hardware_compressor.py'),'exec'),{'__file__':str(root/'validate_hardware_compressor.py')})
original=json.loads((root/'hardware-full-grid-validation.json').read_text())
corrected=json.loads((root/'hardware-p059-corrected-validation.json').read_text())['rows'][0]
result=dict(original,metadata_correction=audit['discrepancies'],rows=[corrected if r['permutation']=='p059' else r for r in original['rows']])
assert len(result['rows'])==90
(root/'hardware-full-grid-corrected-validation.json').write_text(json.dumps(result,indent=2))
