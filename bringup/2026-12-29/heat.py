# run from the project folder, beside closure.py: heat.py OUT.csv HOURS BOARD:LOGIN@ADDRESS=MINUTES ... Warms the boards' chips by keeping their processors busy, each on and off with a period of its own, so that a fit can
# tell apart what each board's warmth does to the ring's sum; and writes the chips' temperatures every 10 s. The busy loops give way to everything else (nice 19) and end by themselves.
import os, subprocess, sys, threading, time; sys.path.insert(0, "gateware/sw")
import rabbitears as R
out, hours, B = sys.argv[1], float(sys.argv[2]), [a.rsplit("=", 1) for a in sys.argv[3:]]; warm, state, t0 = {}, {}, time.time(); end = t0 + hours * 3600; procs = []
def ssh(who, cmd, **kw): p = subprocess.Popen(R.SSH + [who, cmd], **kw); procs.append(p); return p
for b, m in B:
    kind, _, who = b.partition(":"); d = "/sys/bus/iio/devices/iio:device0/in_temp" + ("0" if kind == "brain1" else "7")
    p = ssh(who, "while :; do echo $(cat %s_raw %s_offset %s_scale); sleep 10; done" % (d, d, d), stdout=subprocess.PIPE, text=True)
    def read(p=p, b=b):
        for l in p.stdout:
            try: a, o, c = map(float, l.split()); warm[b] = (a + o) * c / 1000
            except ValueError: pass
    threading.Thread(target=read, daemon=True).start()
with open(out, "w") as f:
    f.write("unix_s," + ",".join("busy_%d,temp_%d" % (i, i) for i in range(len(B))) + "\n")
    try:
        while time.time() < end:
            t = time.time()
            for b, m in B:
                half = float(m) * 30; now = int((t - t0) // half) % 2; k = int((t - t0) // half)
                if state.get(b, (0, -1))[1] != k:
                    state[b] = (now, k); kind, _, who = b.partition(":"); left = max(1, int(min(end, t0 + (k + 1) * half) - t) - 1)
                    if now: ssh(who, "renice -n 19 -p $$ > /dev/null 2>&1; e=$(($(date +%%s) + %d)); for k in %s; do sh -c 'while [ $(date +%%s) -lt '$e' ]; do i=0; while [ $i -lt 100000 ]; do i=$((i+1)); done; done' & done; wait" % (left, " ".join("1234"[:1 if kind == "brain1" else 4])))      # the ZCU102s' Linux has neither timeout(1) nor nice(1), but renice
            f.write("%.1f," % t + ",".join("%d,%.2f" % (state[b][0], warm.get(b, float("nan"))) for b, _ in B) + "\n"); f.flush(); time.sleep(10)
    finally:
        for p in procs: p.terminate()
