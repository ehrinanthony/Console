"""Additional reserved music stress checks with all constants frozen."""
from pathlib import Path
root=Path(__file__).parent
source=(root/'validate_hardware_music.py').read_text()
source=source.replace('hardware-calibration.json','hardware-fir-calibration.json')
source=source.replace('from compressor_stereo import simulate_stereo','from compressor_fir_reference import simulate_stereo')
source=source.replace('VCA_DB_PER_V)',"frozen['sidechain_db_per_v'])")
source=source.replace('((False,False),(True,True))','((True,True),)')
source=source.replace('stereo=link,hp=hp)',"stereo=link,hp=hp,control_tau=frozen['control_filter_tau_s'])")
source=source.replace('music-validation-selection.json','fast-music-validation-selection.json')
source=source.replace('hardware-music-validation.json','hardware-fast-music-validation.json').replace('music-{row[','fast-music-{row[')
source=source.replace('e=aligned-measured', '''e=aligned-measured
        over=abs(e)>1.;edges=np.diff(np.r_[False,over,False].astype(int))
        lengths=np.flatnonzero(edges==-1)-np.flatnonzero(edges==1)
        longest=float(lengths.max()/sr*1000) if len(lengths) else 0.''')
source=source.replace('mean_error_db=float(e.mean()),','mean_error_db=float(e.mean()),fraction_above_1db=float(np.mean(over)),longest_above_1db_ms=longest,worst_time_s=float(np.argmax(abs(e))/sr),')
source+='\nassert len(results)==9\n'
exec(compile(source,str(root/'validate_hardware_music.py'),'exec'),{'__file__':str(root/'validate_hardware_music.py')})
