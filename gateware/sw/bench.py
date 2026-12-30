"""bench.py - two hosts with a module each, brought up, joined and followed; in the simulator the answer is held against the truth. Used by tb/."""
import time

import numpy as np

from rabbit import FC, CALL, Host, Module, Sim, Unheard, allow, follow, gather, join, mark, two_way                   # noqa: F401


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


def unheard(s, a, b, pair, span):
    """Nothing arrives for a while, and two_way() is asked directly, as the ring's program does: it must refuse each time, not measure the noise."""
    s.set("fadeto", s.get("time") + span)
    s.set("fadefrom", s.get("time"))
    end, asked = s.get("time") + 0.7 * span, 0
    while s.get("time") < end:
        for x in (a, b):
            x.run_for(1.2)
            x.track()
        ra, rb = gather(a, b, 4, 1.5 * b.L / b.h.fw)
        try:
            m = two_way(a, b, ra[ra["words"] == a.piece], rb[rb["words"] == b.piece], pair)
        except Unheard:
            asked += 1
            continue
        raise AssertionError("without a signal a flight time of %.2f ns was given" % (m["path"] * 1e9))
    assert asked, "the time without a signal was too short to ask"


def run(n=12, frames=2, log=print, cal=0.0, one=None, silent=0.0, fade=0.0, deaf=0.0, held=0.0, lock=None, row=12, **kw):
    """n two-way measurements between A's and B's modules, or with one = "A" or "B" between the two modules in that host. silent: ms for which the PC says nothing before them. fade: ms for which
    nothing arrives on either side, from 45 ms after that on, when some are made. deaf: ms without a signal before them, in which two_way() has to refuse. held: ms before them
    for which the boards' programs stand still, while the gateware's buffers of records run over. lock: ms after which B's clock is pulled to A's rate, within a few tauB seconds; the
    measurements are then taken in rows, as rabbitears.py does, and each must be sure."""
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
    if held:
        s.set("heldto", s.get("time") + held * 1e-3)
        s.set("heldfrom", s.get("time"))
        s.cmd("! run %d" % (held * 1e3))
    if deaf:
        unheard(s, a, b, pair, deaf * 1e-3)
    if lock is None:
        out = follow(a, b, n, pair, frames, cal=cal)
    else:
        s.set("lockB", s.get("time") + lock * 1e-3)
        out = []
        while len(out) < n:
            out += follow(a, b, row, pair, frames, cal=cal, last=out)
            pair = (out[-1]["ta"], out[-1]["t"])
        assert all(m["sure"] for m in out), "a step is not sure: %s" % [m["sure"] for m in out]
    true = [0.0 if one else truth(s, m["t"]) for m in out]
    err = np.array([m["diff"] - x for m, x in zip(out, true)])
    code = np.array([m["code"] - x for m, x in zip(out, true)])
    return s, (A, B), out, err, code
