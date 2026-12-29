#!/usr/bin/env python3
"""The six sheets, each a function that places the model's parts by reference and draws the wires (gen/sch.py's toolbox).

The manner (Jason, Prompt 50, after GPSDO-PYNQ-Z2 and ECP5-2ADC-2DAC): the signal runs left to right in one row; each section stands in a
dashed frame under its name and its chain in words; yellow boxes say what a part is, blue ones why it is done this way, green ones what is
on the wire they point at, red ones what breaks it. The levels, losses and currents in the boxes come from gen/levels.py, that is from the
design's own scripts, at the moment of drawing. [ds]: from the part's data sheet; "computed": from sim/; nothing on these sheets is measured.

What is drawn is compared with gen/circuit.py by gen/draw.py."""
import levels as LV
import sch
from sch import *      # noqa: F401,F403

G = 2.54
TOP = 43.18                     # where the frames begin, under the title and the legend
dbm = LV.dbm
FOOT = ("Levels, losses and most currents: worked out by sim/chain_budget.py and sim/networks.py when this page was drawn, for typical parts. [ds]: from the part's data sheet.\n"
        "Nothing on this page is measured yet; docs/BRINGUP.md says what to measure first. The reasons at length: PLAN.md.")


def right_port(p, net, n=3, shape="output"):
    W(p, (p[0] + n * G, p[1]))
    port(p[0] + n * G, p[1], net, face="right", shape=shape)


def left_port(p, net, n=3, shape="input"):
    W(p, (p[0] - n * G, p[1]))
    port(p[0] - n * G, p[1], net, face="left", shape=shape)


def lie(ref, x, y, net, lead=G, text="above", to=None):
    """A series part to the right of (x, y), and `net`, the one after it, named on a wire (that ends at x = to). Returns the far end."""
    e = ser(ref, x, y, lead=lead, text=text)
    xe = to or e[0] + 4 * G
    W(e, (xe, y))
    tag(e[0] + 0.5 * G, y, net, up=False, size=0.9)
    return xe, y


def block(ref, p, before, after):
    """A blocking capacitor right of the pin at p, both its nets named. Returns the far end."""
    W(p, (p[0] + 2 * G, p[1]))
    tag(p[0] + 0.25 * G, p[1], before, up=False, size=0.8)
    e = ser(ref, p[0] + 2 * G, p[1], lead=0)
    W(e, (e[0] + 3 * G, p[1]))
    tag(e[0] + 0.25 * G, p[1], after, up=False, size=0.8)
    return e[0] + 3 * G, p[1]


def limiter(ref, n, x, y):
    """A limiting amplifier with DIN+ at (x, y), its offset loop's capacitor and its supply."""
    u = chip(ref, x, y, pin="DIN+")
    a, b = xy(u, "COC1"), xy(u, "COC2")
    xc = a[0] - 4 * G
    t, d = V("C%s1" % n, xc, (a[1] + b[1]) / 2, text="left")
    W(a, t)
    W(b, d)
    tag(xc + 0.5 * G, a[1], netof(ref, "COC1"), size=0.8)
    tag(xc + 0.5 * G, b[1], netof(ref, "COC2"), up=False, size=0.8)
    decouple(u, ["9", "12"], ["C%s2" % n, "C%s3" % n])
    grounds(u, ["1", "4", "17"])
    return u


def lna(ref, n, x, y):
    """A low-noise amplifier with its input pin at (x, y), the shunt capacitor on the line before it, its enable's resistor above."""
    u = chip(ref, x, y, pin="RF_IN", val_at=(x + 19.5, y + 14.0), ref_at=(x + 19.5, y + 13.4), justify="left")
    down("C%s1" % n, x - G, y, text="left")
    W((x - G, y), (x, y))
    p = xy(u, "V_ENABLE")
    e = vser("R%s1" % n, p[0], p[1], dy=-1, lead=2 * G, text="left")
    side_tag(p[0], p[1] - G, "EN%s" % n, right=False)
    other = far_net("R%s1" % n, "EN%s" % n)
    if is_supply(other):
        flag(other, *e)
    else:
        W(e, (e[0], e[1] - G))
        port(e[0], e[1] - G, other, face="up", shape="input", size=1.0)
    decouple(u, ["VCC"], ["C%s2" % n], rise=G)
    grounds(u, ["2", "5", "7"])
    return u


def bpf(ref, x, y):
    u = chip(ref, x, y, pin="IN", val_at=(x + 1.27, y - 5.6), ref_at=(x + 1.27, y - 6.2), justify="left")
    p = xy(u, "GND")
    gnd(*p)
    return u


