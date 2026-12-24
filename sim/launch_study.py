#!/usr/bin/env python3
"""The jack's 1.5 mm wide, 5.2 mm long pad (Amphenol 132289) as a line of its own, solved in two dimensions at 5.8 GHz.

    ~/.local/micromamba/envs/em/bin/python sim/launch_study.py      # writes sim/launch_study.json; 2 to 4 minutes

The ground is cut away under the pad down to a chosen layer (gen/copper.py, VOIDS). The jack's centre pin, 0.9 mm wide or so and soldered on top, is
not in the model: it lowers the impedance by an ohm or two [est]. The step at each end and the jack itself are not in it either. Computed, not measured."""
import cmath
import json
import math
import os
import sys
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from line_study import F, HERE, section                                 # noqa: E402

ORDER = ["In1.Cu", "In2.Cu", "In3.Cu", "In4.Cu", "B.Cu"]
W, L = 1.5, 5.2


def pad(c):
    gap, floor, void = c                                # ground beside it on the top; the first layer left whole; half width of the cut
    X = section(half=4.0)
    X.trace("F.Cu", -W / 2, W / 2, "S1")
    X.trace("F.Cu", -3.9, -W / 2 - gap, "GND")
    X.trace("F.Cu", W / 2 + gap, 3.9, "GND")
    for n in ORDER[:ORDER.index(floor)]:
        X.trace(n, -3.9, -void, "GND")
        X.trace(n, void, 3.9, "GND")
    X.plane(floor)
    a = X.solve(h_cu=0.015).at(F)
    z, e = float(a["z0"]), float(a["eeff"])
    t = cmath.tan(2 * math.pi * F * math.sqrt(e) / 3e11 * L)
    zin = z * (50 + 1j * z * t) / (z + 1j * 50 * t)
    return dict(gap=gap, floor=floor, void=void, z0=round(z, 1), eeff=round(e, 2), rl_db=round(-20 * math.log10(abs((zin - 50) / (zin + 50)) + 1e-9), 1))


if __name__ == "__main__":
    C = [(0.75, "B.Cu", 1.55), (0.75, "In4.Cu", 1.55), (0.75, "In3.Cu", 1.55), (0.5, "B.Cu", 1.25), (0.4, "B.Cu", 1.15), (0.3, "B.Cu", 1.05), (0.75, "B.Cu", 1.15), (0.5, "In4.Cu", 1.55)]
    with ProcessPoolExecutor(8) as p:
        R = list(p.map(pad, C))
    json.dump(dict(f=F, width=W, length=L, pads=R), open(os.path.join(HERE, "launch_study.json"), "w"), indent=1)
    for r in R:
        print("gap %.2f, cut down to %-6s half width %.2f: %5.1f ohm, eeff %.2f, return loss of the pad alone %.1f dB" % (r["gap"], r["floor"], r["void"], r["z0"], r["eeff"], r["rl_db"]))
