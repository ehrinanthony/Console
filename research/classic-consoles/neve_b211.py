"""Small-signal reference for Neve drawing D/10048 (B211 presence network)."""
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "libs"), str(HERE.parent)]
import numpy as np
from scipy import signal
from spice_reference import Spice

# H, M, J use the lower three taps. S uses two capacitors in parallel.
# Upper winding and lower taps are nominal replacement-inductor values.
TAPS = [(360, 2., 100e-9), (700, 1., 47e-9), (1600, .45, 22e-9),
        (3200, .2, 12.2e-9), (4800, .2, 4.7e-9), (7200, .2, 2.42e-9)]


class Presence:
    def __init__(self, tap, position, coil_loss):
        self.label, self.l, self.c = tap
        self.x = position
        self.loss = coil_loss

    def spice(self, output):
        # Inverting amplifier and independent input/output halves of the pot.
        return f"""B211 presence stage
Vsource in 0 AC 1
Rin in midpoint 6800
Rfb out midpoint 6800
Rsum midpoint inv 8200
Eamp out 0 0 inv 1e8
Rfeed inv coil 2700
Lselect coil winding {self.l}
Rloss winding cap {self.loss}
Cselect cap w {self.c}
Rleft in w {max(1e-6, 10000*self.x)}
Rright w out {max(1e-6, 10000*(1-self.x))}
.ac dec 80 10 80000
.end"""

    def analog(self):
        # Thevenin reduction at the wiper. Normalize the stage's polarity.
        r = 2700 + self.loss + 10000*self.x*(1-self.x)
        k = 2*(8200 + 6800/2)
        return [self.l, r+k*(1-self.x), 1/self.c], [self.l, r+k*self.x, 1/self.c]


def validate():
    spice = Spice()
    rows = []
    for tap in TAPS:
        for x in (.01, .25, .5, .75, .99):
            stage = Presence(tap, x, 150.)  # sensitivity assumption, not measured DCR
            f, circuit = spice.ac(stage, "out")
            b, a = stage.analog()
            h = np.polyval(b, 2j*np.pi*f)/np.polyval(a, 2j*np.pi*f)
            error = float(np.max(abs(h + circuit)))
            assert error < 2e-5, (tap, x, error)
            rows.append(dict(marking_hz=tap[0], pot=x, max_complex_error=error))
    result = dict(reference="D/10048 ideal amplifier; 150 ohm assumed winding loss",
                  settings=len(rows), worst_complex_error=max(r["max_complex_error"] for r in rows),
                  nominal_resonances_hz=[round(1/(2*np.pi*np.sqrt(l*c)),1) for _,l,c in TAPS])
    print(json.dumps(result, indent=2))
    (HERE/"neve-b211-results.json").write_text(json.dumps(result,indent=2)+"\n")


if __name__ == "__main__":
    validate()