# ---- page 2 -----------------------------------------------------------------------------------------------------------
def host(c):
    title(20.32, 22.86, "The SFP contacts and the supplies",
          sub="Twenty gold contacts are all that joins the module to its host. From their one supply, a slow switch and a quiet regulator make the module's own.")
    page(525.78, TOP + 218.44, FOOT)
    section(15.24, TOP, 259.08, 218.44, "THE SFP CONTACTS", "host -> twenty contacts -> this module, and one bit back")
    j = chip("J1", 48.26, 121.92, in_bom=False)            # the contacts are the board itself
    pts = [xy(j, p) for p in ("16", "15")]
    yb = pts[0][1] - 2 * G
    bar(pts, yb, vertical=False)
    W((pts[0][0], yb), (pts[0][0], yb - G))
    flag("VHOST", pts[0][0], yb - G)
    W((pts[1][0], yb), (pts[1][0] + 4 * G, yb))
    sch.mark(pts[1][0] + 4 * G, yb, "VHOST")
    yg = grounds(j, ["1", "10", "11", "14", "17", "20"])
    x20 = xy(j, "20")[0]
    W((x20, yg), (x20 + 3 * G, yg))
    sch.mark(x20 + 3 * G, yg, "GND")
    for pin, k in (("RATE_SEL", 9), ("RS1", 4)):           # on their lines, not on a sheet of their own
        p = xy(j, pin)
        W(p, (p[0] + k * G, p[1]))
        down({"RATE_SEL": "R508", "RS1": "R511"}[pin], p[0] + k * G, p[1])
        tag(p[0] + 0.5 * G, p[1], pin, size=0.9)
    finish(j, shapes={"TD+": "output", "TD-": "output", "RD+": "input", "RD-": "input", "TX_DISABLE": "output", "SCL": "output", "SDA": "bidirectional", "LOS": "input",
                      "TX_FAULT": "input"})
    for pin, s in (("TD+", "18, 19: TD, into the module. The host's one-bit pattern, 5.0 Gb/s, 500 to 1200 mV peak to peak between the two."),
                   ("TD-", "It is the radio signal itself, or the mixer's tone: page 3."),
                   ("RD+", "13, 12: RD, out to the host. One bit: a square wave near 187.5 MHz whose edges carry the received phase."),
                   ("RD-", "It is not data: a clock recovery would chase it and must be held (HOST_REQUIREMENTS, H4)."),
                   ("TX_DISABLE", "3: low in our transmit slots, high while we listen; it changes every 128 us. Rests high (R501, page 7)."),
                   ("TX_FAULT", "2: high when the module is too hot, and until its thermometer is set up once (page 7)."),
                   ("LOS", "8: high when little is heard (the second limiter, page 6). At long range it says so all the time: do not gate on it."),
                   ("MOD_ABS", "6: grounded. That tells the host that a module is here."),
                   ("SCL", "5, 4: the I2C bus to four chips. Its pull-up resistors are the host's."),
                   ("SDA", "0x44 the first limiter; 0x10 inputs and outputs; 0x50 identity; 0x48 thermometer.")):
        word(91.44, xy(j, pin)[1] + 0.8, s, size=1.8)
    word(109.22, xy(j, "RATE_SEL")[1] + 0.8, "7: rate select. Not used. The agreement asks for more than 30 k to ground.", size=1.8)
    word(109.22, xy(j, "RS1")[1] + 0.8, "9: ground in an SFP, but RS1 in an SFP+ host, which may drive it: 100 k, not a short.", size=1.8)
    yb = 182.88
    note(20.32, yb, "J1 is the board's own edge, gold on copper: nothing to buy, nothing to solder. The names are the host's (INF-8074i, table 1): "
         "TD comes in here, RD goes out.\nThe ground contacts (all but 6) reach furthest, then the supply, then the signals: that is the order in which they meet the host's springs.", cols=42)
    why(101.6, yb, "WHY AN SFP MODULE\nA node with an SFP cage can have behind it all that a radio lacks here: a fast transceiver, a clock that is the node's own time, 3.3 V and I2C. "
        "It must run our gateware at 5 or 2.5 Gb/s: an ordinary White Rabbit switch will not do.", cols=42)
    warn(182.88, yb, "3.20 TO 3.45 V, 650 mA AT THE CONTACTS\nMeasure it there, with the current flowing. Below 3.20 V the power amplifier falls under the 3.15 V it is specified from; "
         "3.45 V is the IF amplifier's limit. Aim at 3.35 (docs/HOST_REQUIREMENTS.md, H6).", cols=44)
    warn(182.88, 210.82, "REV A, ORDERED 2026-12-24: IN AND OUT ONLY WITH THE HOST'S POWER OFF\nIn front of contacts 15 and 16 it has a strip of ground copper, "
         "and the cage's 3.3 V springs slide over it: a short to ground wherever the solder mask is missing or worn. Seated, nothing touches (docs/BRINGUP.md, section 1). "
         "Rev A has no name printed on it. A board marked \"A.1\" has this circuit and no strip.", cols=44)
    why(101.6, 210.82, "WHY TX_DISABLE SAYS WHOSE TURN IT IS\nEvery SFP cage has this line, and it is the only one we can use as a quick one. (Some hosts put a slow transistor in it, the ZCU102 for one; U501, page 7, bears slow edges.) To an ordinary SFP it means \"laser off\". Here low means that we send, "
        "high that we listen. It counts only once software has armed the module (page 7).", cols=42)

    x0 = 279.4
    section(x0, TOP, 231.14, 71.12, "THE SLOW SWITCH", "VHOST -> 16 milliohm, closing slowly -> 3V3")
    y = 76.2
    u = chip("U901", x0 + 40.64, y, pin="1")
    a, b, on, vb = (xy(u, p) for p in ("1", "2", "ON", "VBIAS"))
    xb = a[0] - 2 * G
    bar([a, b, on, vb], xb)
    W((xb, a[1]), (xb - 9 * G, a[1]))
    flag("VHOST", xb - 9 * G, a[1])
    down("C901", xb - 6 * G, a[1], text="right")
    o = [xy(u, p) for p in ("7", "8")]
    xo = o[0][0] + 2 * G
    bar(o, xo)
    W((xo, o[0][1]), (xo + 8 * G, o[0][1]))
    flag("3V3", xo + 8 * G, o[0][1])
    down("C903", xo + 5 * G, o[0][1])
    q = xy(u, "CT")
    W(q, (q[0] + 3 * G, q[1]))
    tag(q[0] + 0.5 * G, q[1], "SS", size=0.9)
    down("C902", q[0] + 3 * G, q[1])
    finish(u)
    xr = x0 + 114.3
    note(xr, TOP + 15.24, "TPS22965, a switch that is always told to close (ON is tied to its input). The capacitor at CT sets how fast.\n"
         "While we send, about 0.55 A (estimate), it drops 9 mV, or 15 with the greatest resistance in its sheet, 28 milliohm.", cols=60)
    why(xr, 81.28, "WHY SLOWLY\nBehind it 31 uF stand empty. Closed at once, they would pull the host's 3.3 V down, and with it the module's neighbours. "
        "10 nF makes 3V3 rise at 4 ms a volt or slower, and the capacitors take 8 mA at most (computed). The mixer asks for the same: a rise of more than 1 ms [ds].", cols=60)

    y1 = TOP + 73.66
    section(x0, y1, 231.14, 71.12, "THE QUIET 3.0 V", "3V3 -> regulator -> the small amplifiers, the control")
    y = y1 + 33.02
    r = chip("U902", x0 + 40.64, y, pin="IN")
    a, en = xy(r, "IN"), xy(r, "EN")
    xb = a[0] - 2 * G
    bar([a, en], xb)
    W((xb, a[1]), (xb - 9 * G, a[1]))
    flag("3V3", xb - 9 * G, a[1])
    down("C904", xb - 6 * G, a[1], text="right")
    p = xy(r, "OUT")
    W(p, (p[0] + 10 * G, p[1]))
    down("C905", p[0] + 5 * G, p[1])
    flag("3V0", p[0] + 10 * G, p[1])
    finish(r)
    note(xr, y1 + 15.24, "TPS7A2030, 3.0 V and up to 300 mA. About %d mA while we listen, %d while we send. It feeds the first limiter, the four small 5.8 GHz amplifiers, the attenuator, the switches and all of page 7." % (LV.V3_LISTENING, LV.V3_SENDING), cols=60)
    why(xr, y1 + 38.1, "WHY A REGULATOR FOR 0.3 V\nFrom slot to slot the power amplifier turns on and off, and 3V3 steps with its 0.4 A. "
        "An amplifier's delay moves with its supply, and delay in the common chain is clock error, nearly one for one (page 3). "
        "The regulator makes the steps much smaller: by some 80 dB at 1 kHz and 70 at 10 kHz, less for their fast edges [ds, curve at 100 mA]. What is left is its own load: 27 mA more while we listen, some 2 mV (estimate). The same in every slot, it is a constant.", cols=60)

    y2 = y1 + 73.66
    section(x0, y2, 231.14, 71.12, "TWO FILTERED BRANCHES", "3V3 -> a ferrite bead each -> the receiver's last stages")
    y = y2 + 27.94
    for k, (fb, cap, net) in enumerate((("FB901", "C906", "3V3_RX"), ("FB902", None, "3V3_LIM"))):
        xf = x0 + 15.24 + k * 19 * G
        flag("3V3", xf, y)
        e = ser(fb, xf, y, lead=2 * G)
        W(e, (e[0] + 8 * G, y))
        if cap:
            down(cap, e[0] + 4 * G, y, text="left")
        flag(net, e[0] + 8 * G, y)
        sch.mark(e[0] + 2 * G, y, net)
    sig(x0 + 30.48, y + 20.32, "%d mA while we listen: mixer and IF amplifier" % (LV.B.mA["mixer, off in transmit slots (0.6 us)"][1] + LV.B.mA["IF amplifier"][1]), at=(x0 + 15.24 + 11 * G, y), cols=16)
    sig(x0 + 73.66, y + 20.32, "%d mA: the second limiter" % LV.B.mA["limiter 2"][1], at=(x0 + 15.24 + 28.5 * G, y), cols=16)
    note(xr, y2 + 15.24, "Beads of 120 ohm at 100 MHz and less than 0.1 ohm at DC. The capacitors that go with FB902 stand at the limiter (page 6).", cols=60)
    why(xr, y2 + 35.56, "WHY APART\nThe second limiter puts out a strong square wave at the very frequency that the IF amplifier in front of it listens to. "
        "Over a shared supply a little of it would come back to that amplifier's input. A bead in each branch keeps the two apart.", cols=60)


