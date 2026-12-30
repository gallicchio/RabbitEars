"""test_link.py [NAME ...] - whole links in the simulator: two hosts with the real gateware and the real board program, two modules made from the board's netlist,
clocks, distance, motion, noise. Each case joins, takes ten (or n) two-way measurements of 4 ms and holds them against the simulator's true clocks. Three at a time, or JOBS.

Two unlike hosts have a fixed offset (word pipelines, filters: calibration), listed in CONSTANT; the carrier must come within 20 ps of it, so that a wrong one of its
86 ps steps shows."""
import concurrent.futures as cf
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "sw"))
B = dict(ppmB=20, offB=3.21e-6, prx=-70, distance=50)
CASES = {   # name: (arguments, largest rms ps, why)
    "zcu-zcu":      (dict(a="5", b="5", **B), 0.05, "two ZCU102, 20 ppm apart, 50 m"),
    "zcu-brain":    (dict(a="5", b="2.5", **B), 0.05, "ZCU102 calls Brain-1"),
    "brain-zcu":    (dict(a="2.5", b="5", **B), 0.05, "Brain-1 calls ZCU102"),
    "brain-brain":  (dict(a="2.5", b="2.5", **B), 0.05, "two Brain-1"),
    "ecp5-zcu":     (dict(a="5w40", b="5", **B), 0.05, "the ECP5 host, 4 samples a word"),
    "moving":       (dict(a="5", b="2.5", **{**B, "speed": 30, "accel": 30}), 0.2, "30 m/s and 3 g"),
    "far":          (dict(a="5", b="2.5", **{**B, "prx": -87, "distance": 1000}), 0.5, "1 km between plain antennas: -87 dBm"),
    "far-ends":     (dict(a="5", b="5", **{**B, "ppmB": -40, "distance": 2000}), 0.05, "2 km and -40 ppm: the clocks run 270 ps apart while the signal flies"),
    "one-zcu":      (dict(a="5", b="5", prx=-60, distance=1, one="A"), 0.05, "two modules in one ZCU102. One clock: the code cannot choose the carrier's step (here it happens to), and the software must say so"),
    "one-brain":    (dict(a="5", b="2.5", prx=-60, distance=1, one="B"), 0.05, "two modules in one Brain-1"),
    # White Rabbit's normal state. The code then chooses the carrier's step wrongly, so it has to be chosen before the clocks lock and carried on
    "locks-zz":     (dict(a="5", b="5", lock=60, tauB=0.1, row=12, n=48, **{**B, "ppmB": 0.3, "prx": -60}), 0.2, "B's clock is pulled gently to A's rate, over four rows of measurements: each takes its step from the one before"),
    "locks-bb":     (dict(a="2.5", b="2.5", lock=60, tauB=0.02, row=36, n=72, **{**B, "ppmB": 0.3, "prx": -60}), 1.0, "two Brain-1, a quick pull within the first row (4 ms fitted by a parabola then miss up to 1 ps); the second begins at one frequency"),
    "slow-disable": (dict(a="5", b="5", slowdis=1, **B), 0.05, "TX_DISABLE from the ZCU102's open drain, 0.40 us"),
    "cable-zz":     (dict(a="5", b="5", cable=1, ppmB=20, offB=3.21e-6, distance=2, delay=30e-9, jitter=3e-12), 1.0, "two ZCU102, a cable instead of modules, 3 ps of white jitter"),
    "cable-zb":     (dict(a="5", b="2.5", cable=1, ppmB=20, offB=3.21e-6, distance=2, delay=30e-9, jitter=3e-12), 1.0, "the same, ZCU102 and Brain-1"),
    "cable-one":    (dict(a="5", b="5", cable=1, distance=2, delay=30e-9, one="A"), 1.5, "one ZCU102, a cable from cage to cage. One clock: the phase stands still between two of the oscillator table's 1024 steps, 5.2 ps each"),
    "ssh":          (dict(a="5", b="5", late=500, n=5, **B), 0.05, "every command takes 0.5 ms on the network and the PC's sums take their time"),
    "ssh-ecp5":     (dict(a="5w40", b="5", late=500, n=5, **B), 0.05, "the same, the ECP5 host calls a ZCU102"),
    "ssh-cable":    (dict(a="5", b="2.5", cable=1, late=500, n=5, ppmB=-30, offB=3.21e-6, distance=2, delay=30e-9), 1.0, "the same on a cable between ZCU102 and Brain-1"),
    "noisy-cable":  (dict(a="2.5", b="2.5", cable=1, wanderA=1, wanderB=1, ppmB=-9.8, offB=3.21e-6, distance=2, delay=30e-9), 25, "two Brain-1s with the clock noise measured on 2026-12-25"),
    "noisy-air":    (dict(a="2.5", b="2.5", wanderA=1, wanderB=1, **B), 25, "the same clocks with modules"),
    "silent-cable": (dict(a="2.5", b="2.5", cable=1, silent=300, seed=3, wanderA=2, wanderB=2, ppmB=-9.8, offB=3.21e-6, distance=2, delay=30e-9), 50, "the PC says nothing for 0.3 s, clocks twice as noisy: the board's own program follows"),
    "silent-air":   (dict(a="5", b="2.5", silent=300, wanderA=2, wanderB=2, **B), 50, "the same with modules, ZCU102 and Brain-1"),
    "fade-air":     (dict(a="5", b="2.5", fade=100, wanderA=1, wanderB=1, **B), 50, "nothing arrives for 0.1 s in the middle of the measurements: the link has to outlive it"),
    "fade-cable":   (dict(a="2.5", b="2.5", cable=1, fade=100, wanderA=1, wanderB=1, ppmB=-9.8, offB=3.21e-6, distance=2, delay=30e-9), 50, "the same on a cable between two Brain-1s"),
    "deaf-cable":   (dict(a="2.5", b="2.5", cable=1, deaf=60, wanderA=1, wanderB=1, ppmB=-9.8, offB=3.21e-6, distance=2, delay=30e-9), 50, "no signal for 60 ms: two_way() refuses, and then the link goes on"),
    "deaf-air":     (dict(a="5", b="2.5", deaf=60, wanderA=1, wanderB=1, **B), 50, "the same with modules"),
    "held-cable":   (dict(a="2.5", b="2.5", cable=1, held=90, wanderA=1, wanderB=1, ppmB=-9.8, offB=3.21e-6, distance=2, delay=30e-9), 50, "the boards' programs stand still for 90 ms, as a long answer made them until 2026-12-26: the link goes on"),
    "held-air":     (dict(a="5", b="2.5", held=90, wanderA=1, wanderB=1, **B), 50, "the same with modules"),
    "places-cable": (dict(a="5", b="2.5", cable=1, ppmB=20, offB=3.21e-6, distance=2, delay=30e-9, jitter=3e-12, placeA0=12, placeB0=5), 1.0, "cable-zb after another reset: the receivers stand 12 and 5 bits later in their words"),
    "places-air":   (dict(a="5", b="2.5", placeA0=3, placeB0=13, **B), 0.05, "zcu-brain after another reset, 3 and 13 bits later"),
    "places-zz":    (dict(a="5", b="5", placeA0=13, placeB0=0, **B), 0.05, "zcu-zcu after another reset, 13 and 0 bits later"),
    "drifting":     (dict(a="5", b="5", rampB=0.5, **B), 0.2, "0.5 ppm a second, five times what 3 g does. At 5 ppm a second the joining fails"),
    # 73 minutes after a load (147 at 2.5 Gb/s) the word count begins again. The clocks' difference is then 4398 s or 8796 s, where a double has steps of 0.9 or 1.8 ps
    "turn-zz":      (dict(a="5", b="5", leftA=140e3, leftB=152e3, **B), 1.0, "both counts turn over while the two measure"),
    "turn-zb":      (dict(a="5", b="2.5", leftA=145e3, leftB=1e6, **B), 1.0, "A's count turns over while the two measure, B's is near its end"),
    "turn-ecp5":    (dict(a="5w40", b="5", leftA=1e6, leftB=30e3, **B), 1.0, "B's count turns over while the two join"),
    "turn-cable":   (dict(a="5", b="2.5", cable=1, leftA=115e3, leftB=124e3, ppmB=20, offB=3.21e-6, distance=2, delay=30e-9, jitter=3e-12), 1.0, "both turn over during the measurements on a cable"),
}

