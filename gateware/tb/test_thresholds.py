#!/usr/bin/env python3
"""test_thresholds.py - Host.thresholds() against an imitation of a Brain-1's receivers, whose threshold lands somewhere else at each reset (measured 2026-12-29, bringup/BRINGUP_LOG.md): no hardware, a second."""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "sw"))
import rabbit                                                          # noqa: E402
from rabbit import CTRL, GT, HOLD_LO, MEM, MEMDATA, ONES, PLAY, SEND, Fault, Host, Lane      # noqa: E402


class Link:
    simulated = False

    def wait(self, s):
        pass


class Imitation(Host):
    def __init__(self, seed, duty=0.0, never=False, astray=(0.95, 0.95)):
        self.rng, self.duty, self.never = np.random.default_rng(seed), duty, never
        self.link, self.W, self.rxw, self.rate, self.fw = Link(), 20, 20, 2.5e9, 125e6
        self.reg, self.resets, self.good, self.blind = {}, 0, 0, False
        self.lane = [Lane(self, 0), Lane(self, 1)]
        self.share = list(astray)
        self.words = {0: [], 1: []}
        for ln in self.lane:
            ln.wr(GT, 0x30008)
            ln.set_ctrl(PLAY)

    def _mem(self, name):
        return ["12345", "54321"]

    def rd(self, off, n=1):
        k, r = off // 256 - 1, off % 256
        if k >= 0 and r == ONES:
            assert not self.reg[off - ONES + GT] >> 20 & 7, "ones counted in the loopback, which shows nothing"
            return int(round(self.share[k] * 2 ** 20 * 20))
        return self.reg.get(off, 0)

    def transceivers(self):
        return []

    def wr(self, off, val):
        k, r = off // 256 - 1, off % 256
        if k >= 0 and r == MEM:
            self.words[k] = []
        elif k >= 0 and r == MEMDATA:
            self.words[k].append(val)
        elif off == 8 and val == 2:
            self.resets += 1
            for ln in self.lane:
                g = self.reg[ln.base + GT]
                right = g >> 20 & 7 == 2 and not g >> 17 & 1 and self.words[ln.n] == [0x3FF, 0x3FF] and self.reg[ln.base + CTRL] & (PLAY | HOLD_LO) == PLAY | HOLD_LO and not self.reg[ln.base + CTRL] & SEND
                self.good += right
                off_ = self.rng.normal(0, 0.004) if right and not self.never else self.rng.choice([-0.45, 0.45])
                self.share[ln.n] = 0.5 + self.duty + off_
        self.reg[off] = val


def whole(h):
    for ln in h.lane:
        assert h.reg[ln.base + GT] == 0x30008, "the lane's settings are not what they were"
        assert h.reg[ln.base + CTRL] == PLAY and (not h.resets or h.words[ln.n] == [0x12345, 0x54321]), "the lane's pattern or its permission is not what it was"


quiet = lambda *_: None                                                # noqa: E731
n = []
for seed in range(200):
    h = Imitation(seed)
    s = h.thresholds(h.lane, log=quiet)
    assert abs(s - 0.5).max() < 0.03 and h.good == 2 * h.resets
    whole(h)
    n.append(h.resets)
h = Imitation(0, astray=(0.5005, 0.4995))
h.thresholds(h.lane, log=quiet)
assert h.resets == 0, "good receivers were reset"
h = Imitation(0, astray=(0.5, 0.95))
h.thresholds(h.lane[:1], log=quiet)
assert h.resets == 0, "a lane that was not asked for had the receivers reset"
for seed in range(50):                                                 # a module that favours the ones by 0.8 %: not refused
    h = Imitation(seed, duty=0.008)
    assert abs(h.thresholds(h.lane, log=quiet) - 0.508).max() < 0.025
for kw in (dict(never=True), dict(duty=0.2)):
    h = Imitation(1, **kw)
    try:
        h.thresholds(h.lane, log=quiet)
    except Fault:
        whole(h)
    else:
        raise AssertionError("a deaf lane was passed: %s" % kw)
print("test_thresholds: ok, 200 starts with deaf receivers, %.1f resets in the mean, at most %d" % (np.mean(n), max(n)))
