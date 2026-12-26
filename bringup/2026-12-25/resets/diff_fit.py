"""diff_fit.py FILE.csv - does the clocks' difference jump by the receivers' places? The measured rate, integrated over the pauses, foretells it; what is left is fitted to (b_bits - a_bits) / 2."""
import csv, sys
import numpy as np
r = list(csv.DictReader(open(sys.argv[1])))
g = lambda c: np.array([float(x[c]) for x in r])                       # noqa: E731
run, t, d, f, bit = g("run").astype(int), g("t_s"), g("a_minus_b_s"), g("rate"), float(sys.argv[2]) if len(sys.argv) > 2 else 0.2e-9
ks = sorted(set(run))
L = np.array([[g(c)[run == k][0] for c in ("a_bits", "b_bits")] for k in ks])
# the difference with the rate's integral taken off; the rate runs straight across a pause
x = d - d[0] - np.concatenate([[0], np.cumsum((f[1:] + f[:-1]) / 2 * np.diff(t))])
jump = np.array([x[run == b][0] - x[run == a][-1] for a, b in zip(ks, ks[1:])]) * 1e9
gap = np.array([t[run == b][0] - t[run == a][-1] for a, b in zip(ks, ks[1:])])
want = np.diff((L[:, 1] - L[:, 0]) / 2) * bit * 1e9
ok = np.abs(gap - np.median(gap)) < 1
c, res = np.polyfit(want[ok], jump[ok], 1), None
res = jump[ok] - np.polyval(c, want[ok])
print("%d jumps, pauses of %.1f s: jump = %+.3f x (b - a)/2 %+.3f ns; left over %.3f ns rms, without the places %.3f; correlation %+.3f" % (ok.sum(), np.median(gap), c[0], c[1], res.std(), jump[ok].std(), np.corrcoef(want[ok], jump[ok])[0, 1]))
print("\n".join("  %+7.2f ns expected of the places, %+7.2f seen" % x for x in list(zip(want, jump))[:12]))
