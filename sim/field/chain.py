#!/usr/bin/env python3
"""Joins the solved copper (model.py) with the parts on it: how good each match is, what the two matching networks should hold, and whether anything can ring.

    ~/.local/micromamba/envs/em/bin/python sim/field/chain.py              from the kept results, sim/field/results/
    FIELD_BASE=<folder> ... sim/field/chain.py [save]                      from a run of model.py; save keeps it in results/

What a chip does is its data sheet's typical gain and nothing more: none of these chips has an S-parameter file, so a chip's own reflection is not in the
numbers. Every figure here is computed. Nothing is measured."""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import model as M                                                       # noqa: E402

FC, FL = 5.7875e9, 5.575e9
RAW, KEPT = os.environ.get("FIELD_BASE"), os.path.join(HERE, "results")
dB = lambda v: 20 * np.log10(np.abs(v) + 1e-12)                         # noqa: E731


class Net:
    """The driven ports of one window as a square S matrix at 50 ohm: S[m, n, f]. The window's other ports are closed in 50 ohm."""

    def __init__(self, kind, want=None):
        d, self.names = {}, []
        base = os.path.join(M.BASE, "raw_" + kind)
        kept = os.path.join(KEPT, kind + ".npz")
        kept = np.load(kept) if RAW is None and os.path.exists(kept) else None
        for n in want or M.DRIVE.get(kind) or list(M.PORTS_JACK):
            p = os.path.join(base, n + ".npz")
            if kept is not None and n in kept["driven"]:
                d[n] = dict(f=kept["f"], names=kept["names"], S=kept["S"][:, list(kept["driven"]).index(n)].astype(complex))
            elif RAW is not None and os.path.exists(p):
                d[n] = np.load(p)
            else:
                continue
            self.names.append(n)
        if not d:
            raise FileNotFoundError(kind)
        self.f = d[self.names[0]]["f"]
        rows = [list(d[self.names[0]]["names"]).index(m) for m in self.names]
        self.S = np.stack([d[n]["S"][rows] for n in self.names], 1)
        self.kind = kind
        self.all = d

    def check(self):
        S = self.S
        rec = np.abs(S - S.transpose(1, 0, 2)).max(axis=(0, 1))
        big = max(np.linalg.svd(S[:, :, k])[1][0] for k in range(S.shape[2]) if 4e9 < self.f[k] < 8e9)
        k = self.at(FC)
        return "%s: %2d ports; not reciprocal by %.3f at most (%.3f at the carrier); largest singular value 4-8 GHz %.3f" % (self.kind, len(self.names), rec[(self.f > 4e9) & (self.f < 8e9)].max(), rec[k], big)

    def at(self, f):
        return int(np.argmin(np.abs(self.f - f)))

    def s(self, m, n, f):
        return self.S[self.names.index(m), self.names.index(n), self.at(f)]

    def Y(self, f):
        S = self.S[:, :, self.at(f)]
        i = np.eye(len(S))
        return (i - S) @ np.linalg.inv(i + S) / 50


def close(net, f, loads, keep, z0=50.0, pairs=()):
    """The S matrix of the ports in keep (each at z0 ohm) with admittances on others: loads {port: Z}, pairs [(p, q, Z between them)]."""
    Y = net.Y(f).copy()
    ix = net.names.index
    for p, z in loads.items():
        Y[ix(p), ix(p)] += 1 / z
    for p, q, z in pairs:
        a, b = ix(p), ix(q)
        Y[a, a] += 1 / z
        Y[b, b] += 1 / z
        Y[a, b] -= 1 / z
        Y[b, a] -= 1 / z
    Z = np.linalg.inv(Y)
    k = [ix(p) for p in keep]
    y = np.linalg.inv(Z[np.ix_(k, k)])
    i = np.eye(len(k))
    return (i - z0 * y) @ np.linalg.inv(i + z0 * y)


