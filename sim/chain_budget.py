#!/usr/bin/env python3
"""RabbitEars rev A: level, gain, noise and supply-current budget of the module, stage by stage.

Every number has its source in the third column of the tables below: [ds] a data sheet's typical value,
[est] an estimate to be replaced, [sim] sim/pattern_mask.py.  Nothing here is measured.

    python3 sim/chain_budget.py
"""
import math

FC = 5812.5            # MHz, carrier
LO = 5625.0            # MHz, local oscillator: low side, so that its pattern's copy (4375 MHz) is where the filters are strong
RATE = 5000.0          # Mb/s, the host's line rate
IF = FC - LO


def dbm(vpk):          # a sine of vpk volts into 50 ohm
    return 10 * math.log10(vpk ** 2 / 100 / 1e-3)


def line_level(vpp_side, f, t2080=30.0, share=-1.3):
    """The pattern's line at f from one side of a limiter: the square wave's fundamental, the NRZ envelope, the edge."""
    fund = 4 / math.pi * vpp_side / 2
    x = math.pi * f / RATE
    e = math.pi * f * t2080 / 0.6 * 1e-6
    return dbm(fund * abs(math.sin(x) / x) * abs(math.sin(e) / e)) + (share + 1.0)


def run(name, p, stages, show=True):
    """stages: (name, gain dB, NF dB, output P1dB dBm or None, source).  Returns level out, cascaded NF, gain."""
    f_tot, g_tot, g_db = 0.0, 1.0, 0.0
    if show:
        print("\n%s\n  %-34s %7s %7s %8s %7s  %s" % (name, "stage", "gain", "NF", "out dBm", "margin", "source"))
        print("  %-34s %7s %7s %8.1f" % ("in", "", "", p))
    for i, (n, g, nf, op1, src) in enumerate(stages):
        f = 10 ** (nf / 10)
        f_tot += f if i == 0 else (f - 1) / g_tot
        g_tot *= 10 ** (g / 10)
        g_db += g
        lin = p + g
        p = lin if op1 is None else -10 * math.log10(10 ** (-lin / 10) + 10 ** (-(op1 + 1.5) / 10))
        if show:
            print("  %-34s %+7.1f %7.1f %8.1f %7s  %s" % (n, g, nf, p, "" if op1 is None else "%.1f" % (op1 - lin), src))
    return p, 10 * math.log10(f_tot), g_db


BPF_IN = ("DEA165538BT-2236B1-H band-pass", -1.4, 1.4, None, "[ds] 1.16 typ + pads")
BPF_ANT = ("DEA165538BT-2263A1-H band-pass", -0.63, 0.63, None, "[ds] 0.63 typ")
LNA = ("SKY65404-31", 13.0, 1.2, 9.0, "[ds] 13 dB, 1.0 dB, IP1dB -4")
# The line goes on to the mixer's LO; a series resistor taps the transmit arm off it (75 ohm into the arm's 50).
R_TAP = 75.0
_z = 50 * (50 + R_TAP) / (100 + R_TAP)
_thru = 20 * math.log10(2 * _z / (50 + _z))
_tap = _thru + 20 * math.log10(50 / (50 + R_TAP))
THRU = ("past the 75 ohm tap, to the LO", _thru - 0.2, 0.2 - _thru, None, "[arithmetic] + pads")
TAP = ("through the 75 ohm tap", _tap - 0.2, 0.2 - _tap, None, "[arithmetic] + pads")
SW = ("BGS12SN6", -0.63, 0.63, None, "[ds] 0.53 typ at 5000, 0.65 at 6000")
LINE = lambda d: ("line, launch or pads", -d, d, None, "[est]")
CU = lambda what, d: ("copper: " + what, -d, d, None, "[sim] sim/field/chain.py, with 0.05 dB for the metal's own loss [est]")
A_SW, SW_FIL, FIL_JACK, SW_SW, SW_LNA = CU("amplifier to switch", 0.29), CU("switch to filter", 0.43), CU("filter to jack", 0.34), CU("switch to switch", 0.34), CU("switch to amplifier, its input", 0.25)

BLK = lambda n: ("another DC block" if n == 1 else "%d more DC blocks" % n, -0.12 * n, 0.12 * n, None, "[est] 3.3 pF 0201 with its pads")

common = [("DC block, line", -0.3, 0.3, None, "[est]"), BPF_IN, BLK(1), LNA, BLK(1), BPF_IN, BLK(1), LNA]
tx = [TAP, ("PE43711 attenuator, least setting", -2.6, 2.6, None, "[ds] typ near 6 GHz"),
      ("TQP5525 at 3.3 V", 30.5, 7.0, 27.0, "[ds] 30.5 dB at 3.3 V; P1dB scaled from +32 at 5 V [est]"),
      A_SW, SW, SW_FIL, BPF_ANT, FIL_JACK]
