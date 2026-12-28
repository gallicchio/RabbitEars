#!/usr/bin/env python3
"""How warm the board gets without its shell, on the bench and in a cage. An estimate, good to perhaps a third.

    ~/.local/micromamba/envs/em/bin/python sim/heat_bare.py          (a few seconds)

The board as one sheet of 0.5 mm squares: copper carries the heat along it, both faces give it to the air. Currents and places from sim/chain_budget.py and
gen/place.py. Assumed: the outer layers and the two inner ones that are no ground planes are half to 70 % copper; still air and radiation together 14 W/m2K a face,
a fan across the desk 30, a small fan close by 50. In a cage nothing blows: 2.3 mm of air under the board and 5 above it conduct (8 W/m2K on average), and the
20 contacts lead to a host that is as warm as the air (12 K/W, a guess). The jack and what hangs on it are left out: they help."""
import os
import sys

import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as la

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "gen"))
import place as PL                                                      # noqa: E402

D, W, V, K = 0.5, 11.5, 3.3, 390.0
NX, NY = int(PL.LENGTH / D), int(W / D)
SHEET = K * (2 * 0.0152 + 0.7 * 2 * 0.0152 + 0.5 * 2 * 0.035) * 1e-3 + 0.8 * 0.8e-3          # W/K for a square of any size
MA = {"U101": (48, 48), "U102": (13.5, 13.5), "U103": (13.5, 13.5), "U201": (5, 5), "U202": (420, 0), "U301": (0, 13.5), "U302": (0, 13.5), "U304": (2, 90),
      "U401": (0, 53), "U402": (48, 48)}                                # sending, listening
CAGE = 6.25                                                             # K/W, the cage on a host board of 100 x 80 mm in still air (sim/heat.py)


def at(ref):
    x, y = PL.AT[ref][:2]
    return int(x / D), int((y + W / 2) / D)


def solve(h, duty, contacts=None, pad=None):
    """Rise above the air. contacts: K/W; pad: (x0, x1, W/m2K) of a soft pad between the underside and the cage."""
    n = NX * NY
    a, b, total = sp.lil_matrix((n, n)), np.zeros(n), 0.0
    for ref, (t, r) in MA.items():
        p = V * (duty * t + (1 - duty) * r) / 1000 - (duty * 0.1 if ref == "U202" else 0)
        total += p
        i, j = at(ref)
        cells = [(u, v) for u in range(i - 1, i + 2) for v in range(j - 1, j + 2) if 0 <= u < NX and 0 <= v < NY]
        for u, v in cells:
            b[u * NY + v] += p / len(cells)
    edge = int(3 / D)
    for i in range(NX):
        for j in range(NY):
            k = i * NY + j
            a[k, k] += 2 * h * (D * 1e-3) ** 2
            for u, v in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
                if 0 <= u < NX and 0 <= v < NY:
                    a[k, k] += SHEET
                    a[k, u * NY + v] -= SHEET
            if contacts and i < edge:
                a[k, k] += 1 / (contacts * edge * NY)
            if pad and pad[0] <= i * D < pad[1]:
                g = pad[2] * (D * 1e-3) ** 2
                a[k, k] += g
                b[k] += g * CAGE * total                                # the cage itself is warmer than the air, at most by this
    return total, la.spsolve(a.tocsr(), b).reshape(NX, NY)


if __name__ == "__main__":
    print("rise above the air, K                                    hottest place, thermometer U505, power amplifier's junction")
    for name, h, c, pad in (("bench, still air", 14, None, None), ("bench, a fan across the desk", 30, None, None), ("bench, a small fan close by", 50, None, None),
                            ("in a cage, no shell", 8, 12, None),
                            ("in a cage, a soft pad of 2.5 mm under x 34 to 44", 8, 12, (34, 44, 3 / 2.4e-3))):
        for mode, duty in (("listening", 0.0), ("half and half", 0.5), ("sending all the time", 1.0)):
            p, t = solve(h, duty, c, pad)
            print("  %-50s %-21s %.2f W   %4.0f %4.0f %4.0f" % (name, mode, p, t.max(), t[at("U505")], t[at("U202")] + duty * (V * 0.42 - 0.1) * 17))