# ---- page 3 -----------------------------------------------------------------------------------------------------------
def chain(c):
    title(20.32, 22.86, "The common chain",
          sub="The host plays 5.8 GHz on a 5 Gb/s line. This page remakes its edges, keeps the 5.8 GHz and amplifies it: the signal to send, or the mixer's tone.")
    y = 124.46
    h = 243.84
    page(482.6, TOP + h, FOOT)
    section(15.24, TOP, 129.54, h, "EDGES REMADE", "TD -> limiting amplifier")
    xp = 27.94
    u = limiter("U101", "11", 73.66, y)
    for pin, ref, net, na, t in (("DIN+", "C101", "TD_P", "TD_PA", "above"), ("DIN-", "C102", "TD_N", "TD_NA", "below")):
        q = xy(u, pin)
        port(xp, q[1], net, face="left", shape="input")
        e = ser(ref, xp, q[1], lead=2 * G, text=t)
        W(e, q)
        tag(e[0] + G, q[1], na, up=t == "above", size=0.9)
    q = xy(u, "DOUT+")
    tag(q[0] + 0.5 * G, y, "PAT_P", size=0.8)
    e = lie("C103", *q, "PAT_1", lead=2 * G, to=157.48)
    f = bpf("FL101", *e)
    q = xy(u, "DOUT-")
    tag(q[0] + 0.5 * G, q[1], "PAT_N", up=False, size=0.8)
    e2 = ser("C104", *q, lead=2 * G, text="below")
    W(e2, (e2[0] + 3 * G, e2[1]))
    tag(e2[0] + 0.5 * G, e2[1], "PAT_NT", size=0.9)
    down("R104", e2[0] + 3 * G, e2[1])
    finish(u, shapes={"SDA": "bidirectional"})
    sig(20.32, 63.5, "5.0 Gb/s, one bit, 100 ohm between the two; 500 to 1200 mV peak to peak", at=(33.02, y), cols=22)
    sig(91.44, 63.5, "%s in the part near 5.8 GHz, of 450 mV peak to peak a side (computed)" % dbm(LV.CARRIER), at=(129.54, y), cols=22)
    yb = 190.5
    note(20.32, yb - 5.08, "ONET8501P, a limiting amplifier for 10 Gb/s: from 20 mV to 2 V in, edges of 25 ps out (typical; 35 at most) [ds].\n"
         "- RATE1 high, RATE0 low: its widest setting, 11 GHz.\n"
         "- DIS rests high (R503, page 7): nothing comes out until software pulls CHAIN_OFF low.\n"
         "- Its sheet does not say at which swing it wakes. Software sets 900 mV over I2C, address 0x44, register 3.\n"
         "- C111 slows the loop that takes its own offset away. The unused output ends in 50 ohm like the other.\n- TI has ended its production (last orders December 2025): a later board needs another (PLAN.md, section 8, item 7).", cols=62)
    why(20.32, yb + 33.02, "WHY 5.8 GHz CAN COME OUT OF A 5 Gb/s LINE\nA one-bit pattern repeats its spectrum about every multiple of its rate. A tone at 812.5 MHz in the pattern comes again at "
        "5000 + 812.5 = 5812.5 MHz, weaker, and in step with the host's clock. The filters keep that copy. So the carrier's phase is the node's time.", cols=62)
    why(20.32, yb + 63.5, "WHY REMAKE THE EDGES\nThat copy lives in the edges. A host's board, connector and cage soften them, each host in its own way. "
        "The limiter hands the filter the same swing and the same edges from every host. It is made for 10 Gb/s because slower edges hold less at 5.8 GHz. It cannot repair their timing: jitter that comes in goes out.", cols=62)

    x1 = 147.32
    section(x1, TOP, 208.28, h, "ONLY 5.8 GHz IS KEPT", "filter -> 13 dB -> filter -> 13 dB")
    e = block("C106", xy(f, "OUT"), "CH_1", "CH_1A")
    a = lna("U102", "12", e[0] + G, y)
    p1 = (e[0], y)
    e = block("C107", xy(a, "RF_OUT"), "CH_2", "CH_2A")
    p2 = (e[0] - G, y)
    f2 = bpf("FL102", *e)
    e = block("C108", xy(f2, "OUT"), "CH_3", "CH_3A")
    b = lna("U103", "13", e[0] + G, y)
    p = xy(b, "RF_OUT")
    lev = [LV._after(LV.CARRIER, LV.B.common, "DEA", 1), LV.CH[0], LV._after(LV.CARRIER, LV.B.common, "DEA", 2)]
    sig(p1[0] - 7 * G, 63.5, "%s while we send (computed)" % dbm(lev[0]), at=(p1[0] - 2 * G, y), cols=20)
    sig(p2[0] - 3 * G, 63.5, "%s" % dbm(lev[1]), at=p2, cols=20)
    sig(e[0] - 5 * G, 63.5, "%s" % dbm(lev[2]), at=(e[0] - 2 * G, y), cols=20)
    yb = 167.64
    note(x1 + 5.08, yb, "TDK DEA165538BT-2236B1-H passes 5.15 to 5.925 GHz. It loses 1.2 dB there and takes off 27 dB at 4.4 to 4.6 GHz (typical; at least 20) [ds].", cols=52)
    note(x1 + 106.68, yb, "SKY65404-31: 13 dB, 1.0 dB of noise [ds], and always on here (47 ohm from 3V0 to its enable). C121 and C131, 0.3 pF, belong to its input's match. "
         "The maker draws 0.5; our pads and lines are the rest (computed, sim/field).", cols=52)
    why(x1 + 5.08, yb + 30.48, "WHY FILTER TWICE\nThe pattern has copies on both sides of 5 GHz. The next one to our carrier is at %.1f MHz, to the mixer's tone at %.0f. One filter "
        "takes about 27 dB off them (its curve), two take 54. The second also stops what the first amplifier adds outside the band." % (LV.COPY, LV.COPY_LO), cols=52)
    why(x1 + 106.68, yb + 30.48, "WHY AMPLIFY HERE\nThe copy that we keep is small: %s of the limiter's swing. The mixer wants -6 to +6 dBm [ds, to 5 GHz]. "
        "Two of these amplifiers bring it there, and the transmitter lives on the same power." % dbm(LV.CARRIER), cols=52)
    why(x1 + 5.08, yb + 55.88, "WHY A CAPACITOR IN EVERY JOINT\nNo data sheet says whether the amplifiers' pins carry DC, nor whether the filters pass it. So each joint has a block. "
        "3.3 pF in the 0201 size resonates near 5 GHz with its own inductance: at 5.8 GHz it is close to a piece of wire.", cols=52)
    warn(x1 + 106.68, yb + 55.88, "WHAT DRIFTS HERE IS CLOCK ERROR\nThis chain makes both what we send and the tone we listen with, so its delay does not cancel between the two directions: "
         "6 ps of drift in one module are 5.9 ps of clock error. Hence the quiet 3.0 V, the few parts and the thermometer (page 7).", cols=52)
    why(x1 + 5.08, yb + 81.28, "WHY THIS FILTER\nIt is steep for its size, 1.6 x 0.8 mm, and three fit into the module. It is a passive ceramic part: nothing in it moves with the supply. TDK marks it not for new designs, so a later board needs another.", cols=52)
    why(x1 + 106.68, yb + 81.28, "WHY THIS AMPLIFIER\nIt runs from the quiet 3.0 V, adds little noise and has a pin that turns it off. The receiver needs all three (page 5). So one type serves in all "
        "four places, with one match to work out.", cols=52)

    x2 = x1 + 210.82
    section(x2, TOP, 106.68, h, "ONE CHAIN, TWO USES", "to the mixer, and down to the attenuator")
    xc = x2 + 5.08
    W(p, (xc, y))
    tag(p[0] + 0.5 * G, y, "CH_4", up=False, size=0.8)
    e = ser("C105", xc, y, lead=0)
    xn = e[0] + 6 * G
    W(e, (xn, y))
    e3 = vser("R105", xn, y, dy=1, lead=3 * G)
    J(xn, y)
    W(e3, (xn, e3[1] + 2 * G))
    port(xn, e3[1] + 2 * G, "TX_1", face="down", shape="output")
    right_port((xn, y), "CARRIER", n=9)
    sig(xn + 7.62, e3[1] - 1.27, "%s, to the attenuator (page 4)" % dbm(LV.TX_1), at=(xn, e3[1] + 1.27), cols=22)
    sig(x2 + 43.18, y - 25.4, "%s at 5625 MHz at the mixer (page 5; computed)" % dbm(LV.LO_AT_MIXER), at=(xn + 7 * G, y), cols=26)
    sig(x2 + 2.54, y - 25.4, "%s sending, %s listening" % (dbm(LV.CH[1]), dbm(LV.CH_LO)), at=(xc - 0.4, y), cols=17)
    why(x2 + 5.08, 63.5, "WHY ONE CHAIN FOR BOTH\nWe never send and listen at once. So the host plays the coded carrier, 5812.5 MHz, in one slot and a plain tone, 5625 MHz, in the next. "
        "One set of parts serves both, and the module needs no oscillator.", cols=54)
    why(x2 + 5.08, y + 48.26, "WHY A RESISTOR AND NOT A SWITCH\n75 ohm in series branch off enough for the transmitter, and the mixer still gets its share. A switch here would be one more part whose "
        "delay can drift, in the one place where that counts most. While we listen the power amplifier is off; how much of the tone still leaks to the antenna is to be measured (docs/BRINGUP.md, section 5).", cols=54)
    note(x2 + 5.08, y + 83.82, "Nothing here changes between a transmit slot and a receive slot, except what the host plays.", cols=54)