rx = [FIL_JACK, BPF_ANT, SW_FIL, SW, SW_SW, SW, SW_LNA, LNA, BLK(1), BPF_IN, BLK(1), LNA, LINE(0.3),
      ("HHM1752A2 balun and its match", -1.4, 1.4, None, "[ds] 1.2 at most, and 0.2 [sim] sim/field/chain.py"),
      ("LTC5510 mixer, 3.3 V", 0.5, 13.0, 8.0, "[est] about +0.7 at 5.8 GHz and 5 V in its sheet's page 26; noise by guess, 11.6 at 3 GHz"),
      ("lattice and IF band-pass", -2.3, 2.3, None, "[sim] sim/networks.py, at 187.5 MHz"),
      ("TRF37D73 IF amplifier", 22.0, 3.3, 16.0, "[ds] 22 dB at 400 MHz, its lowest line, and its curve is flat there; noise and P1dB at 2000 MHz"),
      ("3 dB pad", -3.0, 3.0, None, "keeps the limiter's input under its 2.5 V limit")]

# supply current, mA: (in a transmit slot, in a receive slot). Typical; the power amplifier is an estimate from 470 at +22 dBm OFDM
mA = {"limiter 1 (ONET8501P)": (48, 48), "chain amplifiers, 2, with their enables": (27, 27), "attenuator, switches, logic, sensors": (5, 5),
      "power amplifier": (420, 0), "receive amplifiers, 2, with their enables": (0, 27), "mixer, off in transmit slots (0.6 us)": (2, 90), "IF amplifier": (0, 53),
      "limiter 2": (48, 48)}
SENDING, LISTENING = (sum(v[i] for v in mA.values()) for i in (0, 1))


if __name__ == "__main__":
    print("carrier %.1f, LO %.1f, IF %.1f MHz; pattern %.1f Gb/s; LO's copy at %.1f MHz" % (FC, LO, IF, RATE / 1e3, 2 * RATE - LO))
    lev = {}
    for amp in (0.45, 0.30, 0.15):
        c, l = line_level(amp, FC), line_level(amp, LO)
        lev[amp] = (c, l)
        print("  limiter at %3.0f mVpp a side: carrier line %.1f dBm, LO line %.1f dBm" % (amp * 1e3, c, l))
    pc, _, _ = run("Common chain, transmit slot (900 mVpp differential)", lev[0.45][0], common)
    pt, _, _ = run("Transmit arm", pc, tx)
    pl, _, _ = run("Common chain, receive slot: the LO at the mixer", lev[0.45][1], common + [THRU, LINE(0.3)])
    p, nf, g = run("Receive arm at a -60 dBm input", -60.0, rx)
    kt = -173.8
    bif = 130e6
    nout = kt + nf + g + 10 * math.log10(bif) + 0
    img = 3.0
    print("\nAt the antenna jack: %.1f dBm.  LO at the mixer: %.1f dBm.  Receive NF %.1f dB, %.1f with the image's noise, gain %.1f dB"
          % (pt, pl, nf, nf + img, g))
    print("Noise alone at the IF limiter: %.1f dBm = %.1f mV rms (the limiter needs a few mV p-p)"
          % (nout + img, 1e3 * math.sqrt(10 ** ((nout + img) / 10) * 1e-3 * 50)))
    print("\n range   path loss   received    C/N0      jitter in 1 kHz   per 100 us slot")
    for d, ga in ((0.001, 4), (0.1, 4), (1, 4), (10, 4), (10, 24)):
        fspl = 92.45 + 20 * math.log10(d) + 20 * math.log10(FC / 1e3)
        pr = pt - fspl + ga
        cn0 = pr - (kt + nf + img)
        # half the time is spent receiving, and a one-bit receiver loses about 2 dB
        eff = cn0 - 2.0 - 3.0
        j = 1e12 / (2 * math.pi * FC * 1e6) / math.sqrt(2 * 10 ** ((eff - 30) / 10))
        js = 1e12 / (2 * math.pi * FC * 1e6) / math.sqrt(2 * 10 ** ((cn0 - 2.0 - 40) / 10))
        print("%6.3f km  %6.1f dB  %6.1f dBm  %5.1f dB-Hz  %6.3f ps         %6.3f ps   (antennas %+d dB)" % (d, fspl, pr, cn0, j, js, ga))
    print("\nsupply current, mA (typical; the PA is an estimate from 470 at +22 dBm OFDM)")
    for k, v in mA.items():
        print("  %-38s transmit %4d   receive %4d" % (k, *v))
    print("  %-38s transmit %4d   receive %4d;  %.2f W average at 3.3 V, half and half" % ("total", SENDING, LISTENING, 3.3 * (SENDING + LISTENING) / 2e3))
