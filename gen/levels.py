#!/usr/bin/env python3
"""What the green boxes of the schematic say: levels, losses and currents, worked out by the design's own scripts (sim/chain_budget.py,
sim/networks.py) each time the sheets are drawn, so that a box cannot fall behind the budget.

    python3 gen/levels.py          prints them all
"""
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "sim"))
import chain_budget as B                                                # noqa: E402
import networks                                                         # noqa: E402

SWING = 0.45                    # V peak to peak on each side of the first limiter, at its greatest setting (900 mV between the two)


def _names(stages):
    return [s[0] for s in stages]


def _after(p, stages, part, nth=1):
    """The level behind the nth stage whose name begins with `part`."""
    at = [i for i, n in enumerate(_names(stages)) if n.startswith(part)][nth - 1]
    return B.run("", p, stages[:at + 1], show=False)[0]


CARRIER, OSC = (B.line_level(SWING, f) for f in (B.FC, B.LO))           # one side of the limiter, at each of the two frequencies
CH = [_after(CARRIER, B.common, "SKY", n) for n in (1, 2)]              # behind each amplifier of the common chain, sending
CH_LO = _after(OSC, B.common, "SKY", 2)                                 # the same, listening
LO_AT_MIXER = B.run("", OSC, B.common + [B.THRU, B.LINE(0.3)], show=False)[0]
TX_1 = _after(CH[1], B.tx, "through the 75")
PA_IN = _after(CH[1], B.tx, "PE43711")
PA_OUT = _after(CH[1], B.tx, "TQP5525")
JACK = B.run("", CH[1], B.tx, show=False)[0]


def path_loss(km):
    return 92.45 + 20 * math.log10(km) + 20 * math.log10(B.FC / 1e3)


FAR = JACK - path_loss(1.0) + 4.0                                       # 1 km between two antennas of 2 dBi
RX_IN = _after(FAR, B.rx, "BGS12SN6", 2)                                # behind the second switch
RX_7 = _after(FAR, B.rx, "SKY", 2)
IF_MIX = _after(FAR, B.rx, "LTC5510")
IF_AMP = _after(FAR, B.rx, "TRF37D73")
LIM = B.run("", FAR, B.rx, show=False)[0]
IF_GAIN = [s[1] for s in B.rx if s[0].startswith("TRF37D73")][0]
FULL = 10 * math.log10((8e-3 / 2 / math.sqrt(2)) ** 2 / 50 / 1e-3)      # 8 mV peak to peak at a limiter's input: from there on its swing is full [ds, typical]
SQUARE_M = 1000 * 10 ** ((LIM - FULL) / 20)                             # the distance at which the signal is that strong at the second limiter
AT_SWITCH = _after(CH[1], B.tx, "copper: amplifier to switch")
_on3v0 = [v for k, v in B.mA.items() if k.startswith(("limiter 1", "chain amp", "attenuator", "receive amp"))]
V3_SENDING, V3_LISTENING = (sum(v[i] for v in _on3v0) for i in (0, 1))  # mA out of the 3.0 V regulator
_, NF, RXGAIN = B.run("", -60.0, B.rx, show=False)
NOISE = -173.8 + NF + 3.0 + RXGAIN + 10 * math.log10(130e6)            # at the second limiter, the image's noise with it
NOISE_MV = 1e3 * math.sqrt(10 ** (NOISE / 10) * 1e-3 * 50)
BEFORE_MIXER = B.run("", 0.0, B.rx[:[i for i, n in enumerate(_names(B.rx)) if n.startswith("LTC5510")][0]], show=False)[2]
COPY = 2 * B.RATE - B.FC                                                # the pattern's nearest copy of the carrier, and of the oscillator
COPY_LO = 2 * B.RATE - B.LO
IMAGE = 2 * B.LO - B.FC
IF_LOSS = {f: networks.if_loss(f) for f in (100.0, 187.5, 400.0)}
_g = {f: networks.if_loss(float(f)) for f in range(100, 401, 2)}
_in = [f for f in _g if _g[f] > max(_g.values()) - 3.0]
IF_WIDTH = max(_in) - min(_in)                                          # MHz between the filter's -3 dB points, as fitted
SENDING, LISTENING = B.SENDING, B.LISTENING


def dbm(v):
    return "%+.0f dBm" % v if abs(v) >= 0.5 else "0 dBm"


if __name__ == "__main__":
    for k, v in list(globals().items()):
        if k.isupper():
            print("%-14s %s" % (k, v))
