# run from the project folder: neighbours.py OUT.csv TURNS ZCU102 OTHER (as zcu102:LOGIN@ADDRESS and brain1:LOGIN@ADDRESS). One link, SFP0 to the other board's lane 0, stays up while the two lower cages
# of the same ZCU102 send the code all the time, or are silent, by turns. Does the neighbours' work move the flight time, or add noise?
import sys, csv; sys.path.insert(0, "gateware/sw")
import numpy as np, rabbit, rabbitears as R
name, turns, Z, O = sys.argv[1], int(sys.argv[2]), sys.argv[3], sys.argv[4]
b, low = R.Boards([Z + "/0", O + "/0"], {}, "cable"), R.Boards([Z.replace("zcu102:", "zcu102lower:")], {}, "bits")
x, y = b.lanes; near = low.lanes[0].h.lane
w = csv.writer(open(name, "w")); w.writerow("turn,neighbours,path_ps,path_sd_ps,noise_a_ps,noise_b_ps,level_a,level_b".split(",")); rows = []
try:
    for ln in (x, y): ln.slots("-"); rabbit.allow(ln)
    for ln in near: ln.slots("T")
    rabbit.join(x, y, log=lambda *z: None); pair = rabbit.mark(x, y)
    for k in range(2 * turns):
        on = (k + k // 2) % 2                                                        # off on on off off on on ...: a slow drift falls out
        for ln in near:
            if on: rabbit.allow(ln); ln.set_ctrl(rabbit.PLAY | rabbit.RUN | rabbit.SEND)
            else: ln.set_ctrl(off=rabbit.SEND | rabbit.RUN)
            y.track(); x.track()
        m = rabbit.follow(x, y, 40, pair); pair = m[-1]["ta"], m[-1]["t"]
        for ln in near:                                                              # a sending lane still pauses between two slots, 2 % of the time: so nine looks, not one
            g = [ln.guard() for _ in range(9)]
            if (sum(not v["TX_DISABLE high"] for v in g) > 4) != bool(on) or (on and any(v["tripped"] for v in g)): raise SystemExit("turn %d: neighbour %d is not as ordered: %s" % (k, ln.n, g[0]))
        p = np.array([q["path"] for q in m]) * 1e12
        rows.append((k, on, np.median(p), p.std(), *(1e12 * np.median([q[c] for q in m]) for c in ("noise_a", "noise_b")), *(np.median([q[c] for q in m]) for c in ("level_a", "level_b")))); w.writerow(["%.2f" % v if i > 1 else v for i, v in enumerate(rows[-1])])
finally:
    for ln in list(near) + [x, y]:
        try: ln.set_ctrl(off=rabbit.SEND | rabbit.RUN)
        except Exception: pass
    b.close(); low.close()
r = np.array(rows); s, q = r[r[:, 1] == 1], r[r[:, 1] == 0]
print("%d turns each. neighbours silent / sending: flight %.2f / %.2f ps, so %+.2f +- %.2f ps; scatter of one %.1f / %.1f ps; noise of the phases, ZCU102 %.2f / %.2f, other board %.2f / %.2f ps; level %.0f / %.0f and %.0f / %.0f"
      % (turns, q[:, 2].mean(), s[:, 2].mean(), s[:, 2].mean() - q[:, 2].mean(), np.hypot(s[:, 2].std(ddof=1), q[:, 2].std(ddof=1)) / turns**.5, q[:, 3].mean(), s[:, 3].mean(), q[:, 4].mean(), s[:, 4].mean(), q[:, 5].mean(), s[:, 5].mean(), q[:, 6].mean(), s[:, 6].mean(), q[:, 7].mean(), s[:, 7].mean()))
