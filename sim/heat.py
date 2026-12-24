#!/usr/bin/env python3
"""Where the module's heat goes: a chain of thermal resistances, by hand arithmetic. An estimate, good to perhaps a third.

    python3 sim/heat.py

From data sheets: the PA's 17 K/W from junction to paddle and its -40 to +85 C ambient (TQP5525, page 2). From gen/: 25 filled vias of 0.2 mm
under the paddle, a 1.016 mm board. Assumed: 20 um of plating in a via, a 0.5 mm pad of 3 W/mK between board and shell, films of air of
8 W/m2K (still) and 25 (a switch's fans), 5 W/m2K of radiation from an anodised shell where it sees the room."""
import math

K_CU, K_PAD = 390.0, 3.0
P_TX, P_RX, V, RF_OUT = 0.545, 0.292, 3.3, 0.063         # A, A, V, W at the jack (sim/chain_budget.py)
I_PA = 0.420                                            # of P_TX
DUTY = 0.5

total = V * (DUTY * P_TX + (1 - DUTY) * P_RX) - DUTY * RF_OUT
pa = DUTY * (V * I_PA - 0.1)                            # 0.1 W leaves the amplifier as a signal, part of it lost in the switch and the filter
always_on = V * P_TX - RF_OUT                           # a carrier held on for a test


def via(drill=0.2, wall=0.020, length=1.016):
    a = math.pi / 4 * (drill ** 2 - (drill - 2 * wall) ** 2)
    return length / 1000 / (K_CU * a * 1e-6)


def pad(area_mm2, t=0.5):
    return t / 1000 / (K_PAD * area_mm2 * 1e-6)


vias = via() / 25
under = pad(6.0 * 6.0)                                  # the four ground planes spread the heat over about 6 x 6 mm
print("heat: %.2f W average, of it %.2f in the power amplifier; %.2f W with the transmitter held on" % (total, pa, always_on))
print("PA junction above the shell under it: 17 (chip) + %.1f (vias) + %.1f (pad) K/W x %.2f W = %.0f K" % (vias, under, pa, pa * (17 + vias + under)))
for g, t in (("no pad: 0.5 mm of air", 0.5 / 1000 / (0.027 * 36e-6)),):
    print("  with %s instead: %.0f K/W, %.0f K" % (g, t, pa * (17 + vias + t)))

nose = 2 * (13.4 + 10) * 12.0 + 13.4 * 10               # mm2 outside the cage: 9 mm of board, the jack's flange
inside = 2 * (13.4 + 8.5) * 44.3
print("shell above the air around it, the cage taking nothing by touch:")
for name, area, h in (("alone on a bench, still air", nose + inside, 8 + 5), ("in a cage, still air: the nose sees the room, the rest a warm cage", nose + inside * 0.3, 8 + 5),
                      ("in a switch, fans", nose + inside * 0.5, 25)):
    r = 1 / (h * area * 1e-6)
    print("  %-68s %3.0f K/W  %3.0f K   transmitter held on %3.0f K" % (name, r, r * total, r * always_on))
