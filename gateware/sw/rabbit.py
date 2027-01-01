"""rabbit.py - drives RabbitEars modules in a host that runs our gateware: a Brain-1, a ZCU102, or the simulator. Runs on the PC; needs numpy.

A Link carries text commands to sw/board/rabbit_io.c, on the board over ssh or inside the simulator. Host is one board, Lane one cage, Module what is
plugged into it. The figures of merit and the order of things are docs/HOST_REQUIREMENTS.md's (H9 to H11).
"""
import json
import os
import signal
import subprocess
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
FC, FLO = 5812.5e6, 5625e6
# a lane's registers (rtl/re_lane.v)
CTRL, GT, LEN, FALL_CODE, STOP_RISE, LO_RX0, RX1_INT, SCHED, LAST_MAX, SLIP, NCO, CODE_INC, CODE_POS, STATUS, LEVEL, DATA = range(0, 64, 4)
CAP, CAPHI, CAPADDR, CAPDATA, MEM, MEMDATA, ONES, EDGES = range(64, 96, 4)
PLAY, RUN, SEND, FORGET, HOLD = 1, 2, 4, 8, 16
TURN = 2 ** 40 - 3776                                                  # the gateware's word count begins again there (re_core.v): 73 minutes at 5 Gb/s, whole codes of 8000 and of 4000 words
HOLD_LO = HOLD | 2 << 5                                                # the oscillator's pattern whatever the slots say, TX_DISABLE high
PATIENCE = 2.0                                                         # s: so long may a lane hear nothing before its link is given up and joined anew
TURNS = 30                                                             # so many turns has the carrier to make while the code is averaged, or its step is not sure: steps()
GUARD = ["TX_DISABLE high", "allowed", "word clock runs", "slot times legal", "transceiver ready", "settled", "module present", "tripped"]


class Fault(Exception):
    pass


class Missed(Fault):
    """The two boards recorded different stretches: one's answer was late on the network. Ask again."""


class Unheard(Missed):
    """A lane does not hear the other one's code: there is nothing to measure. It may be a fade."""


class SshLink:
    """The helper on a real board. argv is the whole command, for example ssh root@board /home/root/rabbit_io 43C00000 gpio"""
    simulated = False

    def __init__(self, argv, first=None):
        # Ctrl-C reaches every process of the terminal's group: ssh would go at once, and whoever calls could not put anything back. It keeps an ignored signal ignored
        self.p = subprocess.Popen(argv, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1, preexec_fn=lambda: signal.signal(signal.SIGINT, signal.SIG_IGN))
        if first is not None:                                          # sudo's password
            self.p.stdin.write(first + "\n")
            self.p.stdin.flush()
        hello = self.p.stdout.readline()
        if not hello.startswith("rabbit_io"):
            raise Fault("the helper did not start: %r" % hello)
        if hello.split()[1] != "5":
            raise Fault("the helper on the board is an old one: build it (sw/board/build.sh) and load again")
        # a sudo that asks for no password leaves it to the helper, which answers it like a command: read on until our own first answer comes
        self.p.stdin.write("r 0 2\n")
        self.p.stdin.flush()
        if not any(self.p.stdout.readline().startswith("52425445 ") for _ in range(3)):
            raise Fault("the helper does not answer as it should")

    def cmd(self, s):
        self.send([s])
        return self.answer()

    def send(self, cmds):
        self.p.stdin.write("".join(c + "\n" for c in cmds))
        self.p.stdin.flush()

    def answer(self):
        r = self.p.stdout.readline()
        if not r:
            raise Fault("the board's helper has gone")
        return r.strip()

    def wait(self, seconds):
        self.cmd("s %d" % round(seconds * 1e6))

    def think(self, seconds):
        """The PC's own time; here it passes by itself."""

    def close(self):
        self.p.communicate(timeout=15)                                 # ends its input, and takes what was never read: the helper waits 10 s for that before it leaves


class Sim:
    """The simulator's process. host("A") and host("B") give the two links."""

    def __init__(self, a="5", b="5", late=0.0, **scene):
        self.late = late                                               # us that a command takes over ssh; the PC's sums take time too then (SimLink.think)
        d = os.path.join(ROOT, "build", "sim")
        self.p = subprocess.Popen([os.path.join(d, "rsim"), d, a, b] + ["%s=%r" % kv for kv in scene.items()], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1, cwd=d)
        if self.p.stdout.readline().strip() != "rsim ready":
            raise Fault("the simulator did not start: run gateware/sim/build.sh")

    def cmd(self, s):
        self.p.stdin.write(s + "\n")
        self.p.stdin.flush()
        return self.p.stdout.readline().strip()

    def set(self, name, value):
        self.cmd("! set %s %r" % (name, value))

    def get(self, name):
        return float(self.cmd("! get %s" % name))

    def stats(self):
        return dict((s.split()[0], dict(kv.split("=", 1) for kv in s.split()[1:] if "=" in kv)) for s in self.cmd("! stats").split(";") if s.strip())

    def host(self, tag):
        return SimLink(self, tag)

    def close(self):
        self.p.stdin.close()
        self.p.wait(10)


class SimLink:
    simulated = True

    def __init__(self, sim, tag):
        self.sim, self.tag = sim, tag

    def cmd(self, s):
        late = "%s s %d" % (self.tag, self.sim.late / 2)
        if self.sim.late:
            self.sim.cmd(late)
        a = self.sim.cmd(self.tag + " " + s)
        if self.sim.late:                                              # and 0.45 us a character to send, print and take apart: measured on a Brain-1, 2026-12-25
            self.sim.cmd("%s s %d" % (self.tag, self.sim.late / 2 + 0.45 * len(a)))
        return a

    def think(self, seconds):
        if self.sim.late:
            self.sim.cmd("%s s %d" % (self.tag, seconds * 1e6))

    def wait(self, seconds):
        self.cmd("s %d" % round(seconds * 1e6))


def together(jobs):
    """jobs: [(link, commands)], one entry a board, the lists alike in length. Each board gets its whole list in one go and works through it by itself, all at the same time: the network's delay
    comes before the first command and after the last, never between two. Returns the answers, one list a board."""
    if not jobs[0][0].simulated:
        for ln, c in jobs:
            ln.send(c)
        return [[ln.answer() for _ in c] for ln, c in jobs]
    out, sim = [[] for _ in jobs], jobs[0][0].sim
    pause = lambda us: sim.cmd("%s s %d" % (jobs[0][0].tag, us)) if sim.late else None      # noqa: E731
    pause(sim.late / 2)
    for step in zip(*(c for _, c in jobs)):
        for k, ((ln, _), c) in enumerate(zip(jobs, step)):
            out[k].append(sim.cmd(ln.tag + " " + c) if k == 0 or not c.startswith("s ") else "")      # the simulator has one time: it passes once
    pause(sim.late / 2 + 0.45 * max(sum(map(len, o)) for o in out))
    return out


def gather(a, b, frames, settle=0.0):
    """What both lanes hear in the same stretch of time, frames long, settle seconds from now."""
    first, t = "s %d" % round(settle * 1e6), "s %d" % round(frames * len(b.sched) * b.L / b.h.fw * 1e6)
    work = lambda *x: [first] + ["d %d 0" % ln.n for ln in x] + [t] + ["d %d 512" % ln.n for ln in x]       # noqa: E731
    if a.h.link is b.h.link:
        ans = together([(a.h.link, work(a, b))])[0][-2:]
    else:
        ans = [x[-1] for x in together([(ln.h.link, work(ln)) for ln in (a, b)])]
    return a.parse(ans[0]), b.parse(ans[1])


