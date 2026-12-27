#!/usr/bin/env python3
"""The whole way of the supply current through the copper: host contacts, load switch, power amplifier, and back through ground.

    ~/.local/micromamba/envs/em/bin/python sim/supply_path.py            a few seconds
    ~/.local/micromamba/envs/em/bin/python sim/supply_path.py --rails    the 3.0 V and the two filtered supplies, pin by pin

Every copper layer as a grid of resistors, every via and plated hole as a barrel between the layers.
The parts stand in their own places: the load switch is a gap, the amplifier draws at its four supply pins and gives back at its ground pad.
Copper as in gen/stack.py, barrels plated 20 um, 20 C and 70 C. Computed, not measured."""
import os
import sys

import numpy as np
from matplotlib.path import Path
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import splu

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "gen"), os.path.join(ROOT, "tools")]
import copper_now                                                       # noqa: E402
import stack                                                            # noqa: E402

S = float(os.environ.get("GRID", 0.08))                 # mm
RHO, PLATE = 1.72e-8, 20e-6                             # ohm m, m
HOT = 1.197                                             # 70 C against 20 C
I_PA, I_REST = 0.42, 0.13                               # A: the amplifier, and the rest at the load switch [sim/chain_budget.py, est]
LAYERS = stack.COPPER
T = {n: t * 1e-3 for n, k, t in stack.STACKUP if k == "copper"}
Z, z = {}, 0.0
for n, _, t in stack.STACKUP:
    Z[n], z = z + t / 2, z + t


class Net:
    """One net's copper as a grid; pins by name; solve(currents) gives volts."""

    def __init__(self, d, net):
        shapes = [s for s in d["shapes"] if s[1] == net]
        pads = [p for p in d["pads"] if p["net"] == net]
        self.xs, self.ys = np.arange(0, 53.4, S), np.arange(-5.8, 5.8, S)
        X, Y = np.meshgrid(self.xs, self.ys)
        P = np.c_[X.ravel(), Y.ravel()]
        self.n = len(P)
        on = np.zeros((len(LAYERS), self.n), bool)
        for layer, _, (ring, holes), _ in shapes:
            q = np.asarray(ring)
            near = np.flatnonzero((P[:, 0] >= q[:, 0].min()) & (P[:, 0] <= q[:, 0].max()) & (P[:, 1] >= q[:, 1].min()) & (P[:, 1] <= q[:, 1].max()))
            hit = Path(ring).contains_points(P[near])
            for hole in holes:
                hit &= ~Path(hole).contains_points(P[near])
            on[LAYERS.index(layer)][near[hit]] = True
        self.pin = {}
        for p in pads:
            k = LAYERS.index(p["layer"])
            x0, y0, x1, y1 = p["box"]
            hit = (P[:, 0] >= x0 - S / 2) & (P[:, 0] <= x1 + S / 2) & (P[:, 1] >= y0 - S / 2) & (P[:, 1] <= y1 + S / 2)
            on[k] |= hit
            self.pin.setdefault(p["ref"] + "." + p["num"], []).append(np.flatnonzero(hit) + k * self.n)
        for v in d["vias"]:                             # a via's land is copper on every layer that has any of this net under it
            if v[0] == net:
                disk = np.hypot(P[:, 0] - v[1], P[:, 1] - v[2]) <= v[3] / 2
                for k in range(len(LAYERS)):
                    if on[k][disk].any():
                        on[k] |= disk
        a, b, g = [], [], []
        i = np.arange(self.n)
        nx = len(self.xs)
        for k, layer in enumerate(LAYERS):
            sq = T[layer] / RHO
            for e, s in ((i[(i % nx) < nx - 1], 1), (i[:self.n - nx], nx)):
                e = e[on[k][e] & on[k][e + s]]
                a.append(e + k * self.n), b.append(e + s + k * self.n), g.append(np.full(len(e), sq))
        self.vias = 0
        for v in d["vias"]:
            if v[0] != net:
                continue
            disk = np.flatnonzero(np.hypot(P[:, 0] - v[1], P[:, 1] - v[2]) <= v[3] / 2)       # the via's land, node by node: joined where a layer has copper
            js = [(k, disk[on[k][disk]]) for k in range(len(LAYERS))]
            js = [(k, q[np.argmin(np.hypot(P[q, 0] - v[1], P[q, 1] - v[2]))]) for k, q in js if len(q)]
            area = np.pi * (v[4] * 1e-3) * PLATE
            self.vias += 1
            for (k0, j0), (k1, j1) in zip(js, js[1:]):
                a.append([j0 + k0 * self.n]), b.append([j1 + k1 * self.n])
                g.append([area / (RHO * abs(Z[LAYERS[k1]] - Z[LAYERS[k0]]) * 1e-3)])
        a, b, g = np.concatenate(a), np.concatenate(b), np.concatenate(g)
        used = np.unique(np.r_[a, b])
        self.idx = -np.ones(len(LAYERS) * self.n, int)
        self.idx[used] = np.arange(len(used))
        self.a, self.b, self.g, self.m, self.on, self.nx = self.idx[a], self.idx[b], g, len(used), on, nx

    def nodes(self, *names):
        q = np.concatenate([n for name in names for n in self.pin[name]])
        q = self.idx[q]
        return q[q >= 0]

    def solve(self, ref, loads):
        """Volts at every node, the pins `ref` held at 0; loads: [(pins, amperes out of the net)]."""
        d = np.zeros(self.m)
        np.add.at(d, self.a, self.g), np.add.at(d, self.b, self.g)
        r = np.arange(self.m)
        d[self.nodes(*ref)] += 1e5
        M = coo_matrix((np.r_[-self.g, -self.g, d + 1e-9], (np.r_[self.a, self.b, r], np.r_[self.b, self.a, r])), (self.m, self.m)).tocsc()
        rhs = np.zeros(self.m)
        for pins, amps in loads:
            q = self.nodes(*pins)
            rhs[q] -= amps / len(q)
        return splu(M).solve(rhs)

    def at(self, v, *names):
        return float(v[self.nodes(*names)].mean())