# ---- page 4 -----------------------------------------------------------------------------------------------------------
def transmit(c):
    title(20.32, 22.86, "Transmit, and the antenna",
          sub="How much, then the power, then the one antenna that both directions share. The amplifier is on only while the interlock says so.")
    y = 132.08
    h = 251.46
    page(441.96, TOP + h, FOOT)
    section(15.24, TOP, 114.3, h, "HOW MUCH", "attenuator, 0 to 31.75 dB")
    u = chip("U201", 45.72, y, pin="RF1")
    left_port((45.72, y), "TX_1", n=4)
    decouple(u, ["VDD", "P/S"], ["C201"])
    grounds(u, [p.num for p in sch.M.parts["U201"].type.pins if sch.side_on_page(u, p.num) == "bottom"])
    q = xy(u, "RF2")
    tag(q[0] + 0.5 * G, y, "TX_2", size=0.9)
    x1 = 132.08
    e = lie("C202", *q, "PA_IN", lead=2 * G, to=x1 + 12.7)
    finish(u)
    sig(20.32, 73.66, "%s from the common chain (page 3)" % dbm(LV.TX_1), at=(40.64, y), cols=22)
    sig(99.06, 73.66, "%s at the least attenuation" % dbm(LV.PA_IN), at=(e[0] - 9 * G, y), cols=14)
    yb = 180.34
    note(20.32, yb, "PE43711, set by software through three slow lines (ATT_LE, ATT_CLK, ATT_SI, page 7).\n- It takes steps of 0.25 dB, but at 5.8 GHz only steps of 1 dB are sure to go the right way [ds].\n"
         "- It wakes at 31.75 dB, the least power [ds].\n- P/S is high: its serial port decides. The pins for setting it by hand are grounded.", cols=58)
    why(20.32, yb + 27.94, "WHY IN FRONT OF THE POWER AMPLIFIER\nHere the signal is small: the attenuator's own loss, some 2.6 dB, costs gain and not power already made, and almost nothing is burnt in it. "
        "Behind the amplifier every dB would be lost from the power already made.", cols=58)
    warn(20.32, yb + 55.88, "LEAVE IT ALONE WHILE TIMING\nEach step has a delay of its own, and that would be read as time (HOST_REQUIREMENTS, H11). Set the power first, then measure.", cols=58)
    why(20.32, yb + 78.74, "WHY THIS ATTENUATOR\nSet up like this it always wakes at its greatest attenuation [ds]. One that woke at none would send full power whenever software forgot it.", cols=58)

    section(x1, TOP, 132.08, h, "POWER", "30 dB, only while TX_ON is high")
    a = chip("U202", *e, pin="RF_IN")
    pts = [xy(a, p) for p in ("20", "19", "18", "9")]
    yc = pts[0][1] - 8 * G
    bar(pts, yc, vertical=False)
    xk0 = pts[0][0]
    W((xk0, yc), (xk0, yc - G))
    flag("3V3", xk0, yc - G)
    x = pts[-1][0]
    for k, r in enumerate(("C203", "C204", "C205", "C207", "C206", "C208")):
        xk = x + (5 + 5 * k) * G
        W((x if k == 0 else xk - 5 * G, yc), (xk, yc))
        if r in ("C206", "C208"):
            b = down(r, xk, yc, end=False)
            rr = "R" + r[1:]
            W(b, (b[0], b[1] + G))
            side_tag(b[0], b[1] + 0.5 * G, netof(rr, "1"), right=True)
            g = V(rr, xk, b[1] + G + 3.81)[1]
            gnd(*g)
        else:
            down(r, xk, yc)
    grounds(a, [p.num for p in sch.M.parts["U202"].type.pins if sch.side_on_page(a, p.num) == "bottom"])
    d = xy(a, "DET")
    W(d, (d[0] + 13 * G, d[1]))
    down("C209", d[0] + 3 * G, d[1])
    down("R209", d[0] + 8 * G, d[1])
    port(d[0] + 13 * G, d[1], "PA_DET", face="right", shape="output")
    q = xy(a, "RF_OUT")
    tag(q[0] + 0.5 * G, y, "PA_OUT", size=0.9)
    eo = ser("C210", *q, lead=3 * G)
    finish(a)
    note(x1 + 5.08, yb, "TQP5525, made for 5 GHz Wi-Fi: 30.5 dB and +22 dBm clean at 3.3 V [ds]. It is on only while TX_ON is high (page 7) and then takes "
         "about %d mA (estimate).\nDET gives a voltage that follows the power sent; C209 and R209 smooth it, software reads it as PA_DET." % LV.B.mA["power amplifier"][0], cols=64)
    why(x1 + 5.08, yb + 30.48, "WHY AN AMPLIFIER THAT BENDS WOULD DO\nThe pattern (MSK) keeps the carrier's size constant and moves only its phase. An amplifier near its limit "
        "bends sizes, and turns the phase with the size. If the size never changes, both stay constant and spread nothing. We still stay %.0f dB below the +22 dBm." % (22 - LV.PA_OUT), cols=64)
    why(x1 + 5.08, yb + 55.88, "WHY SIX CAPACITORS\nThe current jumps by 0.4 A at every slot. 10 uF stand on each side of the last stage's supply, 100 nF at the first two, and 220 pF with 2 ohm on each side: "
        "the 2 ohm keep capacitors and copper from ringing. All six are the maker's circuit [ds].", cols=64)
    warn(x1 + 5.08, yb + 81.28, "The power amplifier needs up to 0.8 us to fall silent [ds]: the receiver waits for that (page 7).", cols=64)
    why(x1 + 5.08, yb + 93.98, "WHY THIS AMPLIFIER\nThe cage has 3.3 V and nothing higher, and this one is specified there. It covers 4.9 to 5.925 GHz and turns on and off in 0.4 us (typical; 0.8 at most) [ds], "
        "short beside a slot of 128.", cols=64)

    x2 = x1 + 134.62
    section(x2, TOP, 160.02, h, "TO THE ANTENNA", "switch -> filter -> jack, both ways")
    ex = (x2 + 22.86, y)
    W(eo, ex)
    s = chip("U203", ex[0], y - 4 * G, pin="RF2", mirror="y")
    p2 = xy(s, "RF2")
    tag(eo[0] + G, y, "PA_SW", size=0.9)
    W(p2, (p2[0] - 3 * G, p2[1]))
    port(p2[0] - 3 * G, p2[1], "RX_1", face="left", shape="output")
    decouple(s, ["VDD"], ["C211"])
    q = xy(s, "RFIN")
    W(q, (q[0] + 6 * G, q[1]))
    tag(q[0] + G, q[1], "ANT_1", size=0.9)
    f = bpf("FL201", q[0] + 6 * G, q[1])
    p = xy(f, "OUT")
    W(p, (p[0] + 15 * G, p[1]))
    tag(p[0] + G, p[1], "ANT", size=0.9)
    finish(s)
    down("L201", p[0] + 6 * G, p[1])
    jack("J2", p[0] + 15 * G, p[1], face="left")
    sig(x2 + 2.54, 63.5, "%s" % dbm(LV.AT_SWITCH), at=(x2 + 5.08, y), cols=20)
    sig(p[0] + 12.7, 63.5, "About %s at the least attenuation (computed; a strong set of parts gives more), settable some 30 dB down. At 1 km, with 2 dBi antennas, %s comes in." % (dbm(LV.JACK), dbm(LV.FAR)), at=(p[0] + 11 * G, p[1]), cols=28)
    yb = 162.56
    note(x2 + 5.08, yb, "BGS12SN6, a two-way switch. RX_ON low: the antenna to the power amplifier. High: to the receiver. It loses 0.5 to 0.65 dB (typical) [ds].\n"
         "FL201, TDK 2263A1-H, loses only 0.63 dB, takes 31 dBm, and takes off 25 dB or more at twice our frequency [ds].", cols=40)
    warn(x2 + 5.08, yb + 40.64, "PASSIVE ANTENNAS ONLY\nFor DC the jack is a short to ground, through L201. Work into a cable or a load first: this is an experimental transmitter without an approval.", cols=40)
    why(x2 + 83.82, yb, "WHY ONE ANTENNA, IN TURNS\nBoth directions then use the same way through the air: the same antenna, the same reflections, the same turn of the drone. "
        "Taken from each other, they cancel. On one recorded flight: 0.3 ps rms, against 3.9 with two antennas and two carriers (simulated).", cols=40)
    why(x2 + 83.82, yb + 40.64, "WHY A COIL TO GROUND\nL201 leads static off the antenna before it reaches a chip. At 5.8 GHz 10 nH are near their own resonance, so the line hardly sees it.", cols=40)
    why(x2 + 5.08, yb + 68.58, "WHY THIS SWITCH\nIt could be had. The BGS12WN6 has the same pins and holds back some 8 dB more [ds], but JLCPCB had one left (December 2026). It fits these pads.", cols=40)
    why(x2 + 83.82, yb + 68.58, "WHY ANOTHER FILTER THAN PAGE 3\nEvery dB here is lost twice: from what we send, and from what we hear. This type loses half as much as those, and takes our power.", cols=40)


