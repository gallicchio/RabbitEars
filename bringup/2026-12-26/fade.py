# run from the project folder: fade.py SECONDS X Y: one link over a cable; now and then both senders fall silent for a while, as in a fade. Does the link outlive it, how soon does it measure again, and does the flight time stay?
import os; os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import sys, time; sys.path.insert(0, "gateware/sw")
import numpy as np, rabbit, rabbitears as R
QUIET = rabbit.HOLD | 1 << 5                                             # the quiet pattern whatever the slots say
rng, end, got, plan = np.random.default_rng(1), time.time() + float(sys.argv[1]), {}, []
b = R.Boards(sys.argv[2:4], {}, "cable"); x, y = b.lanes; old = rabbit.gather
def gather(*z):
    while plan and time.monotonic() >= plan[0][0]:
        for ln in b.lanes: ln.set_ctrl(**plan[0][1])
        plan.pop(0)
    return old(*z)
rabbit.gather = gather
def start():
    for ln in b.lanes: ln.slots("-"); rabbit.allow(ln)
    rabbit.join(x, y, log=lambda *z: None); return rabbit.mark(x, y)
pair = start()
while time.time() < end:
    s = float(rng.choice([0.1, 0.3, 0.5, 1.0, 1.5])); g = got.setdefault(s, dict(n=0, lost=0, gap=[], moved=[])); g["n"] += 1
    try:
        o = rabbit.follow(x, y, 20, pair); pair = o[-1]["ta"], o[-1]["t"]; now = time.monotonic(); plan[:] = [(now + 0.05, dict(on=QUIET)), (now + 0.05 + s, dict(off=QUIET))]
        p = rabbit.follow(x, y, 30, pair); pair = p[-1]["ta"], p[-1]["t"]; t = np.array([m["t"] for m in p]); k = int(np.argmax(np.diff(t))); g["gap"].append(np.diff(t)[k] - s)
        g["moved"].append((np.mean([m["path"] for m in p[k + 1:]]) - np.mean([m["path"] for m in o])) * 1e12)
        if plan: print("the fade was not over", plan)
    except (rabbit.Fault, ValueError, np.linalg.LinAlgError) as e:
        g["lost"] += 1; print("%.1f s: %s" % (s, e)); plan.clear()
        for ln in b.lanes: ln.set_ctrl(off=QUIET)
        while True:
            try: pair = start(); break
            except rabbit.Fault as e2: print("again:", e2)
for ln in b.lanes: ln.set_ctrl(off=rabbit.SEND | rabbit.RUN | QUIET)
b.close()
for s, g in sorted(got.items()): print("silent for %.1f s: %d of %d lost; measuring again after %.0f ms (at most %.0f); flight time moved by %.1f ps rms" % (s, g["lost"], g["n"], np.median(g["gap"]) * 1e3, max(g["gap"], default=np.nan) * 1e3, np.sqrt(np.mean(np.square(g["moved"])))))
