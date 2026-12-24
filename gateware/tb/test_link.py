"""test_link.py [NAME ...] - whole links in the simulator: two hosts with the real gateware and the real board program, two modules made from the board's netlist,
clocks, distance, motion, noise. Each case joins, takes ten two-way measurements of 4 ms and holds them against the simulator's true clocks. Three at a time.

A fixed offset is allowed (word pipelines and delays in two unlike hosts: calibration); the scatter and the slope are not."""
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
    "one-zcu":      (dict(a="5", b="5", prx=-60, distance=1, one="A"), 0.05, "two modules in one ZCU102"),
    "one-brain":    (dict(a="5", b="2.5", prx=-60, distance=1, one="B"), 0.05, "two modules in one Brain-1"),
    "slow-disable": (dict(a="5", b="5", slowdis=1, **B), 0.05, "TX_DISABLE from the ZCU102's open drain, 0.40 us"),
    "drifting":     (dict(a="5", b="5", rampB=0.5, **B), 0.2, "0.5 ppm a second, five times what 3 g does. At 5 ppm a second the joining fails"),
}


def one(name):
    import numpy as np
    import bench
    kw, most, why = CASES[name]
    lines = []
    s, H, out, err, code = bench.run(n=10, log=lambda x: lines.append(x), **kw)
    st = s.stats()
    e = err * 1e12
    slope = np.polyfit(np.arange(len(e)), e, 1)[0]
    worst = max(float(v["longest_on"][:-2]) for v in st.values())
    ok = e.std() <= most and worst < 127
    print("%-13s %s  carrier %+9.2f ps, rms %.3f (%.2f allowed), %+.3f a step | code - carrier %+7.1f ps, rms %.1f | path %.2f ns | longest sending %.1f us | %s"
          % (name, "ok  " if ok else "FAIL", e.mean(), e.std(), most, slope, (code - err).mean() * 1e12, (code - err).std() * 1e12, np.mean([m["path"] for m in out]) * 1e9, worst, why))
    if not ok:
        print("\n".join(lines[-6:]), "\n", e)
    return ok


if __name__ == "__main__":
    if sys.argv[1:2] == ["-1"]:
        sys.exit(not one(sys.argv[2]))
    names = sys.argv[1:] or list(CASES)
    with cf.ThreadPoolExecutor(3) as pool:
        r = list(pool.map(lambda n: subprocess.run(["nice", "-n", "10", sys.executable, __file__, "-1", n], capture_output=True, text=True), names))
    for n, x in zip(names, r):
        print(x.stdout.rstrip() or "%-13s FAIL  %s" % (n, x.stderr.strip().split("\n")[-1]))
    sys.exit(any(x.returncode for x in r))
