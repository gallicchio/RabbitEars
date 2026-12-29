#!/usr/bin/env python3
"""The root sheet: the module as a block diagram. Each box is a sheet, and every line is a real wire between the boxes' pins, so
what a reader follows here is what KiCad connects. Orange: the way of what we send. Blue: the way of what we hear, with the mixer's tone.

The sheets carry these nets as hierarchical labels (gen/draw.py, join()); the root names each once with a global label, so that KiCad's
name for it stays the model's and the board's. (The manner is CostasLink-FMC's gen/sch_root.py.)"""
import levels as LV
import sch
from sch import *      # noqa: F401,F403

G = 2.54
TXC, RXC, HOSTC, CTLC = (255, 232, 204), (220, 236, 255), (250, 246, 232), (238, 238, 234)
SENT, HEARD = (255, 206, 140), (168, 206, 255)          # the bands behind the wires
X1, X2, X3, W1, W2, W3 = 25.4, 147.32, 337.82, 68.58, 124.46, 124.46
Y1, Y2, Y3 = 66.04, 157.48, 248.92
# name: x, y, w, h, colour, heading, what stands under it, how far down the heading stands
BOX = {
    "host": (X1, Y1, W1, 259.08, HOSTC, "THE HOST", "Its transceiver plays one-bit patterns at 5 Gb/s and takes one bit back. It is the whole modem; this module is the radio."),
    "chain": (X2, Y1, W2, 76.2, TXC, "THE COMMON CHAIN", "Remakes the edges, keeps what lies at 5.8 GHz: in one slot the signal to send, in the next the mixer's tone."),
    "control": (X2, Y2, W2, 76.2, CTLC, "CONTROL", "It sends only if software has armed it AND the host asks. The receiver opens only after a wait in which the transmitter falls silent. Here too: the slow lines that software sets and reads, the identity, the thermometer."),
    "intermediate": (X2, Y3, W2, 76.2, RXC, "THE WAY BACK", "187.5 MHz: filtered, lifted, and cut to one bit for the host."),
    "transmit": (X3, Y1, W3, 121.92, TXC, "TRANSMIT, ANTENNA", "How much, the power, and the one antenna for both directions."),
    "receive": (X3, Y3, W3, 76.2, RXC, "RECEIVE", "Guards the receiver from our own power, lifts the signal, moves it down to 187.5 MHz."),
}
# the parts that the signal passes, drawn in the box: x, y, direction, words
STEPS = {
    "chain": (X2 + 15.24, Y1 + 45.72, 1, ["limiter", "filter", "+13 dB", "filter", "+13 dB"]),
    "transmit": (X3 + 15.24, Y1 + 45.72, 1, ["0 to\n-32 dB", "+30 dB", "switch", "filter", "jack"]),
    "receive": (X3 + 15.24, Y3 + 45.72, -1, ["switch", "+13 dB", "filter", "+13 dB", "mixer"]),
    "intermediate": (X2 + 15.24, Y3 + 45.72, -1, ["pair to\none line", "filter", "%+.0f dB" % LV.IF_GAIN, "-3 dB", "limiter"]),
}
UNDER = {"transmit": 58.42}                              # where the file's name stands under a box: clear of the wires there


