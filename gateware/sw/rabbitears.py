#!/usr/bin/env python3
"""rabbitears.py - the bench's command line for RabbitEars modules in a Brain-1 or a ZCU102, or in the simulator, where every line below can be tried first.

    rabbitears.py ACTION BOARD[/LANE] [BOARD[/LANE]] [name=value ...]

BOARD is  brain1:root@ADDRESS   zcu102:petalinux@ADDRESS   zcu102lower:petalinux@ADDRESS (its two lower cages)   or for the simulator  sim5 (a ZCU102)  sim2.5 (a Brain-1).
LANE is 0 or 1: Brain-1 with the SZG-DUALSFP pod SFP1, SFP2; ZCU102 SFP0, SFP2 (the upper two); zcu102lower SFP1, SFP3. Default 0. On a ZCU102 the program needs root: put sudo's password in RABBIT_SUDO.
The two halves of a ZCU102 are in one bitstream, count one word clock alike and are used like two boards, by two programs at once if wanted; but a reset of the transceivers (bits) or load reaches both.

    load    BOARD                  copies the bitstream and the helper (build/out) and loads it. A module that sits in the cage must be disarmed: it is, after power-up
                                   and after every program below. Fails if the word clock is not what it should be, or if a table in the FPGA is damaged (memories.py)
    bits    BOARD/LANE [BOARD/LANE] resets=5              WITHOUT MODULES. The code from the first cage to the second of the same board through a plain SFP cable, compared bit for
                                   bit; one lane alone: the transceiver's own loopback, no cable. Polarity, wrong bits, and whether the delay is the same after each reset
    cable   BOARD/LANE BOARD/LANE n=100 log=cable.csv     WITHOUT MODULES. As link, over a plain SFP cable: what the hosts' own transceivers and clocks add
    cages   BOARD [BOARD ...]      what is plugged in where, by the identity chips of modules and cables, and which cages one cable joins. The boards must be loaded.
                                   Of an optical module also its own view of TX_DISABLE and of the 3.3 V
    look    BOARD/LANE             is there a module, which one, how warm; its lines, its interlock's half that needs no transmission. Sends nothing
    pattern BOARD/LANE what=code|lo|quiet seconds=10      the chain plays it, the module stays disarmed: docs/BRINGUP.md section 4
                                   power, send and link stop, disarmed, when a module reaches 80 C
    power   BOARD/LANE from=31.75 to=0 step=4             INTO A LOAD: arms, checks both halves of the interlock, then the detector against the attenuator
    send    BOARD/LANE att=20 seconds=10 slots=T-         INTO A LOAD, for the spectrum analyser and the oscilloscope: slots "T-" half the time, "T" 98 % of it
    listen  BOARD/LANE             looks for another module's code and says how strong and how far off in frequency
    link    BOARD/LANE BOARD/LANE att=10 n=100 log=link.csv     the whole thing: joins the two and writes one two-way measurement a line
                                   (both lanes may be in one board: then the answer is a constant)
"""
import os
import re
import subprocess
import sys
import time

import numpy as np

import memories
import rabbit
from rabbit import FC, HOLD, Fault, Host, Module, Sim, SshLink, follow, join, mark

ROOT = rabbit.ROOT
KEY = os.path.join(ROOT, "build", "bench_key")                          # a key for the bench's boards alone, if there is one (git ignores build/)
SSH = ["ssh", "-o", "BatchMode=yes", "-o", "LogLevel=ERROR"] + (["-i", KEY] if os.path.exists(KEY) else [])
HELPER = {"brain1": ("43C00000", "gpio"), "zcu102": ("80000000", "mux", "75", "7", "5"), "zcu102lower": ("80008000", "mux", "75", "6", "4")}      # docs/HOSTS_XILINX.md
SCENE = dict(ppmB=20, offB=3.21e-6, prx=-70, distance=50)


