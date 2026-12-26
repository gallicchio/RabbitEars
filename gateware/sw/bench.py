"""bench.py - two hosts with a module each, brought up, joined and followed; in the simulator the answer is held against the truth. Used by tb/."""
import time

import numpy as np

from rabbit import FC, CALL, Host, Module, Sim, allow, follow, join, mark                   # noqa: F401


def start(a="5", b="5", log=print, att=0, lanes=((0,), (0,)), **scene):
    """The simulator with the modules up and armed. The radio stays off meanwhile: that is the slow part of the simulation. With cable=1 there are no modules."""
    t0, cable = time.time(), scene.get("cable", 0) > 0
    s = Sim(a, b, air=int(cable), **scene)
    H = []
    for tag in "AB":
        h = Host(s.host(tag))
        h.wait_clock()
        H.append(h)
    s.cmd("! run 1200")
    for h, ls in zip(H, lanes):
        h.feed(500)
        h.load(cable)
        if cable:
            for n in ls:
                h.lane[n].slots("-")
                allow(h.lane[n])
        h.m = {n: Module(h.lane[n]) for n in ls if not cable}
        for m in h.m.values():
            m.bring_up()
            m.lane.slots("-")
            m.arm(att)
    s.set("air", 1)
    s.stats()
    log("modules up: %.0f s, simulated %.1f ms" % (time.time() - t0, s.get("time") * 1e3))
    return s, H


def truth(sim, t_b):
    """a's word clock reading less b's, s, at the moment when b's reads t_b; and the two clocks' word 0."""
    ba, bb = (float(v) for v in sim.cmd("! get base").split())
    x = t_b + bb
    return float(sim.cmd("! at %.17g" % x)) - x + (bb - ba)


def run(n=12, frames=2, log=print, cal=0.0, one=None, silent=0.0, fade=0.0, **kw):
    """n two-way measurements between A's and B's modules, or with one = "A" or "B" between the two modules in that host. silent: ms for which the PC says nothing before them. fade: ms for which
    nothing arrives on either side, from 45 ms after that on, when some are made."""
    if one:
        kw.update(link=1, lanes=((0, 1), ()) if one == "A" else ((), (0, 1)), modA0=one == "A", modA1=one == "A", modB0=one == "B", modB1=one == "B")
    else:
        kw.update(modA1=0, modB1=0)
    kw = {k: (float(v) if isinstance(v, bool) else v) for k, v in kw.items()}
    s, (A, B) = start(log=log, **kw)
    a, b = {None: (A.lane[0], B.lane[0]), "A": (A.lane[0], A.lane[1]), "B": (B.lane[0], B.lane[1])}[one]
    join(a, b, log=log)
    pair = mark(a, b)
    if silent:
        s.cmd("! run %d" % (silent * 1e3))
    if fade:
        s.set("fadeto", s.get("time") + 45e-3 + fade * 1e-3)
        s.set("fadefrom", s.get("time") + 45e-3)
    out = follow(a, b, n, pair, frames, cal=cal)
    true = [0.0 if one else truth(s, m["t"]) for m in out]
    err = np.array([m["diff"] - x for m, x in zip(out, true)])
    code = np.array([m["code"] - x for m, x in zip(out, true)])
    return s, (A, B), out, err, code
