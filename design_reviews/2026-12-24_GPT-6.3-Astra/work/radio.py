"""Independent small-signal screens for fac848a. Run in the review directory.

Not measured. Component values in nH and pF, power levels in dBm. No implied
compression law: linear levels are compared with thresholds, not clipped.
"""
from pathlib import Path
import sys

import numpy as np


fc, fl, fi = 5787.5, 5575., 212.5
pi = np.pi


def db(p):
    return 10*np.log10(p)


def lin(x):
    return 10**(x/10)


def vdb(v):
    return db(abs(v)**2)


def par(*args):
    return 1/sum(1/x for x in args)


def if_response(mhz, l=1., c=1., trim=0., q=1., feed=0., esl=0., measured=None):
    # Collapse the ladder to a load on the lattice. Unit Norton current;
    # normalized to the available power of the 244 ohm differential source.
    w = 2*pi*mhz*1e6

    def coil(nh, quality):
        if measured and nh in measured:
            return measured[nh](mhz)
        return (1j + 1/(q*quality))*w*nh*l*1e-9

    def cap(pf):
        return .1 + 1j*w*esl*1e-9 + 1/(1j*w*pf*c*1e-12)

    distal = par(coil(20, 35), cap(27), cap(1000)+50)
    series = coil(120, 25) + cap(4.3+trim) + distal
    proximal = par(series, coil(20, 35), cap(27))
    yout = 1/cap(6.8) + 1/(cap(1000)+proximal)
    yp = 1/coil(470, 30) + 1j*w*feed*1e-12
    yn = 1/coil(82, 25)
    a, b = 1/coil(82, 25), 1/cap(6.8)
    s = 1/244 + 1/(.1 + 1/(1j*w*.6e-12))
    y = [[s+yp+a, -s, -a], [-s, s+yn+b, -b], [-a, -b, a+b+yout]]
    p, n, out = np.linalg.solve(y, [1, -1, 0])
    load = out*proximal/(proximal+cap(1000))*distal/series*50/(50+cap(1000))
    return load/np.sqrt(50*244/4), out/np.sqrt(50*244/4), (p-n)/(1-(p-n)*s)


def group(mhz, **kw):
    a, b = [if_response(mhz+x, **kw)[0] for x in (-.005, .005)]
    return -np.angle(b/a)/(2*pi*.01)*1e3  # ns


print("IF MHz: dB load, deg, ns; dB IF_1 V rel 50, external differential Z")
base = if_response(fi)[0]
for f in (100, 150, 175, 181.25, 200, fi, 225, 243.75, 250, 275, 300, 325, 400):
    h, ov, z = if_response(f)
    print("%7.2f %7.2f %7.2f %6.3f   %6.2f  %6.1f%+6.1fj" %
          (f, vdb(h), np.angle(h, deg=True), group(f), vdb(ov), z.real, z.imag))
f = np.arange(1, 1000, .25)
p = np.array([abs(if_response(x)[0])**2 for x in f])
band = f[p >= p.max()/2]
print("3dB range MHz, equiv noise BW referred to 212.5", band[0], band[-1], .25*p.sum()/abs(base)**2)
print("IF sensitivity: gain dB, group ns, phase change deg, equivalent carrier ps")
for kw in ({'l': 1.01}, {'c': 1.01}, {'l': 1.02, 'c': 1.05}, {'trim': .25},
           {'feed': .25}, {'q': .6}, {'esl': .35}, {'l': 1.004, 'c': 1.0012}):
    h = if_response(fi, **kw)[0]
    dt = -np.angle(h/base)/(2*pi*fc)*1e6
    print(kw, "%.3f %.3f %+.2f %+.3f" % (vdb(h), group(fi, **kw), np.angle(h/base, deg=True), dt))


def pad(r):
    # Netlist: R401-3, R404. First r=50 load; then r=100+49.9.
    end = par(r, 300)
    inp = par(300, 18+end)
    h = 2*inp/(50+inp)*end/(18+end)
    if r > 100:
        h *= 100/r
    print("Pad load %.1f Zin %.2f Vdiff/V50 %.4f dB %.3f" % (r, inp, h, vdb(h)))
    for dbm in (11.9, 13., 14.7, 16.5, 18.):
        rms = h*np.sqrt(.05*lin(dbm))
        print(" RFOUT %+4.1f dBm, %.3f Vpp differential" % (dbm, np.sqrt(8)*rms))


