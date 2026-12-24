"""Independent multi-layer DC drop screen; mA into copper sheet model -> mV.

Supply, return and pin locations from metal.py, temperature fixed, ideal equipotential
contact spots. No host impedance, contact R, device dynamics or chassis conduction.
"""
import math
import sys

import numpy as np
import pyamg
import scipy.sparse as sp
from scipy.sparse.linalg import cg
import shapely as sh

from metal import cu, placed, vias, layers

step = float(sys.argv[1]) if len(sys.argv) > 1 else .060
xs, ys = np.arange(.025, 53.3, step), np.arange(-7.113, 7.12, step)
z = np.array([0, .2335, .3787, .6023, .7475, .981])
thick = [.035, .0152, .0152, .0152, .0152, .035]
rho = 1.72e-5 * 1.197  # ohm mm at 70 C


def pin(ref):
    name, num = ref.split(".")
    pads = [p for p in placed["parts"][name]["pads"] if p[0] == int(num)]
    _, net, x, y, w, h, face = max(pads, key=lambda p: p[4] * p[5])
    if name == "J1":
        x = 2.8
    return net, layers.index(face+".Cu"), x, y, min(.12, min(w, h) * .39)


def solve(src, loads, monitor=()):
    net = pin(src[0])[0]
    ids = np.full((6, len(ys), len(xs)), -1, dtype=np.int32)
    start = 0
    edges = []
    for i, l in enumerate(layers):
        g = cu.get((l, net))
        if g is None:
            continue
        sh.prepare(g)
        ok = sh.intersects_xy(g, xs[None, :], ys[:, None])
        ids[i, ok] = np.arange(start, start + ok.sum())
        start += ok.sum()
        for a in (ids[i], ids[i].T):
            u, v = a[:-1], a[1:]
            pair = (u >= 0) & (v >= 0)
            edges.append((u[pair], v[pair], np.full(pair.sum(), thick[i] / rho)))

    def patch(l, x, y, r):
        xx, yy = np.where(abs(xs - x) <= r)[0], np.where(abs(ys - y) <= r)[0]
        a = ids[l][np.ix_(yy, xx)]
        pick = (xs[xx] - x)**2 + (ys[yy, None] - y)**2 <= r*r
        return a[pick & (a >= 0)]

    # Each barrel connects six equipotential rings, linked by vertical wall resistance.
    for n, x, y, _, d in vias:
        if n != net:
            continue
        for i in range(6):
            a = patch(i, x, y, d / 2 + .01)
            assert len(a)
            edges.append((a, np.full_like(a, start+i), np.full(len(a), 2e3)))
        a = np.arange(start, start+5)
        edges.append((a, a+1, math.pi * (d + .020) * .020 / (rho * np.diff(z))))
        start += 6
    a, b, g = [np.concatenate(t) for t in zip(*edges)]
    W = sp.coo_matrix((g, (a, b)), shape=(start, start)).tocsr()
    W += W.T
    diag = W @ np.ones(start)
    load = np.zeros((start, 3))
    taps = {}
    for ref in list(src) + list(loads) + list(monitor):
        n, i, x, y, r = pin(ref)
        patch_id = patch(i, x, y, r)
        assert n == net and len(patch_id), (ref, n, net)
        taps[ref] = patch_id
        if ref in src:
            diag[patch_id] += 5e4
        if ref in loads:
            load[patch_id] += np.array(loads[ref]) / len(patch_id)
    A = sp.diags(diag) - W
    # Ignore unattached copper, not disconnected sinks.
    _, labels = sp.csgraph.connected_components(A)
    live = np.isin(labels, [labels[taps[r][0]] for r in src])
    assert all(live[p].all() for p in taps.values()), (net, step)
    K = A[live][:, live].tocsr()
    M = pyamg.ruge_stuben_solver(K).aspreconditioner()
    v = np.zeros_like(load)
    for j in range(3):
        v[live, j], info = cg(K, load[live, j], M=M, rtol=1e-8, maxiter=500)
        assert info == 0, (net, info)
    out = {ref: v[ix].mean(axis=0) for ref, ix in taps.items()}
    print(net, K.shape[0], "nodes; total mA", load.sum(axis=0))
    for key in list(loads) + list(monitor):
        print(" ", key, np.round(out[key], 3))
    return out


