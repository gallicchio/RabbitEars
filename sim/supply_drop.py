#!/usr/bin/env python3
"""The 3.3 V on In2 from the load switch's vias to the power amplifier's, on the board as routed: a grid of resistors, 0.42 A.

    ~/.local/micromamba/envs/em/bin/python sim/supply_drop.py           a few seconds

Copper 0.0152 mm (gen/stack.py) at 20 C, and at 70 C. The ground's way back, the vias and the short pours on the outside are not in it. Computed."""
import json
import os
import subprocess
import sys

import numpy as np
from matplotlib.path import Path
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import spsolve

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import kienv                                                            # noqa: E402

READ = r"""
import json, sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); m = pcbnew.ToMM; out = dict(poly=[], vias=[])
for z in b.Zones():
    if z.GetNetname() == "3V3" and not z.GetIsRuleArea() and z.IsOnLayer(pcbnew.In2_Cu):
        f = z.GetFilledPolysList(pcbnew.In2_Cu)
        out["poly"] += [[(m(f.Outline(i).CPoint(k).x) - 120, m(f.Outline(i).CPoint(k).y) - 80) for k in range(f.Outline(i).PointCount())] for i in range(f.OutlineCount())]
for t in b.GetTracks():
    if t.Type() == pcbnew.PCB_VIA_T and t.GetNetname() == "3V3":
        out["vias"].append((m(t.GetPosition().x) - 120, m(t.GetPosition().y) - 80))
print("JSON" + json.dumps(out))
"""
S = 0.08                                                # mm, the grid
I_PA = 0.42                                             # A, sim/chain_budget.py [est]
RHO = 1.72e-8


def main():
    r = subprocess.run(list(kienv.python()) + ["-c", READ, os.path.join(ROOT, "hardware", "RabbitEars.kicad_pcb")], capture_output=True, text=True)
    d = json.loads([ln for ln in r.stdout.splitlines() if ln.startswith("JSON")][0][4:])
    xs, ys = np.arange(5.5, 43, S), np.arange(-5.6, 5.6, S)
    X, Y = np.meshgrid(xs, ys)
    P = np.c_[X.ravel(), Y.ravel()]
    on = np.zeros(len(P), bool)
    for p in d["poly"]:
        on |= Path(p).contains_points(P)
    src = [v for v in d["vias"] if 8.8 < v[0] < 11.2 and -0.4 < v[1] < 1.5]
    pa = [v for v in d["vias"] if 37 < v[0] < 40.5 and -1.0 < v[1] < 1.3]
    near = lambda vs: np.any([np.hypot(P[:, 0] - x, P[:, 1] - y) < 0.2 for x, y in vs], axis=0)      # noqa: E731
    a, z = near(src), near(pa)
    on |= a | z
    idx = -np.ones(len(P), int)
    idx[on] = np.arange(on.sum())
    G = 1.52e-5 / RHO                                   # a square's conductance
    nx = len(xs)
    i = np.arange(len(P))
    e = [(i[(i % nx) < nx - 1], 1), (i[: len(P) - nx], nx)]
    A, B = np.concatenate([k[on[k] & on[k + s]] for k, s in e]), np.concatenate([(k + s)[on[k] & on[k + s]] for k, s in e])
    A, B, n = idx[A], idx[B], on.sum()
    M = coo_matrix((np.r_[np.full(len(A), -G)] * 1.0, (A, B)), (n, n))
    M = M + M.T
    M = M.tolil()
    M.setdiag(-np.asarray(M.sum(axis=1)).ravel() + np.where(a[on], 1e6, 0) + 1e-9)
    rhs = np.zeros(n)
    rhs[z[on]] = -I_PA / z.sum()
    v = spsolve(M.tocsc(), rhs)
    drop = -v[z[on]]
    print("%d vias from the load switch, %d at the power amplifier" % (len(src), len(pa)))
    print("3.3 V on In2, %.2f A: %.1f mV at 20 C, %.1f mV at 70 C (worst via %.1f mV); %.0f milliohm" % (I_PA, 1e3 * drop.mean(), 1.197e3 * drop.mean(), 1e3 * drop.max(), 1e3 * drop.mean() / I_PA))


main()
