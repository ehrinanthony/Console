"""Hardware-only diagnostic; never aligns by minimizing model error."""
from pathlib import Path
root=Path(__file__).parent
ids=sorted(p.name for p in (root/'hardware-data/calibration_signals/audio_out').iterdir() if p.is_dir())
source=(root/'inspect_capture_alignment.py').read_text()
source=source.replace("('p000','p009','p018','p021','p082')",repr(tuple(ids)))
source=source.replace('hardware-capture-alignment.json','hardware-permutation-capture-alignment.json')
exec(compile(source,str(root/'inspect_capture_alignment.py'),'exec'),{'__file__':str(root/'inspect_capture_alignment.py')})
