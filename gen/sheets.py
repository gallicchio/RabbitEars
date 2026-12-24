#!/usr/bin/env python3
"""The six sheets, each a function that places the model's parts by reference and draws the wires (gen/sch.py's toolbox).
The signal runs left to right on every sheet. What is drawn is compared with gen/circuit.py by gen/draw.py."""
import sch
from sch import *      # noqa: F401,F403

G = 2.54


def right_port(p, net, n=3, shape="output"):
    W(p, (p[0] + n * G, p[1]))
    port(p[0] + n * G, p[1], net, face="right", shape=shape)


def left_port(p, net, n=3, shape="input"):
    W(p, (p[0] - n * G, p[1]))
    port(p[0] - n * G, p[1], net, face="left", shape=shape)


def lie(ref, x, y, net, lead=G, text="above"):
    """A series part to the right of (x, y), and `net`, the one after it, named on a short wire. Returns the far end."""
    e = ser(ref, x, y, lead=lead, text=text)
    W(e, (e[0] + 4 * G, y))
    tag(e[0] + 0.5 * G, y, net, up=False, size=0.8)
    return e[0] + 4 * G, y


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
    u = chip(ref, x, y, pin="RF_IN", val_at=(x + 20.32, y + 12.19), ref_at=(x + 20.32, y + 9.65), justify="left", fsize=1.0)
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
    u = chip(ref, x, y, pin="IN", val_at=(x + 5.08, y - 5.08), ref_at=(x + 5.08, y - 8.0), justify="left", fsize=1.0)
    p = xy(u, "GND")
    gnd(*p)
    return u


def chain(c):
    title(20.32, 20.32, "The common chain: the host's one-bit pattern, its edges remade, its 5.8 GHz part kept and amplified")
    y = 116.84
    xp = 22.86
    u = limiter("U101", "11", 68.58, y)
    for pin, ref, net, na, t in (("DIN+", "C101", "TD_P", "TD_PA", "above"), ("DIN-", "C102", "TD_N", "TD_NA", "below")):
        q = xy(u, pin)
        port(xp, q[1], net, face="left", shape="input")
        e = ser(ref, xp, q[1], lead=2 * G, text=t)
        W(e, q)
        tag(e[0] + G, q[1], na, up=t == "above", size=0.8)
    q = xy(u, "DOUT+")
    tag(q[0] + 0.5 * G, y, "PAT_P", size=0.8)
    e = lie("C103", *q, "PAT_1", lead=2 * G)
    f = bpf("FL101", *e)
    q = xy(u, "DOUT-")
    tag(q[0] + 0.5 * G, q[1], "PAT_N", up=False, size=0.8)
    e2 = ser("C104", *q, lead=2 * G, text="below")
    W(e2, (e2[0] + 2 * G, e2[1]))
    tag(e2[0] + 0.5 * G, e2[1], "PAT_NT", size=0.8)
    down("R104", e2[0] + 2 * G, e2[1])
    e = block("C106", xy(f, "OUT"), "CH_1", "CH_1A")
    a = lna("U102", "12", e[0] + G, y)
    e = block("C107", xy(a, "RF_OUT"), "CH_2", "CH_2A")
    f2 = bpf("FL102", *e)
    e = block("C108", xy(f2, "OUT"), "CH_3", "CH_3A")
    b = lna("U103", "13", e[0] + G, y)
    p = xy(b, "RF_OUT")
    W(p, (p[0] + 3 * G, y))
    tag(p[0] + 0.5 * G, y, "CH_4", up=False, size=0.8)
    e = ser("C105", p[0] + 3 * G, y)
    xn = e[0] + 3 * G
    W(e, (xn, y))
    e3 = vser("R105", xn, y, dy=1, lead=3 * G)
    J(xn, y)
    W(e3, (xn, e3[1] + 2 * G))
    port(xn, e3[1] + 2 * G, "TX_1", face="down", shape="output")
    right_port((xn, y), "CARRIER", n=4)
    finish(u)
    about(u, "ONET8501P, limiting amplifier, 11 GHz (RATE 1, 0): remakes the edges the host's board has softened.\n"
             "- Its output rests OFF: CHAIN_OFF is high until software pulls it low.\n- Register 3 must be set to 900 mVpp: address 0x44.\n"
             "- It runs from the quiet 3.0 V: its delay is in the clock.", cols=48, dy=2 * G)
    about(f, "TDK DEA165538BT-2236B1-H: 5.15 to 5.925 GHz, 1.2 dB. Two of them take off the pattern's copies, 1.6 GHz away.", cols=34, dy=8 * G)
    about(a, "SKY65404-31: 13 dB, 1 dB noise. The 0.5 pF stands on the input's own pad: 4 mm away it cost CostasLink 15 dB. No sheet says whether these pins carry DC or the filters pass it: hence a block at every one.", cols=40, dy=8 * G)
    note(xn - 20 * G, y - 24 * G, "In a transmit slot the pattern is the coded 5787.5 MHz signal and goes down through 75 ohm to the attenuator. In a receive slot it is "
         "a 5575 MHz tone, the mixer's local oscillator, and goes right.", cols=52)
    sig(30.48, y - 16 * G, "TD: 5.0 Gb/s, 100 ohm, 500 to 2400 mVpp", cols=26)
    sig(xn + G, y - 9 * G, "-1.9 dBm at the mixer (computed)", cols=20)


