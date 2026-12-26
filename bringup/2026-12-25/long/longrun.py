# run from the project folder: longrun.py OUT.csv HOURS X Y (two lanes, as zcu102:LOGIN@ADDRESS/0 brain1:LOGIN@ADDRESS/0). One link over a cable, for hours.
# A line every 10 s: the flight time (median and scatter), the clocks' rate, the noise, both chips' temperatures, and the longest time for which this PC left a lane without a look since the line before.
# A link that is lost is joined again; OUT.txt says when, why, and how long each lane had been left alone: is it the PC that loses them?
import os; os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import signal, subprocess, sys, threading, time; sys.path.insert(0, "gateware/sw")
import numpy as np, rabbit, rabbitears as R
name, hours, X, Y = sys.argv[1], float(sys.argv[2]), sys.argv[3], sys.argv[4]
signal.signal(signal.SIGTERM, lambda *_: sys.exit("ended by a signal"))
last, gap, worst, old = {}, {}, {}, rabbit.Lane.track
def track(self, r=None):
    n = time.monotonic(); gap[self.name] = n - last.get(self.name, n); worst[self.name] = max(worst.get(self.name, 0), gap[self.name]); last[self.name] = n
    return old(self, r)
rabbit.Lane.track = track
warm = {}
def thermometer(spec):
    "one connection for the whole time, a reading every 10 s: a new login each time would keep a Brain-1's only processor busy"
    kind, _, who = spec.split("/")[0].partition(":")
    d = "/sys/bus/iio/devices/iio:device0/in_temp" + ("0" if kind == "brain1" else "7")
    p = subprocess.Popen(R.SSH + [who, "while :; do echo $(cat %s_raw %s_offset %s_scale); sleep 10; done" % (d, d, d)], stdout=subprocess.PIPE, text=True)
    def read():
        for l in p.stdout:
            try: a, b, c = map(float, l.split()); warm[spec] = (a + b) * c / 1000
            except ValueError: pass
    threading.Thread(target=read, daemon=True).start(); return p
T = [thermometer(s) for s in (X, Y)]
f, g = open(name, "w"), open(name.replace(".csv", ".txt"), "w")
f.write("unix_s,n,path_ps,path_sd_ps,rate_ppm,noise_x_ps,noise_y_ps,level_x,level_y,temp_x_C,temp_y_C,alone_x_ms,alone_y_ms,start\n")
def say(s): g.write(time.strftime("%F %T ") + s + "\n"); g.flush(); print(s, flush=True)
end, starts, lost, b = time.time() + hours * 3600, 0, 0, None
try:
    while time.time() < end:
        try:
            if b is None: b = R.Boards([X, Y], {}, "cable")
            x, y = b.lanes
            if any(h.transceivers() for h in b.host.values()): raise rabbit.Fault("a transceiver is not ready")
            for ln in (x, y): ln.slots("-"); rabbit.allow(ln)
            last.clear(); rabbit.join(x, y, log=lambda *z: None); pair = rabbit.mark(x, y); starts += 1; since = time.time()
            say("start %d: receivers at %+d and %+d bits" % (starts, round(x.late * x.h.rate), round(y.late * y.h.rate)))
            m, t0, worst_ = [], time.time(), worst.clear()
            while time.time() < end:
                o = rabbit.follow(x, y, 10, pair); pair = o[-1]["ta"], o[-1]["t"]; m += o
                if time.time() - t0 >= 10:
                    c = lambda k, s=1e12: np.median([q[k] for q in m]) * s
                    f.write("%.1f,%d,%.2f,%.2f,%.5f,%.2f,%.2f,%.0f,%.0f,%.2f,%.2f,%.0f,%.0f,%d\n" % (time.time(), len(m), c("path"), np.std([q["path"] for q in m]) * 1e12, c("rate", 1e6), c("noise_a"), c("noise_b"), c("level_a", 1), c("level_b", 1),
                            warm.get(X, np.nan), warm.get(Y, np.nan), worst.get(x.name, 0) * 1e3, worst.get(y.name, 0) * 1e3, starts)); f.flush()
                    m, t0 = [], time.time(); worst.clear()
        except (rabbit.Fault, OSError, ValueError, np.linalg.LinAlgError) as e:
            lost += 1
            say("LOST %d (%s): %s. Just before it the lanes had been alone for %s ms, at worst in the last 10 s %s" % (lost, type(e).__name__, e, " / ".join("%.0f" % (v * 1e3) for v in gap.values()), " / ".join("%.0f" % (v * 1e3) for v in worst.values())))
            if isinstance(e, OSError) or "gone" in str(e) or "did not start" in str(e):
                try: b and b.close()
                except Exception: pass
                b = None
            time.sleep(2 if lost < 50 else 30)
finally:
    if b:
        for ln in b.lanes:
            try: ln.set_ctrl(off=rabbit.SEND | rabbit.RUN)
            except Exception: pass
        try: b.close()
        except Exception: pass
    for p in T: p.terminate()
    say("end: %d starts, %d losses" % (starts, lost))