np.set_printoptions(suppress=True)
print("mesh mm", step, "70 C; columns TX (420 mA PA), RX, TX stress (470 PA; 61 limiters; 15 LNAs)")
P = np.array([420, 0, 470])
L = np.array([48, 48, 61])
N = np.array([11, 11, 15])
R = np.array([0, 1, 0])
I = 53 * R
M = 88 * R + 2
E = 2 * np.array([2.3, 2.3, 3])
Q = L + (2*N+E) * (1+R) + 5
T = Q + L + P + M + I
host = solve(["J1.15", "J1.16"], {"U901.1": T/2, "U901.2": T/2})
rail = solve(["U901.7", "U901.8"], {"U902.1": Q, "U202.20": .1*P, "U202.19": .2*P,
             "U202.18": .35*P, "U202.9": .35*P, "FB901.1": M+I, "FB902.1": L})
lim = solve(["FB902.2"], {"U402.9": L/2, "U402.12": L/2})
ctrl = solve(["U902.5"], {"U101.9": L/2, "U101.12": L/2, "U102.6": N, "U103.6": N,
             "U302.6": N*R, "U303.6": N*R, "R121.1": E/2, "R131.1": E/2, "U502.5": E*R,
             "U503.7": 2, "U501.5": 2, "U201.2": 1}, ["U203.4", "U301.4"])
rx = solve(["FB901.2"], {"U304.6": (M-64*R)/2, "U304.7": (M-64*R)/2, "L401.1": 32*R,
            "L403.1": 32*R, "U401.1": 7*R, "L407.1": 46*R})
pos = solve(["L401.2"], {"U304.11": 32*R})
neg = solve(["L403.2"], {"U304.10": 32*R})
ret = solve(["J1.1", "J1.10", "J1.11", "J1.14", "J1.17", "J1.20"],
            {"U202.21": P, "U101.17": L, "U402.17": L, "U102.7": N+E/2, "U103.7": N+E/2,
             "U302.7": (N+E/2)*R, "U303.7": (N+E/2)*R, "U401.9": I,
             "U304.4": 64*R, "U304.17": M-64*R, "U503.17": 2, "U501.3": 2, "U201.25": 1},
            ["U902.2", "U203.2", "U301.2", "U502.3"])
print("Contact to local pin-set mV drop, switch allowance 28 mohm, FB 90 mohm, L401/403 .66/2.24 ohm")
common = (host["U901.1"] + host["U901.2"])/2 + .028*T
afterfb = common + rail["FB901.1"] + .09*(I+M)
for key, v in [
    ("VHOST + switch", common),
    ("LDO IN", common + rail["U902.1"] + ret["U902.2"]),
    ("LDO OUT to U101.9", ctrl["U101.9"] + ret["U101.17"] - ret["U902.2"]),
    ("LDO OUT to U101.12", ctrl["U101.12"] + ret["U101.17"] - ret["U902.2"]),
    ("U402.12", common + rail["FB902.1"] + .09*L + lim["U402.12"] + ret["U402.17"]),
    ("U202.9", common + rail["U202.9"] + ret["U202.21"]),
    ("U202.18", common + rail["U202.18"] + ret["U202.21"]),
    ("U304.6", afterfb + rx["U304.6"] + ret["U304.17"]),
    ("U304.11", afterfb + rx["L401.1"] + .66*32*R + pos["U304.11"] + ret["U304.4"]),
    ("U304.10", afterfb + rx["L403.1"] + 2.24*32*R + neg["U304.10"] + ret["U304.4"]),
    ("U401.1", afterfb + rx["U401.1"] + ret["U401.9"]),
]:
    print(key, np.round(v, 3))
