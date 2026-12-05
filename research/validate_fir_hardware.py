"""Held-out validation with frozen calibration and native-quality interpolation."""
from pathlib import Path
import sys
root=Path(__file__).parent
mode=sys.argv[1]
assert mode in ('heldout','music')
name='validate_hardware_compressor.py' if mode=='heldout' else 'validate_hardware_music.py'
source=(root/name).read_text().replace('hardware-calibration.json','hardware-fir-calibration.json')
if mode=='heldout':
 source=source.replace('from compare_hardware_dynamics import *','from compare_hardware_dynamics import *\nfrom compressor_fir_reference import simulate_stereo')
 source=source.replace('simulate_diodes(x,sr,','simulate_stereo(np.column_stack((x,x)),sr,')
 source=source.replace('VCA_DB_PER_V)',"frozen['sidechain_db_per_v'],control_tau=frozen['control_filter_tau_s'])")
 source=source.replace('hardware-heldout-validation.json','hardware-fir-heldout-validation.json').replace('validation-{pid}.npz','fir-validation-{pid}.npz')
 source+='\nassert len(rows)==54\n'
else:
 source=source.replace('from compressor_stereo import simulate_stereo','from compressor_fir_reference import simulate_stereo')
 source=source.replace('VCA_DB_PER_V)',"frozen['sidechain_db_per_v'])")
 source=source.replace('((False,False),(True,True))','((True,True),)')
 source=source.replace('stereo=link,hp=hp)',"stereo=link,hp=hp,control_tau=frozen['control_filter_tau_s'])")
 source=source.replace('hardware-music-validation.json','hardware-fir-music-validation.json').replace('music-{row[','fir-music-{row[')
 source+='\nassert len(results)==9\n'
exec(compile(source,str(root/name),'exec'),{'__file__':str(root/name)})