# ---- page 5 -----------------------------------------------------------------------------------------------------------
def receive(c):
    title(20.32, 22.86, "Receive: from the antenna to 187.5 MHz",
          sub="A second switch guards the receiver. Two amplifiers lift the signal above the mixer's noise. The mixer moves it down to where one bit can carry it.")
    y = 124.46
    h = 213.36
    page(474.98, TOP + h, FOOT)
    section(15.24, TOP, 93.98, h, "THE SECOND SWITCH", "receiver, or 50 ohm")
    s = chip("U301", 40.64, y, pin="RFIN")
    left_port((40.64, y), "RX_1")
    decouple(s, ["VDD"], ["C301"])
    p, q = xy(s, "RF1"), xy(s, "RF2")
    W(p, (p[0] + 3 * G, p[1]))
    tag(p[0] + 0.5 * G, p[1], "RX_LOAD", up=False, size=0.8)
    down("R301", p[0] + 3 * G, p[1])
    tag(q[0] + 0.5 * G, y, "RX_2", size=0.9)
    x1 = 111.76
    e = lie("C302", *q, "RX_3", lead=3 * G, to=x1 + 7.62)
    finish(s)
    sig(63.5, 66.04, "%s for a sender 1 km away: 2 dBi antennas, both switches passed (computed)" % dbm(LV.RX_IN), at=(e[0] - 9 * G, y), cols=22)
    yb = 167.64
    note(20.32, yb, "The second BGS12SN6. RX_ON high joins its input to the receiver. Low, it ends the line in 50 ohm (R301), and most of what leaks through the first switch ends there.", cols=46)
    why(20.32, yb + 27.94, "WHY TWO SWITCHES\nWhile the power amplifier sends, U302 is off, and off it stands +10 dBm [ds]. One switch holds back 15 to 18 dB at least, two 33 [ds]: "
        "even +27 dBm from the amplifier (our estimate of its limit at 3.3 V) leave -6 dBm here.", cols=46)

    section(x1, TOP, 162.56, h, "TWO AMPLIFIERS AND A FILTER", "13 dB -> filter -> 13 dB")
    W(e, (e[0] + G, y))
    a = lna("U302", "32", e[0] + 2 * G, y)
    e = block("C310", xy(a, "RF_OUT"), "RX_4", "RX_4A")
    f = bpf("FL301", *e)
    e = block("C311", xy(f, "OUT"), "RX_5", "RX_5A")
    b = lna("U303", "33", e[0] + G, y)
    p = xy(b, "RF_OUT")
    note(x1 + 5.08, yb, "SKY65404-31, twice: 13 dB and 1.0 dB of noise each [ds]. They are on only while RX_ON is high. 47 ohm to each enable, not the maker's 100: "
         "one gate feeds both, each takes 3 mA, and the pin asks for 2.5 V.", cols=78)
    why(x1 + 5.08, yb + 22.86, "WHY AMPLIFY BEFORE THE MIXER\nThe mixer is noisy: 13 dB at this frequency is our guess, its maker gives none. What stands in front of it covers that. With %.0f dB from the jack to the "
        "mixer the whole receiver comes to %.1f dB, or %.1f with the noise at the image (see right; computed). 3 dB more in the mixer would cost it 0.3." % (LV.BEFORE_MIXER, LV.NF, LV.NF + 3.0), cols=78)
    why(x1 + 5.08, yb + 50.8, "WHY A FILTER BETWEEN THEM, AND NOT IN FRONT\nIn front, its 1.2 dB would be 1.2 dB of noise. The antenna's own filter (page 4) already keeps the loudest neighbours, "
        "2.4 GHz above all, away from the first amplifier. This one, behind 13 dB of gain, costs next to nothing.", cols=78)
    sig(x1 + 48.26, 63.5, "%s at 1 km" % dbm(LV._after(LV.FAR, LV.B.rx, "SKY", 1)), at=(xy(a, "RF_OUT")[0] + 7 * G, y), cols=20)

    x2 = x1 + 165.1
    section(x2, TOP, 180.34, h, "DOWN TO 187.5 MHz", "one line -> a pair -> mixer")
    tag(p[0] + 0.5 * G, y, "RX_6", up=False, size=0.9)
    W(p, (x2 + 5.08, y))
    e = lie("C303", x2 + 5.08, y, "RX_7", lead=0)
    sig(x2 + 5.08, 88.9, "%s at 1 km" % dbm(LV.RX_7 - 0.3), at=(e[0] - 3 * G, y), cols=20)
    t = chip("T301", *e, pin="UNBAL")
    grounds(t, ["2", "5"])
    m = None
    for bal, sfx, ref, cap, up_, txt in (("BAL2", "P", "R303", "C305", True, "above"), ("BAL1", "N", "R304", "C306", False, "below")):
        p = xy(t, bal)
        W(p, (p[0] + 3 * G, p[1]))
        tag(p[0] + 0.5 * G, p[1], "MB_" + sfx, up=up_, size=0.8)
        e = ser(ref, p[0] + 3 * G, p[1], text=txt)
        W(e, (e[0] + 2 * G, e[1]))
        tag(e[0] + 0.5 * G, e[1], "MM_" + sfx, up=up_, size=0.8)
        e = ser(cap, e[0] + 2 * G, e[1], text=txt)
        W(e, (e[0] + 4 * G, e[1]))
        tag(e[0] + 0.5 * G, e[1], "MIX_" + sfx, up=up_, size=0.8)
        if m is None:
            m = chip("U304", e[0] + 4 * G, e[1], pin="IN+")
    x4 = xy(t, "BAL2")[0] + 3 * G
    ya, y_ = xy(t, "BAL2")[1], xy(t, "BAL1")[1]
    V("C304", x4, (ya + y_) / 2, text="left")
    J(x4, ya)
    J(x4, y_)
    decouple(m, ["VCC1", "VCC2"], ["C309"])
    grounds(m, ["4", "9", "12", "13", "16", "17"])
    p, q = xy(m, "LO+"), xy(m, "LO-")
    xl = p[0] - 13 * G
    port(xl, p[1], "CARRIER", face="left", shape="input")
    e = ser("C307", xl, p[1], lead=2 * G)
    W(e, p)
    tag(e[0] + G, p[1], "LO_P", size=0.9)
    lo = (xl + 0.5 * G, p[1])
    e = ser("C308", q[0] - 3 * G, q[1], dx=-1, lead=0, text="below")
    W((q[0] - 3 * G, q[1]), q)
    tag(q[0] - 2.5 * G, q[1], "LO_N", size=0.9)
    W(e, (e[0] - G, e[1]))
    gnd(e[0] - G, e[1], rot=270)
    p = xy(m, "IADJ")
    W(p, (p[0] + 3 * G, p[1]))
    tag(p[0] + 0.5 * G, p[1], "IADJ", size=0.9)
    down("R302", p[0] + 3 * G, p[1])
    finish(m, shapes={"OUT+": "output", "OUT-": "output"})
    o = xy(m, "OUT+")
    sig(o[0] - 10.16, 81.28, "187.5 MHz, a pair of 244 ohm; %s at 1 km (computed)" % dbm(LV.IF_MIX), at=(o[0] + 0.5 * G, o[1]), cols=22)
    sig(x2 + 7.62, lo[1] + 10.16, "The tone from page 3: 5625 MHz, %s (computed). The mixer asks for -6 to +6 [ds, to 5 GHz]." % dbm(LV.LO_AT_MIXER), at=lo, cols=26)
    note(x2 + 5.08, 60.96, "HHM1752A2, a balun: one line of 50 ohm becomes a pair of 200. TDK marks it not for new designs. R303, R304 are links and C304 stays off: places to tune on the bench. The board's copper alone matches the pair "
         "to the mixer: 0.2 dB lost, against 5.5 with the parts that look right on paper (computed, sim/field).", cols=60)
    yb = 187.96
    note(x2 + 5.08, yb, "LTC5510, a mixer with a little gain. Its maker lists it to 6 GHz, but gives gain and noise only to 3, and curves to 6 (page 26, at 5 V); we run it from 3.3. 1 k at IADJ sets 90 mA. "
         "On in 0.6 us [ds]. LO- is grounded for RF, as in the maker's 6 GHz circuit.", cols=46)
    why(x2 + 93.98, yb, "WHY 187.5 MHz, AND NOT STRAIGHT TO ZERO\nAt zero the mixer's own offsets would sit on the signal. Here one bit holds the whole phase. And 1 ps of error behind the mixer "
        "is only %.2f ps of carrier time: the long way back hardly matters." % (187.5 / LV.B.FC), cols=46)
    why(x2 + 93.98, yb + 27.94, "WHY THE TONE STANDS BELOW THE CARRIER\n5625 MHz is 9/4 of 2.5 Gb/s: hosts of 2.5 and of 5.0 Gb/s can both play it cleanly. Noise at %.1f MHz, as far below the tone, "
        "comes down to 187.5 too: the filters pass it, and it costs 3 dB. A tone above would let in %.1f instead, hardly better." % (LV.IMAGE, LV.B.FC + 2 * 187.5), cols=46)
    why(x2 + 5.08, yb + 27.94, "WHY THIS MIXER\nIt runs from 3.3 V, asks for only 0 dBm of tone, and its output reaches down to 187.5 MHz. It gains a little where a passive mixer loses, and a pin "
        "turns it off while we send.", cols=46)