pad(50)
pad(149.9)


def rx(case, front, g, nf, inter, b, mixnf, mixgain, ifgain):
    # A 1 K/K image factor here means equal noise at the other sideband.
    # Fm in SSB convention with two kT contributions at a matched mixer.
    g1, g2 = g-front, 2*g-front-inter-b
    pre = lin(front+nf) + (lin(inter+nf)-1)/lin(g1) + (lin(b)-1)/lin(2*g-front-inter)
    tail = (lin(1.8+3.3)-1 + (lin(3.05)-1)/lin(ifgain-1.8))/lin(g2+mixgain)
    internal = (lin(mixnf)-2)/lin(g2)+tail
    print(case, "dB pre gain, pre NF, one (image cold), equal bands, total gain:",
          "%.2f %.2f %.2f %.2f %.2f" % (g2, db(pre), db(pre+internal), db(2*pre+internal),
                                          g2+mixgain-1.8+ifgain-3.05))
    return pre, internal


pre, internal = rx('project-like', 2.94, 13, 1.2, 1.64, 1.7, 13, .5, 20)
print("image noise weight allowed for 6 dB, relative dB", db((lin(6)-internal)/pre-1))
rx('typ gain & NF', 2.86, 13, 1., 1.64, 1.7, 13, .5, 20)
rx('adverse screen', 3.81, 11, 1.5, 2.48, 1.7, 13, .5, 20)
print("RX path matched linear stress: at jack, FL201 in/out, U203 in/out, U301 in/out, U302 in/out, FL301 in/out, U303 in/out, T301 in/out, mixer in/out, IF amp in/out, pad out")
for j, gain in ((-86.5, 13), (-26.5, 13), (-23.7, 13), (-23.7, 16), (-23.7, -15)):
    stages = [j, -.3, -.63, -.42, -.5, -.34, -.5, -.25, gain, -.12, -1.4, -.12, gain, -.3, -1.2, -.2]
    if gain > 0:
        stages += [.5, -1.8, 20, -3.05]
    print("G %3d " % gain, ' '.join('%5.1f' % x for x in np.cumsum(stages)))


def tx(amp, edge, gain, filt, att, pagain):
    def carrier(f):
        vs = amp/4*4/pi*np.sinc(f/5000)*np.sinc(f*edge*1e-6/.6)
        return db(vs**2/.1)
    for f in (fc, fl):
        common = np.cumsum([carrier(f), -.3, -filt, -.12, gain, -.12, -filt, -.12, gain])
        lo, dsa = common[-1]-2.1, common[-1]-9.74
        arm = np.cumsum([dsa, -att, -.11, pagain, -.29, -.50, -.42, -.63, -.3])
        print("%7.1f %4.2f %2d %2d " % (f, amp, edge, gain), ' '.join('%5.1f' % x for x in
              [common[0], common[3], common[7], common[-1], lo, *arm[:3]]+([] if f==fl else list(arm[3:]))))


print("Matched linear: MHz Vpp ps G, source, U102 in, U103 in/out, mixer LO, DSA in/out, PA in/out, switch in/out, filter in/out, jack")
tx(.9, 30, 13, 1.4, 2.6, 30.5)
tx(.7, 35, 11, 2.24, 2.8, 30.5)
tx(1.1, 25, 16, 1.4, 2.4, 30.5)
tx(1.1, 0, 16, 0, 2.4, 30.5)


def loaded(window, f, drive, loads):
    # Solve for outgoing waves b = S(e + Gamma b); all unlisted loads 50.
    with np.load(Path("project/sim/field/results") / (window+'.npz')) as data:
        rows = list(data['names'])
        cols = list(data['driven'])
        i = np.argmin(abs(data['f']-f*1e6))
        s = data['S'][[rows.index(p) for p in cols], :, i].astype(complex)
    e = np.zeros(len(cols), complex)
    e[cols.index(drive)] = 1
    gamma = np.array([(loads[k]-50)/(loads[k]+50) if k in loads else 0 for k in cols])
    b = np.linalg.solve(np.eye(len(cols))-s*gamma, s@e)
    return {k: (vdb(x), db(max(1e-30,abs(x)**2*(1-abs(g)**2))), np.angle(x, deg=True))
            for k, x, g in zip(cols, b, gamma)}


