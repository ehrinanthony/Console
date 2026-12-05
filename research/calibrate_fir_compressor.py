from pathlib import Path
root=Path(__file__).parent
source=(root/'calibrate_g384_revision.py').read_text()
source=source.replace('from compressor_stereo import simulate_stereo','from compressor_fir_reference import simulate_stereo')
source=source.replace('hardware-revision-calibration.json','hardware-fir-calibration.json')
source=source.replace("result.update(input_calibration_db=","result.update(interpolation='8x centered polyphase half-band FIR, same kernels as native processing',input_calibration_db=")
exec(compile(source,str(root/'calibrate_g384_revision.py'),'exec'),{'__file__':str(root/'calibrate_g384_revision.py')})
