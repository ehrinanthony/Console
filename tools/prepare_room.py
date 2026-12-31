"""Build the wet-only stereo Room bank from the four OpenAIR WAVs.
Run python tools/prepare_room.py .cache after downloading the files listed
in Package/Effects/Ehrin/OpenAIR-Room-LICENSE.txt. Requires numpy, scipy,
and soundfile. The JSFX reads four consecutive 57600-frame responses.
"""
import hashlib
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import butter, resample_poly, sosfilt

OUT = Path(__file__).resolve().parents[1]/'Package/Effects/Ehrin/OpenAIR_Room.wav'
# First direct pulse, in source frames. The largest W peak in Genesis is
# actually the first strong reflection, 2.5 ms after the direct arrival.
SOURCES = [
    ('snare_ir.wav', 754, 'c844570f434497c4e31ea47f13fb0409845dd0a4b2d28d0c8ef616c179309bec'),
    ('s1r4.wav', 3639, '1724204d8a5dacce4451766f243101464cb04989e268202f2e4c26aebebed506'),
    ('18a_smoking_room.wav', 363, '90de9e72cbfc796bf91e5662d44b6a5124a261d2ff260926160007faebdde9e9'),
    ('councilchamber_s1_r1_ir_1_96000.wav', 497, 'c2843a4c83adbb65d0ae6d8b1f2dbd55b0f2763fec05cd98190b9ad429d6b5f6'),
]


def prepare(folder, name, direct, digest):
    path = folder/name
    assert hashlib.sha256(path.read_bytes()).hexdigest() == digest
    audio, rate = sf.read(path)
    if audio.shape[1]==4:
        # Coincident virtual microphones aimed 60 degrees left and right.
        w, x, y, _ = audio[direct:].T
        mid = np.sqrt(2)*w + .5*x
        side = np.sqrt(.75)*y
        stereo = np.column_stack((mid+side, mid-side))
    else:
        # Elveden was recorded with a stereo pair.
        stereo = audio[direct:]
    # Keep each measured tail through its fade into the noise floor.
    length = 52800 if audio.shape[1]==2 else 57600 if name.startswith('council') else 30000
    stereo = resample_poly(stereo, 48000, rate, axis=0)[:length]
    # Leave time zero at the direct arrival, suppress the direct path,
    # and fade in before the first strong reflections.
    stereo[:96] = 0
    stereo[96:116] *= np.sin(np.linspace(0, np.pi/2, 20))[:, None]**2
    stereo = sosfilt(butter(3, 90, fs=48000, btype='highpass', output='sos'), stereo, axis=0)
    # Limit side energy on unusually wide captures to keep the mono sum stable.
    m, s = stereo.mean(axis=1), (stereo[:, 0]-stereo[:, 1])/2
    s *= min(1, .78*np.linalg.norm(m)/np.linalg.norm(s))
    stereo = np.column_stack((m+s, m-s))
    fade = 1200 if length==30000 else 7200
    stereo[-fade:] *= np.linspace(1, 0, fade)[:, None]
    stereo = np.pad(stereo, ((0,57600-len(stereo)),(0,0)))
    # Match energy against pink input through the default return filters.
    f = np.fft.rfftfreq(len(stereo), 1/48000)
    z = np.exp(-2j*np.pi*f/48000)
    h, t = np.exp(-2*np.pi*np.array([115,14000*np.exp(-2.25*.50)])/48000)
    filt = h*(1-z)/(1-h*z)*(1-t)/(1-t*z)
    energy = np.mean(abs(np.fft.rfft(stereo, axis=0))**2, axis=1)*abs(filt)**2
    gain = np.sqrt(np.average(energy, weights=((f>60)&(f<12000))/np.maximum(1,f)))
    stereo /= gain
    # Calibrate the late-only weights used in Roominator at neutral Tone.
    u = np.clip((np.arange(57600)-2400)/720,0,1)
    late = stereo*(u*u*(3-2*u))[:,None]
    h,t = np.exp(-2*np.pi*np.array([100,1500*10**.5])/48000)
    filt = h*(1-z)/(1-h*z)*(1-t)/(1-t*z)
    weights = abs(filt)**2*((f>60)&(f<12000))/np.maximum(1,f)
    power = np.mean(abs(np.fft.rfft(late,axis=0))**2,axis=1)
    print(name,'Roominator late ratio',np.sqrt(np.average(power,weights=weights)))
    return stereo,np.sqrt(np.average(power,weights=weights))


def reflection_table(bank, levels):
    """Print the five late-power rows used in Roominator.jsfx."""
    u = np.clip((np.arange(57600)-2400)/720,0,1)
    late = bank.reshape(4,-1,2)*(u*u*(3-2*u))[None,:,None]
    late *= .5/np.array(levels)[:,None,None]
    f = np.fft.rfftfreq(96000,1/48000)
    use = (f>60)&(f<12000)
    spectrum = np.fft.rfft(late,96000,axis=1)[:,use,:]
    z = np.exp(-2j*np.pi*f[use]/48000)
    pink = 1/f[use]
    for i in range(5):
        h,t = np.exp(-2*np.pi*np.array([100,1500*10**(i/4)])/48000)
        filt = h*(1-z)/(1-h*z)*(1-t)/(1-t*z)
        weights = pink*abs(filt)**2/pink.sum()
        power = np.sum(weights*np.mean(abs(spectrum)**2,axis=2),axis=1)
        cross = np.sum(weights*np.mean((spectrum[:-1]*spectrum[1:].conj()).real,axis=2),axis=1)
        print(f'row({i},'+','.join(f'{v:.6f}' for v in [*power,*cross])+');')


if __name__ == '__main__':
    responses,levels = zip(*(prepare(Path(sys.argv[1]), *s) for s in SOURCES))
    data = np.concatenate(responses)
    assert data.shape == (230400, 2) and abs(data).max() < 1
    sf.write(OUT, data, 48000, subtype='PCM_24')

    reflection_table(sf.read(OUT)[0],levels)