for f in (fl, fc):
    lo = 40.1+5.6j + (f-5000)/1000*(-1.5+8.7j)
    print("Tap MHz, LO load, DSA refl mag, dB at LO and DSA, U103 S11 dB, LO phase deg")
    for z, radius in [(50., 0.), (lo, 0.), (lo, .15849)]:
        res = []
        for angle in np.linspace(0, 2*pi, 37):
            g = radius*np.exp(1j*angle)
            x = loaded('w6', f, 'a2o', dict(atti=50*(1+g)/(1-g), lop=z, lon=.05))
            res.append([x['lop'][1], x['atti'][1], x['a2o'][0], x['lop'][2]])
        print(f, z, radius, np.round(np.min(res, axis=0), 2), np.round(np.max(res, axis=0), 2))
print("L201 ext SRF GHz vs jack S11, S21 and phase. 0 = no parallel C")
for fsrf in (0, 5.5, 5.8, 6.5, 8, 10):
    w = 2*pi*fc*1e6
    cp = 1/((2*pi*fsrf*1e9)**2*10e-9) if fsrf else 0
    z = 1/(1/((1j+.05)*w*10e-9) + 1j*w*cp)
    x = loaded("jack", fc, 'jack', {'l201': z})
    print(fsrf, "%.2f %.2f %.2f" % (x['jack'][0], x['fao'][0], x['fao'][2]))
with np.load(Path("project/sim/field/results/top.npz")) as d:
    band = (d['f']>5e9) & (d['f']<6.5e9)
    for src, dest in [('pao','a3i'), ('pao','s2r'), ('pao','s1r'), ('a2i','a2o'), ('lop','mp'), ('lop','mn'), ('lop','s1a')]:
        b = d['S'][list(d['names']).index(dest),list(d['driven']).index(src)]
        print("Direct", src, dest, "carrier, LO, peak dB", [round(float(vdb(b[np.argmin(abs(d['f']-f*1e6))])), 2)
              for f in (fc, fl)], round(float(vdb(b[band]).max()), 2))


def murata(name):
    path = Path(sys.argv[1]) / ('LQW15AN'+name+'.s2p')
    assert '# Hz S RI R 50' in path.read_text().splitlines()
    t = np.loadtxt(path, comments=('!', '#'))
    f = t[:, 0]/1e6
    s11 = t[:, 1]+1j*t[:, 2]
    s21 = t[:, 3]+1j*t[:, 4]
    assert np.allclose(s11+s21, 1) and np.allclose(t[:, 3:5], t[:, 5:7])

    def series(mhz):
        assert f[0] <= mhz <= f[-1]
        return 100*(1/np.interp(mhz, f, s21)-1)
    return series


if len(sys.argv) > 1:
    coils = {nh: murata(name) for nh, name in
             [(10, '10NG00'), (20, '20NG00'), (82, '82NG00'), (120, 'R12J00')]}
    print("Murata series S2P, nominal nH, MHz, R+jX ohms, X/R")
    for nh, model in coils.items():
        for f in ((fl, fc) if nh == 10 else (fi,)):
            z = model(f)
            print(nh, f, "%.3f%+.3fj %.2f" % (z.real, z.imag, z.imag/z.real))
    x = loaded('jack', fc, 'jack', {'l201': coils[10](fc)})
    print("L201 jack S11, S21, phase", "%.3f %.3f %.3f" % (x['jack'][0], x['fao'][0], x['fao'][2]))
    for f in (181.25, fi, 243.75):
        h = if_response(f, measured=coils)[0]
        print("IF MHz, dB, ns, phase change deg", f, "%.3f %.3f %+.3f" %
              (vdb(h), group(f, measured=coils), np.angle(h/if_response(f)[0], deg=True)))