def transmit(c):
    title(20.32, 20.32, "Transmit: attenuator, power amplifier, antenna switch, filter, jack")
    y = 101.6
    u = chip("U201", 48.26, y, pin="RF1")
    left_port((48.26, y), "TX_1")
    decouple(u, ["VDD", "P/S"], ["C201"])
    grounds(u, [p.num for p in sch.M.parts["U201"].type.pins if sch.side_on_page(u, p.num) == "bottom"])
    q = xy(u, "RF2")
    tag(q[0] + 0.5 * G, y, "TX_2", size=0.8)
    e = lie("C202", *q, "PA_IN", lead=2 * G)
    finish(u)
    a = chip("U202", *e, pin="RF_IN")
    pts = [xy(a, p) for p in ("20", "19", "18", "9")]
    yb = pts[0][1] - 8 * G
    bar(pts, yb, vertical=False)
    x0 = pts[0][0]
    W((x0, yb), (x0, yb - G))
    flag("3V3", x0, yb - G)
    x = pts[-1][0]
    for k, r in enumerate(("C203", "C204", "C205", "C207", "C206", "C208")):
        xk = x + (5 + 5 * k) * G
        W((x if k == 0 else xk - 5 * G, yb), (xk, yb))
        if r in ("C206", "C208"):
            b = down(r, xk, yb, end=False)
            rr = "R" + r[1:]
            W(b, (b[0], b[1] + G))
            side_tag(b[0], b[1] + 0.5 * G, netof(rr, "1"), right=True)
            g = V(rr, xk, b[1] + G + 3.81)[1]
            gnd(*g)
        else:
            down(r, xk, yb)
    grounds(a, [p.num for p in sch.M.parts["U202"].type.pins if sch.side_on_page(a, p.num) == "bottom"])
    d = xy(a, "DET")
    W(d, (d[0] + 11 * G, d[1]))
    down("C209", d[0] + 3 * G, d[1])
    down("R209", d[0] + 8 * G, d[1])
    port(d[0] + 11 * G, d[1], "PA_DET", face="right", shape="output")
    q = xy(a, "RF_OUT")
    tag(q[0] + 0.5 * G, y, "PA_OUT", size=0.8)
    e = ser("C210", *q, lead=3 * G)
    finish(a)
    W(e, (e[0] + 18 * G, y))
    e = (e[0] + 18 * G, y)
    s = chip("U203", e[0] + 8 * G, y - 4 * G, pin="RF2", mirror="y")
    p1, p2 = xy(s, "RF1"), xy(s, "RF2")
    W(e, p1)
    tag(e[0] - 16 * G, y, "PA_SW", up=False, size=0.8)
    W(p2, (p2[0] - 3 * G, p2[1]))
    port(p2[0] - 3 * G, p2[1], "RX_1", face="left", shape="output")
    decouple(s, ["VDD"], ["C211"])
    q = xy(s, "RFIN")
    W(q, (q[0] + 4 * G, q[1]))
    tag(q[0] + G, q[1], "ANT_1", size=0.8)
    f = bpf("FL201", q[0] + 4 * G, q[1])
    p = xy(f, "OUT")
    W(p, (p[0] + 11 * G, p[1]))
    tag(p[0] + G, p[1], "ANT", size=0.8)
    finish(s)
    down("L201", p[0] + 5 * G, p[1])
    jack("J2", p[0] + 11 * G, p[1], face="left")
    about(u, "PE43711: 0 to 31.75 dB. It wakes at 31.75 dB, and P/S high selects its serial port.", cols=40, dy=3 * G)
    about(a, "TQP5525: 30.5 dB and +22 dBm linear at 3.3 V. On only while TX_ON is high, about 420 mA then (estimate). The 220 pF and 2 ohm are Qorvo's, one on "
             "each side of VCC3. DET tells the software what it sends.", cols=52, dy=3 * G)
    about(s, "BGS12WN6: RX_ON high joins the antenna to the receiver.", cols=34, dy=3 * G)
    note(q[0] + 10 * G, y + 14 * G, "L201 bleeds static off the antenna. 10 nH is near its own resonance at 5.8 GHz, so the line hardly sees it.", cols=36)
    sig(p[0] + 2 * G, y - 20 * G, "+18 dBm at most (computed), settable 30 dB down", cols=26)


