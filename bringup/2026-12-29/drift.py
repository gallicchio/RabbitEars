# run from the project folder: drift.py OUT.csv HOURS X Y (two Brain-1 lanes joined by a cable). Do the receivers' thresholds stay where rabbit.square() left them? Every 30 s each lane plays ten ones and ten zeros at
# five swings and the other counts ones; no reset in between. Every other hour both processors are kept busy, to warm the chips. STOP: make a file OUT.csv.stop
import os; os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import subprocess, sys, threading, time; sys.path.insert(0, "gateware/sw")
import rabbit, rabbitears as R
out, hours, specs = sys.argv[1], float(sys.argv[2]), sys.argv[3:5]; b = R.Boards(specs, {}, "cable"); L = b.lanes; old = [ln.rd(rabbit.GT) for ln in L]; warm = {}
SET = [(8, 743), (4, 499), (2, 377), (1, 316), (0, 253)]; D = "/sys/bus/iio/devices/iio:device0/in_temp0"
def thermometer(s):
    p = subprocess.Popen(R.SSH + [s.split("/")[0].partition(":")[2], "while :; do echo $(cat %s_raw %s_offset %s_scale); sleep 10; done" % (D, D, D)], stdout=subprocess.PIPE, text=True)
    def read():
        for l in p.stdout:
            try: a, o, c = map(float, l.split()); warm[s] = (a + o) * c / 1000
            except ValueError: pass
    threading.Thread(target=read, daemon=True).start(); return p
T = [thermometer(s) for s in specs]; load = []; t0 = time.time(); busy = -1; end = t0 + hours * 3600
def play():
    for ln in L: ln.squared = True; ln.hold([0x3FF, 0x3FF])
with open(out, "w") as f:
    f.write("unix_s,busy,temp_x,temp_y," + ",".join("x_%d" % m for _, m in SET) + "," + ",".join("y_%d" % m for _, m in SET) + "\n")
    try:
        rabbit.square(L); play()
        while time.time() < end and not os.path.exists(out + ".stop"):
            t = time.time(); now = int((t - t0) // 3600) % 2
            if now != busy:
                busy = now
                if busy: load = [subprocess.Popen(R.SSH + [s.split("/")[0].partition(":")[2], "timeout 3590 nice sh -c 'while :; do :; done'"]) for s in specs]
            g = []
            for sw, _ in SET:
                for ln, v in zip(L, old): ln.wr(rabbit.GT, v & ~0x7FFF | sw)
                time.sleep(0.02); [h.rd(0) for h in b.host.values()]; time.sleep(0.009); g.append([ln.rd(rabbit.ONES) / 2 ** 20 / 20 for ln in L])
            f.write("%.1f,%d,%.2f,%.2f," % (t, busy, warm.get(specs[0], float("nan")), warm.get(specs[1], float("nan"))) + ",".join("%.5f" % q[k] for k in (0, 1) for q in g) + "\n"); f.flush()
            while time.time() < t + 30 and not os.path.exists(out + ".stop"): time.sleep(1); [h.rd(0) for h in b.host.values()]
    finally:
        for ln, v in zip(L, old): ln.squared = False; ln.wr(rabbit.GT, v); ln.release()
        b.close(); [p.terminate() for p in T + load]
