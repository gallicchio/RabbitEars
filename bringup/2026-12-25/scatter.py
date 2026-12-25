"""scatter.py FILE.csv ... - what the runs of `rabbitears.py cable` say, in stretches of 30 measurements: a - b about a parabola, and the flight time."""
import csv, sys
import numpy as np
for n in sys.argv[1:]:
    r = list(csv.DictReader(open(n)))
    g = lambda c: np.array([float(x[c]) for x in r])                   # noqa: E731
    t, d, p = g("t_s") - float(r[0]["t_s"]), g("a_minus_b_s"), g("path_s") * 1e9
    o = [(d[i:i + 30] - np.polyval(np.polyfit(t[i:i + 30] - t[i], d[i:i + 30], 2), t[i:i + 30] - t[i])).std() * 1e12 for i in range(0, len(t) - 29, 30)]
    print("%-22s %3d in %5.1f s, %4.1f ms apart | a - b about a parabola, ps rms: %s | flight time %.3f ns, scatter %.3f | code - carrier %+.0f ps"
          % (n.split("/")[-1], len(t), t[-1], 1e3 * np.median(np.diff(t)), " ".join("%.0f" % x for x in o), p.mean(), p.std(), 1e12 * (g("code_s") - d).mean()))
