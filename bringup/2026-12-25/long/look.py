# look.py RUN.csv - what a run of longrun.py shows: how far the flight time wanders, over which times, and whether the temperatures explain it
import sys, numpy as np
d = np.genfromtxt(sys.argv[1], delimiter=",", names=True); t = d["unix_s"] - d["unix_s"][0]; p = d["path_ps"]
print("%d lines over %.2f h, %d measurements; starts %d" % (len(t), t[-1] / 3600, d["n"].sum(), d["start"].max()))
print("flight %.1f ps, from %.1f to %.1f, sd %.2f; one line's own error about %.2f ps" % (p.mean(), p.min(), p.max(), p.std(), np.median(d["path_sd_ps"] / np.sqrt(d["n"])) * 1.25))
for m in (1, 3, 6, 12, 30, 60, 180, 360):                                     # Allan's way: means of m lines, neighbours compared
    n = len(p) // m
    if n >= 4: q = p[:n * m].reshape(n, m).mean(1); print("   means of %5.0f s wander by %.2f ps from one to the next" % (m * np.median(np.diff(t)), np.sqrt(np.mean(np.diff(q) ** 2) / 2)))
A = np.c_[np.ones(len(t)), d["temp_x_C"] - d["temp_x_C"].mean(), d["temp_y_C"] - d["temp_y_C"].mean()]; ok = np.isfinite(A).all(1)
k, *_ = np.linalg.lstsq(A[ok], p[ok], rcond=None); r = p[ok] - A[ok] @ k; e = np.sqrt(np.diag(np.linalg.inv(A[ok].T @ A[ok])) * r.var(ddof=3))
print("temperatures %.1f ... %.1f C and %.1f ... %.1f C; flight against them %+.2f +- %.2f and %+.2f +- %.2f ps/K (errors as if each line were independent), sd left %.2f ps" % (*np.nanpercentile(d["temp_x_C"], (0, 100)), *np.nanpercentile(d["temp_y_C"], (0, 100)), k[1], e[1], k[2], e[2], r.std()))
print("clock rate %.3f ... %.3f ppm; longest time a lane was left alone %.0f and %.0f ms; above 200 ms in %d lines" % (d["rate_ppm"].min(), d["rate_ppm"].max(), d["alone_x_ms"].max(), d["alone_y_ms"].max(), (np.maximum(d["alone_x_ms"], d["alone_y_ms"]) > 200).sum()))
