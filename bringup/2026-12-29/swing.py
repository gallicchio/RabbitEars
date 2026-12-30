# run from the project folder: swing.py OUT.csv Z1 Z2 A B (the four boards as BOARD:LOGIN@ADDRESS). How small may the signal get that a host hears? A RabbitEars' last limiter may hand its host
# 300 mV peak to peak instead of 600, and beyond some 250 m less still. Here the four copper cables of the ring stand in for it: both senders of a link are turned down, step by step, and at
# each step the link is joined afresh three times and measured. Swing: the maker's figure for the setting (UG576 table 3-35, UG482 table 3-28), mV peak to peak differential, at the sender. "post" turns
# down every bit of a run but the first, so there the signal is as given only between the edges: the edges keep the first figure. SQUARE=1 in the environment: the receivers' thresholds are set first (rabbit.square).
import os; os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import sys, threading, time; sys.path.insert(0, "gateware/sw")
import numpy as np, rabbit, rabbitears as R
out, Z1, Z2, A, B = sys.argv[1:6]
LINKS = dict(Z1_B=(Z1 + "/0", B + "/0"), Z1_Z2=(Z1 + "/1", Z2 + "/1"), Z2_A=(Z2 + "/0", A + "/0"), A_B=(A + "/1", B + "/1"))
GTH = {20: 765, 8: 396, 4: 265, 2: 199, 0: 134}; GTP = {8: 743, 4: 499, 2: 377, 1: 316, 0: 253}
DB = {0: 0, 12: 3.10, 20: 6.02, 31: 12.96}
PLAN = [(20, 8, 0), (8, 4, 0), (4, 2, 0), (2, 1, 0), (0, 0, 0), (0, 0, 12), (0, 0, 20), (0, 0, 31), (20, 8, 0)]                       # swing of a ZCU102, of a Brain-1, post
rows, lock, STARTS = [], threading.Lock(), int(os.environ.get("STARTS", 3))
def turn(ln, z, b, post):
    five = ln.h.rate == 5e9; g = ln.rd(rabbit.GT) & ~0x7FFF; k = z if five else b
    ln.wr(rabbit.GT, g | post << 5 | k); return (GTH if five else GTP)[k] * 10 ** (-DB[post] / 20)
def link(name, specs):
    b = R.Boards(specs, {}, "cable"); x, y = b.lanes
    try:
        for step, (z, g, post) in enumerate(PLAN):
            for ln in (x, y): ln.slots("-"); mv = [turn(q, z, g, post) for q in (x, y)]
            for start in range(STARTS):
                row = dict(link=name, step=step, post_dB=DB[post], x_mV=mv[0], y_mV=mv[1], start=start, failed=0, n=0)
                while row["failed"] < 4:
                    try:
                        for ln in (x, y): ln.slots("-"); rabbit.allow(ln)
                        rabbit.join(x, y, log=lambda *q: None); pair = rabbit.mark(x, y); o = rabbit.follow(x, y, 40, pair)
                        r = [ln.records(256, again=True) for ln in (x, y)]; r = [q[q["words"] == ln.piece] for q, ln in zip(r, (x, y))]; r = [q[np.abs(q["P"]) > 0.35 * np.abs(q["P"]).max()] for q in r]
                        row.update(n=len(o), path_ps=np.median([m["path"] for m in o]) * 1e12, path_sd=np.std([m["path"] for m in o]) * 1e12,
                                   noise_x=np.median([m["noise_a"] for m in o]) * 1e12, noise_y=np.median([m["noise_b"] for m in o]) * 1e12,
                                   heard_x=np.median(np.abs(r[0]["P"]) / r[0]["words"]) / x.h.W, heard_y=np.median(np.abs(r[1]["P"]) / r[1]["words"]) / y.h.W,          # the correlators' sum a bit
                                   ones_x=np.mean(r[0]["ones"] / r[0]["words"]) / x.h.W, ones_y=np.mean(r[1]["ones"] / r[1]["words"]) / y.h.W); break
                    except (rabbit.Fault, ValueError, np.linalg.LinAlgError, IndexError) as e:
                        row["failed"] += 1; row["why"] = str(e).replace(",", ";")
                with lock: rows.append(row)
    finally:
        for ln in (x, y): turn(ln, 20, 8, 0); ln.set_ctrl(off=rabbit.SEND | rabbit.RUN)
        b.close()
if os.environ.get("SQUARE") == "1":
    b = R.Boards([s for l in LINKS.values() for s in l], {}, "cable")
    try: print({ln.name.split(':')[0] + '/%d' % ln.n: '' for ln in b.lanes} and [np.round(v * 100, 2).tolist() for v in rabbit.square(b.lanes).values()])
    finally: b.close()
T = [threading.Thread(target=link, args=q) for q in LINKS.items()]; t0 = time.time()
for t in T: t.start(); time.sleep(1)
for t in T: t.join()
K = "link step post_dB x_mV y_mV start failed n path_ps path_sd noise_x noise_y heard_x heard_y ones_x ones_y why".split()
rows.sort(key=lambda r: (r["link"], r["step"], r["start"]))
with open(out, "w") as f:
    f.write(",".join(K) + "\n")
    for r in rows: f.write(",".join(("%.4g" % r[k] if isinstance(r.get(k), float) and k != "path_ps" else "%.2f" % r[k] if k == "path_ps" and k in r else str(r.get(k, ""))) for k in K) + "\n")
print("%d of %d starts, %.0f s" % (sum(r["n"] > 0 for r in rows), 4 * STARTS * len(PLAN), time.time() - t0))
