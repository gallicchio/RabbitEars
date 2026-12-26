# free.py OUT.pkl SECONDS X Y : one link; now and then for 0.6 s this PC only listens and corrects nothing. Every record of it is kept: where does the code go?
import os; os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import sys, time, pickle; sys.path.insert(0, "gateware/sw")
import numpy as np, rabbit, rabbitears as R
name, secs, X, Y = sys.argv[1], float(sys.argv[2]), sys.argv[3], sys.argv[4]
out, b, end, lost = [], None, time.time() + secs, 0
def start():
    for ln in b.lanes: ln.slots("-"); rabbit.allow(ln)
    rabbit.join(*b.lanes, log=lambda *z: None); return rabbit.mark(*b.lanes)
b = R.Boards([X, Y], {}, "cable"); x, y = b.lanes; pair = start()
while time.time() < end:
    try:
        o = rabbit.follow(x, y, 8, pair); pair = o[-1]["ta"], o[-1]["t"]
        d = {}
        for t, ln in (("x", x), ("y", y)):
            ln.nudge = 0.0; ln.tune(ln.f); ln.records(4096)
            d[t] = dict(f=ln.f, fc=ln.h.fc, fw=ln.h.fw, wpc=ln.h.wpc, N=ln.h.N, slope=ln.slope, full=ln.full, piece=ln.piece, r=[])
        t0 = time.time()
        while time.time() < t0 + 0.6:
            for t, ln in (("x", x), ("y", y)): d[t]["r"].append(ln.records(4096))
        out.append(d); pair = start()
    except (rabbit.Fault, ValueError, np.linalg.LinAlgError) as e:
        lost += 1; print("lost", e); pair = start()
for ln in b.lanes: ln.set_ctrl(off=rabbit.SEND | rabbit.RUN)
b.close(); pickle.dump(out, open(name, "wb")); print(len(out), "free runs,", lost, "losses")
