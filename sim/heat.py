#!/usr/bin/env python3
"""Where the module's heat goes: a chain of thermal resistances, by hand arithmetic. An estimate, good to perhaps a third.

    python3 sim/heat.py

From data sheets: the PA's 17 K/W from junction to paddle and its -40 to +85 C ambient (TQP5525, page 2). From gen/: 25 filled vias of 0.2 mm
under the paddle, a 1.016 mm board; the bare patch under it (place.BARE) and the tray's block, 0.60 mm away (mech/shell.py). Assumed: 20 um of plating
in a via, a pad of 3 W/mK, films of air of 8 W/m2K (still) and 25 (a switch's fans). Radiation at 330 K: 0.6 W/m2K from bare aluminium (emissivity 0.1),
5.5 from a label or black tape (0.9). In the cage the shell is 0.2 to 0.35 mm from the cage's walls: heat crosses that air by conduction."""
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "gen"))
import place as PL                                                      # noqa: E402

K_CU, K_PAD = 390.0, 3.0
P_TX, P_RX, V, RF_OUT = 0.550, 0.298, 3.3, 0.051         # A, A, V, W at the jack (sim/chain_budget.py)
I_PA = 0.420                                            # of P_TX
DUTY = 0.5

total = V * (DUTY * P_TX + (1 - DUTY) * P_RX) - DUTY * RF_OUT
pa = DUTY * (V * I_PA - 0.1)                            # 0.1 W leaves the amplifier as a signal, part of it lost in the switch and the filter
always_on = V * P_TX - RF_OUT                           # a carrier held on for a test


def via(drill=0.2, wall=0.020, length=1.016):
    a = math.pi / 4 * (drill ** 2 - (drill - 2 * wall) ** 2)
    return length / 1000 / (K_CU * a * 1e-6)


def pad(area_mm2, t=0.60):
    return t / 1000 / (K_PAD * area_mm2 * 1e-6)


vias = via() / 25
under = pad((PL.BARE[2] - PL.BARE[0]) * (PL.BARE[3] - PL.BARE[1]))      # the block; what the planes carry further is left out
print("heat: %.2f W average, of it %.2f in the power amplifier; %.2f W with the transmitter held on" % (total, pa, always_on))
print("PA junction above the shell under it: 17 (chip) + %.1f (vias) + %.1f (pad) K/W x %.2f W = %.0f K" % (vias, under, pa, pa * (17 + vias + under)))
for g, t in (("no pad: 0.60 mm of air", 0.60 / 1000 / (0.027 * 8.4e-6)),):
    print("  with %s instead: %.0f K/W, %.0f K" % (g, t, pa * (17 + vias + t)))

nose = 2 * (15.3 + 9.6) * 13.7 + 15.3 * 9.6             # mm2 outside the cage: the shell's nose and its front; the jack and the antenna's cable come on top
inside = 2 * (13.6 + 8.6) * 47.5
gap = 0.30 / 1000 / (0.027 * inside * 1e-6)             # through 0.3 mm of air to the cage's four walls
print("shell above the air around it:")
for name, r in (("alone on a bench, still air, bare aluminium", 1 / (8.6e-6 * (nose + inside))), ("the same with a label or black tape all over", 1 / (13.5e-6 * (nose + inside))),
                ("in a cage on a host board of 100 x 80 mm, still air (10 W/m2K, both sides)", gap + 1 / (10 * 2 * 0.1 * 0.08)),
                ("in a switch, fans: nose and half of the cage", 1 / (25e-6 * (nose + inside * 0.5)))):
    print("  %-76s %3.0f K/W  %3.0f K   transmitter held on %3.0f K" % (name, r, r * total, r * always_on))
print("shell above its cage, through the air between them: %.1f K/W, %.0f K. The host's own heat comes on top" % (gap, gap * total))
