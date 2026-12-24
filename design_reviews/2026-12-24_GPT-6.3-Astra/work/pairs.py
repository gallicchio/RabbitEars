"""Symmetric quasi-static checks using the supplied 2D solver, not a connector model."""
import sys
from pathlib import Path
import numpy as np

root = Path(__file__).resolve().parents[1] / "project"
sys.path[:0] = [str(root / "gen"), str(root / "sim/em_lib")]
import stack
import xsec

np.random.seed(17)


def line(name, width, pitch, gap, finger=False):
    s = xsec.Section(stack=stack.xsec(), mask=not finger)
    e = (pitch+width)/2
    for sign, net in [(-1, "S1"), (1, "S2")]:
        center = sign*pitch/2
        s.trace("F.Cu", center-width/2, center+width/2, net)
    if gap:
        s.trace("F.Cu", -e-gap-.6, -e-gap, "GND")
        s.trace("F.Cu", e+gap, e+gap+.6, "GND")
    if finger:
        s.plane("In2.Cu")
        s.trace("In1.Cu", -3, -.8, "GND")
        s.trace("In1.Cu", .8, 3, "GND")
    else:
        s.plane("In1.Cu")
    sol = s.solve(freqs=[1e9, 2.5e9, 5.7875e9], h_cu=.007, n_solve=4)
    for f in (2.5e9, 5.7875e9):
        r = sol.at(f)
        z = 2*r["z0"]
        print("%s: %.3f GHz, Zdiff %.2f ohm, vs 100 Gamma %.3f, %.3f ps/mm, %.4f dB/mm" %
              (name, f/1e9, z, (z-100)/(z+100), r["eeff"]**.5/.299792458, r["a_db_mm"]))


line("J1 .6/.8 gap .2 cut In1", .6, .8, .2, True)
line("pre-cap .3/.8 gap .2", .3, .8, .2)
line("post-cap .2/.75 gap .2", .2, .75, .2)
line("post-cap .2/.75 no side ground", .2, .75, None)
line("neck .2/.5 gap .2", .2, .5, .2)