class Boards:
    """Opens each board once; two simulated ones share a simulator."""

    def __init__(self, specs, scene, act=""):
        self.cable, self.bare = act == "cable", act in ("cable", "bits")
        self.sim, self.host, self.lanes = None, {}, []
        sims = [s.split("/")[0] for s in specs if s.startswith("sim")]
        if sims:
            kinds = [s[3:].split("#")[0] or "5" for s in dict.fromkeys(sims)]
            one = len(kinds) == 1 and len(specs) == 2                  # two lanes of one board
            mods = dict(modA1=int(one), modB0=int(not one), modB1=0)
            bare = dict(cable=1, distance=2, delay=30e-9) if self.bare else {}
            self.sim = Sim(kinds[0], (kinds + kinds)[1], **{**SCENE, **mods, "link": int(one), **bare, **scene})
        for s in specs:
            b, _, n = s.partition("/")
            if b not in self.host:
                self.host[b] = self.open(b)
            self.lanes.append(self.host[b].lane[int(n or 0)])
            self.lanes[-1].name = s
        if self.sim:
            self.sim.cmd("! run 1500")

    def open(self, b):
        if b.startswith("sim"):
            h = Host(self.sim.host("AB"[len(self.host)]))
        else:
            kind, _, target = b.partition(":")
            cmd = ("/tmp/rabbit_io",) + HELPER[kind]
            pw = os.environ.get("RABBIT_SUDO") if not target.startswith("root@") else None
            if pw is not None:
                cmd = ("sudo", "-S", "-p", "''") + cmd
            link = SshLink(SSH + [target, " ".join(cmd)], first=pw)
            h = Host(link)
        f = h.wait_clock()
        print("%s: %g Gb/s, word clock %.4f MHz by the board's register clock" % (b, h.rate / 1e9, f / 1e6))
        for ln in h.transceivers():
            print("%s/%d: the transceiver is not ready, so this lane cannot send. Is its cage empty?" % (b, ln.n))
        h.feed(500)
        h.load(self.cable)
        return h

    def close(self):
        for h in self.host.values():
            if not h.link.simulated:
                h.link.close()                                         # the helper withdraws the permission to send and disarms on its way out
        if self.sim:
            self.sim.close()


def up(lane):
    lane.m = Module(lane)
    who = lane.m.bring_up()
    print("%s: %s %s, revision %s, serial %s, %.1f C%s" % (lane.name, who["vendor"], who["part"], who["rev"], who["serial"], lane.m.temperature(),
                                                          "" if lane.m.reads_outputs else " (its ADC does not read outputs back)"))
    return lane.m


def hear(lanes):
    """The receivers' thresholds (rabbit.Host.thresholds) on what the modules hand over: their own noise, before anything is armed."""
    for h in dict.fromkeys(ln.h for ln in lanes):
        try:
            h.thresholds([ln for ln in lanes if ln.h is h])
        except Fault as e:
            print("   NOTE: %s The modules' receivers send noise at all times, half of it ones: a lane far from that will hear nothing" % e)


def load(spec, v):
    kind, _, target = spec.split("/")[0].partition(":")
    out = os.path.join(ROOT, "build", "out")
    bit = os.path.join(out, "rabbit_%s.%s" % (kind.replace("lower", ""), "bit" if kind == "brain1" else "bin"))
    ssh = SSH + [target]
    helper = os.path.join(out, "rabbit_io_" + kind.replace("lower", ""))
    if os.path.getmtime(helper) < os.path.getmtime(os.path.join(ROOT, "gateware", "sw", "board", "rabbit_io.c")):
        raise Fault("build/out holds an older rabbit_io than its source: run gateware/sw/board/build.sh first")
    for src, dst in ((os.path.join(out, "rabbit_io_" + kind.replace("lower", "")), "/tmp/rabbit_io"), (bit, "/tmp/rabbit.bit")):
        with open(src, "rb") as f:
            subprocess.run(ssh + ["cat > %s.new && mv %s.new %s" % (dst, dst, dst)], stdin=f, check=True)
        print("copied", os.path.relpath(src, ROOT))
    pw = os.environ.get("RABBIT_SUDO") if not target.startswith("root@") else None
    if kind == "brain1":
        cmd = "chmod +x /tmp/rabbit_io && cat /tmp/rabbit.bit > /dev/xdevcfg"
    else:
        cmd = "chmod +x /tmp/rabbit_io && %sfpgautil -b /tmp/rabbit.bit -f Full" % ("sudo -S -p '' " if pw is not None else "")
    subprocess.run(ssh + [cmd], input=(pw or "") + "\n", text=True, check=True)
    time.sleep(1)
    for k in (("zcu102", "zcu102lower") if kind.startswith("zcu102") else (kind,)):
        b = Boards([k + ":" + target], {}, "bits")
        try:
            memories.tables(b.lanes[0].h)
        finally:
            b.close()
    print("the receivers' tables are whole")


