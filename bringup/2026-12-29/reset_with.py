# run from the project folder: reset_with.py OUT.npz RESETS X Y (two lanes joined by a cable). What arrives while a receiver comes out of its reset: does that decide where its threshold ends up?
# Each kind of signal in turn, RESETS times; after each reset the ten ones and ten zeros at five swings, and the ones counted. EQ=1 in the environment: the equaliser free during the reset and 50 ms after.
import os; os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import sys, time; sys.path.insert(0, "gateware/sw")
import numpy as np, rabbit, rabbitears as R
out, resets = sys.argv[1], int(sys.argv[2]); b = R.Boards(sys.argv[3:5], {}, "cable"); L = b.lanes; hosts = list(b.host.values()); EQ = int(os.environ.get("EQ", 0))
old = [ln.rd(rabbit.GT) for ln in L]
KIND = {"ten and ten": (0x3FF, 0x3FF, 8, 0), "ten and ten, small": (0x3FF, 0x3FF, 0, 31), "1010": (0x55555, 0x55555, 8, 0), "silence": (0, 0, 0, 0)}
SET = [(8, 0), (4, 0), (2, 0), (0, 0), (0, 20)]; got = {k: [] for k in KIND}
def play(w0, w1):
    for ln in L:
        ln.wr(rabbit.MEM, 1 << 16); ln.wr(rabbit.MEMDATA, w0); ln.wr(rabbit.MEMDATA, w1)
def gt(sw, post, free=0):
    for ln in L: ln.wr(rabbit.GT, (0 if free else 1 << 17) | 1 << 16 | post << 5 | (2 * sw if ln.h.rate == 5e9 else sw))
try:
    for ln in L: ln.slots("-"); ln.wr(rabbit.CTRL, rabbit.PLAY | rabbit.HOLD_LO)
    for _ in range(resets):
        for k, (w0, w1, sw, post) in KIND.items():
            play(w0, w1); gt(sw, post, EQ); time.sleep(0.01)
            for h in hosts: h.wr(8, 2)
            time.sleep(0.002)
            for h in hosts: h.wr(8, 0)
            time.sleep(0.05); play(0x3FF, 0x3FF); r = []
            for sw, post in SET:
                gt(sw, post); time.sleep(0.02); [h.rd(0) for h in hosts]; r.append([ln.rd(rabbit.ONES) / 2 ** 20 / 20 for ln in L])
            got[k].append(r)
finally:
    for ln, v in zip(L, old):
        ln.wr(rabbit.GT, v); ln.wr(rabbit.CTRL, 0); ln.wr(rabbit.MEM, 1 << 16)
        for w in ln.h._mem("lo.mem"): ln.wr(rabbit.MEMDATA, int(w, 16))
    b.close()
np.savez(out, **{k.replace(" ", "_").replace(",", ""): np.array(v) for k, v in got.items()})
print("resets after which a lane reads 48 to 52 %% ones, of %d, at the settings (swing, post) %s" % (resets, SET))
for j, ln in enumerate(L):
    for k, v in got.items():
        v = np.array(v)[:, :, j]; print("  %s %s/%d  %-20s" % (ln.name.split(":")[0], "XY"[j], ln.n, k), " ".join("%4d" % n for n in (abs(v - 0.5) < 0.02).sum(0)), "   ones at 499 mV:", " ".join("%.0f" % (q * 100) for q in np.sort(v[:, 1])))
