"""Compare a fresh Tape strip with the same processor forced awake from frame zero."""
import ctypes as c
from pathlib import Path
import re
import numpy as np

root = Path(__file__).resolve().parents[1]
host = c.CDLL(str(root/'.cache/returns_eel.dll'))
host.start()
host.build.restype = c.c_char_p
host.param.restype = c.POINTER(c.c_double)
host.render.argtypes = [c.c_void_p, c.c_void_p, c.c_int]
source = (root/'Package/Effects/Ehrin/Console_Tape.jsfx').read_text()
chunks = re.split('@init|@slider|@block|@sample', source)
defaults = re.findall(r'(?m)^slider(\d+):([^<]+)<', source)
tone = np.random.default_rng(164).normal(0, .15, (2, 2048))
silence = np.zeros((2, 12345))


def put(name, value):
    host.param(name.encode())[0] = value


def play(data):
    left, right = data.copy()
    host.render(left.ctypes.data, right.ctypes.data, len(left))
    return np.stack((left, right))


def run(model, physical, force):
    host.clearvm()
    for i, code in enumerate([chunks[1], chunks[2], chunks[4]]):
        error = host.build(code.encode(), i)
        assert not error, error
    put('srate', 48000)
    for n, value in defaults:
        put('slider'+n, float(value))
    put('slider1', model)
    put('slider12', physical)
    host.setup(1)
    put('engaged', int(force))
    assert not play(silence).any()
    assert host.param(b'engaged')[0] == int(force)
    put('slider2', 4)
    host.setup(0)
    assert not play(silence[:, :512]).any()
    put('slider10', 1)
    host.setup(0)
    noise = play(silence[:, :512])
    assert noise.any()
    put('slider10', 0)
    host.setup(0)
    signal = play(tone)
    tail = play(silence)
    return np.hstack((noise, signal, tail))


for model in range(22):
    for physical in (0, 1):
        np.testing.assert_array_equal(run(model, physical, False), run(model, physical, True))
print('PASS: Tape idle timing, automation, noise sequence, signal and tails on all 22 models')


# Exercise a shared A800 strip with record histories that must separate
# without a discontinuity. Exchange is disabled in this offline VM.
def reel(data, independent, economy=0, local_only=0, stereo=1, physical=0):
    host.clearvm()
    for i, code in enumerate([chunks[1], chunks[2], chunks[4]]):
        error = host.build(code.encode(), i)
        assert not error, error
    put('srate', 48000)
    for n, value in defaults:
        put('slider'+n, float(value))
    for n, value in [(5,1.74),(11,1),(18,1),(20,stereo),(22,1.3),(26,100),(39,economy),(40,local_only),(12,physical)]:
        put('slider'+str(n), value)
    host.setup(1)
    put('independent', int(independent))
    assert host.param(b'shared')[0] == 1-local_only
    if local_only:
        assert host.param(b'pdc_delay')[0] == 7 + 240*physical
    else:
        put('shift', 512)
        put('pdc_delay', 519+240*physical)
    return play(data)

data = np.hstack((silence, np.repeat(tone[:1], 2, axis=0), tone, silence))
np.testing.assert_array_equal(reel(data, False), reel(data, True))
print('PASS: shared A800 mono to stereo transition')

one_sided=np.stack((tone[0],np.zeros_like(tone[0])))
for quality in (0,1):
    local=reel(one_sided,False,quality,1)
    shared=reel(one_sided,False,quality,0)
    assert abs(local[1]).max()>1e-5
    assert not reel(one_sided,False,quality,1,0)[1].any()
    np.testing.assert_array_equal(local[:,:-512],shared[:,512:])
    stereo=reel(data,False,quality,1)
    np.testing.assert_array_equal(stereo,reel(data,True,quality,1))
    assert np.isfinite(stereo).all()
np.testing.assert_array_equal(reel(data,False,1,1,1,1),reel(data,False,0,1,1,1))
print('PASS: A800 Economy, Physical override, local stereo bleed, mono isolation and delay')