class Host:
    def __init__(self, link):
        self.link = link
        if self.rd(0) != 0x52425445:
            raise Fault("register 0 is not RabbitEars'")
        i = self.rd(4)
        if i >> 24 != 3:
            raise Fault("the FPGA holds version %d of the gateware and this program needs 3: load the board again" % (i >> 24))
        self.W, self.ifp, self.wpc, self.board = i & 255, (i >> 8) & 15, (i >> 12) & 15, (i >> 16) & 15
        self.rxw = ((i >> 20) & 15) * 4                                # received samples a word
        self.rate = 31.25e6 * self.wpc * self.W
        self.fw = self.rate / self.W                                   # word clock, Hz
        self.dir = os.path.join(HERE, "..", "patterns", "%g" % (self.rate / 1e9) + ("" if self.W == 20 else "_w%d" % self.W))
        self.info = json.load(open(os.path.join(self.dir, "info.json")))
        self.N = self.info["code_words"]
        self.D = self.wpc // 2
        chips = np.array([int(x, 16) for x in self._mem("chips.mem")])
        s = np.arange(self.N)
        c = chips[s // self.wpc]
        self.ref = np.exp(1j * np.pi / 2 * ((c >> 1) + np.where(c & 1, 1, -1) * ((s % self.wpc) + 0.5) / self.wpc))       # the code's phase, a word a sample
        t = np.array([int(x, 16) for x in self._mem("ddc.mem")])
        sg = lambda v: (v & 127) - (v & 128)                           # noqa: E731
        t = (sg(t & 255) + 1j * sg(t >> 8)).reshape(self.rxw // 4, self.ifp, 16)
        self.ddc = np.concatenate([np.stack([(g[:, 1 << k] - g[:, 0]) / 2 for k in range(4)], 1) for g in t], 1)       # what one sample adds: [word of the period, sample]
        self.fc = FC                                                   # the carrier whose phase is measured; load(cable=True) changes it
        self.lane = [Lane(self, 0), Lane(self, 1)]
        self.restarts = 0                                              # how often transceivers() had to reset everything because the word clock stood
        self.last = None                                               # the newest word count, and when this PC had it: grow()
        self.count()

    def _mem(self, name):
        return open(os.path.join(self.dir, name)).read().split()

    def rd(self, off, n=1):
        v = [int(x, 16) for x in self.link.cmd("r %x %d" % (off, n)).split()]
        return v[0] if n == 1 else v

    def wr(self, off, val):
        self.link.cmd("w %x %x" % (off, val & 0xFFFFFFFF))
        if off == 0x08 and val:                                        # a reset of the transceivers: the receivers' places have to be asked again
            for ln in self.lane:
                ln.asked = False

    def feed(self, ms):
        self.link.cmd("a %d" % ms)

    def count(self):
        lo = self.rd(0x14)
        return self.grow(lo | (self.rd(0x18) << 32))

    def grow(self, raw):
        """A word count from the gateware, or an array of them, as a number that never begins again: whole turns are added, as many as the time since the last one asks for. Everything in
        this program counts that way; only place() gives a count back to the board."""
        now = time.monotonic()
        if self.last is None:
            self.last, self.last_at = int(np.max(raw)), now
        near = self.last + (0 if self.link.simulated else round((now - self.last_at) * self.fw))
        v = np.asarray(raw, dtype=np.int64)
        if v.size:
            v = v + TURN * np.rint((near - v) / TURN).astype(np.int64)
            self.last, self.last_at = int(v.max()), now
        return v if v.ndim else int(v)

    def wait_clock(self, timeout=3.0):
        """The word clock against the register clock: the transceiver's reference is what we think it is."""
        gate, hz = self.rd(0x20), self.rd(0x24)
        for _ in range(100):
            f = self.rd(0x1C) * hz / gate
            if abs(f / self.fw - 1) < 5e-3:
                return f
            self.link.wait(timeout / 1000 if self.link.simulated else timeout / 100)
        raise Fault("word clock is %.3f MHz, not %.3f: wrong reference clock or the transceiver is not up" % (f / 1e6, self.fw / 1e6))

    def transceivers(self):
        """The lanes whose transceiver is not ready, after a second try with the clock recovery and the equalizer free while the receiver comes out of reset; both are held again
        afterwards. Vivado's model of the GTP starts with both held (tb/xsim); a real one, or a cage that gives it no edges, may not. A reset moves both lanes' delays: not while anything is measured.
        A Brain-1's second transmitter sometimes never ends its start-up, and then the word clock's counters stand still for good (one board of two, 18 of 1709 resets of everything, 2026-12-30;
        0 of 1938 on the other). A reset of the receivers does not help, one of everything did each time: so that comes first, and again if need be."""
        bad = lambda: [ln for ln in self.lane if not ln.guard()["transceiver ready"]]
        for _ in range(5):
            if self.link.simulated or all(ln.guard()["word clock runs"] for ln in self.lane):
                break
            self.restarts += 1
            self.wr(0x08, 4)
            self.link.wait(2e-3)
            self.wr(0x08, 0)
            self.link.wait(0.25)
            self.wr(0x08, 2)                                           # the receivers once more, on a clock that stands
            self.link.wait(2e-3)
            self.wr(0x08, 0)
            self.link.wait(0.02)
        if not bad():
            return []
        held = [ln.rd(0x04) for ln in self.lane]
        for ln, v in zip(self.lane, held):
            ln.wr(0x04, v & ~0x30000)
        self.wr(0x08, 2)                                               # the receivers' reset
        self.link.wait(0.0001 if self.link.simulated else 0.01)
        self.wr(0x08, 0)
        self.link.wait(0.001 if self.link.simulated else 0.3)
        for ln, v in zip(self.lane, held):
            ln.wr(0x04, v)
        self.link.wait(0.0001 if self.link.simulated else 0.05)
        return bad()

    def thresholds(self, lanes, tries=24, log=print):
        """Needed with a Brain-1's bitstreams older than 2026-12-30; with that day's this looks once and finds the thresholds in the middle (brain1/build.tcl, RXLPMOSINTNTRLEN).
        A Brain-1's receiver sets its threshold during its reset, and whatever arrives meanwhile puts it off, by up to some 200 mV peak to peak of signal: nothing at a cable's 750 mV, but at 500 mV and less such
        a lane reads 70 to 95 % ones and hears nothing, and a module's limiter may hand over only 300 (measured on both boards' four lanes, 2026-12-29; the ZCU102's receivers do not do it). So the receivers are
        reset while they listen to their own sender in the transceiver's loopback, ten ones and ten zeros, the equaliser free: 32 of 32 such resets were good down to 377 mV with another signal on the cable, of
        32 without the loopback 6. Then the ones are counted in what arrives, which must be as many ones as zeros (a module's own noise, or square()). The demand falls with the tries, for a module's
        limiter may itself favour one side a little; the last one still excludes a deaf lane. A held pattern keeps TX_DISABLE high. Resets the receivers of BOTH lanes, and only if a lane needs it: before anything
        is measured. Returns the share of ones of each lane."""
        def ones():
            v = []
            for _ in range(3):                                         # each a fresh count over 2^20 words
                self.link.wait(2.2 * 2 ** 20 / self.fw)
                v.append([ln.rd(ONES) / 2 ** 20 / self.rxw for ln in lanes])
            return np.mean(v, 0)
        if self.link.simulated or self.W != 20:                        # simulated receivers are perfect and their counts shorter; the ECP5 host's is an ordinary input
            return np.full(len(lanes), 0.5)
        for k in range(tries):
            share = ones()
            if np.abs(share - 0.5).max() < (0.003 if k < tries // 3 else 0.01 if k < 2 * tries // 3 else 0.03):
                if k:
                    log("   the receivers' thresholds stand in the middle after %d reset%s: %s %% ones" % (k, "s" * (k > 1), ", ".join("%.2f" % (s * 100) for s in share)))
                return share
            held = [ln.rd(GT) for ln in self.lane]
            for ln, v in zip(self.lane, held):
                ln.hold([0x3FF, 0x3FF])
                ln.wr(GT, v & ~(7 << 20 | 1 << 17 | 0x7FFF) | 2 << 20 | {2.5e9: 8, 5e9: 20}[self.rate])
            self.wr(0x08, 2)
            self.link.wait(2e-3)
            self.wr(0x08, 0)
            self.link.wait(0.05)
            for ln, v in zip(self.lane, held):
                ln.wr(GT, v)
                if ln not in lanes or not ln.squared:
                    ln.release()
            self.transceivers()
        raise Fault("after %d resets lane %s still reads %s %% ones: is a signal there, and is it as many ones as zeros?" % (tries, "/".join(str(ln.n) for ln in lanes), ", ".join("%.1f" % (s * 100) for s in share)))

    def load(self, cable=False):
        """The patterns and the receiver's code table into both lanes. cable: for a host to host cable without modules, the code on the 187.5 MHz that a
        module's receiver would deliver. Everything else is the same, but a turn of the carrier is 5.33 ns and not 172 ps."""
        self.fc = FC - FLO if cable else FC
        for ln in self.lane:
            for sel, name in ((0, "if.mem" if cable else "code.mem"), (1, "lo.mem"), (2, "chips.mem")):
                w = self._mem(name)
                if sel == 0:
                    self.playing = np.array([int(x, 16) for x in w])
                if self.W == 40 and sel < 2:                            # halves of 20 bits, the first in time first
                    w = [h for x in w for h in ("%x" % (int(x, 16) & 0xFFFFF), "%x" % (int(x, 16) >> 20))]
                ln.wr(MEM, sel << 16)
                for k in range(0, len(w), 1000):
                    self.link.cmd("W %x %s" % (ln.base + MEMDATA, " ".join(w[k:k + 1000])))


class Lane:
    def __init__(self, host, n):
        self.h, self.n, self.base = host, n, 0x100 * (n + 1)
        self.ctrl, self.left = 0, []
        self.sec = lambda us: int(round(us * 1e-6 * host.fw))
        self.f, self.inc, self.nudge, self.centred = 0.0, 0.0, 0.0, False
        self.seen, self.seen_before = 0, 0                             # the count at the last look of track(), and how long the one before lasted
        self.full = 0.0                                                # the correlator's sum a word when the code is in its place; track() learns it
        self.by_board = False                                          # the board's own program follows the other's clock: hand_over()
        self.dark = None                                               # the count at which the code was first missing
        self.slope = SLOPE[5.0e9]                                      # join() sets it by who sends
        self.squared = False                                           # square() has it play a square wave
        self.late, self.asked = 0.0, False                             # s, what lateness() found, and whether it did since the receiver's last reset

    def rd(self, off):
        return self.h.rd(self.base + off)

    def wr(self, off, val):
        self.h.wr(self.base + off, val)

    def set_ctrl(self, on=0, off=0):
        self.ctrl = (self.ctrl | on) & ~off
        self.wr(CTRL, self.ctrl)

    def hold(self, words):
        """Plays these words of 20 bits (two; four for 40-bit words) over and over in place of the oscillator's pattern. A held pattern keeps TX_DISABLE high."""
        self.wr(CTRL, self.ctrl & RUN | PLAY | HOLD_LO)
        self.wr(MEM, 1 << 16)
        for x in words:
            self.wr(MEMDATA, x)

    def release(self):
        w = [int(x, 16) for x in self.h._mem("lo.mem")]
        self.wr(MEM, 1 << 16)
        for x in w if self.h.W == 20 else [y for x in w for y in (x & 0xFFFFF, x >> 20)]:
            self.wr(MEMDATA, x)
        self.wr(CTRL, self.ctrl)

    def guard(self):
        s = self.rd(STATUS)
        return {n: bool((s >> k) & 1) for k, n in enumerate(GUARD)}

    def slots(self, sched, piece_us=None, chips=4000, listen=False):
        """Slot times by H9. A host that drives TX_DISABLE through an open-drain transistor (board 2, the ZCU102) lifts it 0.2 to 0.35 us late: more quiet after it.
        sched: one character a slot, T transmit, R receive, - neither."""
        self.take_back()
        us, L = self.sec, chips * self.h.wpc
        slow = self.h.board == 2
        fall, code = us(1.2), us(2.4)
        lo = L - us(0.2)
        rise = lo - us(1.9 if slow else 1.3)
        stop = rise - us(1.1)
        rx0, rx1 = (0, L) if listen else (us(3.6), L - us(4.2))
        piece = us(piece_us) if piece_us else rx1 - rx0
        self.L, self.sched, self.piece, self.rx0, self.rx1 = L, sched, piece, rx0, rx1
        self.set_ctrl(off=RUN | SEND)
        for off, v in ((LEN, L), (FALL_CODE, fall | code << 16), (STOP_RISE, stop | rise << 16), (LO_RX0, lo | rx0 << 16), (RX1_INT, rx1 | piece << 16),
                       (SCHED, sum({"T": 1, "R": 2, "-": 0}[c] << 2 * k for k, c in enumerate(sched))),
                       (LAST_MAX, len(sched) - 1 | int((rise - fall) / self.h.fw * 1.05 * self.h.rd(0x24) / 16) << 16)):
            self.wr(off, v)

    def run(self):
        self.h.link.cmd("d %d 0" % self.n)
        self.left = []
        self.set_ctrl(PLAY | RUN)

    def slip(self, words):
        self.wr(SLIP, words & 0xFFFFF)

    def astray(self, r=None):
        """How many words this lane's frame begins too early against the caller's as it arrives: aim is one beginning of it, and the caller's frame is shorter or longer by the
        clocks' rates. Nothing else holds the slots together: 20 ppm move them by a slot's margin in 0.2 s."""
        at, period = slot_start(self, r), len(self.sched) * self.L / (1 + self.f / self.h.fc)
        k = np.floor((at - self.aim) / period)
        self.aim += k * period
        off = self.aim - at                                            # 0 or a little less than nothing, down to a whole frame
        return off if off > -500 else off + period

    def keep(self, r=None):
        """Moves the slots back into line. Earlier only by what the receive slot has in front of its window."""
        if self.by_board:
            return
        off = int(round(self.astray(r)))
        if abs(off) > 25:
            self.slip(max(off, -int(0.8 * self.rx0)))

    # ---- the receiver
    def tune(self, f):
        """The baseband frequency to turn back, Hz of this host's clock, and with it the rate of the code."""
        self.take_back()
        self.f = f
        n = int(round((f / self.h.fc + self.nudge) * 2 ** 32))
        self.inc = n / 2 ** 32                                         # what the copy of the code really does
        self.h.link.cmd("n %d %x %x" % (self.n, int(round(f / self.h.fw * 2 ** 32)) & 0xFFFFFFFF, n & 0xFFFFFFFF))

    def hand_over(self, aim=False):
        """From now on the board's own program follows the other one's clock, every 4 ms, and with aim keeps the slots in line. A PC on a network is sometimes silent for a quarter of a
        second, and in that time two free crystals can run apart by a chip: 18 losses in a night (2026-12-26). track() then only looks, until slots() or tune() takes the lane back."""
        keep = " %.1f %d %d %d" % (self.aim % TURN, self.rx0, self.L, len(self.sched)) if aim else ""
        self.dark = None
        self.h.link.cmd("t %d %d %d %.1f %.1f %.6f %.3f%s" % (self.n, self.piece, self.h.N, self.h.fc, self.h.fw, self.slope, self.full, keep))
        self.by_board = True

    def take_back(self):
        """The PC steers again. Returns how often the board's program corrected the lane, and how often it heard no code."""
        if not self.by_board:
            return None
        self.by_board = False
        return tuple(int(x) for x in self.h.link.cmd("t %d" % self.n).split()[1:])

    def offset(self, r):
        """How far, in words, the sender's code stands ahead of the copy, from early and late."""
        r = r[np.abs(r["P"]) > 0.5 * np.abs(r["P"]).max()]
        e, l = np.abs(r["E"]), np.abs(r["L"])
        return float(((e - l) / (e + l)).mean()) * self.slope * self.h.wpc

    def track(self, r=None):
        """Frequency and place of the code from what came in since the last look, and both put right. No lane that hears the other may be left alone for more than some 50 ms: the clocks
        of two Brain-1s wander by 0.1 ppm in that time (measured 2026-12-25), and the code goes with them, 32 ns a chip. It also brings the copy to the middle: place() leaves it up to half a word off, by
        chance; one percent of error in SLOPE is then 40 ps at 2.5 Gb/s, a different figure after every start, and the carrier's step is chosen by it. False if there was too little to judge by."""
        r = self.records(128) if r is None else r                      # 64 are looked at. 4096 held the board's program up for 90 ms, and the code was lost meanwhile (Brain-1, 2026-12-26)
        r = r[r["words"] == self.piece][-64:]
        if len(r) < 4:
            return False
        s = np.abs(r["P"])
        q = r[s > 0.5 * s.max()]
        if self.full and np.median(np.abs(q["P"])) < 0.3 * self.full * self.piece:
            now = int(r["count"][-1])
            if self.by_board and (self.dark is None or now - self.dark < PATIENCE * self.h.fw):
                self.dark = now if self.dark is None else self.dark    # a fade: the board goes on at the last rate
                return False
            self.asked = self.asked and not self.by_board              # another program may have reset the receivers: lateness() asks again
            raise Fault("lane %d has lost the other one's code" % self.n)
        self.dark = None
        self.full = max(self.full * 0.99, float(np.median(np.abs(q["P"]))) / self.piece)
        if self.by_board:
            self.f, self.inc = float(r["turn"][-1]) * self.h.fw, float(r["inc"][-1])
            return True
        if len(q) < 4:
            return False
        t, ph, code, amp = phases(self, q)
        # The copy creeps until the next look, whenever that is: the longer of the last two intervals. Too short a guess and it creeps off the code (4 ms assumed, 39 real, 2026-12-25)
        took, self.seen = q["count"][-1] - self.seen, q["count"][-1]
        span = min(max(took, self.seen_before, 3e-3 * self.h.fw), 0.1 * self.h.fw)
        self.seen_before = took
        k = t > t[-1] - 5e-3                                           # the newest 5 ms say where the frequency is now
        if k.sum() >= 4:
            f = np.polyfit(t[k] - t[-1], ph[k], 1)[0]
            off = self.offset(q[k])
            now = np.mean(code[k]) * self.h.fw, q["count"][k].mean()
            # with one clock at both ends nothing creeps, and the copy only stands on whole words: pushed to and fro over a word's edge, the code reads 170 ps differently each time
            still = abs(f / self.h.fc) * span < 0.25
            self.nudge = 0.0 if abs(off) > 0.6 or still else float(np.clip(0.6 * off / span, -3e-6, 3e-6))
            self.tune(f)
            if abs(off) > 0.6:
                self.place(*now)
        return True

    def find_again(self):
        """After a fade the code may stand anywhere: free clocks run apart by a chip in half a second. One recording and one look at all places of the code. Whether it was there."""
        m = self.search(span=1.0, centre=self.f)
        if m["snr"] > 13:
            self.place(m["phi"], m["at"])
        return m["snr"] > 13

    def middle(self, r):
        """Whether the copy of the code stands within 0.05 chips of its middle. Farther out the error of SLOPE counts. With one clock at both ends nothing creeps, and it is left where it stands."""
        return abs(self.offset(r)) < 0.05 * self.h.wpc or abs(self.f / self.h.fc) < 1e-7

    def place(self, phi, at):
        """The prompt correlator to stand at code word (count + phi) from the next start of this host's own code on. phi was true at the count `at`; the
        sender's clock has run on since then, by f / fc of the time that has passed (2 words in 5 ms at 20 ppm)."""
        # the board's own program does it: over the network the moment would be a guess
        a = self.h.link.cmd("p %d %d %.6f %.1f %.12e" % (self.n, self.h.N, phi % self.h.N, at % TURN, self.f / self.h.fc))
        if not a.startswith("ok"):
            raise Fault("lane %d: the code could not be put in its place: %s" % (self.n, a))

    def records(self, limit=512, again=False):
        """What the correlators have finished, as a structured array. again: also what was handed out before, up to 16384 of the newest: to see afterwards how a code was lost."""
        return self.parse(self.h.link.cmd("d %d %d%s" % (self.n, limit, " 1" if again else "")))

    def parse(self, answer):
        v = answer.split()
        a = np.array([int(x, 16) for x in v[1:]], dtype=np.int64).reshape(-1, 14)
        r = np.zeros(len(a), dtype=[("slot", int), ("piece", int), ("words", int), ("count", int), ("nco", float), ("place", float), ("frac", float), ("ones", int), ("turn", float), ("inc", float), ("P", complex), ("E", complex), ("L", complex)])
        s = lambda x: (x ^ 0x80000000) - 0x80000000                    # noqa: E731
        r["slot"], r["piece"], r["words"], r["count"] = a[:, 0] >> 28, (a[:, 0] >> 24) & 15, a[:, 0] & 0xFFFF, self.h.grow(a[:, 1] | ((a[:, 0] >> 16) & 255) << 32)
        r["nco"], r["ones"] = a[:, 2] / 2 ** 32, a[:, 4]
        r["place"] = (a[:, 3] >> 22) * self.h.wpc + ((a[:, 3] >> 19) & 7) - self.h.D       # the prompt arm's place at the first word, whole words
        r["frac"] = (a[:, 3] & 0x7FFFF) / 2 ** 19                      # and how far it is on its way to the next step
        r["turn"], r["inc"] = s(a[:, 12]) / 2 ** 32, s(a[:, 13]) / 2 ** 32       # the carrier's turns and the code's words a word, while this record was made
        for k, n in enumerate("PEL"):
            r[n] = s(a[:, 5 + 2 * k]) + 1j * s(a[:, 6 + 2 * k])
        return r

    def capture(self, now=False, words=None):
        """8192 (5 Gb/s) or 4096 words (2.5) of raw received bits, or only the first of them, and the count of the first."""
        n = words or (8192 if self.h.wpc == 8 else 4096)
        self.wr(CAP, 2 if now else 1)
        for _ in range(200):
            self.h.link.wait(100e-6 if self.h.link.simulated else 1e-3)
            if self.rd(STATUS) & 512:
                break
        else:
            raise Fault("no capture: is the lane running, and is there a receive slot?")
        at = self.h.grow(self.rd(CAP) | self.rd(CAPHI) << 32)
        self.wr(CAPADDR, 0)
        w = np.concatenate([np.array([int(x, 16) for x in self.h.link.cmd("R %x %d" % (self.base + CAPDATA, 1024)).split()]) for _ in range(n // 1024)])
        return at, w

    def compare(self):
        """What arrives, bit for bit, against the code that this host's own patterns are (code.mem or if.mem): a dictionary with the delay in bits (within one code period, from
        the word that the fabric hands over to the word that it gets), inverted or not, the bits compared, the wrong ones beside an edge and the others. None if the code is not there.
        The clock recovery is held, so the sampling stands anywhere in the bit: beside an edge a wrong bit is no fault, elsewhere it is."""
        h = self.h
        at, w = self.capture(now=True)
        b = ((w[:, None] >> np.arange(h.W)) & 1).ravel() * 2 - 1
        sent = ((h.playing[:, None] >> np.arange(h.W)) & 1).ravel() * 2 - 1
        n = sent.size                                                  # one code period; the count and the code's word 0 began together
        c = np.fft.ifft(np.fft.fft(b[:n], n) * np.conj(np.fft.fft(sent))).real
        k = int(np.argmax(np.abs(c)))
        if abs(c[k]) < 0.25 * n:
            return None
        inverted = bool(c[k] < 0)
        want = sent[(np.arange(b.size) - k) % n] * (-1 if inverted else 1)
        bad = b != want
        part = bad[:b.size // 1280 * 1280].reshape(-1, 1280)           # 64 words of 20: where more than a tenth is wrong, the sender was not playing the code
        good = part.mean(1) < 0.1
        good[1:] &= part[:-1].mean(1) < 0.1                            # and the blocks beside it, which may hold the pause's end
        good[:-1] &= part[1:].mean(1) < 0.1
        use = np.repeat(good, 1280)
        want, bad = want[:use.size], bad[:use.size]
        edge = (want != np.roll(want, 1)) | (want != np.roll(want, -1))
        return dict(delay=(k + at * h.W) % n, inverted=inverted, bits=int(use.sum()), beside=int((bad & use & edge).sum()), wrong=int((bad & use & ~edge).sum()))

    def lateness(self, again=False):
        """Where the receiver came out of its last reset, s, against the middle of its places (OWN): it stops at any second one of the 20 bits of a word, so the delay of everything received
        changes by up to 4 ns (ZCU102) or 8 ns (Brain-1) from start to start. two_way() takes it off. Read in the transceiver's own loopback, which leaves the place as it is
        (48 of 48 resets, 2026-12-25), with a mark of two words in place of the oscillator's pattern: a held pattern keeps TX_DISABLE high, so a module stays silent and permission
        is not needed. It agreed with the code's own delay in 192 of 192 resets. The sender's share is in it too: were it to move, the clocks'
        difference would be wrong (the flight time would not). It does not: a ring of four links added up within 107 ps over 20 starts. A receiver without a transceiver (the ECP5 host's) has no such places.
        Asked once after a reset and then remembered: each visit to the loopback lets the clock recovery run and stop at another place within a bit, and that moves the flight time, by 1.3 ps rms
        between two ZCU102s; with the answer kept, 10 starts repeated the one before within the measurement's 0.8 ps (2026-12-26)."""
        if self.asked and not again:
            return self.late
        h, self.late = self.h, 0.0
        if h.W != 20:
            return 0.0
        gt = self.rd(GT)
        want = np.array([(m >> k) & 1 for m in MARK for k in range(20)]) * 2 - 1

        def pattern(words):
            self.wr(MEM, 1 << 16)
            for x in words:
                self.wr(MEMDATA, x)
        try:
            self.wr(CTRL, self.ctrl & RUN | PLAY | HOLD_LO)
            pattern(MARK)
            loop = gt & ~(7 << 20) | 2 << 20
            self.wr(GT, loop & ~(1 << 16))                             # the clock recovery runs until it stands in the middle of this lane's own bits, and is held there. One lane in
            h.link.wait(20e-6 if h.link.simulated else 3e-3)           # eight stood on an edge after every reset, and its place was read one bit too high in half of them: 0.1 ns
            self.wr(GT, loop | 1 << 16)
            h.link.wait(20e-6 if h.link.simulated else 1e-3)
            for _ in range(4):
                at, w = self.capture(now=True, words=1024)
                bits = ((w[:, None] >> np.arange(20)) & 1).ravel()[:20480 // 40 * 40].reshape(-1, 40).mean(0) * 2 - 1
                fit = np.array([(bits * np.roll(want, k)).mean() for k in range(40)])
                k = int(np.argmax(fit))
                if fit[k] > 0.8:                                       # on an edge two neighbours mix, 0.67 and 0.33 were seen; in the middle it is 1.00
                    break
            else:
                raise Fault("lane %d: its own loopback does not return the mark (best match %.2f): is the transceiver up?" % (self.n, fit[k]))
        finally:
            self.wr(GT, gt)
            pattern([int(x, 16) for x in h._mem("lo.mem")])
            self.wr(CTRL, self.ctrl)
            h.link.wait(20e-6 if h.link.simulated else 1e-3)
        place = (k + at * 20 - OWN[h.rate] + 20) % 40 - 20
        if abs(place) > 13:                                            # 20 places, and a bit or two that the sender moves
            raise Fault("lane %d: its receiver stands %+d bits from the middle of its places, more than it can: a bitstream of another version? Load the board again" % (self.n, place))
        self.late, self.asked = place / h.rate, True
        return self.late

    def search(self, span=600e3, centre=0.0, now=False):
        """Finds the code in one period of raw bits: frequency, place, and how far the peak stands above the noise (dB, power against the mean)."""
        h = self.h
        at, w = self.capture(now)
        w = w[:h.N]
        b = ((w[:, None] >> np.arange(h.rxw)) & 1) * 2 - 1
        c = at + np.arange(h.N)
        z = (b * h.ddc[c % h.ifp]).sum(1)
        t = np.arange(h.N) / h.fw
        step = 0.5 * h.fw / h.N
        fs = centre + step * np.arange(-int(np.ceil(span / step)), int(np.ceil(span / step)) + 1)
        R = np.conj(np.fft.fft(h.ref))
        best = (-1, 0, 0)
        total = 0.0
        for f in fs:
            p = np.abs(np.fft.ifft(np.fft.fft(z * np.exp(-2j * np.pi * f * t)) * R)) ** 2
            total += p.mean()
            k = int(np.argmax(p))
            if p[k] > best[0]:
                best = (p[k], f, k)
        h.link.think(0.4e-3 * len(fs))
        # z[n] ~ ref[n - k]: at count c the sender's code stands at word c - at - k
        return dict(f=best[1], phi=(-at - best[2]) % h.N, snr=10 * np.log10(best[0] * len(fs) / total), at=at + h.N // 2)

    def pull_in(self, frames=1, log=None, mind=lambda: None):
        """From the search's few kilohertz to a few hertz: phase from piece to piece, then from slot to slot."""
        h = self.h
        gap = 2 * self.L / h.fw
        # the copy of the code stands on whole words: with one clock for both ends it stays up to half a word off its place. d is of powers, twice the d of phases()
        near = 1.3 / (self.slope * h.wpc)
        calm = max(0.05 / gap / 4 * max(h.fc / FC, 0.1), 0.2e-6 * h.fc)       # what the clocks themselves wander between two looks is no reason for another
        for rounds in range(12):
            mind()
            self.run_for(frames)
            r = self.records()
            r = r[r["words"] == self.piece]
            ok = np.abs(r["P"]) > 0.35 * np.abs(r["P"]).max()
            q = r[ok]
            if len(q) < 4:
                continue
            total = q["P"] * np.exp(2j * np.pi * (q["nco"] + (q["words"] - 1) / 2 * (self.f / h.fw)))
            mid = (q["count"] + (q["words"] - 1) / 2) / h.fw
            same = (np.diff(q["count"]) == self.piece)
            z = total[1:] * np.conj(total[:-1]) * np.exp(-2j * np.pi * self.f * np.diff(mid))
            df = np.angle(z[same].sum()) / 2 / np.pi / (self.piece / h.fw)
            f = self.f + df
            # the periodogram over all pieces, within what the pieces allow
            span = max(300.0, 0.02 * h.fw / self.piece)
            fs = f + np.arange(-span, span, 0.05 / (mid[-1] - mid[0]))
            p = np.abs(np.exp(-2j * np.pi * np.outer(fs, mid - mid[0])) @ total)
            f = fs[np.argmax(p)]
            rest = np.unwrap(np.angle(total * np.exp(-2j * np.pi * f * mid)))
            f += np.polyfit(mid - mid[0], rest, 1, w=np.abs(total))[0] / 2 / np.pi            # between the periodogram's steps
            d = (np.abs(q["E"]) ** 2 - np.abs(q["L"]) ** 2).sum() / (np.abs(q["E"]) ** 2 + np.abs(q["L"]) ** 2).sum()
            if log:
                log("   lane %d: %+.1f Hz, moved %+.1f, code early-late %+.3f, |P| %.0f" % (self.n, f, f - self.f, d, np.abs(q["P"]).mean()))
            done = abs(f - self.f) < calm and abs(d) < near
            self.tune(f)
            if done:
                return f
            if abs(d) >= near:                                         # the code more than half a word off its middle
                t, ph, code, amp = phases(self, q)
                self.place(np.mean(code[-8:]) * h.fw, q["count"][-8:].mean())
                self.run_for(0.1)
        raise Fault("lane %d did not pull in" % self.n)

    def run_for(self, frames):
        self.h.link.cmd("d %d 0" % self.n)
        self.h.link.wait(frames * len(self.sched) * self.L / self.h.fw)


ARM_N, CHAIN_OFF, ATT_LE, ATT_CLK, ATT_SI, TX_ON_S = 2, 4, 8, 16, 32, 128
OUTPUTS = ARM_N | CHAIN_OFF | ATT_LE | ATT_CLK | ATT_SI


class Module:
    """The chips on the module's bus: 50 identity, 10 ADC with the control lines (ADS7128), 48 thermometer (TMP117), 44 first limiter (ONET8501P)."""

    def __init__(self, lane):
        self.lane, self.h, self.out = lane, lane.h, ARM_N | CHAIN_OFF

    def i2c(self, addr, data=(), n=0):
        r = self.h.link.cmd("i %d %x %d %s" % (self.lane.n, addr, n, " ".join("%02x" % b for b in data))).split()
        if not r or r[0] != "ok":
            raise Fault("lane %d: nobody answers at I2C address %02x" % (self.lane.n, addr))
        return [int(x, 16) for x in r[1:]]

    def adc(self, reg, val=None):
        if val is None:
            self.i2c(0x10, (0x10, reg))
            return self.i2c(0x10, (), 1)[0]
        self.i2c(0x10, (0x08, reg, val))

    def outputs(self, on=0, off=0):
        self.out = (self.out | on) & ~off
        self.adc(0x0B, self.out)

    def identity(self):
        b = self.i2c(0x50, (0,), 96)
        if sum(b[:63]) & 255 != b[63] or sum(b[64:95]) & 255 != b[95]:
            raise Fault("lane %d: the identity's check codes are wrong" % self.lane.n)
        t = lambda a, z: bytes(b[a:z]).decode("ascii", "replace").strip()                    # noqa: E731
        return dict(vendor=t(20, 36), part=t(40, 56), rev=t(56, 60), serial=t(68, 84))

    def attenuate(self, dB):
        code = int(round(dB * 4))
        if not 0 <= code <= 127:
            raise ValueError(dB)
        for k in range(8):                                             # the least bit first, D7 = 0
            bit = ATT_SI if (code >> k) & 1 else 0
            self.outputs(bit, ATT_CLK | ATT_LE | (ATT_SI ^ bit))
            self.outputs(ATT_CLK)
        self.outputs(off=ATT_CLK)
        self.outputs(ATT_LE)
        self.outputs(off=ATT_LE | ATT_SI)

    def temperature(self):
        a, b = self.i2c(0x48, (0,), 2)
        v = a << 8 | b
        return (v - (v >> 15 << 16)) * 0.0078125

    def cool(self, most=80.0):
        """The temperature, C; at 80 C or more (TX_FAULT's limit too) the module is shut and the program ends. Without its shell a sending module gets there in minutes
        (sim/heat_bare.py). On the way out the board's helper disarms the other lanes."""
        t = self.temperature()
        if t >= most:
            self.shut()
            raise Fault("lane %d: the module is at %.0f C, %.0f at most: disarmed. Give it its shell, or air from a fan" % (self.lane.n, t, most))
        return t

    def limiter(self, reg, val=None):
        if val is None:
            return self.i2c(0x44, (reg,), 1)[0]
        self.i2c(0x44, (reg, val))

    def sending(self):
        """What the interlock says now (TX_ON through R509)."""
        return bool(self.adc(0x0D) & TX_ON_S)

    def expect(self, what, got, want):
        if got != want:
            raise Fault("lane %d: %s is %r, not %r" % (self.lane.n, what, got, want))

    def bring_up(self):
        """H10, (a) to (e): everything but the permission to send. The chain plays from here on."""
        self.lane.set_ctrl(off=SEND)
        g = self.lane.guard()
        self.expect("TX_DISABLE at the pin", g["TX_DISABLE high"], True)
        who = self.identity()
        if who["vendor"] != "RabbitEars radio":
            raise Fault("lane %d holds %r, not a RabbitEars: nothing in it was touched" % (self.lane.n, who["vendor"]))
        self.out = ARM_N | CHAIN_OFF
        self.adc(0x07, 0)                                              # all inputs: each line must rest where its resistor pulls it
        self.adc(0x05, OUTPUTS | TX_ON_S)
        self.lines("at rest", self.adc(0x0D), self.out)
        self.adc(0x0B, self.out)                                       # the values first: the output register wakes as 0, which would arm
        self.expect("the ADC's output register", self.adc(0x0B), self.out)
        self.adc(0x09, OUTPUTS)                                        # push-pull
        self.adc(0x07, OUTPUTS)                                        # from here on they drive
        # each attenuator line up and down once, read back. The data sheet promises the pin's level for "digital I/O" in one place and for inputs only in
        # another: a chip that gives 0 for its outputs is taken at its word, and check_power() has to find what this would have found
        self.reads_outputs = bool(self.adc(0x0D) & self.out)
        if self.reads_outputs:
            for bit in (0, ATT_LE, ATT_CLK, ATT_SI):
                self.outputs(bit, ATT_LE | ATT_CLK | ATT_SI)
                self.lines("driven", self.adc(0x0D), self.out)
            self.outputs(off=ATT_LE | ATT_CLK | ATT_SI)
        self.expect("TX_ON", self.sending(), False)
        self.attenuate(31.75)
        self.limiter(3, 3)
        self.expect("the limiter's swing", self.limiter(3) & 3, 3)
        self.i2c(0x48, (2, 0x28, 0x00))                                # 80 C and 70 C, then T/nA and POL: TX_FAULT high when too hot
        self.i2c(0x48, (3, 0x23, 0x00))
        self.i2c(0x48, (1, 0x02, 0x38))
        self.expect("the thermometer's setting", self.i2c(0x48, (1,), 2)[1] & 0x18, 0x18)
        self.lane.set_ctrl(PLAY)
        self.outputs(off=CHAIN_OFF)
        return who

    def lines(self, when, got, want):
        names = ("PA_DET", "ARM_N", "CHAIN_OFF", "ATT_LE", "ATT_CLK", "ATT_SI", "", "TX_ON")
        wrong = ["%s is %d" % (names[k], (got >> k) & 1) for k in range(1, 8) if (OUTPUTS | TX_ON_S) >> k & 1 and (got ^ want) >> k & 1]
        if wrong:
            raise Fault("lane %d: lines %s: %s, and should not be" % (self.lane.n, when, ", ".join(wrong)))

    def arm(self, attenuation):
        """H10 (f). The first moment of being armed is spent with the chain silent and the attenuator at its end: should TX_DISABLE not reach the gate, the
        amplifier comes on with nothing to amplify, is seen, and is off again after two messages on the bus."""
        self.attenuate(31.75)
        self.outputs(CHAIN_OFF)
        self.outputs(off=ARM_N)
        if self.sending():
            self.outputs(ARM_N)
            raise Fault("lane %d: TX_ON with TX_DISABLE high: disarmed again" % self.lane.n)
        self.outputs(off=CHAIN_OFF)
        self.attenuate(attenuation)
        self.lane.set_ctrl(FORGET)
        self.lane.set_ctrl(off=FORGET)
        self.h.link.cmd("x %d 1" % self.lane.n)
        self.lane.set_ctrl(SEND)

    def detector(self, n=16):
        """The highest of n readings of the amplifier's power detector, V. Slots run meanwhile, so some of them fall into a transmission."""
        self.adc(0x11, 0)                                              # channel 0
        v = [self.i2c(0x10, (), 2) for _ in range(n)]
        return max(a << 4 | b >> 4 for a, b in v) / 4096 * 3.0

    def check_power(self, attenuation):
        """With T and something else in the slots and the module armed: does the power follow the attenuator? First at its end, then as asked.
        The amplifier gives +19.5 dBm at 0 dB; what the detector makes of it is TQP5525's plot for 5 V, so only half to twice the step is asked for."""
        rise = lambda att: np.interp(19.5 - att, (-1, 0, 4, 8, 12, 16, 20, 24), (0, .003, .010, .030, .065, .130, .220, .370))         # noqa: E731
        # told to be silent by both halves, with the code playing: the detector must not care where the attenuator stands
        self.outputs(ARM_N)
        self.lane.set_ctrl(HOLD, SEND)
        v = []
        for att in (31.75, attenuation):
            self.attenuate(att)
            v.append(self.detector(8))
        self.attenuate(31.75)
        self.lane.set_ctrl(SEND, HOLD)
        if v[1] - v[0] > 0.015:
            self.shut()
            raise Fault("lane %d: the amplifier works although TX_DISABLE and ARM_N are high; the chain is off, take the module out" % self.lane.n)
        self.outputs(CHAIN_OFF | ARM_N)                                # the other half of the interlock: TX_DISABLE moves, ARM_N alone must hold
        if any(self.sending() for _ in range(16)):
            self.shut()
            raise Fault("lane %d: TX_ON with ARM_N high: only TX_DISABLE holds this module" % self.lane.n)
        self.outputs(off=ARM_N)
        idle = self.detector()
        self.outputs(off=CHAIN_OFF)
        low = self.detector()
        if low - idle > 0.015:
            self.shut()
            raise Fault("lane %d: the detector says %+.3f V with the attenuator at its end: it does not attenuate; disarmed" % (self.lane.n, low - idle))
        self.attenuate(attenuation)
        got, want = self.detector() - idle, float(rise(attenuation))
        if want > 0.02 and not want / 2 < got < want * 2:
            self.shut()
            raise Fault("lane %d: the detector says %+.3f V at %.2f dB, not about %.3f; disarmed" % (self.lane.n, got, attenuation, want))
        return idle, low, got

    def selftest(self):
        """While slots run with T and something else in them: the interlock must be seen in both states."""
        seen = [self.sending() for _ in range(24)]
        if not any(seen) or all(seen):
            self.shut()
        self.expect("TX_ON seen high while slots run", any(seen), True)
        self.expect("TX_ON seen low while slots run", not all(seen), True)

    def shut(self):
        """Something is wrong: both halves of the interlock, the quicker one first, and the chain in front of the amplifier."""
        self.lane.set_ctrl(off=SEND)
        self.outputs(ARM_N | CHAIN_OFF)

    def disarm(self):
        self.lane.set_ctrl(off=SEND)
        self.outputs(ARM_N)
        self.expect("TX_ON", self.sending(), False)
        self.h.link.cmd("x %d 0" % self.lane.n)


def allow(lane):
    """Permission to send for a cage that holds no module of ours: a cable. The guard works as always, TX_DISABLE moves, the cable does not care."""
    lane.set_ctrl(PLAY | FORGET, SEND)
    lane.set_ctrl(off=FORGET)
    lane.set_ctrl(SEND)


CALL, ANSWER = "TRTRTRTRTRTRTR-R", "RTRTRTRTRTRTRTRT"      # A's sixteen slots, one left out so that B can tell where they begin; and B's


def square(lanes, log=print):
    """thresholds() for lanes joined by plain cables: each plays ten ones and ten zeros meanwhile, with TX_DISABLE high as for any held pattern, and at a small swing, 253 mV (Brain-1) or 265 (ZCU102):
    what is good there is good above it, while at 743 mV a threshold may stand 200 mV off and hardly show."""
    swing = {id(ln): ln.rd(GT) & 0x7FFF for ln in lanes}
    for ln in lanes:
        ln.slots("-")
        ln.squared = True
        ln.wr(GT, ln.rd(GT) & ~0x7FFF | (0 if ln.h.rate == 2.5e9 else 4))
        ln.hold([0x3FF] * (ln.h.W // 10))
    try:
        return {h: h.thresholds([ln for ln in lanes if ln.h is h], log=log) for h in dict.fromkeys(ln.h for ln in lanes)}
    finally:
        for ln in lanes:
            ln.squared = False
            ln.wr(GT, ln.rd(GT) & ~0x7FFF | swing[id(ln)])
            ln.release()


def frame(lane, r, phi):
    """Where the caller's frame begins, seen by a lane that only listens in pieces of one code period: the count at the start of its slot 0, and how much
    better that fits than the next best. The caller's slots begin at its code's word 0, so only whole code periods are open."""
    h, size = lane.h, len(CALL) * lane.L
    s, c = np.abs(r["P"]), r["count"]
    s = s / s.max()
    zero = int(c[0] + (-(c[0] + phi)) % h.N)                           # a word 0 of the caller's code
    edge = np.concatenate([[0], np.cumsum([1.0 if (CALL[k // 128] == "T" and 2.4 / 128 < (k % 128 + 0.5) / 128 < 124.8 / 128) else 0.0 for k in range(16 * 128)])])
    upto = lambda x: np.interp(x % size, np.linspace(0, size, 16 * 128 + 1), edge) + np.floor(x / size) * edge[-1]              # noqa: E731
    fit = []
    for k in range(size // h.N):
        x = c - (zero + k * h.N)
        want = (upto(x + r["words"]) - upto(x)) / (16 * 128) * size / r["words"]
        fit.append(np.mean((s - want) ** 2))
    o = np.argsort(fit)
    return zero + int(o[0]) * h.N, fit[o[1]] / fit[o[0]]


def acquire(lane, span, centre=0.0, now=False, mind=lambda: None):
    """Finds the code twice. One look knows the frequency to a few kilohertz; meanwhile the PC's sums and the network take tens of milliseconds, in which the code runs away by
    5 words a millisecond at 20 ppm. How far it went between two looks gives the clocks' rate, to 0.4 ppm in 10 ms, and the second look is quick."""
    def look(span, centre):
        for tries in range(40):                                        # it does not know the slots yet: 47 % of the looks fall into a gap (measured 2026-12-26). With 12 of them one joining in a few thousand heard nothing
            m = lane.search(span=span, centre=centre, now=now)
            mind()
            if m["snr"] > 13:
                return m
            lane.h.link.wait(tries * 0.618 % 1 * 8 * lane.h.N / lane.h.fw)  # anywhere in a pair of slots, 256 us: at an even pace the looks could fall into the gaps again and again
        raise Fault("nothing heard: the best peak is %.1f dB above the mean" % m["snr"])
    m, h = look(span, centre), lane.h
    for again in range(8):
        h.link.wait(10e-3)
        n = look(1.1 * h.fw / h.N, m["f"])                             # three steps to each side: a look that caught only the end of a slot can be two steps off
        words = n["at"] - m["at"]
        if words < 0.06 * h.fw or again == 7:
            break
        m = n                                                          # too many looks between the two fell into gaps: the code may have gone round meanwhile, and nobody counted
    guess = max(m, n, key=lambda x: x["snr"])["f"] / h.fc * words
    n["f"] = (guess + (n["phi"] - m["phi"] - guess + h.N / 2) % h.N - h.N / 2) / words * h.fc
    return n


def join(a, b, log=print, quick=False):
    """Lane a calls, lane b listens, finds it, answers in the gaps, and a finds the answer. Both modules are up and armed. Afterwards both receive every slot."""
    code = a.h.N / a.h.fw * 1e6                                        # one code period, us
    slope, wide = (SLOPE, 1.0) if a.h.fc == FC else (SLOPE_CABLE, a.h.fc / FC)
    a.slope, b.slope = slope[b.h.rate], slope[a.h.rate]
    for x in (a, b):
        x.lateness()                                                   # no reset of a receiver after this, or both the code and the clocks' difference are off by its new place
    for x in (a, b):
        x.nudge, x.centred, x.full = 0.0, False, 0.0
    a.slots(CALL, piece_us=code / 4)                                   # from here on a's slots never stop: b lines up with them
    b.slots("R", piece_us=code, listen=True)
    a.run()
    b.run()
    a.set_ctrl(SEND)
    a.h.link.wait(0.6e-3)
    m = acquire(b, 600e3 * wide, now=True)
    log("b hears a: %+.0f Hz (%+.1f ppm), code at word %d, %.1f dB" % (m["f"], m["f"] / b.h.fc * 1e6, m["phi"], m["snr"]))
    b.tune(m["f"])
    b.place(m["phi"], m["at"])
    b.h.link.wait(0.1e-3)
    b.slots("R", piece_us=code / 4, listen=True)
    b.run()
    b.pull_in(frames=16, log=log)
    b.slots("R", piece_us=code, listen=True)
    b.run()
    b.run_for(40)
    r = b.records()
    b.track(r)
    on = r[np.abs(r["P"]) > 0.7 * np.abs(r["P"]).max()]
    phi = (on["place"] - on["count"])[-1] % b.h.N
    begin, sure = frame(b, r, int(round(phi)))
    log("a's frame begins at b's count %d; the next best place fits %.0f times worse" % (begin, sure))
    b.slots(ANSWER, piece_us=code)
    b.run()
    b.run_for(1.2)
    align(b, begin, log)
    b.run_for(1.2)
    b.track()
    b.hand_over(aim=True)                                              # before the search for the answer: that takes the PC's time
    b.set_ctrl(SEND)
    a.h.link.wait(0.3e-3)
    m = acquire(a, 40e3 * wide, -b.f, mind=b.track)
    log("a hears b: %+.0f Hz, code at word %d, %.1f dB" % (m["f"], m["phi"], m["snr"]))
    a.tune(m["f"])
    a.place(m["phi"], m["at"])
    a.pull_in(frames=2, log=log, mind=b.track)
    a.run_for(1.2)
    for x in (a, b):
        x.track()
    a.hand_over()
    return b.f


def slot_start(lane, r=None):
    """The count at which the lane's frame began, from its last whole records."""
    if r is None:
        r = lane.records()
    k = -1
    return int(r["count"][k] - lane.rx0 - r["piece"][k] * lane.piece - r["slot"][k] * lane.L)


def align(lane, begin, log=print):
    lane.aim = begin
    off = int(round(lane.astray()))
    if off:
        lane.slip(off)
        lane.run_for(2.2)
    left = lane.astray()
    left -= len(lane.sched) * lane.L * (left > len(lane.sched) * lane.L / 2)
    log("slots moved by %d words; %.0f left" % (off, left))
    if abs(left) > 200:
        raise Fault("the slots did not line up")


# The code's place in chips for one unit of (early - late) / (early + late), by the sender's line rate: its pattern decides. From tb/calibrate_code.py, in the
# simulator with the filters' data sheet curves; to be measured again with real modules.
MARK = (0xb769c, 0x7a230)                                              # 40 bits, no run above 4; turned against itself it matches by 0.1 at most
OWN = {5.0e9: 337, 2.5e9: 470}                                         # bits, sender and receiver through the loopback: the middle of 327 ... 346 and of 460 ... 480 (2026-12-25, senders without buffers)
SLOPE = {5.0e9: 0.98, 2.5e9: 0.76}
SLOPE_CABLE = {5.0e9: 0.94, 2.5e9: 0.90}                                # the same for if.mem over a cable


def phases(lane, r, start=0):
    """Each record's middle (s of this host's clock, from the word count start on), carrier phase (turns, unwrapped along the tuned frequency), code place (s of the sender's clock less
    this one's, within one code period), and amplitude."""
    h, inc = lane.h, r["turn"]
    half = (r["words"] - 1) / 2
    t = (r["count"] - start + half) / h.fw
    ph = np.angle(r["P"]) / 2 / np.pi + r["nco"] + half * inc - lane.f * t
    ph = np.unwrap(ph, period=1) + lane.f * t
    e, l = np.abs(r["E"]), np.abs(r["L"])
    amp = np.abs(r["P"])
    d = (e - l) / (e + l) * lane.slope * h.wpc
    # the replica stands still in whole words and steps by one when frac runs over: its mean place in the piece, and the peak beside it
    drift = r["inc"]
    before = np.clip(np.where(drift > 0, 1 - r["frac"], r["frac"]) / np.maximum(np.abs(drift), 1e-15), 0, r["words"])
    code = (r["place"] - r["count"] % h.N + np.sign(drift) * (1 - before / r["words"]) + d) / h.fw
    T = h.N / h.fw
    code = code[0] % T + (code - code[0] + T / 2) % T - T / 2          # whole code periods mean nothing
    return t, ph, code, amp


def mark(a, b, tries=5):
    """One frame that both hosts can name: a leaves out its slot 2 from a known frame on, b sees which one that was. Returns the frame's first word on both
    clocks, s. It settles whole frames (2 ms); what is left is the slots' alignment, under a microsecond, and the code's place settles that."""
    size, k = len(a.sched) * a.L, 2
    assert a.sched[k] == "T" and b.sched[k] == "R"
    word = sum({"T": 1, "R": 2, "-": 0}[c] << 2 * n for n, c in enumerate(a.sched))
    for _ in range(tries):
        a.track()
        b.track()
        b.run_for(1.2)
        b.keep()
        b.run_for(1.2)
        b.records()
        b.h.link.wait(2.2 * size / a.h.fw)
        v = [int(x, 16) for x in a.h.link.cmd("m %x %x" % (a.base + SCHED, word & ~(3 << 2 * k))).split()]
        c0, c1 = a.h.grow(v[0] << 32 | v[1]), a.h.grow(v[2] << 32 | v[3])
        b.h.link.wait(3.2 * size / a.h.fw)
        r = b.records()
        a.track()
        a.wr(SCHED, word)
        a.h.link.wait(1.2 * size / a.h.fw)
        begin = slot_start(a) + k * a.L                                # one of a's slots k
        r = r[(r["slot"] == k) & (r["words"] == b.piece)]
        s = np.abs(r["P"])
        low = s < 0.5 * s[:3].mean()
        n = int(np.argmax(low))
        if n < 3 or s[n:].max() > 0.5 * s[:n].min():
            continue                                                   # no clean step from there to not there
        if (c0 - begin) // size != (c1 - begin) // size:
            continue                                                   # the write fell on the slot's very start: which one it caught is not known
        first = begin + ((c1 - begin) // size + 1) * size
        x = r[n]
        return (first - k * a.L) / a.h.fw, (int(x["count"]) - b.rx0 - int(x["piece"]) * b.piece - k * b.L) / b.h.fw
    raise Fault("no mark was seen")


def level(lane, r):
    """The code's strength against what this lane is used to: the median of the stronger half of the records, so that empty slots do not count. 1 before track() has learnt it."""
    if not lane.full or not len(r):
        return 1.0
    s = np.sort(np.abs(r["P"]) / r["words"])
    return float(np.median(s[-(len(s) + 1) // 2:])) / lane.full


def two_way(a, b, ra, rb, pair, order=2, cal=0.0, near=None):
    """Both directions at one moment (H11): a's clock less b's. ra, rb: what the two lanes received over the same stretch. Returns a dictionary:
    t, ta   the moment on b's clock and on a's, s (word count / word clock). Hand (ta, t) in as the next pair
    code    a - b from the code's place, s
    diff    a - b from the carrier, s: the one of its values, 1 / (2 fc) = 86 ps apart, that is nearest to the code's (less cal, the difference between the
            two that the electronics make: a constant to be measured once). With near = (diff, rate, t) of the last measurement, the one that follows it
    path    the flight time and all delays, s, from the code, within half a code period
    rate    a's clock against b's, parts in one; noise_a, noise_b: rms of the phases about their curves, s
    The phase seen by b is fc (Ta(t - tau) - Tb(t)), that seen by a fc (Tb(t - tau) - Ta(t)); the delays leave in the difference, times in the sum."""
    T, fc = a.h.N / a.h.fw, a.h.fc                                     # one code period, s: the code alone says a - b only within half of that
    wrap = lambda x: (x + T / 2) % T - T / 2                           # noqa: E731
    out, sides, whole = {}, [], []
    for ln, r in ((a, ra), (b, rb)):
        # track() lets a fade pass for two seconds. Whoever asks meanwhile must not get the noise's time: 5 of 731 starts of the ring were wrong by 22 ns to 2.2 us, without a word (2026-12-26)
        loud = level(ln, r)
        if loud < 0.4:
            raise Unheard("lane %d does not hear the other one's code: %.2f of its usual level" % (ln.n, loud))
        r = r[np.abs(r["P"]) > 0.35 * np.median(np.sort(np.abs(r["P"]))[-len(r) // 2:])]
        if len(r) < order + 2:
            raise Fault("lane %d: %d records are too few" % (ln.n, len(r)))
        whole.append(int(r["count"][0]) // ln.h.N)
        sides.append(phases(ln, r, whole[-1] * ln.h.N))
    (ta, pa, ca, wa), (tb, pb, cb, wb) = sides
    # Hours after its start a clock's reading has no picoseconds left in a double: the sums are done from the last whole code before each side's first record on
    na, nb = whole
    pair = pair[0] - na * T, pair[1] - nb * T

    def at(t, y, w, t0, n):
        k = np.polyfit(t - t0, y, n, w=w)
        return k, y - np.polyval(k, t - t0)

    def code_at(p, c, w, carrier):
        """The code's place at the moment at which the carrier's curve reads so many turns. Code and carrier both follow the clocks' wandering, so their difference stands still and is averaged;
        a line through the code alone missed the wandering of noisy clocks by some 20 ps rms, enough to choose the wrong one of the carrier's 86 ps steps in 2 of 480 (simulated 2026-12-26)."""
        return np.average(c - (p - p[0]) / fc, weights=w) + (carrier - p[0]) / fc

    # Only the stretch that both heard. Over a network the two are read one after the other, 10 to 20 ms apart, and a curve fitted to one side's was asked for a moment that lay
    # milliseconds outside of it: 0.7 ps with quiet clocks in the simulator, far more with real ones (found 2026-12-25)
    rate = np.polyfit(tb - tb[0], pb, 1, w=wb)[0] / fc
    tba = pair[0] + (tb - pair[1]) * (1 + rate)                        # b's moments on a's clock, to a microsecond: enough for this
    lo, hi = max(ta[0], tba[0]) - 1e-6, min(ta[-1], tba[-1]) + 1e-6
    ka, kb = (ta >= lo) & (ta <= hi), (tba >= lo) & (tba <= hi)
    if min(ka.sum(), kb.sum()) < order + 2:
        raise Missed("the two lanes heard each other at different times: %.1f ms in common" % ((hi - lo) * 1e3))
    ta, pa, ca, wa = (x[ka] for x in (ta, pa, ca, wa))
    tb, pb, cb, wb = (x[kb] for x in (tb, pb, cb, wb))
    out["common"] = hi - lo
    # b's middle moment; the same moment on a's clock is found with the code
    t0 = (tb[0] + tb[-1]) / 2
    kb, resb = at(tb, pb, wb, t0, order)
    kcb = code_at(pb, cb, wb, kb[-1])
    a0 = pair[0] + (t0 - pair[1]) * (1 + kb[-2] / fc)
    for _ in range(3):
        ka, resa = at(ta, pa, wa, a0, order)
        kca = code_at(pa, ca, wa, ka[-1])
        d = wrap(kcb - kca) / 2
        a0 += (t0 + d - a0 + T / 4) % (T / 2) - T / 4
    out["t"], out["ta"], out["code"], out["path"] = nb * T + t0, na * T + a0, (na - nb) * T + (a0 - t0), wrap(-(kcb + kca)) / 2
    out["rate"] = (kb[-2] - ka[-2]) / 2 / fc
    # both directions are seen when they arrive, and the clocks ran apart while they flew: 20 ppm in 266 ns, halved, is 2.7 ps, and over 1 km 34 ps. The code sees it
    # as the carrier does; without it the code picked the wrong one of the carrier's steps at 1 km (found 2026-12-24)
    late = out["rate"] * out["path"] / 2
    # each receiver's place in its word (lateness): the code came later by all of it, the carrier only by the turns that the intermediate frequency makes meanwhile. Over a cable there is
    # no other carrier than that frequency
    place = (b.late - a.late) / 2
    out["code"] += late + place
    out["path"] -= (a.late + b.late) / 2
    phase, step = (kb[-1] - ka[-1]) / 2 / fc + late + place * (FC - FLO) / fc, 1 / 2 / fc
    aim = out["code"] - cal if near is None else near[0] + near[1] * (out["t"] - near[2])
    out["diff"] = phase + round((aim - phase) / step) * step
    out["noise_a"], out["noise_b"] = resa.std() / fc, resb.std() / fc
    out["level_a"], out["level_b"] = float(np.median(wa)), float(np.median(wb))
    out["fa"], out["fb"], out["turns"] = ka[-2], kb[-2], abs(out["rate"]) * fc * (hi - lo)
    return out


def steps(out, step, cal=0.0, last=None):
    """Which of the carrier's steps each measurement of a row stands on. The code alone is not enough: its noise is 17 ps (a ZCU102 with itself, 2026-12-25) and it may stand 40 ps beside the
    carrier, half a step being 43. Nor is the carrier alone: two Brain-1s wander by a nanosecond between two measurements. So the carrier is asked first whether it foretells the next
    measurement, by its rate; steps that mean nothing would miss by 25 ps rms. If it does, one choice serves the row, made by all its codes. Returns whether it did.
    Between hosts at ONE frequency, as White Rabbit makes them, the code chooses wrongly: a one-bit receiver also gives a weak image of the code that pushes it to and fro with the carrier's
    phase, and there that phase stands still (up to 4 steps at 5 Gb/s and 9 at 2.5, simulated 2026-12-30). 30 turns average it out: 0.1 ppm for 50 ms, 1 ppm for 5. Means over that and more were 31 ps off at most, over 14 to 20 turns up to 61, and half a step is 43.
    So only those are asked during which the carrier turned; "sure" says whether it did so TURNS times in all; and last, the row before with its steps sure, serves instead of the code
    when the carrier foretells this row from it. Thus a step chosen while the clocks still differ is carried through their lock."""
    d, c, t, f, turns = (np.array([m[k] for m in out]) for k in ("diff", "code", "t", "rate", "turns"))
    for m in out:
        m["sure"] = step > 1e-9 or bool(m["turns"] >= TURNS)           # over a cable a step is 2.7 ns, and nothing pushes the code so far
    if len(out) < 4:
        return False
    miss = d[1:] - d[:-1] - (f[1:] + f[:-1]) / 2 * (t[1:] - t[:-1])
    miss -= np.round(miss / step) * step
    x = d[0] + np.concatenate([[0], np.cumsum((f[1:] + f[:-1]) / 2 * (t[1:] - t[:-1]) + miss)])
    ask = turns > 0.5 if step < 1e-9 and (turns > 0.5).any() else np.ones(len(t), bool)
    if last and last[-1]["sure"] and t[0] > last[-1]["t"] and miss.std() < step / 8:
        # over the gap by both sides' rates and slopes; how far that can be trusted, their unrest says: free clocks wander too much for it
        z, gap = last[-1], t[0] - last[-1]["t"]
        slope, unrest = [], []
        for u, v in ((np.array([m["t"] for m in last[-6:]]), np.array([m["rate"] for m in last[-6:]])), (t[:6], f[:6])):
            if len(u) > 3:
                k = np.polyfit(u - u[0], v, 1)
                slope.append(k[0])
                unrest.append(np.abs(v - np.polyval(k, u - u[0])).max())
        if len(slope) == 2:
            ahead = z["diff"] + (z["rate"] + f[0]) / 2 * gap - gap ** 2 / 12 * (slope[1] - slope[0])
            y = x + round((ahead - x[0]) / step) * step
            if max(unrest) * gap < step / 8 and abs(ahead - y[0]) < step / 6:
                for m, v in zip(out, y):
                    m["diff"], m["sure"] = float(v), True
                return True
    x += round(np.mean((c - cal - x)[ask]) / step) * step
    if miss.std() < step / 8 and (c - cal - x)[ask].std() < 0.6 * step:
        for m, v in zip(out, x):
            m["diff"], m["sure"] = float(v), step > 1e-9 or bool(turns.sum() >= TURNS)
        return True
    return False


def heard(lane, r):
    """Whether the code was there all the time. One slot in eight of the caller's is empty on purpose."""
    return len(r) >= 4 and (np.abs(r["P"]) > 0.4 * lane.full * lane.piece).mean() > 0.75


def follow(a, b, n, pair, frames=2, log=None, cal=0.0, last=None):
    """n two-way measurements one after the other, both lanes tracked. Which of the carrier's 86 ps steps is the right one is asked of the code each time: from one measurement to
    the next, 40 ms later over a network, the clocks wander by nanoseconds, so the carrier cannot be carried over (2026-12-25; the simulated clocks had stood still).
    Between hosts at one frequency it can and must be: last is the list of those before these, and "sure" in each says whether its step is certain. See steps()."""
    out, rows = [], [[]]
    for x in (a, b):
        x.run_for(1.2)
        x.track()
    skip, again, since = 0 if a.centred and b.centred else 6, 0, None  # skip: until both copies of the code stand in the middle
    while len(out) < n:
        ra, rb = gather(a, b, frames, 1.5 * b.L / b.h.fw)              # the pause: what track() ordered acts at the next start of the code, and no record may hold the old place and the new
        ha, hb = ra[ra["words"] == a.piece], rb[rb["words"] == b.piece]
        if since is not None and b.h.count() - since > 2 * PATIENCE * b.h.fw:
            raise Fault("the two lanes hear each other only now and then")
        if not (heard(a, ha) and heard(b, hb)):                        # a fade. The boards go on by themselves; track() gives the link up when it lasts too long
            since = b.h.count() if since is None else since
            for x, r in ((a, ra), (b, rb)):
                x.track(r)
                if x.dark is not None and int(r["count"][-1]) - x.dark > 0.1 * x.h.fw:
                    x.find_again()
            skip = 2
            continue
        if since is not None:
            if not (a.middle(ha) and b.middle(hb)):
                a.track(ra)
                b.track(rb)
                continue
            since = None
            rows.append([])                                            # the carrier is not carried over a fade
        try:
            m = two_way(a, b, ha, hb, pair, cal=cal)
        except Missed:
            again += 1
            if again == 4:
                raise
            a.track(ra)
            b.track(rb)
            continue
        again = 0
        pair = (m["ta"], m["t"])
        if skip:
            skip -= 1
        else:
            out.append(m)
            rows[-1].append(m)
            if log:
                log(m)
        a.track(ra)
        b.track(rb)
        a.centred = b.centred = True
        b.keep(rb)
    for row in rows:
        steps(row, 1 / 2 / a.h.fc, cal, last)
        last = row or last
    return out