def receive(c):
    title(20.32, 20.32, "Receive: a second switch, two amplifiers, and the mixer down to 212.5 MHz")
    y = 96.52
    s = chip("U301", 38.1, y, pin="RFIN")
    left_port((38.1, y), "RX_1")
    decouple(s, ["VDD"], ["C301"])
    p, q = xy(s, "RF1"), xy(s, "RF2")
    W(p, (p[0] + 2 * G, p[1]))
    tag(p[0] + 0.5 * G, p[1], "RX_LOAD", size=0.8)
    down("R301", p[0] + 2 * G, p[1])
    tag(q[0] + 0.5 * G, y, "RX_2", size=0.8)
    e = lie("C302", *q, "RX_3", lead=3 * G)
    finish(s)
    a = lna("U302", "32", e[0] + 2 * G, y)
    W(e, (e[0] + G, y))
    f = bpf("FL301", *block("C310", xy(a, "RF_OUT"), "RX_4", "RX_4A"))
    e = block("C311", xy(f, "OUT"), "RX_5", "RX_5A")
    b = lna("U303", "33", e[0] + G, y)
    p = xy(b, "RF_OUT")
    tag(p[0] + 0.5 * G, y, "RX_6", up=False, size=0.8)
    e = lie("C303", *p, "RX_7", lead=3 * G)
    t = chip("T301", *e, pin="UNBAL")
    grounds(t, ["2", "5"])
    # the pair, on into the mixer
    m = None
    for bal, sfx, ref, cap, up_, txt in (("BAL2", "P", "L301", "C305", True, "above"), ("BAL1", "N", "L302", "C306", False, "below")):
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
    ya, yb = xy(t, "BAL2")[1], xy(t, "BAL1")[1]
    V("C304", x4, (ya + yb) / 2, text="left")
    J(x4, ya)
    J(x4, yb)
    decouple(m, ["VCC1", "VCC2"], ["C309"])
    grounds(m, ["4", "9", "12", "13", "16", "17"])
    p, q = xy(m, "LO+"), xy(m, "LO-")
    xl = p[0] - 13 * G
    port(xl, p[1], "CARRIER", face="left", shape="input")
    e = ser("C307", xl, p[1], lead=2 * G)
    W(e, p)
    tag(e[0] + G, p[1], "LO_P", size=0.8)
    e = ser("C308", q[0] - 3 * G, q[1], dx=-1, lead=0, text="below")
    W((q[0] - 3 * G, q[1]), q)
    tag(q[0] - 2.5 * G, q[1], "LO_N", size=0.8)
    W(e, (e[0] - G, e[1]))
    gnd(e[0] - G, e[1], rot=270)
    p = xy(m, "IADJ")
    W(p, (p[0] + 3 * G, p[1]))
    tag(p[0] + 0.5 * G, p[1], "IADJ", size=0.8)
    down("R302", p[0] + 3 * G, p[1])
    finish(m, shapes={"OUT+": "output", "OUT-": "output"})
    about(s, "The second BGS12WN6. While transmitting it joins the receiver to nothing and this side to 50 ohm: with the first, about 52 dB between the power "
             "amplifier and U302, which stands +10 dBm when off.", cols=44, dy=9 * G)
    about(t, "HHM1752A2, 50 to 200 ohm. 0.8 nH in each leg and 0.3 pF bring 200 ohm to the mixer's 42 + j22: 0.7 dB lost, 2.5 without them (computed). The two legs "
             "are exchanged, which turns the IF over and changes nothing else.", cols=46, dy=12 * G)
    about(m, "LTC5510, active mixer. Its sheet specifies the input to 3 GHz and shows it working to 6 (page 26, at 5 V). 1 k sets 90 mA at 3.3 V.\n"
             "- LO 5575 MHz, below the signal. The image is at 5362.5 MHz, inside the filters: it costs 3 dB of noise.", cols=48, dy=3 * G)
    about(a, "RX_ON high turns both amplifiers and the mixer on.", cols=30, dy=9 * G)


