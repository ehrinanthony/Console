"""Compare one user-supplied dry/wet pair. Never infer transfer curves from different takes.

Usage: python research/custom_reference_pair.py dry.wav wet.wav [--shelf]
Requires numpy, scipy and soundfile. Use --shelf only for isolated high shelves.
"""
import argparse
import numpy as np
import soundfile as sf
from scipy import optimize, signal


def compare(dry, wet):
    a, rate = sf.read(dry, always_2d=True, dtype="float32")
    b, other_rate = sf.read(wet, always_2d=True, dtype="float32")
    if other_rate != rate or a.shape[1] != b.shape[1]:
        raise ValueError("Both sources need the same sample rate and channel count")
    n = min(len(a), len(b), rate * 8)
    corr = signal.correlate(b[:n, 0], a[:n, 0], method="fft")
    lag = int(np.argmax(abs(corr))) - n + 1
    a = a[max(0, -lag):]
    b = b[max(0, lag):]
    n = min(len(a), len(b))
    a, b = a[:n], b[:n]
    if n < 16384 or not np.any(a) or not np.any(b):
        raise ValueError("Insufficient overlap or silent audio")
    print("Lag in frames", lag, "Correlation", np.sum(a*b)/np.sqrt(np.sum(a*a)*np.sum(b*b)))
    f, x = signal.welch(a[:, 0], rate, nperseg=16384)
    _, y = signal.welch(b[:, 0], rate, nperseg=16384)
    for h in np.geomspace(26, 16000, 60):
        mask = (f > h*.947) & (f < h*1.056) & (x > x.max()*1e-7)
        if mask.any():
            yield h, np.median(10*np.log10(np.maximum(y[mask]/x[mask], 1e-16)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dry")
    parser.add_argument("wet")
    parser.add_argument("--shelf", action="store_true")
    args = parser.parse_args()
    points = list(compare(args.dry, args.wet))
    print("Hz,relative_dB")
    for freq, delta in points:
        print(f"{freq:.2f},{delta:.3f}")
    if args.shelf:
        hz, db = np.array(points).T

        def residual(params):
            mid, gain, offset = params
            ratio = 10**(gain/20)
            u = (hz/mid)**2
            return 10*np.log10((1+u*ratio)/(1+u/ratio)) + offset - db

        fit = optimize.least_squares(residual, [2000, 9, -1.5],
                                     bounds=([20, -24, -60], [30000, 24, 60]))
        print("Midpoint Hz, gain dB, offset dB", fit.x)

