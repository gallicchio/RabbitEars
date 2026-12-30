#!/usr/bin/env python3
"""memories.py - are the block RAMs that the word clock reads still what they should be? Bit for bit, on a running board, without a cable: each lane in its transceiver's own loopback.

    memories.py BOARD CHECKS RESETS [WHAT]     RESETS resets of the transceivers before each of CHECKS checks. WHAT: 4 everything (default), 1 the transmitters, 2 the receivers

A block RAM that is read while its clock misbehaves can lose bits for good, and a reset of the transmitters takes the word clock away (found by the DroneChirp project on a Brain-1, 2026-12-25:
up to one reset in twenty, depending on the build). Ours: none in 25200 resets of each kind of board. How often depends on the build's wiring, so every new bitstream gets this test: 120 200 1, four minutes.
In that project only memories on a receiver's recovered clock were hit by resets; we have none. A reference clock that stops can do it too, and the PLL's lock bit does not show that: load the board again after any doubt.
Knows 20-bit words only, so it cannot look at the ECP5 host's memories (40). There re_core.v itself stops the reads before it resets the transmitters (GATE), since 2026-12-29.
code     the player's memory: what the lane sends is captured and compared with the file. Written again at every start by rabbit.Host.load()
sine     the correlators' tables: they come with the bitstream and nothing writes them again, so "rabbitears.py load" looks at them each time (tables()). The correlators' sums are compared with a model of re_ddc.v, re_rx.v and re_arm.v in whole numbers,
         fed with the raw bits that the same lane captured: all 1024 places of all three arms, several times each
BOARD as in rabbitears.py. Nothing leaves a module: refuses if a RabbitEars sits in a cage.
"""
import os
import sys
import time

import numpy as np

import rabbit
from rabbit import CAP, CAPADDR, CAPDATA, CODE_INC, CTRL, GT, MEM, MEMDATA, NCO, PLAY, RUN, SEND, Fault

sg = lambda v, b: (v & (1 << b) - 1) - ((v >> b - 1 & 1) << b)         # noqa: E731


def batch(h, cmds):
    if h.link.simulated:
        return [h.link.cmd(c) for c in cmds]
    h.link.send(cmds)
    return [h.link.answer() for _ in cmds]


