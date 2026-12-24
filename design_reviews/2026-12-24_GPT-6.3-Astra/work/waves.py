"""Periodic sign-sampled RF spectra. Ideal NRZ plus optional edge and duty errors.

The same *illustrative* filter response as pattern_rates.py is applied for
comparison only. This is not a regulatory detector or a nonlinear PA model.
"""
import numpy as np

fs, fc, fl, chip = 5000., 5787.5, 5575., 31.25  # MHz
lo, hi = 5725., 5850.


def db(p):
    return 10*np.log10(np.maximum(p, 1e-30))


def spectrum(bits, tr=0., skew=0.):
    n = len(bits)
    k = np.arange(int(9000*n/fs))
    f = k*(fs/n)
    v = np.fft.rfft(bits)
    phase = np.mod(k, n)
    def image(a):
        return np.where(phase <= n//2, a[np.minimum(phase, n-phase)], np.conj(a[np.minimum(phase, n-phase)]))
    if skew:
        # Advance rising edges by skew/2 and retard falling edges by skew/2 (ps).
        step = bits - np.roll(bits, 1)
        u = image(np.fft.rfft(np.maximum(step, 0)))
        d = image(np.fft.rfft(np.minimum(step, 0)))
        ph = np.exp(1j*np.pi*f*skew*1e-6)
        a = (ph*u+d/ph)/(2j*np.pi*np.maximum(k, 1))
        a[0] = 0
    else:
        a = image(v)/n * np.sinc(f/fs)
    p = 2*abs(a*np.sinc(f*tr*1e-6/.6))**2
    p[0] = 0
    return f, p


def model(f):
    a = np.interp(f, [0, 2700, 3850, 4500, 4900, 5150, 5925, 6200, 6600, 8000],
                  [40, 43, 31, 27, 8, 1.2, 1.2, 8, 28, 27])
    return 10**(-3*a/10)


def bins(f, p, offset=0., smooth=1):
    b = np.bincount(np.floor(f/.1+offset).astype(int), p)
    if smooth > 1:
        b = np.convolve(b, np.ones(smooth)/smooth, mode="same")
    mid = (np.arange(len(b))+.5-offset)*.1
    outside = (mid < lo) | (mid >= hi)
    i = np.argmax(b*outside)
    return db(b[i]/max(b[~outside])), mid[i]


def best(f, p, rbw):
    # Whole-line rectangular bandwidth, independent of alignment, wholly inside its band.
    size = int(np.ceil(rbw / (fs/n) - 1e-9))
    ma, freq = -1, -1
    for sl in f:
        if not len(sl):
            continue
        summed = np.convolve(p[sl], np.ones(size), mode="full")[:len(sl)]
        i = np.argmax(summed)
        if summed[i] > ma:
            ma, freq = summed[i], sl[i]*fs/n
    return ma, freq


def msk(chips, truncate=None):
    i = np.arange(truncate or len(chips)*160)
    k, u = divmod(i, 160)
    offset = np.r_[0, np.cumsum(chips)]
    acc = offset[k] + (u+.5)/160*chips[k]
    return np.where(np.cos(2*np.pi*((i+.5)*fc/fs % 1)+np.pi/2*acc+.3) >= 0, 1., -1.)


def tone(f, n):
    return np.where(np.cos(2*np.pi*(np.arange(n)+.5)*f/fs+.3) >= 0, 1., -1.)


for center, n in [(fc, 400), (fl, 200)]:
    bits = tone(center, n)
    print("tone", center, "MHz", n, "bits; line Vpp differential 900 mV loaded, single side dBm")
    for tr in (0, 25, 30, 35):
        f, p = spectrum(bits, tr)
        i = np.argmin(abs(f-center))
        level = db(p * (.225**2/50)*1e3)
        print(" tr", tr, "ps, image %.2f, base %.2f, copy %.2f" %
              (level[i], level[i-n], level[2*n-i]))
    ix = np.flatnonzero((f>=5150) & (f<=5925) & (np.abs(f-center)>1))
    print("  other passband lines dBc", [(round(float(f[j]), 2), round(float(level[j]-level[i]), 2))
                                          for j in sorted(ix, key=lambda j: -p[j])[:9]])
    if center == fl:
        ix = np.flatnonzero((abs(f-fl)>145) & (abs(f-fl)<290))
        print("  possible self-IF (RF, IF, dBc)", [(float(f[j]), float(abs(f[j]-fl)), round(float(level[j]-level[i]), 1))
                                                  for j in ix if level[j] > level[i]-60])

rng = np.random.default_rng(2)
f, p = spectrum(msk(rng.choice([-1., 1.], size=8192), 2**20))
p *= model(f)
for b in (5, 1):
    print("project truncation", b, "x100 kHz: %.2f at %.2f" % bins(f, p, smooth=b))

print("Continuous-phase repeat examples; tr/skew ps; input dBm (one side before filters),"
      " max 100k outside vs inside dB and end line MHz, 3k at +17 dBm in band")
for m in (20, 100, 1000, 3000, 8000):
    n = m*160
    for seed in (2, 19, 31, 53):
        seq = np.random.default_rng(seed).permutation(np.tile([-1., 1.], m//2))
        assert seq.sum() == 0 and n%400 == 0
        bits = msk(seq)
        for tr, skew in [(30, 0)] + ([(0, 0), (30, 2), (30, 5)] if seed == 2 and m <= 3000 else []):
            f, p = spectrum(bits, tr, skew)
            inside = [np.flatnonzero((f>=lo) & (f<hi))]
            outside = [np.flatnonzero(f<lo), np.flatnonzero(f>=hi)]
            a = p*model(f)
            ref, _ = best(inside, a, .100)
            side, end = best(outside, a, .100)
            psd, _ = best(inside, a, .003)
            print("%5d chips seed %2d %2d/%d   %6.2f   %6.2f at %8.3f   %6.2f" %
                  (m, seed, tr, skew, db(sum(p[inside[0]]) * .225**2/.05), db(side/ref), end,
                   17+db(psd/sum(a[inside[0]]))))