def no_module(lane):
    """bits and cable let TX_DISABLE fall: not with a module of ours in the cage, although it would still be disarmed."""
    m = Module(lane)
    try:
        i = m.identity()
        print("%s: holds %s %s, serial %s" % (lane.name, i["vendor"], i["part"], i["serial"]))
        if i["vendor"].startswith("RabbitEars"):
            raise Fault("take the module out of %s: this test wants a plain cable, or nothing" % lane.name)
    except Fault as e:
        if "nobody" not in str(e) and "check codes" not in str(e):
            raise
        print("%s: no identity to be read (%s)" % (lane.name, e))
    try:
        m.adc(0x0D)
    except Fault:
        return
    raise Fault("something answers at I2C address 10 in %s, as a RabbitEars does: take it out" % lane.name)


def bits(b, v):
    x, y = b.lanes[0], b.lanes[-1]
    if x.h is not y.h:
        raise Fault("both lanes must be in one board: the comparison needs one clock")
    h, wait = x.h, x.h.link.wait
    for ln in {x.n: x, y.n: y}.values():
        no_module(ln)
    if x is y:
        x.wr(rabbit.GT, x.rd(rabbit.GT) & ~(7 << 20) | 2 << 20)        # near-end PMA loopback [UG576, UG482]; a change asks for a receiver's reset
    x.slots("T")
    rabbit.allow(x)
    seen, total = {2: [], 4: []}, [0, 0, 0]
    try:
        for k in range(1 + 2 * int(v.get("resets", 5))):
            what = 0 if k == 0 else 2 if k % 2 else 4                  # the receivers alone, then everything
            if what and not h.link.simulated:
                x.set_ctrl(off=rabbit.SEND | rabbit.RUN)
                h.wr(0x08, what)
                wait(0.01)
                h.wr(0x08, 0)
                wait(0.3)
                h.wait_clock()
            if y in h.transceivers() or x in h.transceivers():
                raise Fault("a transceiver is not ready")
            x.set_ctrl(rabbit.PLAY | rabbit.RUN | rabbit.SEND)
            wait(1e-3)
            g = y.rd(rabbit.GT)                                        # one clock: the sampling stays where the reset left it, on an edge perhaps, where nothing can be compared. The clock
            y.wr(rabbit.GT, g & ~(1 << 16))                            # recovery brings it to the middle and is held again
            wait(3e-3)
            y.wr(rabbit.GT, g | 1 << 16)
            wait(1e-3)
            for _ in range(6):                                         # a capture is a quarter of a slot long; one that meets the pause between two slots loses a little
                m = y.compare()
                if m:
                    break
                wait(47e-6)
            else:
                g = x.guard()
                raise Fault("the code does not arrive. Is there a cable? The guard says: " + ", ".join(n for n, on in g.items() if on))
            total = [t + m[c] for t, c in zip(total, ("bits", "beside", "wrong"))]
            print("   %-21s delay %6d bits = %8.2f ns, %s, %d bits compared, wrong beside an edge %d, elsewhere %d"
                  % (("as it is", "", "receivers reset", "", "everything reset")[what], m["delay"], m["delay"] / h.rate * 1e9, "INVERTED" if m["inverted"] else "right way up", m["bits"], m["beside"], m["wrong"]))
            for w in (2, 4):
                if what == w or k == 0:
                    seen[w].append(m["delay"])
    finally:
        x.set_ctrl(off=rabbit.SEND)
        if x is y:
            x.wr(rabbit.GT, x.rd(rabbit.GT) & ~(7 << 20))
    print("   %d bits: %d wrong beside an edge (some are no fault: the sampling point was brought to the middle once and then held), %d elsewhere (must be 0)" % tuple(total))
    for w, name in ((2, "the receivers"), (4, "everything")):
        print("   delays after resetting %s: %s" % (name, "all the same" if len(set(seen[w])) == 1 else "from %d to %d bits: it MOVES, by up to %.2f ns" % (min(seen[w]), max(seen[w]), (max(seen[w]) - min(seen[w])) / h.rate * 1e9)))
    if total[2]:
        raise Fault("wrong bits away from every edge")


def cable(b, v):
    x, y = b.lanes
    for ln in (x, y):
        no_module(ln)
    rabbit.square((x, y))
    for ln in (x, y):
        ln.slots("-")
        rabbit.allow(ln)
    try:
        measure(x, y, v, "cable.csv")
    finally:
        for ln in (x, y):
            ln.set_ctrl(off=rabbit.SEND)


