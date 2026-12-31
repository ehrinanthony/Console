"""Run the limiter DSP in the same WDL VM as effect_returns_audio.py."""
import ctypes as c
from pathlib import Path
import re
import numpy as np

root = Path(__file__).resolve().parents[1]
vm = c.CDLL(str(root / '.cache/returns_eel.dll'))
vm.start()
vm.build.restype = c.c_char_p
vm.param.restype = c.POINTER(c.c_double)
vm.render.argtypes = [c.c_void_p, c.c_void_p, c.c_int]
src = (root / 'Package/Effects/Ehrin/custom_comp_True_Peak_Limit.jsfx').read_text()
_, init, sliders, block, sample, _ = re.split('@init|@slider|@block|@sample|@gfx', src)

# The standalone VM lacks REAPER's native dot product.
init = init.replace('mem_multiply_sum(h,t,32)', '+'.join(f'h[{i}]*t[{i}]' for i in range(32)))

def start(rate):
    vm.clearvm()
    for i, code in enumerate((init, sliders + block, sample)):
        err = vm.build(code.encode(), i)
        assert not err, err
    vm.param(b'srate')[0] = rate
    vm.param(b'slider2')[0] = -3
    vm.setup(1)
    delay = int(vm.param(b'pdc_delay')[0])
    assert delay == int(np.ceil(.005 * rate)) + 32
    return delay

def render(left, right):
    l, r = left.copy(), right.copy()
    vm.render(l.ctypes.data, r.ctypes.data, len(l))
    assert np.isfinite(l).all() and np.isfinite(r).all()
    return l, r

for sr in (44100, 48000, 96000, 192000):
    delay = start(sr)
    # A right-channel transient must not cause a step in the left channel.
    x = np.full(sr // 2, .25)
    y = np.zeros_like(x)
    y[sr // 10::sr // 8] = 4
    l, r = render(x, y)
    step = abs(np.diff(l[delay:])).max()
    print(sr, 'largest gain step', step / .25)
    assert step / .25 < 1 / (delay - 32)
    assert .6 < abs(r).max() <= 10**(-3/20)
    assert vm.param(b'held')[0] <= 10**(-3/20)
    assert np.array_equal(np.flatnonzero(r), np.flatnonzero(y) + delay)
    start(sr)
    tone = .3 * np.sin(np.arange(sr) * (2*np.pi*997/sr))
    l, r = render(tone, -tone)
    assert np.array_equal(l[delay:], tone[:-delay]) and np.array_equal(r, -l)
    assert not l[:delay].any()
