# run from the project folder: chosen.py TIMES X Y (two lanes joined by a cable): does rabbit.square(), which resets the receivers until half of what they read are ones, leave them good at small swings?
import os; os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import sys, time; sys.path.insert(0, "gateware/sw")
import numpy as np, rabbit, rabbitears as R
n = int(sys.argv[1]); b = R.Boards(sys.argv[2:4], {}, "cable"); L = b.lanes; hosts = list(b.host.values()); old = [ln.rd(rabbit.GT) for ln in L]; SET = [(8, 0), (4, 0), (2, 0), (1, 0), (0, 0), (0, 12), (0, 20)]; got = []; took = []; said = []
def spoil():
    for h in hosts: h.wr(8, 2)
    time.sleep(0.002)
    for h in hosts: h.wr(8, 0)
    time.sleep(0.05)
try:
    for _ in range(n):
        spoil(); t = time.time(); rabbit.square(L, said.append); took.append(time.time() - t); r = []
        for ln in L:
            ln.wr(rabbit.MEM, 1 << 16); [ln.wr(rabbit.MEMDATA, 0x3FF) for _ in range(2)]; ln.wr(rabbit.CTRL, rabbit.PLAY | rabbit.HOLD_LO)
        for sw, post in SET:
            for ln, v in zip(L, old): ln.wr(rabbit.GT, v & ~0x7FFF | post << 5 | (2 * sw if ln.h.rate == 5e9 else sw))
            time.sleep(0.02); [h.rd(0) for h in hosts]; r.append([ln.rd(rabbit.ONES) / 2 ** 20 / 20 for ln in L])
        for ln, v in zip(L, old): ln.wr(rabbit.GT, v)
        got.append(r)
finally:
    for ln, v in zip(L, old):
        ln.wr(rabbit.GT, v); ln.wr(rabbit.CTRL, 0); ln.wr(rabbit.MEM, 1 << 16)
        for w in ln.h._mem("lo.mem"): ln.wr(rabbit.MEMDATA, int(w, 16))
    b.close()
g = np.array(got); print("%.1f s in the mean, at most %.1f; resets a time: %s" % (np.mean(took), max(took), " ".join(s.split("after ")[1].split()[0] for s in said)))
for j, ln in enumerate(L): print(ln.name.split(":")[0], "XY"[j], "reads 48 to 52 %% ones, of %d, at %s:" % (n, SET), (abs(g[:, :, j] - 0.5) < 0.02).sum(0))