CAGE = {"brain1": ("SFP1", "SFP2"), "zcu102": ("SFP0, upper", "SFP2, upper"), "zcu102lower": ("SFP1, lower", "SFP3, lower")}


def cages(specs, v):
    """The identity chip of every cage; a cable has one at each end, with the cable's serial number. On a ZCU102 the processor reads them."""
    ends = {}
    for s in specs:
        kind, _, rest = s.partition(":")
        for k in (("zcu102", "zcu102lower") if kind.startswith("zcu102") else (kind,)):
            b = Boards([k + (":" + rest if rest else "")], {}, "bits")
            try:
                for ln in b.lanes[0].h.lane:
                    where = "%s %s" % (rest or s, CAGE.get(k, ("lane 0", "lane 1"))[ln.n])
                    m = Module(ln)
                    try:
                        i = m.identity()
                    except Fault as e:
                        print("   %-38s nothing to read (%s)" % (where, e))
                        continue
                    print("   %-38s %s %s, serial %s" % (where, i["vendor"], i["part"], i["serial"]))
                    ends.setdefault((i["part"], cable_of(i["serial"])), []).append(where)
                    if m.i2c(0x50, (92,), 1)[0] & 0x40:                # SFF-8472: this module has diagnostics, at 0x51
                        d = m.i2c(0x51, (96,), 15)
                        print("   %-38s says: TX_DISABLE %s, light received %s, supply %.2f V (3 %% at best), %.0f C"
                              % ("", "high" if d[14] & 0x80 else "low", "no" if d[14] & 2 else "yes", (d[2] << 8 | d[3]) * 1e-4, ((d[0] << 8 | d[1]) ^ 0x8000) / 256 - 128))
            finally:
                b.close()
    print("   joined by one cable:" if any(len(e) == 2 for e in ends.values()) else "   no cable has both its ends in these cages")
    for (part, serial), e in ends.items():
        if len(e) == 2:
            print("      %s  <->  %s   (%s %s)" % (e[0], e[1], part, serial))


def cable_of(serial):
    """The two ends of one cable carry one number, some makers' with -1 and -2 (or -A and -B) behind it."""
    return re.sub(r"[-_ ]?[12AB]$", "", serial) if re.search(r"[-_ ][12AB]$", serial) else serial


def look(b, v):
    m = up(b.lanes[0])
    ln = b.lanes[0]
    ln.slots("-")
    print("   guard: " + ", ".join("%s %s" % (k, "yes" if x else "no") for k, x in ln.guard().items() if k != "tripped"))       # it rests tripped until it is armed
    print("   lines at rest and driven: right. TX_ON %s" % ("HIGH" if m.sending() else "low"))
    print("   detector %.3f V, limiter's register 3: %02x" % (m.detector(4), m.limiter(3)))


def pattern(b, v):
    ln, m = b.lanes[0], up(b.lanes[0])
    n = {"code": 0, "quiet": 1, "lo": 2}[v.get("what", "code")]
    ln.set_ctrl(HOLD | n << 5)
    print("   playing %s, disarmed" % v.get("what", "code"))
    ln.h.link.wait(float(v.get("seconds", 10)))
    print("   detector %.3f V" % m.detector(4))


def power(b, v):
    ln, m = b.lanes[0], up(b.lanes[0])
    ln.slots("T-")
    m.arm(31.75)
    ln.run()
    idle, low, got = m.check_power(10)
    print("   the interlock holds with either half; detector: amplifier alone %.3f V, attenuator 31.75 dB %+.3f, 10 dB %+.3f" % (idle, low - idle, got))
    att, end, step = (float(v.get(k, d)) for k, d in (("from", 31.75), ("to", 0), ("step", 4)))
    while att >= end - 1e-9:
        m.attenuate(att)
        print("   %5.2f dB   detector %+.3f V over idle   %.1f C" % (att, m.detector(24) - idle, m.cool()))
        if att == end:
            break
        att = max(end, att - step)
    m.selftest()
    m.disarm()


def send(b, v):
    ln, m = b.lanes[0], up(b.lanes[0])
    s, att = v.get("slots", "T-"), float(v.get("att", 20))
    ln.slots("T-")
    m.arm(31.75)
    ln.run()
    m.check_power(att)
    if s != "T-":
        ln.slots(s)
        ln.run()
        ln.set_ctrl(rabbit.SEND)
    left = float(v.get("seconds", 10))
    print("   sending %s at %.2f dB for %g s" % (s, att, left))
    while left > 0:                                                    # looks at the thermometer every second
        m.cool()
        ln.h.link.wait(min(1.0, left))
        left -= 1.0
    g = ln.guard()
    m.disarm()
    print("   done; %s" % ("the guard TRIPPED" if g["tripped"] else "%.1f C" % m.temperature()))


