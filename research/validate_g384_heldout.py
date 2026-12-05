"""Frozen held-out burst tests using the documented G384 detector revision."""
from pathlib import Path
root=Path(__file__).parent
source=(root/'validate_hardware_compressor.py').read_text()
source=source.replace('from compare_hardware_dynamics import *','from compare_hardware_dynamics import *\nfrom compressor_stereo import simulate_stereo')
source=source.replace('hardware-calibration.json','hardware-revision-calibration.json')
source=source.replace('simulate_diodes(x,sr,','simulate_stereo(np.column_stack((x,x)),sr,')
source=source.replace('VCA_DB_PER_V)',"frozen['sidechain_db_per_v'],control_tau=frozen['control_filter_tau_s'])")
source=source.replace('hardware-heldout-validation.json','hardware-g384-heldout-validation.json')
source=source.replace('validation-{pid}.npz','g384-validation-{pid}.npz')
exec(compile(source,str(root/'validate_hardware_compressor.py'),'exec'),{'__file__':str(root/'validate_hardware_compressor.py')})