def intermediate(c):
    title(20.32, 20.32, "The 212.5 MHz IF: a lattice, a band-pass, 20 dB, and one bit back to the host")
    y = 101.6
    x = 35.56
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
    W((xn, y), (xn + 5 * G, y))
    J(xn, y)
    tag(xn + G, y, "IF_1", size=0.8)
    down("C401", xn + 4 * G, y)
    e = ser("C403", xn + 5 * G, y)
    W(e, (e[0] + 11 * G, y))
    tag(e[0] + 0.5 * G, y, "IF_2", size=0.8)
    down("L404", e[0] + 3 * G, y)
    down("C404", e[0] + 8 * G, y)
    e = ser("L405", e[0] + 11 * G, y)
    W(e, (e[0] + 2 * G, y))
    tag(e[0] + 0.5 * G, y, "IF_3", up=False, size=0.8)
    e = ser("C405", e[0] + 2 * G, y)
    W(e, (e[0] + 11 * G, y))
    tag(e[0] + 0.5 * G, y, "IF_4", size=0.8)
    down("L406", e[0] + 3 * G, y)
    down("C406", e[0] + 8 * G, y)
    e = lie("C407", e[0] + 11 * G, y, "IF_5")
    a = chip("U401", *e, pin="RFIN")
    decouple(a, ["VCC"], ["C408"])
    grounds(a, ["3", "4", "6", "8", "9"])
    finish(a, skip=("RFOUT",))
    p = xy(a, "RFOUT")
    W(p, (p[0] + 6 * G, y))
    tag(p[0] + 0.5 * G, y, "IF_6", up=False, size=0.8)
    up("L407", p[0] + 5 * G, y)
    e = ser("C409", p[0] + 6 * G, y)
    W(e, (e[0] + 3 * G, y))
    tag(e[0] + 0.5 * G, y, "IF_7", size=0.8)
    down("R401", e[0] + 2 * G, y, text="left")
    e = ser("R402", e[0] + 3 * G, y)
    W(e, (e[0] + 3 * G, y))
    tag(e[0] + 0.5 * G, y, "IF_8", size=0.8)
    down("R403", e[0] + 2 * G, y)
    port(e[0] + 3 * G, y, "IF_8", face="right", shape="output", size=1.0)
    # the second row: the limiter
    y2 = y + 36 * G
    x = 193.04
    u = limiter("U402", "42", x, y2)
    port(x - 17 * G, y2, "IF_8", face="left", shape="input", size=1.0)
    e = ser("C410", x - 17 * G, y2, lead=3 * G)
    W(e, (x, y2))
    tag(e[0] + G, y2, "LIM_P", size=0.8)
    q = xy(u, "DIN-")
    e = ser("C411", q[0] - 5 * G, q[1], dx=-1, lead=0, text="below")
    W((q[0] - 5 * G, q[1]), q)
    tag(q[0] - 4 * G, q[1], "LIM_N", up=False, size=0.8)
    W(e, (e[0] - 3 * G, e[1]))
    tag(e[0] - 2.5 * G, e[1], "LIM_T", size=0.8)
    down("R404", e[0] - 3 * G, e[1], text="left")
    for pin, ref, net, out, t in (("DOUT+", "C412", "RDL_P", "RD_P", "above"), ("DOUT-", "C413", "RDL_N", "RD_N", "below")):
        q = xy(u, pin)
        tag(q[0] + 0.5 * G, q[1], net, up=t == "above", size=0.8)
        e = ser(ref, *q, lead=3 * G, text=t)
        right_port(e, out, n=2)
    finish(u)
    note(35.56, y + 22 * G, "The lattice, L402, C401, L403 and C402, brings the mixer's 244 ohm to 50 ohm and makes one line of its pair. L401 and L403 carry the mixer's "
         "32 mA a side.", cols=48)
    note(x - 34 * G, y + 22 * G, "Band-pass, three sections, 120 MHz wide. With the lattice 1.8 dB is lost at 212.5 MHz and 34 dB at 100 and at 400 MHz (computed).", cols=44)
    about(a, "TRF37D73: 20 dB. Off while transmitting (PWDN high).", cols=34, dy=3 * G)
    about(u, "The second limiter, at its lowest bandwidth, 2.2 GHz (RATE 0, 0): one bit goes back to the host, 600 mVpp. Its registers are not used: both limiters have "
             "the one address, so this one is off the bus. LOS high: little is heard.", cols=52, dy=3 * G)
    sig(x + 34 * G, y2 - 9 * G, "RD: a square wave near 212.5 MHz, 100 ohm, 600 mVpp. Not NRZ data", cols=30)
    note(e[0] + 9 * G, y - 14 * G, "3 dB, which keeps the amplifier's largest output inside the limiter's 2.5 V limit.", cols=30)