# ---- page 6 -----------------------------------------------------------------------------------------------------------
def intermediate(c):
    title(20.32, 22.86, "The 187.5 MHz way back to the host",
          sub="One line out of the mixer's pair, a filter, %.0f dB, and a limiting amplifier that hands the host one bit: when did the received wave cross zero?" % LV.IF_GAIN)
    y = 119.38
    h = 198.12
    page(518.16, TOP + h, FOOT)
    section(15.24, TOP, 93.98, h, "OUT OF THE MIXER", "a pair, 244 ohm -> one line, 50")
    x = 33.02
    yn = y + 12 * G
    port(x, y, "IF_P", face="left", shape="input")
    W((x, y), (x + 3 * G, y))
    up("L401", x + 3 * G, y)
    e = ser("L402", x + 3 * G, y, lead=3 * G)
    xn = e[0] + 3 * G
    port(x, yn, "IF_N", face="left", shape="input")
    W((x, yn), (x + 3 * G, yn))
    down("L403", x + 3 * G, yn)
    e2 = ser("C402", x + 3 * G, yn, lead=3 * G)
    W(e2, (xn, yn), (xn, y))
    W(e, (xn, y))
    x1 = 111.76
    W((xn, y), (x1 + 5.08, y))
    J(xn, y)
    tag(xn + G, y, "IF_1", size=0.9)
    down("C401", xn + 5 * G, y)
    sig(20.32, 66.04, "%s for a sender 1 km away (computed)" % dbm(LV.IF_MIX), at=(x + G, y), cols=22)
    yb = 180.34
    note(20.32, yb, "Four parts do a transformer's work: L402 and C401 delay one side, C402 and L403 advance the other, and the two meet in step at IF_1.\n"
         "The supply of the mixer's two output pins, 32 mA each, comes through L401 and L403.", cols=46)
    warn(20.32, yb + 33.02, "Those pins need 3.10 V or more. So the coils' resistance counts: 0.66 and 0.87 ohm leave them 3.12 at the lowest supply (gen/circuit.py checks it).", cols=46)

    section(x1, TOP, 104.14, h, "THE IF FILTER", "three sections, about %.0f MHz wide" % (10 * round(LV.IF_WIDTH / 10)))
    e = ser("C403", x1 + 5.08, y)
    W(e, (e[0] + 11 * G, y))
    tag(e[0] + 0.5 * G, y, "IF_2", size=0.9)
    down("L404", e[0] + 3 * G, y)
    down("C404", e[0] + 8 * G, y)
    e = ser("L405", e[0] + 11 * G, y)
    W(e, (e[0] + 2 * G, y))
    tag(e[0] + 0.5 * G, y, "IF_3", up=False, size=0.9)
    e = ser("C405", e[0] + 2 * G, y)
    x2 = x1 + 106.68
    W(e, (x2 + 5.08, y))
    tag(e[0] + 0.5 * G, y, "IF_4", size=0.9)
    down("L406", e[0] + 3 * G, y)
    down("C406", e[0] + 8 * G, y)
    lo = LV.IF_LOSS
    sig(x1 + 46.99, 66.04, "Mixer to amplifier, lattice included: %.1f dB lost at 187.5 MHz, %d or more at 100 and at 400 (computed)" % (-lo[187.5], -max(lo[100.0], lo[400.0])),
        at=(e[0] + 10.5 * G, y), cols=30)
    note(x1 + 5.08, yb - 20.32, "Its middle is at 212.5 MHz. Our 187.5 stands lower, where it loses 0.5 dB more; hosts of 2.5 Gb/s need that place (page 5).", cols=52)
    why(x1 + 5.08, yb, "WHY FILTER HERE\nThe limiter at the end keeps one bit, and in one bit the loudest wins. So what we do not want has to go before it. The signal fills some 50 MHz; "
        "beyond that there are noise, other people's 5 GHz stations, and what the mixer lets through of its tone.", cols=52)
    why(x1 + 5.08, yb + 33.02, "WHY NO NARROWER\nA narrower filter would delay more, and its delay would move more with temperature. The host's FPGA does the fine filtering, "
        "in numbers that do not drift.", cols=52)

    section(x2, TOP, 127.0, h, "%.0f dB, THEN 3 dB OFF" % LV.IF_GAIN, "amplifier -> pad")
    e = lie("C407", x2 + 5.08, y, "IF_5", lead=G)
    a = chip("U401", *e, pin="RFIN")
    decouple(a, ["VCC"], ["C408"])
    grounds(a, ["3", "4", "6", "8", "9"])
    finish(a, skip=("RFOUT",))
    p = xy(a, "RFOUT")
    W(p, (p[0] + 8 * G, y))
    tag(p[0] + 0.5 * G, y, "IF_6", up=False, size=0.9)
    up("L407", p[0] + 5 * G, y)
    e = ser("C409", p[0] + 8 * G, y)
    W(e, (e[0] + 3 * G, y))
    tag(e[0] + 0.5 * G, y, "IF_7", size=0.9)
    down("R401", e[0] + 2 * G, y, text="left")
    e = ser("R402", e[0] + 3 * G, y)
    x3 = x2 + 129.54
    W(e, (x3 + 5.08, y))
    tag(e[0] + 0.5 * G, y, "IF_8", size=0.9)
    down("R403", e[0] + 2 * G, y)
    note(x2 + 5.08, yb - 20.32, "TRF37D73: %.0f dB from 3.3 V and 53 mA, 50 ohm in and out, so nothing else is needed to match it [ds]. L407 feeds its output pin. PWDN is TX_ON: off while we send." % LV.IF_GAIN, cols=62)
    note(x2 + 5.08, yb - 5.08, "R401, R402 and R403 are a pad of 3 dB. It keeps the amplifier's largest output within the 2.5 V that the limiter's input stands [ds].", cols=62)
    why(x2 + 5.08, yb + 12.7, "WHY AMPLIFY THE NOISE\nThe limiter must decide on what the antenna brought, not on its own noise. Behind amplifier and pad the receiver's noise alone is "
        "%.1f mV rms at the limiter's input, and in it a signal from 1 km, %.0f dB weaker (computed)." % (LV.NOISE_MV, LV.NOISE - LV.LIM), cols=62)
    why(x2 + 5.08, yb + 40.64, "WHY A SIGNAL BELOW THE NOISE IS ENOUGH\nThe host knows the code and uses some 3750 chips of it in every slot. What agrees with them adds up in step, the noise only as the root of their number. "
        "At 1 km that leaves 0.12 ps of noise in a loop of 1 kHz (computed).", cols=62)

    section(x3, TOP, 154.94, h, "ONE BIT BACK TO THE HOST", "limiting amplifier -> RD")
    u = limiter("U402", "42", x3 + 53.34, y)
    e = ser("C410", x3 + 5.08, y, lead=G)
    W(e, (x3 + 53.34, y))
    tag(e[0] + 4 * G, y, "LIM_P", size=0.9)
    q = xy(u, "DIN-")
    e = ser("C411", q[0] - 5 * G, q[1], dx=-1, lead=0, text="below")
    W((q[0] - 5 * G, q[1]), q)
    tag(q[0] - 4 * G, q[1], "LIM_N", up=False, size=0.9)
    W(e, (e[0] - 3 * G, e[1]))
    tag(e[0] - 2.5 * G, e[1], "LIM_T", size=0.9)
    down("R404", e[0] - 3 * G, e[1], text="right")
    for pin, ref, net, out, t in (("DOUT+", "C412", "RDL_P", "RD_P", "above"), ("DOUT-", "C413", "RDL_N", "RD_N", "below")):
        q = xy(u, pin)
        tag(q[0] + 0.5 * G, q[1], net, up=t == "above", size=0.8)
        e = ser(ref, *q, lead=6 * G, text=t)
        right_port(e, out, n=3)
    finish(u)
    sig(x3 + 97.79, 66.04, "Near 187.5 MHz, 100 ohm. A square wave from a sender within some %.0f m; from farther away smaller, and noisy (computed). Not data." % (50 * round(LV.SQUARE_M / 50)), at=(e[0] + G, y), cols=26)
    sig(x3 + 5.08, 66.04, "%s of signal at 1 km, %s of noise" % (dbm(LV.LIM), dbm(LV.NOISE)), at=(x3 + 35.56, y), cols=20)
    yb = 185.42
    note(x3 + 5.08, yb, "ONET8501P again, now at its slowest, 2.2 GHz (RATE 0, 0). It is off the bus: both limiters have the one address, 0x44, so its clock is held high "
         "and nothing can write to it. LOS goes high when little is heard.", cols=80)
    why(x3 + 5.08, yb + 17.78, "WHY ONE BIT AND NO CONVERTER\nThe phase is in when the wave crosses zero, and one bit says that. A weak signal in noise loses about 2 dB by it. "
        "For that the host needs no converter: RD is the pair that any SFP has.", cols=80)
    warn(x3 + 5.08, yb + 38.1, "TWO THINGS TO MEASURE FIRST\nIts swing is full only from 8 mV peak to peak at its input (typical; 20 at most) [ds]. Below that it only amplifies, and the host's own input makes the bit. "
         "And its sheet does not say at which swing it wakes: 600 mV or 300.", cols=80)


