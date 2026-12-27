#!/usr/bin/env python3
"""What two Xilinx hosts do to the module's contacts: the edge of TX_DISABLE, and the 3.3 V while the transmitter's slots come and go.

    python3 sim/host_edges.py        a few seconds

1. ZCU102: TX_DISABLE is pulled down by an NDS331N and up by 4.7 k to 3.3 V [UG1182 figure 3-27], with the module's R501, 4.7 k to 3.0 V, beside it.
   The capacitance is the transistor's (Coss 85 + Crss 28 pF [ds, typical at 10 V; more at 3 V]), the traces and the gate: 100 to 250 pF [est].
2. The supply: 4.7 uH and 22 + 0.1 uF in each of VCCR and VCCT [the same figure]; the module joins them. Its own capacitors stand behind the load switch
   (TPS22965, 16 milliohm [ds]). Slots of 128 us, 550 mA sending and 300 receiving [sim/chain_budget.py, est]. Ceramics count half at 3.3 V [est].
   The pod's circuit (SZG-DUALSFP) is not known, so it stands here as an inductor and a capacitor with a wide range.
Computed, nothing measured."""
import numpy as np
from scipy.linalg import expm


def edge():
    print("1. TX_DISABLE from an open drain, 4.7 k to 3.3 V in the host and 4.7 k to 3.0 V in the module")
    r, v = 2350.0, 3.15
    print("   pF   tau, us   ns/V at 1.5 V   0.8 to 2.0 V, us   past VT+ of the Schmitt gate, us: least 1.50 V, most 2.00 V")
    for c in (100, 150, 250):
        tau = r * c * 1e-12
        t = lambda x: -tau * np.log(1 - x / v) * 1e6                    # noqa: E731
        print("  %4d %8.2f %14.0f %18.2f %20.2f %16.2f" % (c, tau * 1e6, tau / (v - 1.5) * 1e9, t(2.0) - t(0.8), t(1.5), t(2.0)))
    print("   the plain 74LVC1G02 allows 10 ns/V; the 74LVC1G57 has Schmitt inputs, 0.50 V of hysteresis at least")
    print("   the lowest high level, 3.0 V rail at 2.955, host at 3.135 V: %.2f V; the gate needs 2.00" % ((2.955 + 3.135) / 2))


def supply(name, L, Rl, Ch, esr, n, slot=128e-6, send=0.55, rest=0.30, src=0.005):
    """Source - (L, Rl)/n - Ch*n - load switch - module's capacitors - load. States: i, vc host, vc module."""
    L, Rl, Ch, esr = L / n, Rl / n + src, Ch * n, esr / n
    Cm, em, Rs = 15.5e-6, 0.004, 0.016
    # node equations: h (cage contact), m (module's 3V3)
    # (h - vc1)/esr + (h - m)/Rs = i;  (m - vc2)/em + (m - h)/Rs = -I
    G = np.array([[1 / esr + 1 / Rs, -1 / Rs], [-1 / Rs, 1 / em + 1 / Rs]])
    Gi = np.linalg.inv(G)
    B = np.array([[1, 1 / esr, 0, 0, 0], [0, 0, 1 / em, -1, 0]])         # i, vc1, vc2, I, Vs
    N = Gi @ B                                                          # h, m from the states and the inputs
    e = lambda k: np.eye(5)[k]                                          # noqa: E731
    A = np.zeros((5, 5))
    A[0] = (e(4) - Rl * e(0) - N[0]) / L
    A[1] = (N[0] - e(1)) / esr / Ch
    A[2] = (N[1] - e(2)) / em / Cm
    dt = 0.25e-6
    P = expm(A * dt)
    x = np.array([rest, 0, 0, rest, 0.0])
    x[1] = x[2] = -rest * Rl
    k = int(round(slot / dt))
    h, m = [], []
    for s in range(120):                                                # long enough for a resonance to build up
        x[3] = send if s % 2 == 0 else rest
        for _ in range(k):
            h.append(N[0] @ x)
            m.append(N[1] @ x)
            x = P @ x
    h, m = np.array(h[len(h) // 2:]) * 1e3, np.array(m[len(m) // 2:]) * 1e3
    f0 = 1 / 2 / np.pi / np.sqrt(L * (Ch + Cm))
    print("  %-44s resonance %5.1f kHz | contacts %6.1f to %6.1f mV | module's 3.3 V %6.1f to %6.1f mV | host needs %.3f V for 3.15 at the amplifier"
          % (name, f0 / 1e3, h.min(), h.max(), m.min(), m.max(), 3.15 + 0.021 - m.min() / 1e3))      # 21 mV in the copper, contacts to amplifier and back, warm: sim/supply_path.py


if __name__ == "__main__":
    edge()
    print("2. the supply against the host's own 3.3 V, in the steady run of slots")
    for r in (0.02, 0.05, 0.10):
        supply("ZCU102, coils of %.0f milliohm" % (r * 1e3), 4.7e-6, r, 11e-6, 0.005, 2)
    supply("H6: 100 uF after each, 0.05 ohm", 4.7e-6, 0.05, 100e-6, 0.01, 2)
    for L, C in ((1e-6, 5e-6), (4.7e-6, 5e-6), (4.7e-6, 11e-6), (10e-6, 5e-6)):
        supply("a pod with %.1f uH and %.0f uF in each" % (L * 1e6, C * 1e6), L, 0.05, C, 0.005, 2)
    print("  worst slot length for the ZCU102's circuit, 0.02 ohm:")
    for us in (30, 38, 42, 50, 64, 128, 256):
        supply("   slots of %d us" % us, 4.7e-6, 0.02, 11e-6, 0.005, 2, slot=us * 1e-6)
