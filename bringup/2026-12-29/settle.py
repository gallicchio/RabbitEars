# run from the project folder: settle.py TIMES SECONDS X Y (two lanes joined by a cable): what a receiver's threshold does in the first seconds after rabbit.square(). Ones at 253 mV (the other end's smallest swing), each half second.
import os; os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import sys, time; sys.path.insert(0, "gateware/sw")
import numpy as np, rabbit, rabbitears as R
n, secs = int(sys.argv[1]), float(sys.argv[2]); b = R.Boards(sys.argv[3:5], {}, "cable"); L = b.lanes; hosts = list(b.host.values()); old = [ln.rd(rabbit.GT) for ln in L]
try:
    for k in range(n):
        for h in hosts: h.wr(8, 2); time.sleep(0.002); h.wr(8, 0)
        time.sleep(0.05); said = []; rabbit.square(L, said.append); t0 = time.time(); g = []
        for ln, v in zip(L, old): ln.wr(rabbit.GT, v & ~0x7FFF); ln.squared = True; ln.hold([0x3FF, 0x3FF])
        while time.time() < t0 + secs: time.sleep(0.03 if time.time() < t0 + 1 else 0.5); g.append((time.time() - t0, *[ln.rd(rabbit.ONES) / 2 ** 20 / 20 * 100 for ln in L]))
        g = np.array(g); at = [0, 1, 2, 4, 8, 12, 16, 20, 30, 40, 60]; i = [int(np.argmin(abs(g[:, 0] - a))) for a in at if a <= secs]
        print("start %d, s after: %s" % (k + 1, " ".join("%5.0f" % g[j, 0] for j in i)))
        for q, x in ((1, "X"), (2, "Y")): print("          lane %s:  %s   largest step %.2f at %.1f s" % (x, " ".join("%5.1f" % g[j, q] for j in i), abs(np.diff(g[:, q])).max(), g[1 + int(np.argmax(abs(np.diff(g[:, q])))), 0]))
finally:
    for ln, v in zip(L, old): ln.squared = False; ln.wr(rabbit.GT, v); ln.release()
    b.close()
