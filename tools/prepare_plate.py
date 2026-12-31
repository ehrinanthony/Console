"""Build the stereo Plate kernel from the Hopkins EMT 140 bonus ZIP.
Usage: python tools/prepare_plate.py .cache/HopkinsEMT140.zip
Requires numpy, scipy and soundfile. See THIRD_PARTY_NOTICES.md.
"""
import io
import sys
import zipfile
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import butter, sosfilt

RATE = 48000
OUT = Path(__file__).resolve().parents[1]/'Package/Effects/Ehrin/Hopkins_EMT140.wav'


def capture(archive, setting):
    x, rate = sf.read(io.BytesIO(archive.read(f'EMT 140 Medium {setting}.wav')))
    assert rate == RATE and x.shape[1] == 2
    # Suppress LF rumble and the persistent ultrasonic noise in the captures
    # without changing playback speed or lifting the noise floor.
    x = sosfilt(butter(8, [72, 14500], fs=rate, btype='bandpass', output='sos'), x, axis=0)
    x[-960:] *= np.linspace(1, 0, 960)[:, None]
    return x/np.sqrt(np.sum(x*x)/2)


if __name__ == '__main__':
    with zipfile.ZipFile(sys.argv[1]) as pack:
        short, long = (capture(pack, n) for n in (3, 5))
        assert (len(short), len(long)) == (226304, 352768)
        # Two independent responses packed end to end, never played in sequence.
        sf.write(OUT, np.concatenate((short, long)), RATE, subtype='PCM_24')
