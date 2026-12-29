#!/usr/bin/env python3
"""RabbitEars rev A: the small matching networks of gen/circuit.py, solved node by node, values read from the circuit.

1. The balun's 200 ohm into the mixer's input at 5812.5 MHz, with and without its three parts.
2. The mixer's output at 187.5 MHz through the lattice and the band-pass into the IF amplifier.
Losses: inductors by their data sheets' Q or resistance where known, else [est]. Copper's own parasitics are not in it.

    python3 sim/networks.py
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "gen"))
import circuit                                                          # noqa: E402

UNIT = {"p": 1e-12, "n": 1e-9, "u": 1e-6}


def value(v):                                   # "4p3" -> 4.3e-12
    for u, k in UNIT.items():
        if u in v:
            a, b = v.split(u)
            return float(a + "." + (b or "0")) * k
    raise ValueError(v)


def solve(f, elems, src, drive, load):
    """elems: (node, node, impedance function of f). src: (node, node, Rs) with a 1 A source across it; the gain from the
    power available there to the power in load (node, node, R)."""
    names = sorted({n for a, b, _ in elems for n in (a, b)} - {"0"})
    ix = {n: k for k, n in enumerate(names)}
    y = np.zeros((len(names),) * 2, complex)
    rhs = np.zeros(len(names), complex)

    def stamp(a, b, g):
        for p, q, s in ((a, a, 1), (b, b, 1), (a, b, -1), (b, a, -1)):
            if p != "0" and q != "0":
                y[ix[p], ix[q]] += s * g
    for a, b, z in elems:
        stamp(a, b, 1 / z(f))
    a, b, rs = src
    stamp(a, b, 1 / rs)
    for n, s in ((a, drive), (b, -drive)):
        if n != "0":
            rhs[ix[n]] += s
    v = np.linalg.solve(y, rhs)
    get = lambda n: 0 if n == "0" else v[ix[n]]
    la, lb, g = load
    return abs(get(la) - get(lb)) ** 2 * g(f) / (abs(drive) ** 2 * rs / 4)


def ind(l, q=None, r=0.0):
    return lambda f: 2j * math.pi * f * l + r + (2 * math.pi * f * l / q if q else 0)


def cap(c, esl=0.0, esr=0.1):
    return lambda f: 1 / (2j * math.pi * f * c) + 2j * math.pi * f * esl + esr


def if_loss(mhz):
    """dB (negative) from the mixer's output, 244 ohm || 0.6 pF, through the lattice and the band-pass to the IF amplifier's 50 ohm."""
    c = circuit.build()
    val = lambda ref: value(c.parts[ref].value)
    e = [("P", "N", cap(0.6e-12)), ("P", "0", ind(val("L401"), 30)), ("P", "1", ind(val("L402"), 25)), ("1", "0", cap(val("C401"))),
         ("N", "0", ind(val("L403"), 25)), ("N", "1", cap(val("C402"))), ("1", "2", cap(val("C403"))), ("2", "0", ind(val("L404"), 35)),
         ("2", "0", cap(val("C404"))), ("2", "3", ind(val("L405"), 25)), ("3", "4", cap(val("C405"))), ("4", "0", ind(val("L406"), 35)),
         ("4", "0", cap(val("C406"))), ("4", "5", cap(val("C407"))), ("5", "0", lambda f: 50.0)]
    return 10 * math.log10(solve(mhz * 1e6, e, ("P", "N", 244.0), 1.0, ("5", "0", lambda f: 1 / 50.0)))


def main():
    c = circuit.build()
    val = lambda ref: value(c.parts[ref].value)
    # 1. the mixer's input, parallel R || jX, between the sheet's rows at 5 and 6 GHz
    def zin(f):
        t = (f - 5e9) / 1e9
        r, x = 42.7 + t * (55.9 - 42.7), 155 + t * (89 - 155)
        return 1 / (1 / r + 1 / (1j * x))
    gl = lambda f: (1 / zin(f)).real
    blk = cap(val("C305"), 0.30e-9)
    print("mixer's input at 5812.5 MHz: %.0f %+.0fj ohm [ds, between rows]" % (zin(5.8125e9).real, zin(5.8125e9).imag))
    print("  power reaching it from a 200 ohm balun, dB:   MHz  0.8 nH, 0.3 pF   neither    (parts alone: the board's own copper turns this round, sim/field/chain.py)")
    for mhz in (5437.5, 5725, 5812.5, 5875):
        f = mhz * 1e6
        base = [("p", "0", lambda f: 1e6), ("n", "0", lambda f: 1e6), ("mp", "ip", blk), ("mn", "in", blk), ("ip", "in", zin)]
        full = base + [("p", "n", cap(0.3e-12, 0.3e-9)), ("p", "mp", ind(0.8e-9, 25)), ("n", "mn", ind(0.8e-9, 25))]
        bare = base + [("p", "mp", lambda f: 1e-3), ("n", "mn", lambda f: 1e-3)]
        g = [10 * math.log10(solve(f, e, ("p", "n", 200.0), 1.0, ("ip", "in", gl))) for e in (full, bare)]
        print("  %45s %6.1f %8.1f %12.1f" % ("", mhz, *g))
    # 2. the IF
    print("IF, mixer to amplifier, dB:")
    fs = [50, 100, 150, 175, 187.5, 200, 212.5, 225, 237.5, 250, 275, 325, 400, 600, 1000]
    g = [if_loss(m) for m in fs]
    print("  " + "  ".join("%g: %.1f" % (m, x) for m, x in zip(fs, g)))


if __name__ == "__main__":
    main()
