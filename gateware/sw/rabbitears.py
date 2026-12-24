#!/usr/bin/env python3
"""rabbitears.py - the bench's command line for RabbitEars modules in a Brain-1 or a ZCU102, or in the simulator, where every line below can be tried first.

    rabbitears.py ACTION BOARD[/LANE] [BOARD[/LANE]] [name=value ...]

BOARD is  brain1:root@ADDRESS   zcu102:petalinux@ADDRESS   or for the simulator  sim5 (a ZCU102)  sim2.5 (a Brain-1).
LANE is 0 or 1: Brain-1 with the SZG-DUALSFP pod SFP1, SFP2; ZCU102 SFP0, SFP2. Default 0. On a ZCU102 the program needs root: put sudo's password in RABBIT_SUDO.

    load    BOARD                  copies the bitstream and the helper (build/out) and loads it. A module that sits in the cage must be disarmed: it is, after power-up
                                   and after every program below. Fails if the word clock is not what it should be
    look    BOARD/LANE             is there a module, which one, how warm; its lines, its interlock's half that needs no transmission. Sends nothing
    pattern BOARD/LANE what=code|lo|quiet seconds=10      the chain plays it, the module stays disarmed: docs/BRINGUP.md section 4
    power   BOARD/LANE from=31.75 to=0 step=4             INTO A LOAD: arms, checks both halves of the interlock, then the detector against the attenuator
    send    BOARD/LANE att=20 seconds=10 slots=T-         INTO A LOAD, for the spectrum analyser and the oscilloscope: slots "T-" half the time, "T" 98 % of it
    listen  BOARD/LANE             looks for another module's code and says how strong and how far off in frequency
    link    BOARD/LANE BOARD/LANE att=10 n=100 log=link.csv     the whole thing: joins the two and writes one two-way measurement a line
                                   (both lanes may be in one board: then the answer is a constant)
"""
import os
import subprocess
import sys
import time

import numpy as np

import rabbit
from rabbit import FC, HOLD, Fault, Host, Module, Sim, SshLink, follow, join, mark

ROOT = rabbit.ROOT
HELPER = {"brain1": ("43C00000", "gpio"), "zcu102": ("80000000", "mux", "75", "7", "5")}      # docs/HOSTS_XILINX.md
SCENE = dict(ppmB=20, offB=3.21e-6, prx=-70, distance=50)


class Boards:
    """Opens each board once; two simulated ones share a simulator."""

    def __init__(self, specs, scene):
        self.sim, self.host, self.lanes = None, {}, []
        sims = [s.split("/")[0] for s in specs if s.startswith("sim")]
        if sims:
            kinds = [s[3:].split("#")[0] or "5" for s in dict.fromkeys(sims)]
            one = len(kinds) == 1 and len(specs) == 2                  # two lanes of one board
            mods = dict(modA1=int(one), modB0=int(not one), modB1=0)
            self.sim = Sim(kinds[0], (kinds + kinds)[1], **{**SCENE, **mods, "link": int(one), **scene})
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
            pw = os.environ.get("RABBIT_SUDO")
            if pw is not None:
                cmd = ("sudo", "-S", "-p", "''") + cmd
            link = SshLink(["ssh", "-o", "BatchMode=yes", target, " ".join(cmd)], first=pw)
            h = Host(link)
        f = h.wait_clock()
        print("%s: %g Gb/s, word clock %.4f MHz by the board's register clock" % (b, h.rate / 1e9, f / 1e6))
        for ln in h.transceivers():
            print("%s/%d: the transceiver is not ready, so this lane cannot send. Is its cage empty?" % (b, ln.n))
        h.feed(500)
        h.load()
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