w = lambda f: 2 * np.pi * f                                             # noqa: E731
cap = lambda c, f, r=0.3: r + 1 / (1j * w(f) * c)                       # an 0201 of 0.3 ohm [est]                            # noqa: E731
ind = lambda l, f, q=20: 1j * w(f) * l * (1 - 1j / q)                   # an 0201 wound or film inductor: Q 20 at 5.8 GHz [est] # noqa: E731


def through():
    print("\nCopper between two 50 ohm ends (a filter's or a chip's pad each side): loss, and what each side sees come back")
    for k, a, b, what in (("w1", "lim", "f1i", "limiter to filter FL101"), ("w2", "a1o", "f2i", "amplifier U102 to filter FL102"), ("w4", "atto", "pai", "attenuator to power amplifier"),
                          ("w4", "pao", "s1t", "power amplifier to switch"), ("w4", "s1a", "fai", "switch to antenna filter"), ("w5", "s1r", "s2a", "switch to switch"), ("w5", "a3o", "f3i", "amplifier U302 to filter FL301"),
                          ("w3", "a4o", "tu", "amplifier U303 to balun")):
        try:
            n = Net(k)
            print("  %-34s %s" % (what, "   ".join("%.4g GHz: %5.2f dB, back %5.1f and %5.1f dB" % (f / 1e9, dB(n.s(b, a, f)), dB(n.s(a, a, f)), dB(n.s(b, b, f))) for f in (FL, FC))))
        except (FileNotFoundError, ValueError) as e:
            print("  %-34s not solved yet (%s)" % (what, e))


def lna_inputs():
    """Skyworks' circuit has 0.5 pF at the input's own pad, fed from 50 ohm. What does our copper with that capacitor present to the pin, and what does the pin lose by it?"""
    print("\nThe four amplifiers' inputs: the source the pin sees, against 0.5 pF at the pin on 50 ohm, and the power that costs if the pin wants exactly that")
    for k, src, pin, c, what in (("w1", "f1o", "a1i", "a1c", "U102"), ("w2", "f2o", "a2i", "a2c", "U103"), ("w5", "s2r", "a3i", "a3c", "U302"), ("w5", "f3o", "a4i", "a4c", "U303")):
        try:
            n = Net(k)
            out = []
            for f in (FL, FC):
                zi = 1 / (1 / 50 + 1 / cap(0.5e-12, f, 0))
                gi = (zi - 50) / (zi + 50)
                row = []
                for v in (None, 0.2, 0.3, 0.4, 0.5, 0.6):
                    S = close(n, f, {c: 1e9 if v is None else cap(v * 1e-12, f)}, [src, pin])
                    g, pin_g = S[1, 1], np.conj(gi)
                    av = abs(S[1, 0]) ** 2 / (1 - abs(g) ** 2)          # available from the copper, over what the source has
                    m = (1 - abs(g) ** 2) * (1 - abs(pin_g) ** 2) / abs(1 - g * pin_g) ** 2
                    row.append((v, 50 * (1 + g) / (1 - g), 10 * np.log10(av), 10 * np.log10(m)))
                out.append((f, zi, row))
            for f, zi, row in out:
                print("  %s %.4g GHz, wants %.0f%+.0fj: %s" % (what, f / 1e9, zi.real, zi.imag, "; ".join("%s: %.0f%+.0fj %.2f dB" % ("none" if v is None else "%.1f pF" % v, z.real, z.imag, a + m) for v, z, a, m in row)))
        except (FileNotFoundError, ValueError) as e:
            print("  %-6s not solved yet (%s)" % (what, e))