# every load of the smaller rails: source pin, net, {pin: mA}; currents typical from the data sheets, as in sim/chain_budget.py
RAILS = [("U902.5", "3V0", {"U101.9": 24, "U101.12": 24, "U102.6": 13, "U103.6": 13, "U302.6": 13, "U303.6": 13, "U503.10": 1, "U201.2": 1}),
         ("FB901.2", "3V3_RX", {"U304.6": 52, "U304.7": 52, "U401.1": 55}),
         ("FB902.2", "3V3_LIM", {"U402.9": 24, "U402.12": 24})]


def rails(d):
    for src, net, loads in RAILS:
        n = Net(d, net)
        v = n.solve([src], [([p], 1e-3 * i) for p, i in loads.items()])
        print("%s from %s, %d mA, 70 C:" % (net, src, sum(loads.values())))
        for p in loads:
            print("    %-8s %5.1f mV" % (p, -1e3 * HOT * n.at(v, p)))


def main():
    d = copper_now.load()
    if "--rails" in sys.argv:
        return rails(d)
    all_i = I_PA + I_REST
    host, rail, gnd = Net(d, "VHOST"), Net(d, "3V3"), Net(d, "GND")
    PA = ["U202.9", "U202.18", "U202.19", "U202.20"]
    v1 = host.solve(["J1.15", "J1.16"], [(["U901.1", "U901.2"], all_i)])
    a = -host.at(v1, "U901.1", "U901.2")
    v2 = rail.solve(["U901.7", "U901.8"], [(["U202.18", "U202.19", "U202.20"], I_PA * 0.9), (["U202.9"], I_PA * 0.1), (["FB901.1"] if "FB901.1" in rail.pin else ["U902.1"], I_REST)])
    b = -rail.at(v2, *PA[1:])
    b9 = -rail.at(v2, PA[0])
    VEE = [p for p in ("J1.1", "J1.10", "J1.11", "J1.14", "J1.17", "J1.20") if p in gnd.pin]
    v3 = gnd.solve(VEE, [(["U202.21"], -I_PA), (["U304.17"], -I_REST)])
    c = gnd.at(v3, "U202.21")
    print("grid %.2f mm; vias: VHOST %d, 3V3 %d, GND %d; ground contacts %d" % (S, host.vias, rail.vias, gnd.vias, len(VEE)))
    for name, x in (("contacts 15, 16 to the load switch, %.2f A" % all_i, a), ("load switch to the amplifier's pins 18-20, %.2f A" % I_PA, b), ("  the same to its pin 9", b9),
                    ("the amplifier's ground pad back to the contacts", c), ("sum in the copper", a + b + c)):
        print("%-60s %5.1f mV at 20 C, %5.1f at 70 C" % (name, 1e3 * x, 1e3 * HOT * x))
    lo = 3.20 - 0.028 * all_i - HOT * (a + b + c)
    print("at the amplifier, 3.20 V at the contacts, load switch 28 milliohm: %.3f V; it wants 3.15" % lo)
    print("so the contacts need %.3f V; the 3.3 V sag between sending and receiving at the amplifier is not in this" % (3.15 + 0.028 * all_i + HOT * (a + b + c)))


main()