def load(spec, v):
    kind, _, target = spec.split("/")[0].partition(":")
    out = os.path.join(ROOT, "build", "out")
    bit = os.path.join(out, "rabbit_%s.%s" % (kind, "bit" if kind == "brain1" else "bin"))
    ssh = ["ssh", "-o", "BatchMode=yes", target]
    for src, dst in ((os.path.join(out, "rabbit_io_" + kind), "/tmp/rabbit_io"), (bit, "/tmp/rabbit.bit")):
        with open(src, "rb") as f:
            subprocess.run(ssh + ["cat > %s.new && mv %s.new %s" % (dst, dst, dst)], stdin=f, check=True)
        print("copied", os.path.relpath(src, ROOT))
    pw = os.environ.get("RABBIT_SUDO")
    if kind == "brain1":
        cmd = "chmod +x /tmp/rabbit_io && cat /tmp/rabbit.bit > /dev/xdevcfg"
    else:
        cmd = "chmod +x /tmp/rabbit_io && %sfpgautil -b /tmp/rabbit.bit" % ("sudo -S -p '' " if pw is not None else "")
    subprocess.run(ssh + [cmd], input=(pw or "") + "\n", text=True, check=True)
    time.sleep(1)
    Boards([spec], {}).close()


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
        print("   %5.2f dB   detector %+.3f V over idle   %.1f C" % (att, m.detector(24) - idle, m.temperature()))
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
    print("   sending %s at %.2f dB for %s s" % (s, att, v.get("seconds", 10)))
    ln.h.link.wait(float(v.get("seconds", 10)))
    g = ln.guard()
    m.disarm()
    print("   done; %s" % ("the guard TRIPPED" if g["tripped"] else "%.1f C" % m.temperature()))


def listen(b, v):
    ln = b.lanes[0]
    up(ln)
    ln.slots("R", piece_us=ln.h.N / ln.h.fw * 1e6, listen=True)
    ln.run()
    ln.h.link.wait(1e-3)
    best = max((ln.search(now=True) for _ in range(int(v.get("tries", 6)))), key=lambda m: m["snr"])
    print("   best peak %.1f dB above the mean%s: %+.0f Hz (%+.2f ppm), code word %d" % (best["snr"], "" if best["snr"] > 13 else ", which is NOTHING", best["f"], best["f"] / FC * 1e6, best["phi"]))


def link(b, v):
    x, y = b.lanes
    for ln in (x, y):
        m = up(ln)
        ln.slots("T-")
        m.arm(31.75)
        ln.run()
        m.check_power(10)
        m.attenuate(float(v.get("att", 10)))
        ln.slots("-")
        ln.set_ctrl(rabbit.SEND)
    join(x, y)
    pair, near = mark(x, y), None
    f = open(v.get("log", "link.csv"), "w")
    f.write("t_s,a_minus_b_s,code_s,path_s,rate,noise_a_s,noise_b_s,level_a,level_b,temp_a_C,temp_b_C\n")
    todo, e, n = int(v.get("n", 100)), [], 0
    while n < todo:
        k = min(10, todo - n)
        warm = (x.m.temperature(), y.m.temperature())
        for r in follow(x, y, k, pair, int(v.get("frames", 2)), cal=float(v.get("cal_ps", 0)) * 1e-12):
            f.write("%.9f,%.15e,%.12e,%.12e,%.6e,%.3e,%.3e,%.0f,%.0f,%.3f,%.3f\n" % (tuple(r[c] for c in ("t", "diff", "code", "path", "rate", "noise_a", "noise_b", "level_a", "level_b")) + warm))
            e.append((r["t"], r["diff"]))
            pair = (r["ta"], r["t"])
        n += k
        f.flush()
    t, d = np.array(e).T
    fit = np.polyfit(t - t[0], d, min(2, len(t) - 1))
    print("   %d measurements: a - b = %.3f ns at the start, a's clock %+.4f ppm against b's, scatter about a parabola %.3f ps rms -> %s"
          % (n, fit[-1] * 1e9, fit[-2] * 1e6, (d - np.polyval(fit, t - t[0])).std() * 1e12, f.name))
    for ln in (x, y):
        ln.m.disarm()


def main(argv):
    if len(argv) < 2 or argv[0] not in ("load", "look", "pattern", "power", "send", "listen", "link"):
        print(__doc__)
        return 2
    specs = [a for a in argv[1:] if "=" not in a]
    v = dict(a.split("=", 1) for a in argv[1:] if "=" in a)
    act = globals()[argv[0]]
    try:
        if argv[0] == "load":
            act(specs[0], v)
            return 0
        if len(specs) != (2 if argv[0] == "link" else 1):
            raise Fault("%s takes %s" % (argv[0], "two lanes" if argv[0] == "link" else "one lane"))
        b = Boards(specs, {k[4:]: float(x) for k, x in v.items() if k.startswith("sim_")})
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
