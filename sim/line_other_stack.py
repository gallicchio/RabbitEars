#!/usr/bin/env python3
"""The module's 5.8 GHz line widths on its own stack and on JLCPCB's JLC08161H-7628 (8 layers, 1.6 mm). For a line over In1 only the top prepreg differs, 0.2084 and 0.2104 mm.

    ~/.local/micromamba/envs/em/bin/python sim/line_other_stack.py       # 45 s; computed, not measured"""
import os, sys
from concurrent.futures import ProcessPoolExecutor
for k in ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "OMP_NUM_THREADS"): os.environ[k] = "1"
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "em_lib"), os.path.join(HERE, "..", "gen")]
def one(c):
    import stack, xsec
    h, w, s = c; st = [(n, k, (h if n == "d1" else t), f, e) for n, k, t, f, e in stack.xsec()]
    X = xsec.Section(mask=True, half_width=3.0, stack=st)
    X.trace("F.Cu", -w / 2, w / 2, "S1"); X.trace("F.Cu", -2.9, -w / 2 - s, "GND"); X.trace("F.Cu", w / 2 + s, 2.9, "GND"); X.plane("In1.Cu")
    a = X.solve(h_cu=0.006).at(5.8e9); return c, float(a["z0"]), float(a["eeff"])
C = [(h, w, 0.20) for h in (0.2084, 0.2104) for w in (0.22, 0.25, 0.28, 0.30, 0.32)]
with ProcessPoolExecutor(10) as p: R = {c: (z, e) for c, z, e in p.map(one, C)}
for w in (0.22, 0.25, 0.28, 0.30, 0.32): print("%.2f mm: %.2f ohm on 0.2084, %.2f on 0.2104; eeff %.3f, %.3f" % (w, R[(0.2084, w, 0.2)][0], R[(0.2104, w, 0.2)][0], R[(0.2084, w, 0.2)][1], R[(0.2104, w, 0.2)][1]))
