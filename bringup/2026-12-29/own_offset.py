# run from the project folder: own_offset.py OUT.csv RESETS X Y (two lanes joined by a cable). After each reset of the receivers: ones counted at small swings, over the cable from the other lane and then in the
# transceiver's own loopback from its own sender. Does a lane see its own threshold's offset without help, and how many resets leave it good?
import os; os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import sys, time; sys.path.insert(0, "gateware/sw")
import numpy as np, rabbit, rabbitears as R
out, resets = sys.argv[1], int(sys.argv[2]); b = R.Boards(sys.argv[3:5], {}, "cable"); L = b.lanes; hosts = list(b.host.values()); every = [ln for h in hosts for ln in h.lane]
old = {id(ln): ln.rd(rabbit.GT) for ln in every}; NOW = {}
def gt(ln, swing, post, loop): ln.wr(rabbit.GT, loop << 20 | 1 << 17 | 1 << 16 | post << 5 | (2 * swing if ln.h.rate == 5e9 else swing))
def ones(ln): return ln.rd(rabbit.ONES) / 2 ** 20 / 20
SET = [(8, 0), (4, 0), (2, 0), (1, 0), (0, 0), (0, 12), (0, 20), (0, 31)]; rows = []
def both(loop, lanes):
    r = []
    for sw, post in SET:
        for ln in every: gt(ln, sw, post, loop)
        time.sleep(0.02); hosts[0].rd(0); hosts[1].rd(0); r.append([ones(ln) for ln in lanes])
    return np.array(r).T
try:
    for ln in every:
        ln.slots("-"); ln.wr(rabbit.MEM, 1 << 16)
        for w in (0x3FF, 0x3FF): ln.wr(rabbit.MEMDATA, w)
        ln.wr(rabbit.CTRL, rabbit.PLAY | rabbit.HOLD_LO)
    for k in range(resets):
        for ln in every: gt(ln, 8, 0, 0)
        for h in hosts: h.wr(8, 2)
        time.sleep(0.002)
        for h in hosts: h.wr(8, 0)
        time.sleep(0.05)
        c, l = both(0, L), both(2, every); rows.append((c, l))
finally:
    for ln in every:
        ln.wr(rabbit.GT, old[id(ln)]); ln.wr(rabbit.CTRL, 0); ln.wr(rabbit.MEM, 1 << 16)
        for w in ln.h._mem("lo.mem"): ln.wr(rabbit.MEMDATA, int(w, 16))
    b.close()
np.savez(out, cable=np.array([r[0] for r in rows]), loop=np.array([r[1] for r in rows]), settings=np.array(SET))
i = [every.index(ln) for ln in L]
for j, ln in enumerate(L):
    print("lane", ln.name.split(":")[0], "AB"[j], ln.n, "  settings", SET)
    for c, l in rows: print("  cable " + " ".join("%5.1f" % (v * 100) for v in c[j]) + "    loop " + " ".join("%5.1f" % (v * 100) for v in l[i[j]]))
