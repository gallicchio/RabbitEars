# run from the project folder: offset.py OUT.csv RESETS X-Y [X-Y ...] (links: two lanes, BOARD:LOGIN@ADDRESS/LANE, joined by a cable). Where does each receiver's threshold stand? Each sender plays a square wave,
# ten ones and ten zeros, at every swing it has, and the other end counts ones in 2^20 words: half of them if the threshold is in the middle. Nothing is joined. Then the same after the receivers' reset, and
# with the equaliser left free for a while or for good: we hold it (register GT, bit 17), so what it had found at that moment stays.
import os; os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import sys, time; sys.path.insert(0, "gateware/sw")
import numpy as np, rabbit, rabbitears as R
out, resets, L = sys.argv[1], int(sys.argv[2]), [a.split("-", 1) for a in sys.argv[3:]]
b = R.Boards([x for l in L for x in l], {}, "cable"); P = list(zip(b.lanes[::2], b.lanes[1::2])); every = b.lanes; hosts = list(b.host.values())
GTH = [134, 199, 265, 330, 396, 460, 523, 587, 647, 707, 765, 822, 873, 921, 963, 1000]; GTP = [253, 316, 377, 439, 499, 561, 621, 682, 743, 800, 850, 890, 930, 960, 990, 1018]
old = {ln.name: ln.rd(rabbit.GT) for ln in every}
def wait(s): time.sleep(s); [h.rd(0) for h in hosts]
def gt(ln, keep, bits): ln.wr(rabbit.GT, ln.rd(rabbit.GT) & keep | bits)
def swing(k, post=0):
    for ln in every: gt(ln, ~0x7FFF, post << 5 | (2 * k if ln.h.rate == 5e9 else k))
def free(yes):
    for ln in every: gt(ln, ~(1 << 17), 0 if yes else 1 << 17)
def sweep(what, f):
    for k, post in [(k, 0) for k in (15, 10, 8, 6, 4, 3, 2, 1, 0)] + [(0, 12), (0, 20), (0, 26), (0, 31)]:
        swing(k, post); wait(0.03)
        for x, y in P:
            for s, r in ((x, y), (y, x)): f.append((what, r.name.split(":")[0] + ":" + TAG[r.name], TAG[s.name], (GTH if s.h.rate == 5e9 else GTP)[k], post, r.rd(rabbit.ONES) / 2 ** 20 / 20, r.rd(rabbit.EDGES) / 2 ** 20 / 20))
    swing(10 if False else 8); wait(0.02)
def reset():
    for h in hosts: h.wr(8, 2)
    wait(0.002)
    for h in hosts: h.wr(8, 0)
    wait(0.05)
    return [ln.name for h in hosts for ln in h.lane if not ln.guard()["transceiver ready"]]
TAG = {}
for i, l in enumerate(L):
    for n in l: TAG[n] = "%s%s" % (dict(zip(b.host, "ABCDEFG"))[n.split("/")[0]], n[-1])
print(" ".join("%s=%s" % (t, n.split(":")[0]) for n, t in TAG.items())); f = []
try:
    for ln in every:
        ln.slots("-"); ln.wr(rabbit.MEM, 1 << 16)
        for w in (0x3FF, 0x3FF): ln.wr(rabbit.MEMDATA, w)
        ln.wr(rabbit.CTRL, rabbit.PLAY | rabbit.HOLD_LO)
    swing(8); wait(0.05); sweep("as found", f)
    free(True); wait(0.2); free(False); wait(0.02); sweep("free 0.2 s, then held", f)
    free(True); wait(0.05); sweep("free all the time", f); free(False)
    for k in range(resets): bad = reset(); sweep("reset %d%s" % (k + 1, " not ready" if bad else ""), f)
    for k in range(resets): reset(); free(True); wait(0.2); free(False); wait(0.02); sweep("reset, free, held %d" % (k + 1), f)
finally:
    for ln in every:
        ln.wr(rabbit.GT, old[ln.name]); ln.wr(rabbit.CTRL, 0); ln.wr(rabbit.MEM, 1 << 16)
        for w in ln.h._mem("lo.mem"): ln.wr(rabbit.MEMDATA, int(w, 16))
    b.close()
open(out, "w").write("state,receiver,sender,mV,post,ones,edges\n" + "".join("%s,%s,%s,%d,%d,%.5f,%.5f\n" % r for r in f))
for r in dict.fromkeys(q[1] for q in f):
    print(r, "from", next(q[2] for q in f if q[1] == r)); mv = [(q[3], q[4]) for q in f if q[1] == r and q[0] == "as found"]
    print("   %-24s" % "mV, post" + " ".join("%5d%s" % (m, "abcd"[[12, 20, 26, 31].index(p)] if p else " ") for m, p in mv))
    for w in dict.fromkeys(q[0] for q in f): print("   %-24s" % w + " ".join("%5.1f " % (q[5] * 100) for q in f if q[0] == w and q[1] == r))
