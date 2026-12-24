#!/usr/bin/env python3
"""The root sheet: the module as a block diagram whose boxes are the other sheets. Global labels join the sheets: the lines here
are drawings, not wires."""
import sch
from sch import *      # noqa: F401,F403

G = 2.54
PAPER = "A3"
INK = (110, 20, 20)
W_, H_ = 86.36, 38.1
AT = {"host": (20.32, 96.52), "chain": (124.46, 63.5), "transmit": (228.6, 63.5), "receive": (228.6, 147.32), "intermediate": (124.46, 147.32), "control": (124.46, 218.44)}


def way(root, pts, words=None, at=None):
    for a, b in zip(pts, pts[1:]):
        root.line(*a, *b, width=0.5, color=INK)
    (x0, y0), (x1, y1) = pts[-2:]
    dx, dy = (x1 > x0) - (x1 < x0), (y1 > y0) - (y1 < y0)
    for s in (1, -1):
        root.line(x1 - dx * 2 + s * dy * 1.2, y1 - dy * 2 + s * dx * 1.2, x1, y1, width=0.5, color=INK)
    if words:
        root.text(at[0], at[1], words, size=1.5, color=INK)


def draw(root, c, sheets, pages):
    sch.begin(root, c, "root")
    title(20.32, 20.32, "RabbitEars rev A: a 5.8 GHz radio head in an SFP module, for two-way time transfer", size=3.0)
    text(20.32, 27.94, "The host's transceiver plays 5 Gb/s patterns and is the modem. The module filters, amplifies, mixes and switches, and holds no FPGA and no oscillator.",
         size=1.8)
    text(20.32, 33.02, "One antenna, one carrier: the two ends take turns, about 100 us each. Every box is a sheet.", size=1.8)
    out = []
    for name, sh in sheets.items():
        x, y = AT.get(name, (320.0, 218.44))
        root.sheet(x, y, W_, H_, name, name + ".kicad_sch", pages[name])
        root.text(x + G, y + 6.35, sh.title[0].upper() + sh.title[1:], size=2.0, bold=True)
        for k, line in enumerate(kisch.wrap(sh.says, 46).split("\n")):
            root.text(x + G, y + 12.7 + 3.0 * k, line, size=1.5)
    r, b = lambda n: AT[n][0] + W_, lambda n: AT[n][1] + H_
    way(root, [(r("host"), 104.14), (115.57, 104.14), (115.57, 82.55), (AT["chain"][0], 82.55)], "TD", (109.22, 102.87))
    way(root, [(r("chain"), 82.55), (AT["transmit"][0], 82.55)], "5812.5", (211.6, 80.8))
    way(root, [(167.64, b("chain")), (167.64, 127.0), (247.65, 127.0), (247.65, AT["receive"][1])], "5625 MHz, the LO", (180.34, 125.2))
    way(root, [(285.75, b("transmit")), (285.75, AT["receive"][1])], "from the antenna", (287.0, 125.2))
    way(root, [(AT["receive"][0], 166.37), (r("intermediate"), 166.37)], "187.5", (212.6, 164.6))
    way(root, [(AT["intermediate"][0], 166.37), (115.57, 166.37), (115.57, 125.73), (r("host"), 125.73)], "RD", (109.22, 124.46))
    way(root, [(63.5, b("host")), (63.5, 237.49), (AT["control"][0], 237.49)], "TX_DISABLE, I2C", (66.04, 235.7))
    way(root, [(r("transmit"), 82.55), (345.44, 82.55)], "SMA: +18 dBm", (318.77, 80.8))
    root.circle(348.0, 82.55, 2.2, width=0.5, color=INK, fill=(255, 255, 255))
    root.circle(348.0, 82.55, 0.4, width=0.8, color=INK)
    return out + ["root: " + m for m in root.overlaps()]
