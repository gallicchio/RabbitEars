# run from the project folder: starts.py N X Y: N starts with the receivers' place asked anew each time (the loopback is switched on and off), N with the first answer kept, taking turns
import os; os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import sys, time; sys.path.insert(0, "gateware/sw")
import numpy as np, rabbit, rabbitears as R
n = int(sys.argv[1]); b = R.Boards(sys.argv[2:4], {}, "cable"); x, y = b.lanes; ask = rabbit.Lane.lateness; got = {True: [], False: []}
for ln in b.lanes: ln.slots("-"); rabbit.allow(ln); ask(ln)
for k in range(2 * n):
    anew = (k // 2) % 2 == 0                                           # two by two
    rabbit.Lane.lateness = ask if anew else (lambda self: self.late)
    for again in range(5):
        try:
            for ln in b.lanes: ln.slots("-"); rabbit.allow(ln)
            rabbit.join(x, y, log=lambda *z: None); o = rabbit.follow(x, y, 200, rabbit.mark(x, y)); break
        except rabbit.Fault as e: print("again:", e)
    p = np.array([q["path"] for q in o]) * 1e12; got[anew].append(np.mean(p)); print("%s %.2f +- %.2f   late %+d %+d   level %.0f %.0f" % ("asked" if anew else "kept ", p.mean(), p.std() / len(p) ** .5, round(x.late * x.h.rate), round(y.late * y.h.rate), np.median([q["level_a"] for q in o]), np.median([q["level_b"] for q in o])), flush=True)
for ln in b.lanes: ln.set_ctrl(off=rabbit.SEND | rabbit.RUN)
b.close()
for k in got: print("asked anew" if k else "kept", "mean %.2f sd %.2f ps; steps from the one before: %s" % (np.mean(got[k]), np.std(got[k], ddof=1), np.round(np.diff(got[k]), 1)))