def tap():
    print("\nThe tap: from amplifier U103 past R105 (75 ohm) to the attenuator, and on to the mixer's LO")
    try:
        n = Net("w6")
        z = 50 * 125 / 175                                              # the LO's 50 ohm beside 75 + 50
        ideal = dB(2 * z / (50 + z) * 50 / 125), dB(2 * z / (50 + z)), dB((z - 50) / (z + 50))
        for f in (FL, FC):
            S = close(n, f, {"lon": 0.05}, ["a2o", "atti", "lop"])
            print("  %.4g GHz: to the attenuator %.2f dB, to LO+ %.2f dB, back to the amplifier %.1f dB; without copper %.2f, %.2f and %.1f" % ((f / 1e9, dB(S[1, 0]), dB(S[2, 0]), dB(S[0, 0])) + ideal))
    except (FileNotFoundError, ValueError) as e:
        print("  not solved yet (%s)" % e)


MIX = 41 + 22j                                                          # LTC5510's differential RF input at 5.8 GHz, between its table's 5 and 6 GHz


def mixer(show=True):
    """Balun (200 ohm across tp, tn), C304 across, a coil or a link (R303, R304) in each leg, the blocks in the model, the mixer's pins."""
    print("\nThe mixer's match: what the balun's 200 ohm side sees, for a coil in each leg (R303, R304) and C304")
    try:
        n = Net("w3")
        if not {"tp", "tn", "mc", "lp", "ln", "mp", "mn"} <= set(n.names):
            raise FileNotFoundError("w3 has only " + " ".join(n.names))
    except (FileNotFoundError, ValueError) as e:
        print("  not solved yet (%s)" % e)
        return
    ix = n.names.index

    def zin(f, L, C, m=1.0):
        Y = n.Y(f).copy()
        for p, z in (("mc", cap(C, f) if C else 1e9), ("lp", ind(L, f)), ("ln", ind(L, f)), ("tu", 50.0), ("a4o", 50.0)):
            if p in n.names:
                Y[ix(p), ix(p)] += 1 / z
        z = MIX.real * m + 1j * MIX.imag * f / 5.8e9
        a, b = ix("mp"), ix("mn")
        for p, q, s in ((a, a, 1), (b, b, 1), (a, b, -1), (b, a, -1)):
            Y[p, q] += s / z
        Z = np.linalg.inv(Y)
        i = np.zeros(len(Y), complex)
        i[ix("tp")], i[ix("tn")] = 1, -1
        v = Z @ i
        vd = v[ix("tp")] - v[ix("tn")]
        im = (v[a] - v[b]) / z
        # the mixer's share of a 200 ohm source's power
        ig = 1 / (200 + vd)
        return vd, 10 * np.log10(abs(im * ig) ** 2 * z.real * 4 * 200)
    best = []
    for L in (0.2, 0.4, 0.6, 0.8, 1.0, 1.2, 1.5):
        for C in (0, 0.1, 0.2, 0.3, 0.4, 0.5):
            z, p = zin(FC, L * 1e-9, C * 1e-12)
            best.append((p, L, C, z))
    for p, L, C, z in [q for q in best if q[1:3] == (0.8, 0.3)] + sorted(best, key=lambda q: -q[0])[:5]:
        print("  L %.1f nH, C %.1f pF: %4.0f%+.0fj ohm, back %.1f dB, %.2f dB reaches the mixer" % (L, C, z.real, z.imag, dB((z - 200) / (z + 200)), p))


def jack():
    print("\nThe antenna's way: filter FL201's pad, line, L201's place, jack")
    try:
        n = Net("jack")
        print("  " + n.check())
        for f in (5.0e9, 5.5e9, FC, 6.0e9, 7.0e9):
            i = n.names.index("jack")
            print("  %.4g GHz: jack back %.1f dB" % (f / 1e9, dB(n.S[i, i, n.at(f)])) + ("" if len(n.names) < 3 else "; with 10 nH at L201: back %.1f dB, through %.2f dB" % (lambda S: (dB(S[1, 1]), dB(S[1, 0])))(close(n, f, {"l201": ind(10e-9, f)}, ["fao", "jack"]))))
    except (FileNotFoundError, ValueError) as e:
        print("  not solved yet (%s)" % e)