def draw(root, c, sheets, pages, cross, shapes):
    sch.begin(root, c, "root")
    page(609.6, Y1 + 259.08 + 7.62, "Computed and simulated: nothing on these pages is measured yet. README.md says how far the module is, PLAN.md why it is as it is.")
    _x = 20.32
    sch._head(_x, 25.4, "RabbitEars: a 5.8 GHz radio in an SFP module", 6.0, bold=True)
    sch._head(_x, 33.02, "Two of them, each in the cage of a node that runs our gateware, are to keep the two nodes' clocks together through the air.", 2.6)
    sch._head(_x, 38.1, "Each box is a page, and each line between them a wire. Orange: what we send. Blue: what we hear, and the tone that brings it down. Supplies are not drawn here.", 2.2)
    key(_x, 43.18)
    bad, pins, done_ = [], {s: [] for s in BOX}, collections.defaultdict(set)

    def pin(s, n, side, at):
        """A pin of the box s at the place `at` along its edge (an x for the top and the bottom, a y for the sides)."""
        x, y, w, h = BOX[s][:4]
        if s not in cross.get(n, ()):
            bad.append("root: %s is not a net that %s shares" % (n, s))
        if n not in [q[0] for q in pins[s]]:
            pins[s].append((n, shapes.get((s, n), "passive"), side, at - (y if side in "lr" else x)))
        done_[n].add(s)
        return {"l": (x, at), "r": (x + w, at), "t": (at, y), "b": (at, y + h)}[side]

    def name(x, y, n, up=True):
        tag(x, y, n, up=up, size=1.0)

    def across(a, b, nets, y, pitch=2, band=None, words="", tag_at=2 * G, words_at=2.0):
        """Nets from the right edge of a to the left edge of b, straight, from y downwards."""
        xa, xb = BOX[a][0] + BOX[a][2], BOX[b][0]
        if band:
            root.band(xa, y - 2.0, xb - xa, (len(nets) - 1) * pitch * G + 4.0, band)
        for k, n in enumerate(nets):
            yy = y + k * pitch * G
            W(pin(a, n, "r", yy), pin(b, n, "l", yy))
            name(xa + tag_at, yy, n)
        if words:
            text(xa + words_at, y - 4.6, words, size=1.9, italic=True)

    # what we send
    across("host", "chain", ["TD_P", "TD_N"], Y1 + 12.7, band=SENT, words="the pattern, 5 Gb/s")
    across("chain", "transmit", ["TX_1"], Y1 + 12.7, band=SENT, words="the signal, %s" % LV.dbm(LV.TX_1))
    # what we hear
    y = Y3 + 15.24
    across("intermediate", "receive", ["IF_P", "IF_N"], y, band=HEARD, words="187.5 MHz, a pair", words_at=8 * G + 4.0)
    across("host", "intermediate", ["RD_P", "RD_N"], y, band=HEARD, words="one bit, 187.5 MHz")
    across("host", "intermediate", ["LOS"], y + 7 * G, words="little is heard")
    xr = X3 + W3 - 25.4
    yt, yb = Y1 + BOX["transmit"][3], Y3
    root.band(xr - 2.0, yt, 4.0, yb - yt, HEARD)
    W(pin("transmit", "RX_1", "b", xr), pin("receive", "RX_1", "t", xr))
    side_tag(xr, yt + 5 * G, "RX_1", size=1.0)
    text(xr + 4.0, yt + 9 * G, "from the antenna", size=1.9, italic=True)
    # the mixer's tone: out of the chain, down past the control lines, into the receiver
    xc, ya, ye = X2 + W2 + 8 * G, Y1 + 63.5, Y3 + 63.5
    root.band(X2 + W2, ya - 2.0, xc - X2 - W2 + 2.0, 4.0, HEARD)
    root.band(xc - 2.0, ya + 2.0, 4.0, ye - ya - 4.0, HEARD)
    root.band(xc - 2.0, ye - 2.0, X3 - xc + 2.0, 4.0, HEARD)
    W(pin("chain", "CARRIER", "r", ya), (xc, ya), (xc, ye), pin("receive", "CARRIER", "l", ye))
    name(X2 + W2 + 2 * G, ya, "CARRIER")
    text(X2 + W2 + 2.0, ya - 4.6, "the mixer's tone, 5625 MHz, %s" % LV.dbm(LV.LO_AT_MIXER), size=1.9, italic=True)
    # control: from the host, to the chain, to the transmitter and the receiver
    yh = Y2 + 12.7
    across("host", "control", ["TX_DISABLE"], yh, words="low: we send")
    across("host", "control", ["TX_FAULT"], yh + 6 * G, words="too hot")
    ys = yh + 12 * G
    for k, n in enumerate(("SCL", "SDA")):                 # the bus branches up to the first limiter's registers
        yy = ys + k * 2 * G
        a, b = pin("host", n, "r", yy), pin("control", n, "l", yy)
        W(a, b)
        name(X1 + W1 + 2 * G, yy, n)
    text(X1 + W1 + 2.0, ys - 4.6, "the I2C bus", size=1.9, italic=True)
    x0 = X2 + 38 * G
    for k, n in enumerate(("CHAIN_OFF",)):
        W(pin("control", n, "t", x0), pin("chain", n, "b", x0))
        side_tag(x0, Y2 - 4 * G, n, size=1.0)
    yl = Y1 + 53.34
    for k, n in enumerate(("SCL", "SDA")):
        xv = X2 - (5 - 2 * k) * G
        yy = ys + k * 2 * G
        yy1 = yl + k * 2 * G
        W((xv, yy), (xv, yy1), pin("chain", n, "l", yy1))
        J(xv, yy)
    yr = Y2 + 5.08
    for n, yy in (("ATT_LE", yr), ("ATT_CLK", yr + 2 * G), ("ATT_SI", yr + 4 * G), ("PA_DET", yr + 8 * G)):
        W(pin("control", n, "r", yy), pin("transmit", n, "l", yy))
        name(X3 - 9 * G, yy, n)
    text(X3 - 41.0, yr - 4.6, "how much", size=1.9, italic=True)
    text(X3 - 41.0, yr + 8 * G - 4.6, "the power sent", size=1.9, italic=True)
    # the two that go to transmit's lower edge: its amplifier's switch, and the antenna's
    rows = [("TX_ON", yr + 13 * G, X3 + 9 * G), ("RX_ON", yr + 17 * G, X3 + 20 * G)]
    for n, yy, xv in rows:
        W(pin("control", n, "r", yy), (xv, yy), pin("transmit", n, "b", xv))
        name(X3 - 9 * G, yy, n)
    text(X3 - 41.0, rows[0][1] - 4.6, "send", size=1.9, italic=True)
    text(X3 - 41.0, rows[1][1] - 4.6, "listen", size=1.9, italic=True)
    n, yy, xv = rows[1]
    W((xv, yy), pin("receive", n, "t", xv))
    J(xv, yy)
    n, yy, xv = rows[0]
    xd = X2 + W2 + 3 * G
    W((xd, yy), (xd, Y3 - 3 * G), (X2 + W2 - 10 * G, Y3 - 3 * G), pin("intermediate", n, "t", X2 + W2 - 10 * G))
    J(xd, yy)

    for s, (x, y, w, h, colour, head, says) in BOX.items():
        root.sheet(x, y, w, h, s, s + ".kicad_sch", pages[s], pins=pins[s], fill=colour, name_at=(x + UNDER.get(s, 0.5), y + h + 6.0), name_size=1.5, file_at=(x + UNDER.get(s, 0.5), y + h + 0.8))
        left = max([kisch.text_w(n, 1.27) for n, _, side, _ in pins[s] if side == "l"] + [0.0]) + 5.0
        right = max([kisch.text_w(n, 1.27) for n, _, side, _ in pins[s] if side == "r"] + [0.0]) + 4.0
        text(x + left, y + 10.16, head, size=4.0, bold=True)
        cols = int((w - left - right) / (2.2 * 0.86))
        for k, ln in enumerate(kisch.wrap(says, cols).split("\n")):
            text(x + left, y + 17.78 + 3.9 * k, ln, size=2.2)
        text(x + left, y + 17.78 + 3.9 * (k + 1) + 1.0, "page %s%s" % (pages[s], ": its contacts, our supplies" if s == "host" else ""), size=1.9, italic=True)
    for s, (x, y, d, words) in STEPS.items():
        w, gap, h = 15.24, 5.08, 12.7
        for i, t in enumerate(words):
            xx = x + (i if d > 0 else len(words) - 1 - i) * (w + gap)
            root.rect(xx, y, w, h, style="solid", width=0.3)
            lines = t.split("\n")
            for k, ln in enumerate(lines):
                text(xx + (w - kisch.text_w(ln, 1.9) * 1.03) / 2, y + h / 2 + 0.9 + (k - (len(lines) - 1) / 2) * 3.3, ln, size=1.9)
            if i:
                a, b = (xx - gap + 0.6, xx - 0.6) if d > 0 else (xx + w + gap - 0.6, xx + w + 0.6)
                ym = y + h / 2
                root.line(a, ym, b, ym, width=0.4)
                for e in (-1.0, 1.0):
                    root.line(b - d * 1.8, ym + e, b, ym, width=0.4)
    # the jack, and what the air does
    xj, yj = X3 + W3, Y1 + 45.72 + 6.35
    root.line(xj, yj, xj + 8.0, yj, width=0.5)
    root.circle(xj + 10.5, yj, 2.5, width=0.4)
    root.circle(xj + 10.5, yj, 0.5, width=0.6)
    xw = X3 + W3 + 40.64
    sig(xj + 4.0, yj - 30.48, "about %s out at full power, %s in at 1 km (typical parts, computed)" % (LV.dbm(LV.JACK), LV.dbm(LV.FAR)), cols=16, at=None)
    note(xw, Y1, "WHAT IT DOES\nNode A sends for about 100 us while B listens, then the other way round, thousands of times a second. Each measures when the other's signal comes in. Half the difference is "
         "the clocks' error, half the sum the distance. The aim is 5 ps rms, 20 ps over a flight.", cols=42)
    why(xw, Y1 + 32, "WHY ONE ANTENNA AND ONE CARRIER, IN TURNS\nThen both directions go the same way: through one antenna, past the same reflections. What they add is the same for both and cancels in the clocks' difference (not in the distance).", cols=42)
    why(xw, Y1 + 60, "WHY NO FPGA AND NO OSCILLATOR HERE\nThe host has both. Its transceiver runs from the node's own clock, so the carrier it plays is the node's time already. And a module of plain radio parts "
        "stays small, and works in any host with a 5 Gb/s (or 2.5) lane, our gateware and enough 3.3 V.", cols=42)
    why(xw, Y1 + 95, "WHY ONE CHAIN FOR SENDING AND FOR THE TONE\nThey are never needed at once: the host plays the one or the other. So one set of parts does, and no oscillator is needed.", cols=42)
    warn(xw, Y1 + 120, "WHAT DOES NOT CANCEL\nA delay that drifts inside one module or one host. 6 ps of it in the common chain are 5.9 ps of clock error. So: few parts there, a quiet supply, and a thermometer to correct by.", cols=42)
    warn(xw, Y1 + 145, "IT IS SILENT UNTIL TOLD OTHERWISE\nIn a host that does not know it, it radiates nothing. It holds no approval as a transmitter: work into a cable or a load first.", cols=42)
    for n, ss in sorted(cross.items()):
        if done_[n] != set(ss):
            bad.append("root: %s is not drawn at %s" % (n, " ".join(sorted(set(ss) - done_[n]))))
    for s in sheets:
        if s not in BOX:                                    # parts new in the circuit, on a page of their own for now
            root.sheet(X1, 340.0, 50.8, 12.7, s, s + ".kicad_sch", pages[s])
    bad += sch.flush()
    for hx0, hy0, hx1, hy1, word_ in sch.HEADS:
        if any(min(q[0], q[2]) < hx1 and max(q[0], q[2]) > hx0 and min(q[1], q[3]) < hy1 and max(q[1], q[3]) > hy0 for q in root._segs):
            bad.append("root: a wire runs through %r" % word_[:30])
    return bad + ["root: " + m for m in root.overlaps() + root.nets()]
