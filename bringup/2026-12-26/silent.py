# run from the project folder: silent.py SECONDS X Y [old]: one link; now and then this PC says nothing for a while. old: the PC itself follows, as until 2026-12-25; else the boards do
import os; os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import sys, time; sys.path.insert(0, "gateware/sw")
import numpy as np, rabbit, rabbitears as R
secs, X, Y = float(sys.argv[1]), sys.argv[2], sys.argv[3]; rng, end, tally, paths, done = np.random.default_rng(1), time.time() + secs, {}, [], []
if sys.argv[4:] == ["old"]: rabbit.Lane.hand_over = lambda self, aim=False: None
def start():
    for ln in b.lanes: ln.slots("-"); rabbit.allow(ln)
    rabbit.join(*b.lanes, log=lambda *z: None); return rabbit.mark(*b.lanes)
b = R.Boards([X, Y], {}, "cable"); x, y = b.lanes; pair = start()
while time.time() < end:
    p = float(rng.choice([0.1, 0.25, 0.4, 1.0])); t = tally.setdefault(p, [0, 0]); t[1] += 1
    try:
        o = rabbit.follow(x, y, 4, pair); pair = o[-1]["ta"], o[-1]["t"]
        time.sleep(p)
        o = rabbit.follow(x, y, 4, pair); pair = o[-1]["ta"], o[-1]["t"]; paths += [q["path"] * 1e12 for q in o]
    except (rabbit.Fault, ValueError, np.linalg.LinAlgError) as e:
        t[0] += 1; print("lost after %.2f s: %s" % (p, e))
        while True:
            try: pair = start(); break
            except rabbit.Fault as e2: print("again:", e2)
print("corrected by the boards, and looks without a code:", [ln.take_back() for ln in b.lanes])
for ln in b.lanes: ln.set_ctrl(off=rabbit.SEND | rabbit.RUN)
b.close()
for p in sorted(tally): print("silent for %.2f s: %d of %d lost" % (p, *tally[p]))
print("path %.2f ps, sd %.2f" % (np.median(paths), np.std(paths)))