def listen(b, v):
    ln = b.lanes[0]
    up(ln)
    hear((ln,))
    ln.slots("R", piece_us=ln.h.N / ln.h.fw * 1e6, listen=True)
    ln.run()
    ln.h.link.wait(1e-3)
    best = max((ln.search(now=True) for _ in range(int(v.get("tries", 6)))), key=lambda m: m["snr"])
    print("   best peak %.1f dB above the mean%s: %+.0f Hz (%+.2f ppm), code word %d" % (best["snr"], "" if best["snr"] > 13 else ", which is NOTHING", best["f"], best["f"] / FC * 1e6, best["phi"]))


def link(b, v):
    x, y = b.lanes
    for ln in (x, y):
        up(ln)
    hear((x, y))
    for ln in (x, y):
        m = ln.m
        ln.slots("T-")
        m.arm(31.75)
        ln.run()
        m.check_power(10)
        m.attenuate(float(v.get("att", 10)))
        ln.slots("-")
        ln.set_ctrl(rabbit.SEND)
    measure(x, y, v, "link.csv", lambda: (x.m.cool(), y.m.cool()))
    for ln in (x, y):
        ln.m.disarm()


def measure(x, y, v, log, warmth=None):
    """Joins the two lanes and writes n two-way measurements, with the modules' temperatures where there are modules."""
    join(x, y)
    pair, last = mark(x, y), None
    f = open(v.get("log", log), "w")
    f.write("t_s,a_minus_b_s,code_s,path_s,rate,noise_a_s,noise_b_s,level_a,level_b,sure" + (",temp_a_C,temp_b_C" if warmth else "") + "\n")
    todo, e, n, unsure = int(v.get("n", 100)), [], 0, 0
    while n < todo:
        k = min(10, todo - n)
        warm = warmth() if warmth else ()
        last = follow(x, y, k, pair, int(v.get("frames", 2)), cal=float(v.get("cal_ps", 0)) * 1e-12, last=last)
        for r in last:
            f.write("%.9f,%.15e,%.12e,%.12e,%.6e,%.3e,%.3e,%.0f,%.0f,%d" % tuple(r[c] for c in ("t", "diff", "code", "path", "rate", "noise_a", "noise_b", "level_a", "level_b", "sure")) + "".join(",%.3f" % c for c in warm) + "\n")
            e.append((r["t"], r["diff"]))
            pair = (r["ta"], r["t"])
            unsure += not r["sure"]
        n += k
        f.flush()
    t, d = np.array(e).T
    fit = np.polyfit(t - t[0], d, min(2, len(t) - 1))
    print("   %d measurements: a - b = %.3f ns at the start, a's clock %+.4f ppm against b's, scatter about a parabola %.3f ps rms -> %s"
          % (n, fit[-1] * 1e9, fit[-2] * 1e6, (d - np.polyval(fit, t - t[0])).std() * 1e12, f.name))
    if unsure:
        print("   %d of them may stand on a wrong one of the carrier's 86 ps steps: the two clocks run too much alike (column sure; rabbit.steps() says why). Let them differ by 0.2 ppm or more" % unsure)


def main(argv):
    if len(argv) < 2 or argv[0] not in ("load", "look", "pattern", "power", "send", "listen", "link", "bits", "cable", "cages"):
        print(__doc__)
        return 2
    specs = [a for a in argv[1:] if "=" not in a]
    v = dict(a.split("=", 1) for a in argv[1:] if "=" in a)
    act = globals()[argv[0]]
    try:
        if argv[0] in ("load", "cages"):
            act(specs[0] if argv[0] == "load" else specs, v)
            return 0
        if len(specs) != (2 if argv[0] in ("link", "cable") else 1) and not (argv[0] == "bits" and len(specs) == 2):
            raise Fault("%s takes %s" % (argv[0], "two lanes" if argv[0] in ("link", "cable") else "one lane"))
        b = Boards(specs, {k[4:]: float(x) for k, x in v.items() if k.startswith("sim_")}, argv[0])
        try:
            act(b, v)
        finally:
            b.close()
    except Fault as e:
        print("STOPPED: %s" % e)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
