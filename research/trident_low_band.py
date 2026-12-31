"""Compare rendered A-Range impulses against local hardware pairs.

Usage: python research/trident_low_band.py impulse_folder kick_dry kick_wet snare_dry snare_wet vocal_dry vocal_wet
See docs/Trident-Low-Band.md for filenames, settings and source.
"""
import argparse
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy import signal


def transfer(dry, wet):
    x, sr = sf.read(dry, always_2d=True)
    y, other = sf.read(wet, always_2d=True)
    if other != sr or len(x) != len(y):
        raise ValueError("Expected synchronous equal-length takes")
    f, xx = signal.welch(x[:, 0], sr, nperseg=32768)
    _, yy = signal.welch(y[:, 0], sr, nperseg=32768)
    _, xy = signal.csd(x[:, 0], y[:, 0], sr, nperseg=32768)
    valid = (abs(xy)**2 > .93 * xx * yy) & (xx > xx.max()*1e-7)
    for h in np.geomspace(18, 1100, 70):
        m = valid & (abs(f-h) < max(.75, .03*h))
        if m.any():
            yield f[m].mean(), np.mean(xy[m]/xx[m])


def impulse(path, freq):
    x, sr = sf.read(path, always_2d=True)
    y = x[:, 0]
    n = np.arange(len(y)) - sr//4
    keep = (n >= 0) & (n < sr//2)
    return np.array([np.dot(y[keep], np.exp(-2j*np.pi*f/sr*n[keep])) for f in freq])/.09


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    parser.add_argument('takes', nargs=6)
    args = parser.parse_args()
    for i, (eq, hp) in enumerate([('BD','25'), ('SD','100'), ('VO','100')]):
        f, ref = map(np.array, zip(*transfer(*args.takes[i*2:i*2+2])))
        actual = impulse(args.folder/f'eq{eq}.wav', f)*impulse(args.folder/f'hp{hp}.wav', f)
        err = 20*np.log10(abs(actual/ref))
        print(eq, 'minimum Hz', round(f.min(), 1))
        for top in (200, 600, 1100):
            m = f <= top
            print('through', top, 'Hz, bins', m.sum(), 'centered RMS dB', round(err[m].std(), 3))

