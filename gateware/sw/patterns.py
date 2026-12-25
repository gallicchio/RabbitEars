#!/usr/bin/env python3
"""One-bit patterns for RabbitEars at any host line rate: the coded carrier, the local oscillator and the quiet pattern.

A transceiver is a one-bit DAC. The module keeps what its three 5150 to 5925 MHz filters pass, so what matters is the pattern's spectrum there, copies
of the line rate included. design() starts from the hard-limited carrier and flips bits while that lowers the error left inside the filters but
outside 5725 to 5850 MHz; the bins that stand out get more weight and it runs again. It is a local search: a better pattern may exist.

    python3 patterns.py study             the figure of merit for every rate the two Xilinx hosts and the ECP5 can make
    python3 patterns.py make <Gb/s> [W]   writes ../patterns/<rate>/: code, lo, quiet (words of W bits, bit 0 is sent first), the receiver's tables, info.json
    python3 patterns.py cable             writes if.mem beside each code.mem: the code on 187.5 MHz, as it leaves a module's last limiter. For a cable without modules

Carrier 5812.5 MHz and local oscillator 5625 MHz since 2026-12-24 (they were 5787.5 and 5575). At 2.5 Gb/s, the rate that a -1 Zynq-7000's
transceiver can make, a 5575 MHz pattern has a line 200 MHz from itself, 8 dB down, which beats into the receiver's IF. 5625 is 9/4 of 2.5 Gb/s and
9/8 of 5: a plain square wave with no such line.
"""
import json
import os
import sys

import numba
import numpy as np

FC, FLO, CHIP, NCHIP = 5812.5e6, 5625.0e6, 31.25e6, 1000
BAND = (5725e6, 5850e6)
# loss of one band-pass, dB, against MHz: TDK's typical figures for the 2236B1 with straight lines between (as sim/pattern_rates.py); SPEC has its least figures
TYP = np.array([(0, 40), (2700, 43), (3850, 31), (4500, 27), (4900, 8), (5150, 1.2), (5925, 1.2), (6200, 8), (6600, 28), (8000, 27), (20000, 27)], float)
SPEC = np.array([(0, 40), (2700, 41), (3850, 27), (4400, 20), (4600, 20), (5150, 1.8), (5925, 1.8), (6600, 20), (20000, 20)], float)
HERE = os.path.dirname(os.path.abspath(__file__))


def loss(f, table=TYP):
    return np.interp(np.abs(f) / 1e6, table[:, 0], table[:, 1])