def host(c):
    title(20.32, 20.32, "The SFP contacts and the supplies")
    x, y = 63.5, 101.6
    j = chip("J1", x, y, in_bom=False)                     # the contacts are the board itself
    pts = [xy(j, p) for p in ("16", "15")]
    yb = pts[0][1] - 2 * G
    bar(pts, yb, vertical=False)
    W((pts[0][0], yb), (pts[0][0], yb - G))
    flag("VHOST", pts[0][0], yb - G)
    W((pts[1][0], yb), (pts[1][0] + 4 * G, yb))
    sch.mark(pts[1][0] + 4 * G, yb, "VHOST")
    grounds(j, ["1", "10", "11", "14", "17", "20"])
    finish(j, shapes={"TD+": "output", "TD-": "output", "RD+": "input", "RD-": "input", "TX_DISABLE": "output", "SCL": "output", "SDA": "bidirectional", "LOS": "input",
                      "TX_FAULT": "input", "RATE_SEL": "output", "RS1": "output"})
    u = chip("U901", 180.34, y, pin="1")
    a, b, on, vb = (xy(u, p) for p in ("1", "2", "ON", "VBIAS"))
    xb = a[0] - 2 * G
    bar([a, b, on, vb], xb)
    W((xb, a[1]), (xb - 8 * G, a[1]))
    flag("VHOST", xb - 8 * G, a[1])
    down("C901", xb - 5 * G, a[1], text="left")
    o = [xy(u, p) for p in ("7", "8")]
    xo = o[0][0] + 2 * G
    bar(o, xo)
    W((xo, o[0][1]), (xo + 8 * G, o[0][1]))
    flag("3V3", xo + 8 * G, o[0][1])
    down("C903", xo + 5 * G, o[0][1])
    q = xy(u, "CT")
    W(q, (q[0] + 3 * G, q[1]))
    tag(q[0] + 0.5 * G, q[1], "SS", size=0.8)
    down("C902", q[0] + 3 * G, q[1])
    finish(u)
    r = chip("U902", 304.8, y, pin="IN")
    a, en = xy(r, "IN"), xy(r, "EN")
    xb = a[0] - 2 * G
    bar([a, en], xb)
    W((xb, a[1]), (xb - 8 * G, a[1]))
    flag("3V3", xb - 8 * G, a[1])
    down("C904", xb - 5 * G, a[1], text="left")
    p = xy(r, "OUT")
    W(p, (p[0] + 8 * G, p[1]))
    down("C905", p[0] + 4 * G, p[1])
    flag("3V0", p[0] + 8 * G, p[1])
    finish(r)
    y2 = y + 34 * G
    for k, (fb, cap, net, words) in enumerate((("FB901", "C906", "3V3_RX", "mixer and IF amplifier, 147 mA"), ("FB902", None, "3V3_LIM", "the second limiter, 48 mA"),
                                               ("FB903", "C907", "3V3_D", "attenuator and control"))):
        x0 = 154.94 + k * 32 * G
        flag("3V3", x0, y2)
        e = ser(fb, x0, y2, lead=2 * G)
        W(e, (e[0] + 7 * G, y2))
        if cap:
            down(cap, e[0] + 4 * G, y2)
        flag(net, e[0] + 7 * G, y2)
        sch.mark(e[0] + 2 * G, y2, net)
        word(x0, y2 + 9 * G, words)
    about(j, "The SFP contacts, INF-8074i table 1, by the host's names: TD comes into the module, RD goes out. MOD_ABS is grounded: a module is here.\n"
             "- Contact 9 is RS1 in an SFP+ host, which may drive it, so it is not grounded here.\n"
             "- The host must give 3.20 to 3.45 V and 600 mA: docs/HOST_REQUIREMENTS.md, H6.", cols=44, dy=3 * G)
    about(u, "TPS22965, load switch, 16 mohm. 10 nF at CT gives 3.9 ms a volt: the module's 25 uF then draw 6 mA when it is plugged in, and the mixer's supply rises slower "
             "than the 1 ms it asks.", cols=48, dy=8 * G)
    about(r, "TPS7A2030: 3.0 V for the timing chain (92 mA), so that the power amplifier's 0.4 A steps do not reach it.", cols=44, dy=8 * G)


