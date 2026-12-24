#!/usr/bin/env python3
"""What the simulator needs besides the gateware: the module's netlist as text and the filters' impulse responses.

    python3 prepare.py <out dir>      reads build/model.json (python3 gen/circuit.py writes it)

nets.txt     one line a pin: part, value, pin, net. Parts that are not fitted are left out.
rf_<R>.txt   complex taps at the line rate that turn the pattern's bits into its envelope about 5625 MHz behind three band-pass filters
if_<R>.txt   real taps at the line rate for the IF filter: its loss from sim/networks.py's solver, its phase taken as linear [simplification]
"""
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [os.path.join(HERE, "..", "sw"), os.path.join(ROOT, "sim"), os.path.join(ROOT, "gen")]
import patterns                                                         # noqa: E402

FLO = patterns.FLO


def if_gain(fs):
    """The IF filter's gain as built, from its parts' values, 1 at its best frequency."""
    import circuit
    import networks as nw
    c = circuit.build()
    val = lambda ref: nw.value(c.parts[ref].value)                      # noqa: E731
    cap, ind = nw.cap, nw.ind
    e = [("P", "N", cap(0.6e-12)), ("P", "0", ind(val("L401"), 30)), ("P", "1", ind(val("L402"), 25)), ("1", "0", cap(val("C401"))),
         ("N", "0", ind(val("L403"), 25)), ("N", "1", cap(val("C402"))), ("1", "2", cap(val("C403"))), ("2", "0", ind(val("L404"), 35)),
         ("2", "0", cap(val("C404"))), ("2", "3", ind(val("L405"), 25)), ("3", "4", cap(val("C405"))), ("4", "0", ind(val("L406"), 35)),
         ("4", "0", cap(val("C406"))), ("4", "5", cap(val("C407"))), ("5", "0", lambda f: 50.0)]
    g = np.array([math.sqrt(nw.solve(f, e, ("P", "N", 244.0), 1.0, ("5", "0", lambda f: 1 / 50.0))) for f in fs])
    return g / g.max()


def main(out):
    os.makedirs(out, exist_ok=True)
    m = json.load(open(os.path.join(ROOT, "build", "model.json")))
    with open(os.path.join(out, "nets.txt"), "w") as h:
        for ref, p in m["parts"].items():
            if not p["dnp"]:
                for pin, net in p["pins"].items():
                    if net:
                        h.write("%s %s %s %s\n" % (ref, p["value"].replace(" ", "_"), pin, net))
    fg = np.arange(5e6, 1000e6, 5e6)
    gif = if_gain(fg)
    print("IF filter, dB below its best: " + "  ".join("%g MHz %.1f" % (f, 20 * math.log10(np.interp(f * 1e6, fg, gif))) for f in (100, 150, 187.5, 212.5, 250, 300, 400)))
    for R in (5.0e9, 2.5e9):
        n = int(round(9.6e-9 * R)) // 8 * 8
        t = (np.arange(n) - (n - 1) / 2) / R
        f = np.linspace(-R / 2, R / 2, 4001)[:-1]
        H = 10 ** (-3 * patterns.loss(FLO + f) / 20)
        g = np.array([np.mean(H * np.exp(2j * np.pi * f * x)) for x in t]) * np.hamming(n)
        np.savetxt(os.path.join(out, "rf_%g.txt" % (R / 1e9)), np.c_[g.real, g.imag], fmt="%.8e")
        up = int(round(R / 1.25e9))
        n = 48 * up
        t = (np.arange(n) - (n - 1) / 2) / R
        h = np.array([2 * np.sum(gif * np.cos(2 * np.pi * fg * x)) * 5e6 / R for x in t]) * np.hamming(n) * up
        np.savetxt(os.path.join(out, "if_%g.txt" % (R / 1e9)), h, fmt="%.8e")


if __name__ == "__main__":
    main(sys.argv[1])