GAIN = dict(lna=13.0, lna_max=16.0, bpf=-1.4, tap=-9.4, att=-2.6, pa=30.0)


def leak(kind="top"):
    """What leaks past the chips inside the shell ("top"), or on the bare board on a bench ("topopen"). A loop's gain is the leak from an output back to an input plus everything between them."""
    print("\nLeaks", "inside the shell" if kind == "top" else "on the bare board, no shell", "from the whole model: worst of 5.0-6.5 GHz, chips at 50 ohm")
    try:
        n = Net(kind, M.LEAK)
    except (FileNotFoundError, ValueError) as e:
        print("  not solved yet (%s)" % e)
        return
    d = next(iter(n.all.values()))
    names = list(d["names"])
    band = (n.f > 5.0e9) & (n.f < 6.5e9)

    def S(m, k):                                                        # either end may have been the driven one
        if k in n.all:
            return dB(n.all[k]["S"][names.index(m)])[band].max()
        if m in n.all:
            return dB(n.all[m]["S"][names.index(k)])[band].max()
        return float("nan")
    g = GAIN
    L, X = g["lna"], g["lna_max"]
    for a, b, gain, most, what in (
            ("pao", "a1i", 2 * L + g["bpf"] + g["tap"] + g["att"] + g["pa"], 2 * X + g["bpf"] + g["tap"] + g["att"] + g["pa"] + 3, "sending: power amplifier's output to the first amplifier"),
            ("pao", "a2i", L + g["tap"] + g["att"] + g["pa"], X + g["tap"] + g["att"] + g["pa"] + 3, "sending: power amplifier's output to the second amplifier"),
            ("pao", "pai", g["pa"], g["pa"] + 3, "sending: round the power amplifier"),
            ("a2o", "a1i", 2 * L + g["bpf"], 2 * X, "carrier chain: second amplifier's output to the first's input"),
            ("a1o", "a1i", L, X, "round U102"), ("a2o", "a2i", L, X, "round U103"),
            ("a4o", "a3i", 2 * L + g["bpf"], 2 * X, "receiving: U303's output to U302's input"),
            ("a4o", "s2a", 2 * L + g["bpf"] - 1, 2 * X, "receiving: U303's output to the switch"),
            ("a3o", "a3i", L, X, "round U302")):
        s = S(b, a)
        print("  %-66s leak %6.1f dB, gain %5.1f (at most %.1f): loop %6.1f (%.1f) dB" % (what, s, gain, most, s + gain, s + most))
    for a, b, what in (("lop", "s2a", "LO at the mixer to the receiver's input"), ("lop", "a3i", "LO at the mixer to U302"), ("a2o", "s1a", "carrier chain to the antenna side of the switch"), ("a2o", "a3i", "carrier chain to U302")):
        print("  %-66s leak %6.1f dB" % (what, S(b, a)))


def save():
    """Keeps what this needs, small enough for git: one file for each window, the driven ports' columns."""
    os.makedirs(KEPT, exist_ok=True)
    for k in list(M.WINDOWS) + ["jack", "top", "topopen"]:
        try:
            n = Net(k, M.LEAK if k.startswith("top") else None)
        except FileNotFoundError:
            print("  %s: nothing to keep" % k)
            continue
        d = n.all[n.names[0]]
        np.savez_compressed(os.path.join(KEPT, k + ".npz"), f=n.f, names=d["names"], driven=n.names, S=np.stack([n.all[m]["S"] for m in n.names], 1).astype(np.complex64))
        print("  kept %s: %s" % (k, " ".join(n.names)))


def main():
    print("field results in", RAW or KEPT)
    for k in list(M.WINDOWS) + ["jack"]:
        try:
            print("  " + Net(k).check())
        except FileNotFoundError:
            print("  %s: nothing yet" % k)
    through(), lna_inputs(), tap(), mixer(), jack(), leak(), leak("topopen")


if __name__ == "__main__":
    save() if sys.argv[1:] == ["save"] else main()