def code_chips(seed=5, n=NCHIP):
    """n chips of +1/-1 whose sum is 0, so that MSK's phase closes on itself; the seed with the lowest circular sidelobes of 200 tries."""
    best = None
    for s in range(200):
        c = np.ones(n)
        c[np.random.default_rng(1000 * seed + s).permutation(n)[:n // 2]] = -1
        x = np.exp(1j * msk(c, 4, np.arange(4 * n)))
        a = np.abs(np.fft.ifft(np.abs(np.fft.fft(x)) ** 2)) / x.size
        p = a[6:-5].max()
        if best is None or p < best[0]:
            best = (p, c)
    return best[1], 20 * np.log10(best[0])


def msk(chips, per, n):
    """MSK's phase at sample centres n + 1/2, per samples a chip (per may be a fraction)."""
    t = (n + 0.5) / per
    k = np.floor(t).astype(int) % chips.size
    acc = np.concatenate([[0], np.cumsum(chips)])[:-1] * np.pi / 2
    return acc[k] + chips[k] * np.pi / 2 * (t - np.floor(t))


def rf_lines(b, R, fmax=20e9, edge=30e-12):
    """The NRZ wave's lines up to fmax: frequency, complex amplitude, with the edge's own roll-off."""
    X = np.fft.fft(b) / b.size
    k = np.arange(int(fmax / R * b.size))
    f = k * R / b.size
    return f, 2 * X[k % b.size] * np.sinc(f / R) * np.sinc(f * edge / 0.6)


def weights(N, R, w_in=0.02, table=TYP, nfil=3):
    """What an error at each of the pattern's own frequencies does behind the filters, all copies added."""
    f = np.arange(int(20e9 / R * N)) * R / N
    p = 10 ** (-nfil * loss(f, table) / 10) * (np.sinc(f / R) * np.sinc(f * 30e-12 / 0.6)) ** 2
    p[(f >= BAND[0]) & (f <= BAND[1])] *= w_in
    W = np.bincount(np.arange(f.size) % N, p, minlength=N)
    return 0.5 * (W + W[(-np.arange(N)) % N])


@numba.njit(cache=True, fastmath=True)
def descend(b, g, w, half, sweeps):
    """Flip bits while each flip lowers the weighted error. g is the error seen through the weights, w the weights' correlation from -half to half."""
    N = b.size
    w0 = w[half]
    for s in range(sweeps):
        flips = 0
        for n in range(N):
            if b[n] * g[n] > w0 * 1.0000001:
                d = -2.0 * b[n]
                b[n] = -b[n]
                for j in range(-half, half + 1):
                    m = n + j
                    if m < 0:
                        m += N
                    elif m >= N:
                        m -= N
                    g[m] += d * w[j + half]
                flips += 1
        # pairs: move one transition by a bit
        for n in range(N):
            m = n + 1 if n + 1 < N else 0
            if b[n] != b[m] and 2.0 * (b[n] * g[n] + b[m] * g[m]) > 2.0 * (2.0 * w0 - 2.0 * w[half + 1]) * 1.0000001:
                d = -2.0 * b[n]
                b[n], b[m] = b[m], b[n]
                for j in range(-half, half + 1):
                    p = n + j
                    p = p + N if p < 0 else (p - N if p >= N else p)
                    q = m + j
                    q = q + N if q < 0 else (q - N if q >= N else q)
                    g[p] += d * w[j + half]
                    g[q] -= d * w[j + half]
                flips += 1
        if flips == 0:
            break
    return s


def merit(b, R, table=TYP, nfil=3, rbw=100e3):
    """Behind the filters: the worst 100 kHz outside the band against the best inside (dB), where, the restricted band, and the carrier's own level (dB of a full square wave)."""
    f, X = rf_lines(b, R)
    P = np.abs(X) ** 2 / 2 * 10 ** (-nfil * loss(f, table) / 10)
    B = np.bincount((f // rbw).astype(int), P)
    fb = (np.arange(B.size) + 0.5) * rbw
    ins = (fb > BAND[0]) & (fb < BAND[1])
    d = 10 * np.log10(B / B[ins].max() + 1e-30)
    out = np.where(ins, -999, d)
    w = int(np.argmax(out))
    res = (fb > 5350e6) & (fb < 5460e6)
    return dict(worst=float(out[w]), at=float(fb[w] / 1e6), restricted=float(d[res].max()), share=float(100 * B[ins].sum() / B.sum()),
                level=float(10 * np.log10(B[ins].sum())))


def design(R, chips, amp=0.9, rounds=6, table=TYP, verbose=False):
    N = int(round(NCHIP * R / CHIP))
    n = np.arange(N)
    s = np.cos(2 * np.pi * ((FC / R * (n + 0.5)) % 1.0) + msk(chips, R / CHIP, n) + 0.3)
    b0 = np.where(s >= 0, 1.0, -1.0)
    s = s * amp * 4 / np.pi
    W0 = weights(N, R, table=table)
    W, best = W0.copy(), None
    half = 300
    b = b0.copy()
    for r in range(rounds):
        w = np.fft.fftshift(np.fft.ifft(W).real)[N // 2 - half:N // 2 + half + 1].copy()
        w *= 0.5 + 0.5 * np.cos(np.pi * np.arange(-half, half + 1) / (half + 1))
        full = np.zeros(N)
        full[np.arange(-half, half + 1) % N] = w
        g = np.fft.ifft(np.fft.fft(b - s) * np.fft.fft(full)).real
        descend(b, g, w, half, 60)
        m = merit(b, R, table)
        if verbose:
            print("   round %d: %s" % (r, m))
        if best is None or m["worst"] < best[0]["worst"]:
            best = (m, b.copy())
        # more weight where the lines stand out, smoothed over 5 MHz
        f, X = rf_lines(b, R)
        P = np.abs(X) ** 2 * 10 ** (-3 * loss(f, table) / 10)
        P[(f >= BAND[0]) & (f <= BAND[1])] = 0
        k = max(1, int(5e6 / (R / N)))
        P = np.convolve(P, np.ones(k) / k, "same")
        boost = (P / (P.max() + 1e-30)) ** 0.7 * 3.0
        fold = np.zeros(N)
        np.maximum.at(fold, np.arange(f.size) % N, boost)
        W = W * (1 + np.maximum(fold, fold[(-np.arange(N)) % N]))
    return b0, best[1], best[0]


IMAGE = (115e6, 290e6)          # a line this far from the oscillator, on either side, beats with it into the IF filter (100 to 300 MHz wide)


def lo_merit(b, R, nfil=2):
    """The oscillator's own level behind its two filters (dB of a full square wave), and the worst line that beats into the IF, dB below it."""
    f, X = rf_lines(b, R)
    P = np.abs(X) ** 2 / 2 * 10 ** (-nfil * loss(f) / 10)
    k0 = int(round(FLO / R * b.size))
    d = np.abs(f - FLO)
    m = (d >= IMAGE[0]) & (d <= IMAGE[1])
    k = np.flatnonzero(m)[np.argmax(P[m])]
    return dict(level=float(10 * np.log10(P[k0])), worst=float(10 * np.log10(P[k] / P[k0] + 1e-30)), at=float(f[k] / 1e6))


def lo_design(R, N, amp=0.9, rounds=8):
    """A tone in N bits (a whole number of its cycles) whose one-bit noise stays out of the lines that would beat into the receiver's IF."""
    n = np.arange(N)
    assert abs(FLO / R * N - round(FLO / R * N)) < 1e-6
    s = np.cos(2 * np.pi * ((FLO / R * (n + 0.5)) % 1.0) + 0.1)
    b0 = np.where(s >= 0, 1.0, -1.0)
    f = np.arange(int(20e9 / R * N)) * R / N
    d = np.abs(f - FLO)
    p = 10 ** (-2 * loss(f) / 10) * (np.sinc(f / R) * np.sinc(f * 30e-12 / 0.6)) ** 2 * np.where((d >= IMAGE[0]) & (d <= IMAGE[1]), 1.0, 0.01)
    W = np.bincount(np.arange(f.size) % N, p, minlength=N)
    W = 0.5 * (W + W[(-np.arange(N)) % N])
    half, best = min(300, N // 2 - 1), (lo_merit(b0, R), b0)
    for k, a in enumerate(np.linspace(amp - 0.15, amp + 0.15, rounds)):
        w = np.fft.fftshift(np.fft.ifft(W).real)[N // 2 - half:N // 2 + half + 1].copy()
        w *= 0.5 + 0.5 * np.cos(np.pi * np.arange(-half, half + 1) / (half + 1))
        full = np.zeros(N)
        full[np.arange(-half, half + 1) % N] = w
        b = np.where(s + np.random.default_rng(k).normal(0, 0.15, N) >= 0, 1.0, -1.0)
        g = np.fft.ifft(np.fft.fft(b - s * a * 4 / np.pi) * np.fft.fft(full)).real
        descend(b, g, w, half, 200)
        m = lo_merit(b, R)
        if m["worst"] < best[0]["worst"]:
            best = (m, b.copy())
    return b0, best[1], best[0]


def skewed(b, R, ps):
    """merit() when the high bits come out ps longer than the low ones: every rising edge that much early (first order: a pulse at each rise)."""
    f, X = rf_lines(b, R)
    rise = ((b > 0) & (np.roll(b, 1) < 0)).astype(float)
    Y = np.fft.fft(rise) / b.size
    k = np.arange(f.size)
    # a pulse of height 2 and length ps ending at the bit's start; the bit's own reference is its middle
    E = 2 * 2 * Y[k % b.size] * (ps * 1e-12 * R) * np.exp(1j * np.pi * f / R) * np.sinc(f * 30e-12 / 0.6)
    P = np.abs(X + E) ** 2 / 2 * 10 ** (-3 * loss(f) / 10)
    B = np.bincount((f // 100e3).astype(int), P)
    fb = (np.arange(B.size) + 0.5) * 100e3
    ins = (fb > BAND[0]) & (fb < BAND[1])
    return float(10 * np.log10(B[~ins].max() / B[ins].max()))


def write_mem(path, b, W):
    v = (b > 0).astype(np.uint8).reshape(-1, W)
    with open(path, "w") as h:
        for r in v:
            h.write("%0*x\n" % ((W + 3) // 4, int("".join(map(str, r[::-1])), 2)))


def study_lo(R):
    b0, b, m = lo_design(R, int(round(R * 1.6e-6)))
    m0 = lo_merit(b0, R)
    print("%.3f Gb/s | oscillator squared up: level %.1f, worst line that reaches the IF %6.1f dB at %.0f MHz | designed: level %.1f, %6.1f at %.0f"
          % (R / 1e9, m0["level"], m0["worst"], m0["at"], m["level"], m["worst"], m["at"]), flush=True)


def ddc_table(R, W, rxw):
    """re_ddc.v's table: for each group of four samples, each word of the IF's period, each value of the four, the sums with the cosine and minus the sine."""
    fif, fs = FC - FLO, R / W * rxw                         # a word holds rxw samples, evenly spaced
    assert abs(fs - round(fs)) < 1e-6 and rxw % 4 == 0
    per = int(round(fs)) // int(np.gcd(int(round(fs)), int(fif)))
    ifp = int(np.lcm(per, rxw) // rxw)
    assert ifp in (1, 2, 4)
    ifp = max(ifp, 2)
    a = 2 * np.pi * fif / fs * (np.arange(ifp * rxw) + 0.5)
    co, si = np.round(15 * np.cos(a)).astype(int).reshape(ifp, rxw), np.round(-15 * np.sin(a)).astype(int).reshape(ifp, rxw)
    rows = []
    for g in range(rxw // 4):
        for p in range(ifp):
            for v in range(16):
                s = np.array([1 if (v >> k) & 1 else -1 for k in range(4)])
                rows.append("%02x%02x" % (int(s @ si[p, 4 * g:4 * g + 4]) & 255, int(s @ co[p, 4 * g:4 * g + 4]) & 255))
    return ifp, rows


def cable(R, W, chips):
    """What a receiving module hands to its host, squared up: the oscillator and the filters are left out, the carrier is the IF itself."""
    n = np.arange(int(round(NCHIP * R / CHIP)))
    s = np.cos(2 * np.pi * (((FC - FLO) / R * (n + 0.5)) % 1.0) + msk(chips, R / CHIP, n) + 1e-3)
    write_mem(os.path.join(HERE, "..", "patterns", "%g" % (R / 1e9) + ("" if W == 20 else "_w%d" % W), "if.mem"), np.where(s >= 0, 1, -1), W)


def make(R, W, chips, side, rxw=None):
    """Everything the gateware loads for one line rate. The receiver's tables: re_ddc.v, re_arm.v and re_rx.v say how they are read."""
    d = os.path.join(HERE, "..", "patterns", "%g" % (R / 1e9) + ("" if W == 20 else "_w%d" % W))
    os.makedirs(d, exist_ok=True)
    best = None
    done = os.path.join(HERE, "..", "patterns", "%g" % (R / 1e9))
    if W != 20 and os.path.exists(os.path.join(done, "code.mem")):     # the same bits, in longer words
        b = np.concatenate([2 * ((int(x, 16) >> np.arange(20)) & 1) - 1 for x in open(os.path.join(done, "code.mem")).read().split()])
        old = json.load(open(os.path.join(done, "info.json")))
        best = (b, old["out_of_band"], old["amp"])
    for amp in () if best else (0.75, 0.8, 0.85, 0.9, 0.95):
        b0, b, m = design(R, chips, amp)
        print("amp %.2f: worst %.1f dB at %.0f MHz, level %.1f" % (amp, m["worst"], m["at"], m["level"]), flush=True)
        if best is None or m["worst"] < best[1]["worst"]:
            best = (b, m, amp)
    b, m, amp = best
    n = np.arange(2 * W)
    lo = np.where(np.cos(2 * np.pi * ((FLO / R * (n + 0.5)) % 1.0) + 0.1) >= 0, 1, -1)
    assert np.array_equal(lo, np.roll(lo, int(round(R / np.gcd(int(R), int(FLO))))))
    q = np.where(n % 2 == 0, 1, -1)
    write_mem(os.path.join(d, "code.mem"), b, W)
    write_mem(os.path.join(d, "lo.mem"), lo, W)
    write_mem(os.path.join(d, "quiet.mem"), q[:W], W)
    cable(R, W, chips)
    rxw = rxw or W
    ifp, rows = ddc_table(R, W, rxw)
    open(os.path.join(d, "ddc.mem"), "w").write("\n".join(rows) + "\n")
    turn = np.concatenate([[0], np.cumsum(chips)])[:-1].astype(int) & 3
    with open(os.path.join(d, "chips.mem"), "w") as h:
        for t, c in zip(turn, chips):
            h.write("%x\n" % ((t << 1) | (c > 0)))
    with open(os.path.join(d, "sincos.mem"), "w") as h:
        for k in range(1024):
            a = 2 * np.pi * (k + 0.5) / 1024
            h.write("%05x\n" % (((int(round(255 * np.sin(a))) & 511) << 9) | (int(round(255 * np.cos(a))) & 511)))
    ls = lo_merit(np.tile(lo, int(R * 1.6e-6) // lo.size), R)
    json.dump(dict(rate=R, W=W, rxw=rxw, word_clock=R / W, fc=FC, flo=FLO, chip=CHIP, nchip=NCHIP, wpc=int(round(R / CHIP / W)), code_words=int(round(NCHIP * R / CHIP / W)),
                   lo_words=2, ifp=ifp, amp=amp, code_sidelobe_dB=round(side, 1), out_of_band=m, lo=ls,
                   skew_dB={str(p): round(skewed(b, R, p), 1) for p in (0, 1, 2, 5, 10)}), open(os.path.join(d, "info.json"), "w"), indent=1)
    print(open(os.path.join(d, "info.json")).read())


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else "study"
    chips, side = code_chips()
    if what == "study":
        only = [float(x) for x in sys.argv[2:]] or [5.0, 4.0, 3.75, 3.3, 3.125, 2.5, 2.0]
        print("code: %d chips, worst circular sidelobe %.1f dB" % (NCHIP, side))
        for R in only:
            for amp in (0.8, 0.95):
                b0, b, m = design(R * 1e9, chips, amp)
                m0 = merit(b0, R * 1e9)
                ms = merit(b, R * 1e9, SPEC)
                print("%.3f Gb/s amp %.2f | squared up: worst %6.1f dB at %.0f MHz, 5350-5460 %6.1f, level %5.1f | designed: worst %6.1f at %.0f, 5350-5460 %6.1f, level %5.1f, in band %.1f %% | least filters: %6.1f at %.0f"
                      % (R, amp, m0["worst"], m0["at"], m0["restricted"], m0["level"], m["worst"], m["at"], m["restricted"], m["level"], m["share"], ms["worst"], ms["at"]), flush=True)
        for R in only:
            study_lo(R * 1e9)
            b0, b, m = design(R * 1e9, chips, 0.8)
            print("%.3f Gb/s | high bits longer than low by 0, 1, 2, 5, 10 ps: squared up %s, designed %s" % (R, *[" ".join("%.1f" % skewed(x, R * 1e9, p) for p in (0, 1, 2, 5, 10)) for x in (b0, b)]), flush=True)
    if what == "make":
        make(float(sys.argv[2]) * 1e9, int(sys.argv[3]) if len(sys.argv) > 3 else 20, chips, side, int(sys.argv[4]) if len(sys.argv) > 4 else None)
    if what == "cable":
        for R, W in ((5e9, 20), (2.5e9, 20), (5e9, 40)):
            cable(R, W, chips)
