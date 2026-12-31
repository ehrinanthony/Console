"""Build the wet-only OpenAIR Hall bank. Run python tools/prepare_hall.py .cache
with the three original stereo WAV files in that directory. See
Package/Effects/Ehrin/OpenAIR-Hall-LICENSE.txt. Requires numpy, scipy, soundfile.
"""
import hashlib
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import butter, resample_poly, sosfilt

OUT = Path(__file__).resolve().parents[1]/'Package/Effects/Ehrin/OpenAIR_Hall.wav'
# First arrival in native frames, output length in 48 kHz frames, SHA-256.
SOURCES = [
    ('usina_main_s1_p5.wav', 4812, 104000, '8368cee92e3c27fb0cf246ad0bad0a4a79520d10b8084e20b47c0de4e1872a4d'),
    ('st_georges_medium.wav', 1944, 142800, 'cad17609d49b025a06204b0cb248a38717327f9d1d3c16fc4954ecc0cb0a33b3'),
    ('1a_marble_hall.wav', 30, 216000, '951b9c4dcac29421787211cb99ba75c8e792d7727f63dc4579755f70f5bad000'),
]


def prepare(folder, name, start, length, checksum):
    path = folder/name
    assert hashlib.sha256(path.read_bytes()).hexdigest() == checksum
    data, rate = sf.read(path)
    ir = resample_poly(data[start:], 48000, rate, axis=0)[:length]
    assert ir.shape == (length, 2)
    # Keep the native arrival spacing after suppressing the direct pulse.
    ir[:480] = 0
    ir[480:720] *= np.sin(np.linspace(0, np.pi/2, 240))[:, None]**2
    ir = sosfilt(butter(3, 85, fs=48000, btype='highpass', output='sos'), ir, axis=0)
    # Elveden settles into steady background noise after the useful decay.
    fade = 24000 if name.startswith('1a_') else 3600
    ir[-fade:] *= np.cos(np.linspace(0, np.pi/2, fade))[:, None]**2
    # Calibrate each stereo pair through Hall's default HP and damping poles.
    f = np.fft.rfftfreq(384000, 1/48000)
    z = np.exp(-2j*np.pi*f/48000)
    h, t = np.exp(-2*np.pi*np.array([65,15700*np.exp(-2.25*.60)])/48000)
    poles = h*(1-z)/(1-h*z)*(1-t)/(1-t*z)
    power = np.mean(abs(np.fft.rfft(ir, n=384000, axis=0))**2, axis=1)*abs(poles)**2
    return ir/np.sqrt(np.average(power, weights=((f>60)&(f<12000))/np.maximum(1,f)))


if __name__ == '__main__':
    bank = np.concatenate([prepare(Path(sys.argv[1]), *s) for s in SOURCES])
    assert bank.shape == (462800, 2) and abs(bank).max() < 1
    sf.write(OUT, bank, 48000, subtype='PCM_24')