def control(c):
    title(20.32, 20.32, "Control: the transmit interlock and the I2C parts")
    y = 81.28
    n = chip("U501", 86.36, y, pin="A")
    a, b = xy(n, "A"), xy(n, "B")
    for p, net, ref, k in ((a, "TX_DISABLE", "R501", 10), (b, "ARM_N", "R502", 4)):
        W(p, (p[0] - 16 * G, p[1]))
        port(p[0] - 16 * G, p[1], net, face="left", shape="input")
        up(ref, p[0] - k * G, p[1], rise=G if net == "TX_DISABLE" else 4 * G)
    decouple(n, ["VCC"], ["C501"])
    finish(n, skip=("Y",))
    q = xy(n, "Y")
    i = chip("U502", q[0] + 32 * G, q[1], pin="A")
    xd = q[0] + 17 * G
    W(q, (xd, q[1]))
    tag(q[0] + G, q[1], "TX_ON", size=1.0)
    e = ser("R512", xd, q[1], lead=G)
    W(e, xy(i, "A"))
    a, b = H("D501", (xd + e[0]) / 2 + G / 2, q[1] - 5 * G)
    W((xd, q[1]), (xd, a[1]), a)
    xk = e[0] + G
    W(b, (xk, b[1]), (xk, q[1]))
    J(xd, q[1])
    J(xk, q[1])
    tag(xk + 4 * G, q[1], "RX_WAIT", size=1.0)
    down("C505", xk + 2 * G, q[1])
    down("R504", q[0] + 6 * G, q[1])
    e = vser("R509", q[0] + 12 * G, q[1], dy=1, lead=2 * G)
    J(q[0] + 12 * G, q[1])
    J(q[0] + 6 * G, q[1])
    W(e, (e[0], e[1] + G))
    port(e[0], e[1] + G, "TX_ON_S", face="down", shape="output", size=1.0)
    finish(i, skip=("Y",))
    right_port(xy(i, "Y"), "RX_ON")
    note(256.54, y - 14 * G, "It transmits only if TX_DISABLE is low AND software has made ARM_N low. Both rest high, so an unknown host, a missing one and a reset all mean "
         "silence.\n- TX_ON high: power amplifier on, IF amplifier off.\n- RX_ON high: both switches to the receiver; receive amplifiers and mixer on. It rises 1.5 to 3 us after TX_ON falls, when the "
         "power amplifier is silent, and falls at once.\n"
         "- TX_ON_S lets software read the result. It cannot drive it: 10 k stands between.", cols=60)
    y2 = y + 33 * G
    u = chip("U503", 101.6, y2, pin="SCL")
    decouple(u, ["DVDD", "AVDD"], ["C502"])
    q = xy(u, "DECAP")
    W(q, (q[0] - 3 * G, q[1]))
    tag(q[0] - 2.5 * G, q[1], "DECAP", size=0.8)
    down("C503", q[0] - 3 * G, q[1], text="left")
    finish(u, shapes={"IO0": "input", "IO6": "input", "IO7": "input"})
    m = chip("U504", 205.74, y2, pin="SCL")
    decouple(m, ["VCC"], [])
    q = xy(m, "WP")
    W(q, (q[0] - 9 * G, q[1]))
    tag(q[0] - 2.5 * G, q[1], "EE_WP", up=False, size=0.8)
    tp("TP501", q[0] - 4 * G, q[1], name_at="right")
    vser("R510", q[0] - 9 * G, q[1], dy=1, lead=0)
    e = sch.PLACED["R510"][0]
    bot = max((e.pin("1"), e.pin("2")), key=lambda z: z[1])
    S_power_down("3V3_D", *bot)
    finish(m)
    t = chip("U505", 292.1, y2, pin="SCL")
    decouple(t, ["V+"], ["C504"])
    finish(t)
    y3 = y2 + 27 * G
    for k, (ref, net) in enumerate((("R503", "CHAIN_OFF"), ("R505", "ATT_LE"), ("R506", "ATT_CLK"), ("R507", "ATT_SI"), ("R508", "RATE_SEL"), ("R511", "RS1"))):
        x = 30.48 + 11 * G * (k + (k > 4))
        port(x, y3, net, face="up", shape="passive", size=1.0)
        if ref == "R503":
            tp_, bt = V(ref, x, y3 + 2 * G + 3.81)
            W((x, y3), tp_)
            S_power_down("3V0", *bt)
        else:
            down(ref, x, y3, drop=2 * G)
        if ref == "R508":
            e = ser("R513", x, y3 + G, lead=2 * G)
            right_port(e, "RATE_SEL_S", n=1)
    about(u, "ADS7128, address 0x10: each pin an ADC input or a GPIO, and an input until software says otherwise, so the resistors decide what rests where.", cols=44, dy=3 * G)
    about(m, "The module's identity, address 0x50. Ground TP501 to write it.", cols=34, dy=3 * G)
    about(t, "Thermometer, address 0x48, 0.1 degree. ALERT is TX_FAULT: set it active high in its own EEPROM, so that a hot module reports a fault.", cols=42, dy=3 * G)


def S_power_down(net, x, y):
    """A rail's flag hanging down at the end of a part that hangs down."""
    sch.S.power(net, x, y, rot=180)


ALL = [
    ("host", "the SFP contacts and the supplies", "The 20 contacts; a slow-start switch; 3.0 V for the timing chain.", host),
    ("chain", "the common chain", "The host's pattern, edges remade, filtered and amplified: the signal, or the mixer's LO.", chain),
    ("transmit", "transmit and antenna", "Attenuator, power amplifier, switch, filter, SMA jack.", transmit),
    ("receive", "receive and mixer", "Second switch, two amplifiers, balun, mixer.", receive),
    ("intermediate", "the IF and the limiter", "212.5 MHz: lattice, band-pass, 20 dB, one bit back to the host.", intermediate),
    ("control", "control and interlock", "What lets it transmit; the ADC and GPIO, the identity, the thermometer.", control),
]
