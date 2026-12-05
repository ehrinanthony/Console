"""Run the frozen music selection against the verified rack circuit revision."""
from pathlib import Path
root=Path(__file__).parent
source=(root/'validate_hardware_music.py').read_text()
source=source.replace('hardware-calibration.json','hardware-revision-calibration.json')
source=source.replace('VCA_DB_PER_V)',"frozen['sidechain_db_per_v'])")
source=source.replace('((False,False),(True,True))','((True,True),)')
source=source.replace('stereo=link,hp=hp)',"stereo=link,hp=hp,control_tau=frozen['control_filter_tau_s'])")
source=source.replace('hardware-music-validation.json','hardware-g384-music-validation.json')
source=source.replace('music-{row[','g384-music-{row[')
exec(compile(source,str(root/'validate_hardware_music.py'),'exec'),{'__file__':str(root/'validate_hardware_music.py')})