def grab(ln, before=(), after=()):
    """One capture of raw words, begun at once, with other commands before it and before it is read: all in one go on the board. The count of its first word, the words, the answers of after."""
    h, b = ln.h, ln.base
    n = 1024 * (8 if h.wpc == 8 else 4)
    c = list(before) + ["w %x 2" % (b + CAP), "s 80"] + list(after) + ["r %x 2" % (b + CAP), "w %x 0" % (b + CAPADDR)] + ["R %x 1024" % (b + CAPDATA)] * (n // 1024)
    a = batch(h, c)[len(before) + 2:]
    lo, hi = (int(x, 16) for x in a[len(after)].split())
    return lo | hi << 32, np.array([int(x, 16) for s in a[len(after) + 2:] for x in s.split()]), a[:len(after)]


def code(ln):
    """The words of the player's memory that do not come back as they were written: {place: wrong bits}. The lane plays the code in loopback already."""
    h, N = ln.h, ln.h.N
    sent = ((h.playing[:, None] >> np.arange(20)) & 1).ravel() * 2 - 1
    seen, wrong = np.zeros(N, bool), {}
    for _ in range(8):                                                 # a capture is one code period and a little; the pause between two slots takes words away
        at, w, _ = grab(ln)
        b = ((w[:, None] >> np.arange(20)) & 1).ravel() * 2 - 1
        c = np.fft.ifft(np.fft.fft(b[:20 * N]) * np.conj(np.fft.fft(sent))).real
        k = int(np.argmax(c))
        if c[k] < 0.25 * 20 * N:
            continue
        delay = (k + at * 20) % (20 * N)                               # the code and the count begin together after a reset: then this is one of the receiver's twenty places
        if abs(delay - rabbit.OWN[h.rate]) > 13:
            raise Fault("lane %d: its code comes back after %d bits and not after about %d: the code no longer goes with the word count" % (ln.n, delay, rabbit.OWN[h.rate]))
        place = (np.arange(b.size) - k) % (20 * N)
        bad = b != sent[place]
        run = np.convolve(bad, np.ones(400), "same") > 60              # the pause: nearly half of the bits differ there, a damaged word has 20 at most
        run = np.convolve(run, np.ones(1201), "same") > 0
        word, use = place // 20, ~run
        np.logical_or.at(seen, word[use], True)
        for x in word[bad & use]:
            wrong[int(x)] = wrong.get(int(x), 0) + 1
        if seen.all():
            return wrong
    raise Fault("lane %d: only %d of %d words of the code came back" % (ln.n, seen.sum(), N))


class Model:
    """re_ddc, the code's phase with an empty chip table, and re_arm, in whole numbers."""

    def __init__(self, h):
        d = np.array([int(x, 16) for x in h._mem("ddc.mem")]).reshape(5, h.ifp, 16)
        self.h, self.di, self.dq = h, sg(d & 255, 8), sg(d >> 8, 8)
        s = np.array([int(x, 16) for x in h._mem("sincos.mem")])
        self.co, self.si = sg(s & 511, 9), sg(s >> 9, 9)

    def sums(self, w, first, nco, place):
        """w: the piece's raw words; first: the count of the first; nco: the carrier's phase with it (32 bits); place: the early arm's place then. Six sums, and the places of the table used."""
        h, k = self.h, np.arange(len(w))
        p, g = (first + k) % h.ifp, np.arange(5)[:, None]
        four = (w[None, :] >> 4 * g) & 15
        i, q = self.di[g, p, four].sum(0), self.dq[g, p, four].sum(0)
        ph = ((nco + (k << 22)) & 0xFFFFFFFF) >> 22
        out, used = [], []
        for late in (h.D, 0, 2 * h.D):                                 # prompt, early, late
            a = (ph - ((place + k - late) % h.wpc * (256 // h.wpc) + 128 // h.wpc)) % 1024
            c, s = self.co[a], self.si[a]
            out += [int((i * c + q * s).sum()) >> 2, int((q * c - i * s).sum()) >> 2]
            used.append(a[(i != 0) | (q != 0)])
        return out, used


def sine(ln, model):
    """The records whose sums are not the model's: a list of differences. The lane receives its own oscillator's pattern, the replica's chip table is empty and stands still."""
    h, b = ln.h, ln.base
    at, w, (r,) = grab(ln, ["w %x %x" % (b + CTRL, PLAY), "w %x %x" % (b + CTRL, PLAY | RUN), "s 70"], ["d %d 512" % ln.n])
    v = r.split()
    a = np.array([int(x, 16) for x in v[1:]], dtype=np.int64).reshape(-1, 14)
    bad, n, used = [], 0, [np.zeros(1024, bool) for _ in range(3)]
    for x in a:
        first, words = int(x[1] | (x[0] >> 16 & 255) << 32), int(x[0] & 0xFFFF)
        if words != 1024 or first < at or first + words > at + len(w):
            continue
        want, u = model.sums(w[first - at:first - at + words], first, int(x[2]), int((x[3] >> 22) * h.wpc + (x[3] >> 19 & 7)))
        got = [int(sg(int(y), 32)) for y in x[5:11]]
        for k in range(3):
            used[k][u[k]] = True
        n += 1
        if got != want:
            bad.append(tuple(g - q for g, q in zip(got, want)))
    if n < 2 or not all(u.all() for u in used):
        raise Fault("lane %d: %d pieces of the capture fit, %s of 1024 places used" % (ln.n, n, [int(u.sum()) for u in used]))
    return bad


def ready(ln):
    """For sine(): the chip table empty, so that every word of a piece meets another place of the sine; every slot a receive slot, so TX_DISABLE stays high; the replica still."""
    ln.wr(MEM, 2 << 16)
    ln.h.link.cmd("W %x %s" % (ln.base + MEMDATA, " ".join(["0"] * 1000)))
    ln.slots("R", piece_us=1024 / ln.h.fw * 1e6, listen=True)
    ln.wr(NCO, 1 << 22)
    ln.wr(CODE_INC, 0)


def tables(h):
    """Both lanes' sine tables, once; a Fault if one is damaged. No permission to send is asked for: modules may sit in the cages. Afterwards the patterns must be loaded again (Host.load)."""
    model = Model(h)
    for ln in h.lane:
        gt = ln.rd(GT)
        ready(ln)
        ln.wr(GT, gt & ~(7 << 20) | 2 << 20)
        h.link.wait(20e-6 if h.link.simulated else 1e-3)
        try:
            bad = sine(ln, model)
        finally:
            ln.set_ctrl(off=RUN)
            ln.wr(GT, gt)
        if bad:
            raise Fault("lane %d: its correlators add up wrongly, off by %s: a table in the FPGA is damaged. Load the bitstream again" % (ln.n, bad[0]))


def main(argv):
    import rabbitears as R
    spec, checks, resets, what = argv[0], int(argv[1]), int(argv[2]), int(argv[3]) if len(argv) > 3 else 4
    specs = [spec] + ([spec.replace("zcu102:", "zcu102lower:")] if spec.startswith("zcu102:") else [])
    boards = [R.Boards([s], {"distance": 2.0} if s.startswith("sim") else {}, "bits") for s in specs]
    H = [b.lanes[0].h for b in boards]
    lanes = [ln for h in H for ln in h.lane]
    sim, model = H[0].link.simulated, Model(H[0])
    hits = {(s.split(":")[0], n): [0, 0] for s in specs for n in (0, 1)}
    names, last, done, t0 = list(hits), {}, 0, time.time()
    wait = lambda s: H[0].link.wait(s / 20 if sim else s)              # noqa: E731

    def write_code(ln):
        ln.wr(MEM, 0)
        w = ln.h._mem("if.mem" if boards[0].cable else "code.mem")
        for k in range(0, len(w), 1000):
            ln.h.link.cmd("W %x %s" % (ln.base + MEMDATA, " ".join(w[k:k + 1000])))
    try:
        if not sim:
            for ln, n in zip(lanes, names):
                ln.name = "%s/%d" % n
                R.no_module(ln)
        for c in range(checks):
            if resets:
                for ln in lanes:
                    ln.set_ctrl(off=SEND | RUN)
                batch(H[0], ["w 8 %x" % what, "s 1000", "w 8 0", "s %d" % (12000 if what & 4 else 3000)] * resets + ["w 8 2", "s 1000", "w 8 0", "s 12000"])      # the receivers lose their clock with the transmitters
                done += resets
            for h in H:
                h.wait_clock()
            for _ in range(100):
                late = [ln for ln in lanes if not ln.guard()["transceiver ready"]]
                if not late:
                    break
                wait(0.01)
            else:
                raise Fault("lane %d is not ready after a reset" % late[0].n)
            keep = [ln.rd(GT) & ~(7 << 20) for ln in lanes]
            for ln, g in zip(lanes, keep):
                ln.slots("T")
                rabbit.allow(ln)
                ln.set_ctrl(PLAY | RUN | SEND)
                ln.wr(GT, (g | 2 << 20) & ~(1 << 16))                  # the clock recovery finds the middle of the lane's own bits, and is held there
            wait(0.07)
            for ln, g in zip(lanes, keep):
                ln.wr(GT, g | 2 << 20 | 1 << 16)
            wait(0.001)
            for ln, n in zip(lanes, names):
                bad = code(ln)
                if bad:
                    again = code(ln)
                    hits[n][0] += bool(again)
                    print("%5d resets  %s/%d  the code: %d words are wrong: %s%s" % (done, *n, len(again), sorted(again)[:8], "" if again else "  gone at the second look: no damage"), flush=True)
                    write_code(ln)
            for ln, n in zip(lanes, names):
                ln.set_ctrl(off=SEND | RUN)
                ready(ln)
                bad = sine(ln, model)
                if bad and last.get(n) != len(bad):
                    hits[n][1] += not last.get(n)
                    print("%5d resets  %s/%d  the SINE TABLE: %d pieces with wrong sums, for example off by %s" % (done, *n, len(bad), bad[0]), flush=True)
                last[n] = len(bad)
            for ln, g in zip(lanes, keep):
                ln.set_ctrl(off=RUN)
                ln.wr(GT, g | 1 << 16)
    finally:
        for b in boards:
            for ln in b.lanes[0].h.lane:
                try:
                    ln.set_ctrl(off=SEND | RUN)
                except Exception:
                    pass
            b.close()
    print("%d resets (kind %d), %d checks of %d lanes, %.0f s. Damage found: %s" % (done, what, checks, len(lanes), time.time() - t0, ", ".join("%s/%d code %d sine %d" % (*n, *v) for n, v in hits.items())))
    return int(any(sum(v) for v in hits.values()))


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]) if len(sys.argv) > 2 else print(__doc__))
    except Fault as e:
        sys.exit("STOPPED: %s" % e)
