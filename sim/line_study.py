#!/usr/bin/env python3
"""The board's 50 ohm line and 100 ohm pair on JLCPCB's JLC06101H-7628A (gen/stack.py), solved in two dimensions.

    ~/.local/micromamba/envs/em/bin/python sim/line_study.py        # writes sim/line_study.json

em_lib/xsec.py is DroneChirp-TXR's solver, copied from BenchRF: causal dielectrics, JLCPCB's mask, rough copper. Computed, not measured."""
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
for k in ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "OMP_NUM_THREADS"):
    os.environ[k] = "1"
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "em_lib"), os.path.join(os.path.dirname(HERE), "gen")]
F = 5.8e9


def section(half=3.0):
    import stack
    import xsec
    return xsec.Section(mask=True, half_width=half, stack=stack.xsec())


def line(c):
    w, s = c
    X = section()
    X.trace("F.Cu", -w / 2, w / 2, "S1")
    X.trace("F.Cu", -2.9, -w / 2 - s, "GND")
    X.trace("F.Cu", w / 2 + s, 2.9, "GND")
    X.plane("In1.Cu")
    a = X.solve(h_cu=0.006).at(F)
    return dict(w=w, gap=s, z0=round(float(a["z0"]), 2), eeff=round(float(a["eeff"]), 3), db_mm=round(float(a["a_db_mm"]), 4))


if __name__ == "__main__":
    with ProcessPoolExecutor(6) as p:
        R = list(p.map(line, [(w, s) for w in (0.20, 0.25, 0.30, 0.32, 0.34) for s in (0.15, 0.20, 0.25)]))
    json.dump(dict(f=F, lines=R), open(os.path.join(HERE, "line_study.json"), "w"), indent=1)
    for r in R:
        print("w %.2f gap %.2f: %.1f ohm, eeff %.2f, %.4f dB/mm at 5.8 GHz" % (r["w"], r["gap"], r["z0"], r["eeff"], r["db_mm"]))