CONSTANT = {("5", "2.5", 0): 4346.6, ("2.5", "5", 0): -4346.6, ("5w40", "5", 0): -4001.6, ("5", "2.5", 1): 4000.0}      # ps, as simulated; like hosts: 0
# ps, what the code says less what the carrier says, as simulated: the filters treat unlike patterns unlike. It must stay the same from start to start: 43 ps more and the
# carrier's step is wrong. Given to follow() as cal
CODE = {("5", "2.5", 0): 26, ("2.5", "5", 0): -26, ("5w40", "5", 0): -45}


def one(name):
    import numpy as np
    import bench
    kw, most, why = CASES[name]
    lines = []
    unlike = 0 if kw.get("one") else CODE.get((kw["a"], kw["b"], kw.get("cable", 0)), 0)
    s, H, out, err, code = bench.run(**{"n": 10, "cal": unlike * 1e-12, "log": lines.append, **kw})
    st = s.stats()
    e = err * 1e12
    slope = np.polyfit(np.arange(len(e)), e, 1)[0]
    worst = max(float(v["longest_on"][:-2]) for v in st.values())
    known = 0.0 if kw.get("one") else CONSTANT.get((kw["a"], kw["b"], kw.get("cable", 0)), 0.0)
    sure = [m["sure"] for m in out]
    ok = (not any(sure) if kw.get("one") and not kw.get("cable") else all(sure)) and e.std() <= most and worst < 127 and abs(e.mean() - known) < 20 and ("lock" in kw or abs((code - err).mean() * 1e12 - unlike) < 20)     # between locked hosts the code IS wrong: that is why
    print("%-13s %s  %s carrier %+9.2f ps, rms %.3f (%.2f allowed), %+.3f a step | code - carrier %+7.1f ps, rms %.1f | path %.2f ns | longest sending %.1f us | %s"
          % (name, "ok  " if ok else "FAIL", "sure  " if all(sure) else "UNSURE", e.mean(), e.std(), most, slope, (code - err).mean() * 1e12, (code - err).std() * 1e12, np.mean([m["path"] for m in out]) * 1e9, worst, why))
    if not ok:
        print("\n".join(lines[-6:]), "\n", e)
    return ok


if __name__ == "__main__":
    if sys.argv[1:2] == ["-1"]:
        sys.exit(not one(sys.argv[2]))
    names = sys.argv[1:] or list(CASES)
    with cf.ThreadPoolExecutor(int(os.environ.get("JOBS", 3))) as pool:
        r = list(pool.map(lambda n: subprocess.run(["nice", "-n", "10", sys.executable, __file__, "-1", n], capture_output=True, text=True), names))
    for n, x in zip(names, r):
        print(x.stdout.rstrip() or "%-13s FAIL  %s" % (n, x.stderr.strip().split("\n")[-1]))
    sys.exit(any(x.returncode for x in r))
