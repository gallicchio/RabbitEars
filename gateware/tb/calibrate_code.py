"""calibrate_code.py HOST_A HOST_B [cable] - rabbit.py's SLOPE: how far the code is off its place for a given (early - late) / (early + late). In the simulator host
B's correlators are put off their middle on purpose, by -3 to 3 words, while the carrier says how the true place moves. About a minute."""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "sw"))
import bench                                                           # noqa: E402
import rabbit                                                          # noqa: E402

quiet = lambda *a: None                                                # noqa: E731
cable = dict(cable=1, distance=2, delay=30e-9) if "cable" in sys.argv else dict(prx=-60, distance=50)
s, (A, B) = bench.start(a=sys.argv[1], b=sys.argv[2], ppmB=20, offB=3.21e-6, modA1=0, modB1=0, log=quiet, **cable)
a, b = A.lane[0], B.lane[0]
rabbit.join(a, b, log=quiet)
b.slope = 0.0


def look(frames):
    b.records()
    b.run_for(frames)
    r = b.records()
    r = r[r["words"] == b.piece]
    r = r[np.abs(r["P"]) > 0.5 * np.abs(r["P"]).max()]
    t, ph, c, amp = rabbit.phases(b, r)
    e, l = np.abs(r["E"]), np.abs(r["L"])
    return r["count"] + (r["words"] - 1) / 2, c * B.fw, (e - l) / (e + l)


drift = b.f / B.fc
n0, c0, d0 = look(2)
base, at = np.mean(c0 - drift * n0), 0.0
X, Y = [], []
for off in range(-3, 4):
    b.place(base + off, at)
    b.run_for(0.2)
    n, c, d = look(1)
    x = (c - drift * n - base + B.N / 2) % B.N - B.N / 2
    X += list(x / B.wpc)
    Y += list(d)
X, Y = np.array(X), np.array(Y)
near = np.abs(Y) < 0.3
k = np.polyfit(Y[near], X[near], 1)
k3 = np.linalg.lstsq(np.c_[Y, Y ** 3, np.ones(len(Y))], X, rcond=None)[0]
print("%s <- %s: place - peak = %+.4f x d %+.4f chips for |d| < 0.3, rest %.4f rms; over all %d: %+.4f d %+.4f d^3, rest %.4f"
      % (sys.argv[2], sys.argv[1], k[0], k[1], (X[near] - np.polyval(k, Y[near])).std(), len(X), k3[0], k3[1], (X - np.c_[Y, Y ** 3, np.ones(len(Y))] @ k3).std()))
for q in range(0, len(X), 9):
    print("  %+.3f %+.3f" % (X[q], Y[q]), end="")
print()
