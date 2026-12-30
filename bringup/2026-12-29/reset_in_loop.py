# run from the project folder: reset_in_loop.py OUT.npz RESETS X Y (two lanes joined by a cable). As with a module in the cage: a slow signal arrives all the time (Y plays ten ones and ten zeros, 499 mV). X's receiver
# is reset while it listens to that, or to its own sender in the transceiver's loopback, and is then given the cable again. How many resets leave its threshold in the middle? Then the lanes change places.
import os; os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import sys, time; sys.path.insert(0, "gateware/sw")
import numpy as np, rabbit, rabbitears as R
out, resets = sys.argv[1], int(sys.argv[2]); b = R.Boards(sys.argv[3:5], {}, "cable"); L = b.lanes; hosts = list(b.host.values()); old = [ln.rd(rabbit.GT) for ln in L]
KIND = {"the cable, eq. free": (0, 0x55555, 1), "loop 1010, eq. free": (2, 0x55555, 1), "loop 1010, eq. held": (2, 0x55555, 0), "loop ten and ten, free": (2, 0x3FF, 1), "loop silent, free": (2, 0, 1)}
SET = [(8, 0), (4, 0), (2, 0), (0, 0), (0, 20)]; got = {}
def play(ln, w):
    ln.wr(rabbit.MEM, 1 << 16); ln.wr(rabbit.MEMDATA, w); ln.wr(rabbit.MEMDATA, w)
def gt(ln, sw=8, post=0, free=0, loop=0): ln.wr(rabbit.GT, loop << 20 | (0 if free else 1 << 17) | 1 << 16 | post << 5 | (2 * sw if ln.h.rate == 5e9 else sw))
try:
    for ln in L: ln.slots("-"); ln.wr(rabbit.CTRL, rabbit.PLAY | rabbit.HOLD_LO)
    for x, y in (L, L[::-1]):
        if x.h.rate == 5e9: continue
        play(y, 0x3FF)
        for _ in range(resets):
            for k, (loop, w, free) in KIND.items():
                play(x, w); gt(y, 4); gt(x, 8, 0, free, loop); time.sleep(0.005)
                x.h.wr(8, 2); time.sleep(0.002); x.h.wr(8, 0); time.sleep(0.05); gt(x); r = []
                for sw, post in SET: gt(y, sw, post); time.sleep(0.02); y.h.rd(0); r.append(x.rd(rabbit.ONES) / 2 ** 20 / 20)
                got.setdefault((x.name.split("@")[0] + " " + "XY"[L.index(x)] + "/%d" % x.n, k), []).append(r)
finally:
    for ln, v in zip(L, old):
        ln.wr(rabbit.GT, v); ln.wr(rabbit.CTRL, 0); ln.wr(rabbit.MEM, 1 << 16)
        for w in ln.h._mem("lo.mem"): ln.wr(rabbit.MEMDATA, int(w, 16))
    b.close()
np.savez(out, names=["|".join(k) for k in got], ones=np.array(list(got.values())))
print("resets that leave 48 to 52 %% ones, of %d, at the other's (swing, post) %s" % (resets, SET))
for (l, k), v in got.items(): v = np.array(v); print("  %-16s %-24s" % (l, k), " ".join("%3d" % n for n in (abs(v - 0.5) < 0.02).sum(0)), "   at 253 mV:", " ".join("%.0f" % (q * 100) for q in np.sort(v[:, 3])))