# ---- page 7 -----------------------------------------------------------------------------------------------------------
def control(c):
    title(20.32, 22.86, "Control: what lets it transmit, and what software sees",
          sub="Two keys must turn before it sends: one is software's, one the host's fast line. The receiver opens only after a wait in which the transmitter falls silent.")
    hA = 198.12
    page(510.54, TOP + hA + 2.54 + 86.36, "Times and voltages here: worked out by hand from the parts' data sheets [ds]. H9, H10: docs/HOST_REQUIREMENTS.md.\n" + FOOT.split("\n")[1])
    section(15.24, TOP, 175.26, hA, "WHAT SOFTWARE SETS AND READS", "I2C -> eight pins")
    y0 = 88.9
    u = chip("U503", 48.26, y0, pin="SCL")
    decouple(u, ["DVDD", "AVDD"], ["C502"])
    q = xy(u, "DECAP")
    W(q, (q[0] - 3 * G, q[1]))
    tag(q[0] - 2.5 * G, q[1], "DECAP", size=0.8)
    down("C503", q[0] - 3 * G, q[1], text="left")
    xr = xy(u, "IO2")[0] + 4 * G
    xp = xr + 6 * G
    for pin, ref, net, says in (("IO2", "R503", "CHAIN_OFF", "high: the first limiter is off, and\nwith it all of 5.8 GHz"),
                                ("IO3", "R505", "ATT_LE", ""), ("IO4", "R506", "ATT_CLK", "the attenuator's three lines rest low,\nso it stays where it wakes: 31.75 dB,\nthe least power (page 4)"),
                                ("IO5", "R507", "ATT_SI", "")):
        p = xy(u, pin)
        W(p, (xp, p[1]))
        (up if ref == "R503" else down)(ref, xr, p[1])
        port(xp, p[1], net, face="right", shape="output")
        for k, ln in enumerate(says.split("\n")):
            word(xp + 21.59, p[1] - 1.27 + 3.81 * k, ln, size=1.8)
    finish(u, skip=("IO0", "IO1", "IO7"), shapes={"SDA": "bidirectional"})
    arm, back = xy(u, "IO1"), xy(u, "IO7")
    right_port(xy(u, "IO0"), "PA_DET", n=10, shape="input")
    word(xp + 21.59, xy(u, "IO0")[1] + 0.9, "reads the power amplifier's detector", size=1.8)
    word(xr, xy(u, "IO6")[1] + 0.9, "IO6 is free", size=1.8)
    xB = 193.04
    yA = arm[1] - 3 * G
    n = chip("U501", xB + 55.88, yA, pin="A")
    a, b = xy(n, "A"), xy(n, "B")
    W(arm, b)
    up("R502", xr, arm[1])
    tag(xr + 6 * G, arm[1], "ARM_N", size=1.1)
    word(xp + 21.59, arm[1] - 1.9, "low: armed. Rests high", size=1.8)
    yb = 185.42
    note(20.32, yb, "ADS7128, address 0x10: eight pins, each an input that measures, or a plain output. All wake as inputs [ds], so at first the resistors alone decide what rests where. "
         "C503 is its inner supply's.", cols=45)
    warn(20.32, yb + 25.4, "WRITE THE VALUE BEFORE THE DIRECTION\nIts output register wakes as 0, and ARM_N low is \"armed\". So: first write ARM_N and CHAIN_OFF high, then make them outputs "
         "(HOST_REQUIREMENTS, H10).", cols=45)
    why(106.68, yb, "WHY ONE CHIP FOR ALL OF IT\nOf the cage's lines only I2C can carry so many settings. This one has outputs for the slow lines and inputs that see the power sent and what the "
        "interlock decided. It does not see RX_ON: that takes a probe (docs/BRINGUP.md, section 3).", cols=44)

    section(xB, TOP, 152.4, hA, "THE INTERLOCK", "sends only if both keys are low")
    W(a, (a[0] - 15 * G, a[1]))
    port(a[0] - 15 * G, a[1], "TX_DISABLE", face="left", shape="input")
    up("R501", a[0] - 8 * G, a[1])
    decouple(n, ["VCC"], ["C501"])
    finish(n, skip=("Y",))
    q = xy(n, "Y")
    xC = xB + 154.94
    xd = xC + 15.24
    W(q, (xd, q[1]))
    tag(q[0] + 0.5 * G, q[1], "TX_ON", size=1.1, shape="output")
    x9 = q[0] + 7 * G
    e = vser("R509", x9, q[1], dy=1, lead=2 * G)
    J(x9, q[1])
    W(e, (x9, back[1]), back)
    tag(back[0] + 5 * G, back[1], "TX_ON_S", size=1.1)
    down("R504", x9 + 6 * G, q[1], drop=2 * G)
    xt = x9 + 12 * G
    W((xt, q[1]), (xt, q[1] - 6 * G), (xt + 2 * G, q[1] - 6 * G))
    J(xt, q[1])
    port(xt + 2 * G, q[1] - 6 * G, "TX_ON", face="right", shape="output")
    sig(x9 + 2.54, 60.96, "High: power amplifier on, IF amplifier off (pages 4 and 6)", at=(xt + G, q[1] - 6 * G), cols=28)
    note(xB + 5.08, arm[1] + 20.32, "74LVC1G57, wired as NOR (pin 6, our B, is C in its sheet): TX_ON is high only when TX_DISABLE and ARM_N are both low. Its inputs switch at two levels, so a slow edge from a host counts once.", cols=40)
    why(x9 + 2.54, arm[1] + 20.32, "WHY IT READS ITSELF BACK\nThrough 10 k software sees what the gate decided. It cannot push the gate's output the other way.", cols=25)
    why(xB + 5.08, yb - 10.16, "WHY TWO KEYS\nIt must radiate nothing in a host that does not know it. But an ordinary host pulls TX_DISABLE low to get light. So the second key, ARM_N, "
        "needs software that knows this module. Both rest high.", cols=40)
    why(xB + 81.28, yb - 10.16, "WHY 4.7 k AT ONE AND 10 k AT THE OTHER\nAn ECP5 that is not yet configured pulls its pins low with up to 150 uA. Against that 4.7 k still hold TX_DISABLE at 2.3 V or so: off. ARM_N never leaves the module, so 10 k will do.", cols=36)
    warn(xB + 5.08, yb + 25.4, "ONCE ARMED, IT STAYS ARMED\nARM_N is a bit in U503. It outlives a reset of the host. So the host must let TX_DISABLE rest high, and disarm before it resets (H9).", cols=40)

    section(xC, TOP, 144.78, hA, "THE RECEIVER WAITS", "off at once, on 1.5 to 3 us late")
    e = ser("R512", xd, q[1], lead=G)
    xk = e[0] + G
    i = chip("U502", xk + 14 * G, q[1], pin="A")
    W(e, xy(i, "A"))
    aa, bb = H("D501", (xd + e[0]) / 2 + G / 2, q[1] - 5 * G)
    W((xd, q[1]), (xd, aa[1]), aa)
    W(bb, (xk, bb[1]), (xk, q[1]))
    J(xd, q[1])
    J(xk, q[1])
    tag(xk + 6 * G, q[1], "RX_WAIT", size=1.0)
    down("C505", xk + 3 * G, q[1])
    finish(i, skip=("Y",))
    ro = xy(i, "Y")
    right_port(ro, "RX_ON", n=6)
    sig(ro[0] - 22.86, 60.96, "High: both switches to the receiver, its amplifiers and the mixer on (pages 4 and 5)", at=(ro[0] + 3 * G, ro[1]), cols=30)
    note(xC + 5.08, arm[1] + 20.32, "TX_ON rises: D501 lifts RX_WAIT at once, the inverter drops RX_ON, and the receiver is told to close.\n"
         "TX_ON falls: the 220 pF empty through 10 k, RX_WAIT sinks slowly, and RX_ON comes back only 1.5 to 3 us later (computed).", cols=74)
    why(xC + 5.08, arm[1] + 45.72, "WHY WAIT\nThe power amplifier needs up to 0.8 us to fall silent [ds], and the switches move within 0.5 [ds]. Without the wait its last power could run into the "
        "first receive amplifier, which stands +1 dBm while it is on [ds].", cols=74)
    warn(xC + 5.08, yb - 12.7, "AT BOTH EDGES THE HOST MUST HELP\nWhen TX_DISABLE falls, the amplifier wakes about as fast as the antenna switch turns; when it rises, the amplifier works on for up to 0.8 us. "
         "So the host plays nothing near 5.8 GHz from 1 us before each edge to 1 us after it (H9).", cols=74)
    note(xC + 5.08, yb + 12.7, "Of a slot of 128 us the wait takes about 3 at most. The host uses what it hears from 4 us after the edge.", cols=74)

    y2 = TOP + hA + 2.54
    h2 = 86.36
    section(15.24, y2, 175.26, h2, "IDENTITY", "an ordinary SFP memory")
    yc = y2 + 38.1
    m = chip("U504", 48.26, yc, pin="SCL")
    decouple(m, ["VCC"], [], rise=G)
    q = xy(m, "WP")
    W(q, (q[0] - 7 * G, q[1]))
    tag(q[0] - 2.5 * G, q[1], "EE_WP", up=False, size=0.8)
    tp("TP501", q[0] - 3 * G, q[1], name_at="left")
    vser("R510", q[0] - 7 * G, q[1], dy=1, lead=0)
    e = sch.PLACED["R510"][0]
    S_power_down("3V0", *max((e.pin("1"), e.pin("2")), key=lambda z: z[1]))
    finish(m, shapes={"SDA": "bidirectional"})
    note(96.52, y2 + 17.78, "AT24C02, address 0x50. SFP hosts read this memory to learn what is plugged in: maker, name, power. Once written at bring-up, ours says that this is a radio.\n"
         "It is locked by R510. While writing it, hold TP501 to ground: the bare square on the underside, 1 mm wide.", cols=50)
    why(96.52, y2 + 45.72, "WHY LOCKED\nA host that writes to the wrong address would wipe out what the module is.", cols=50)

    section(xB, y2, 152.4, h2, "THERMOMETER", "good to 0.2 degrees -> TX_FAULT")
    t = chip("U505", xB + 30.48, yc, pin="SCL")
    decouple(t, ["V+"], ["C504"])
    finish(t, shapes={"SDA": "bidirectional"})
    note(xB + 76.2, y2 + 17.78, "TMP117, address 0x48. Its ALERT is the SFP's TX_FAULT: high above 80 C, until it is below 70 again.", cols=39)
    warn(xB + 76.2, y2 + 38.1, "Two bits and two limits have to be written into its own memory once (H10). Until then a new module reports a fault.", cols=39)
    why(xB + 5.08, y2 + 62.23, "WHY SO GOOD A ONE: the common chain drifts with its temperature, and that drift does not cancel (page 3). What we cannot cancel we want to correct. It stands on the underside, 6 mm from the power amplifier and 17 to 32 mm from the parts of that chain: well placed to raise the alarm. How well it follows the chain is to be measured.", cols=80)
    note(xC + 5.08, y2 + 5.08, "SWITCHING IT ON, IN THIS ORDER (H10)\n- TX_DISABLE high.\n- U503: values first, then outputs.\n- Attenuator at 31.75 dB, the least power.\n- The first time only: ARM_N low while TX_DISABLE and CHAIN_OFF are high. TX_ON_S must read low; if not, ARM_N high again (CHAIN_OFF stays high), and stop.\n"
         "- A new module, once: the thermometer's two bits and two limits, and the identity.\n- First limiter to 900 mV, then CHAIN_OFF low.\n- ARM_N low last.", cols=74)


def S_power_down(net, x, y):
    """A rail's flag hanging down at the end of a part that hangs down."""
    sch.S.power(net, x, y, rot=180)


# name, title, one line for the root's box, what draws it (which sets the page's own size: page())
ALL = [
    ("host", "the SFP contacts and the supplies", "Twenty contacts. A slow switch, a quiet 3.0 V.", host),
    ("chain", "the common chain", "Remakes the edges, keeps the 5.8 GHz: the signal to send, or the mixer's tone.", chain),
    ("transmit", "transmit and antenna", "How much, the power, and the one antenna.", transmit),
    ("receive", "receive and mixer", "Guards the receiver, lifts the signal, moves it down to 187.5 MHz.", receive),
    ("intermediate", "the 187.5 MHz way back", "Filter, 22 dB, and one bit for the host.", intermediate),
    ("control", "control and interlock", "Two keys to transmit; what software sets, reads and is warned by.", control),
]
