#!/usr/bin/env python3
"""The board's 5.8 GHz copper as laid, solved in 3D with openEMS: every section between two chips, and what leaks past them inside the shell.

    PY=~/.local/micromamba/envs/em/bin/python
    $PY sim/field/model.py export                      the copper of build/field/board.kicad_pcb (a frozen copy) to build/field/copper.json
    $PY sim/field/model.py dry top                     builds the model and says its size
    setsid nohup $PY sim/field/model.py run top 10 &   solves every port that is not solved yet, one after the other, on 10 threads at nice 19
    $PY sim/field/model.py test                        a plain 0.32 mm line, whose impedance sim/line_study.py knows

"top"   from the first limiter to the antenna filter: In1 as a perfect floor, the shell's walls and lid as perfect metal, a 50 ohm port at every pin of a
        chip or filter that carries 5.8 GHz and at every part whose value may change (chain.py puts the parts and the chips in).
"topopen"  the same without lid and walls.
"w1" to "w5"  windows of "top" that hold every match (WINDOWS); two threads each are enough.
"jack"  the antenna filter's output, the line, L201's place, the jack: all six layers, the shell's nose around it.

DC blocks and the 75 ohm tap are bodies on their pads with their value in the middle. Copper is perfect and 35 um thick on the top; the laminate has its loss
at 5.8 GHz. Chips have no bodies. Millimetres; x from the contacts' edge, y from the middle, down; z = 0 is In1's upper face. Computed, not measured."""
import json
import math
import os
import re
import shutil
import subprocess
import sys
import time

import numpy as np
from shapely.geometry import Point, Polygon, box
from shapely.ops import unary_union

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [os.path.join(ROOT, "gen"), os.path.join(ROOT, "tools")]
import place as PL                                                      # noqa: E402
import stack                                                            # noqa: E402

BASE = os.environ.get("FIELD_BASE") or os.path.join(ROOT, "build", "field")
F0 = 5.7875e9
TAND = 0.02                                                             # 7628 at 5.8 GHz [est]
SUB, CU = stack.STACKUP[1][2], stack.STACKUP[0][2]
ZT = SUB + CU                                                           # the top copper's upper face
LID = 4.3                                                               # above it: mech/shell.py keeps this
WALL = PL.BODY_W / 2 + 0.15
BLOCK = 3.3e-12

# name: signal pad, ground pad of the same part
PORTS_TOP = {
    "lim": ("U101.11", "U101.17"), "limn": ("U101.10", "U101.17"), "f1i": ("FL101.1", "FL101.2"), "f1o": ("FL101.3", "FL101.2"), "a1c": "C121", "a1i": ("U102.3", "U102.7"), "a1o": ("U102.4", "U102.7"),
    "f2i": ("FL102.1", "FL102.2"), "f2o": ("FL102.3", "FL102.2"), "a2c": "C131", "a2i": ("U103.3", "U103.7"), "a2o": ("U103.4", "U103.7"),
    "atti": ("U201.5", "U201.25"), "atto": ("U201.14", "U201.25"), "pai": ("U202.3", "U202.21"), "pao": ("U202.13", "U202.21"),
    "s1t": ("U203.3", "U203.2"), "s1r": ("U203.1", "U203.2"), "s1a": ("U203.5", "U203.2"), "fai": ("FL201.1", "FL201.2"),
    "s2a": ("U301.5", "U301.2"), "s2r": ("U301.1", "U301.2"), "a3c": "C321", "a3i": ("U302.3", "U302.7"), "a3o": ("U302.4", "U302.7"), "f3i": ("FL301.1", "FL301.2"), "f3o": ("FL301.3", "FL301.2"),
    "a4c": "C331", "a4i": ("U303.3", "U303.7"), "a4o": ("U303.4", "U303.7"), "tu": ("T301.1", "T301.2"), "tn": ("T301.3", "T301.2"), "tp": ("T301.4", "T301.5"),
    "mc": "C304", "lp": "R303", "ln": "R304", "mp": ("U304.2", "U304.17"), "mn": ("U304.3", "U304.17"), "lop": ("U304.15", "U304.17"), "lon": ("U304.14", "U304.17")}
PORTS_JACK = {"fao": ("FL201.3", "FL201.2"), "l201": "L201", "jack": "coax"}
SHORTS = ["C122", "C132", "C322", "C332", "C201", "C203", "C204", "C211", "C301"]              # 100 nF: a short at 5.8 GHz but for their bodies
BLOCKS = ["C103", "C104", "C105", "C106", "C107", "C108", "C202", "C210", "C302", "C303", "C305", "C306", "C307", "C308", "C310", "C311"]
# windows of "top": a tenth of its size each, for the matches; the whole of it is only needed for what leaks from one end to the other
WINDOWS = {"w1": (8.3, -0.9, 20.6, 5.4), "w2": (17.0, -0.9, 30.4, 5.4), "w3": (20.3, -4.9, 34.0, 1.6), "w4": (30.9, -0.6, 47.2, 5.4), "w5": (31.0, -5.2, 45.6, 3.4),
           "w6": (20.3, -4.2, 34.3, 5.2)}
DRIVE = {"w1": ["lim", "limn", "f1i", "f1o", "a1c", "a1i"], "w2": ["a1o", "f2i", "f2o", "a2c", "a2i"], "w3": ["a4o", "tu", "tn", "tp", "mc", "lp", "ln", "mp", "mn"],
         "w4": ["atto", "pai", "pao", "s1t", "s1a", "fai"], "w5": ["s1r", "s2a", "s2r", "a3c", "a3i", "a3o", "f3i", "f3o", "a4c", "a4i"], "w6": ["a2o", "atti", "lop", "lon"]}
LEAK = ["a1i", "pao", "s2a", "a3i", "lop", "a2i", "s1a"]
RES = {"R105": 75.0, "R104": 49.9, "R301": 49.9}


def simple(g):
    """A shape as polygons without holes: each hole is cut open through its middle."""
    out, todo = [], [q for q in getattr(g, "geoms", [g]) if q.geom_type == "Polygon" and q.area > 1e-5]
    while todo:
        q = todo.pop()
        if not q.interiors:
            out.append(q)
            continue
        c = q.interiors[0].centroid
        a, b, d, e = q.bounds
        halves = (box(a - 1, b - 1, c.x, e + 1), box(c.x, b - 1, d + 1, e + 1)) if d - a > e - b else (box(a - 1, b - 1, d + 1, c.y), box(a - 1, c.y, d + 1, e + 1))
        for h in halves:
            k = q.intersection(h)
            todo += [p for p in getattr(k, "geoms", [k]) if p.geom_type == "Polygon" and p.area > 1e-5]
    return out


def grade(need, lo, hi, res, least, ratio=2.3):
    """Mesh lines from lo to hi through the wanted ones (earlier ones win where two are closer than `least`), no step over res(x), neighbours within `ratio`."""
    keep = [lo, hi]
    for v in need:
        if lo + least < v < hi - least and all(abs(v - k) >= least for k in keep):
            keep.append(v)
    keep.sort()
    out = [lo]
    for a, b in zip(keep, keep[1:]):                                    # as many steps as the wanted density asks for, spaced by it
        u = np.linspace(a, b, 400)
        c = np.concatenate([[0], np.cumsum(np.diff(u) / np.array([res(v) for v in (u[1:] + u[:-1]) / 2]))])
        n = max(1, math.ceil(c[-1] - 0.05))
        out += [float(np.interp(c[-1] * k / n, c, u)) for k in range(1, n)] + [b]
    for _ in range(30):                                                 # split what is too wide beside a narrow one
        d = np.diff(out)
        bad = [k for k in range(len(d)) if (k and d[k] > ratio * d[k - 1]) or (k + 1 < len(d) and d[k] > ratio * d[k + 1])]
        if not bad:
            break
        k = max(bad, key=lambda i: d[i])
        out.insert(k + 1, (out[k] + out[k + 1]) / 2)
    return np.array(out)


class Model:
    def __init__(self, kind, copper=None, over=None):
        self.kind = kind
        d = json.load(open(copper or os.path.join(BASE, "copper.json")))
        self.pads = {}
        for p in d["pads"]:
            k = "%s.%s" % (p["ref"], p["num"])
            b = p["box"]
            if k in self.pads and self.pads[k]["layer"] == p["layer"]:  # two lands with one number: the box round both
                o = self.pads[k]["box"]
                p = dict(p, box=[min(o[0], b[0]), min(o[1], b[1]), max(o[2], b[2]), max(o[3], b[3])])
            elif k in self.pads and p["layer"] != "F.Cu":
                continue
            self.pads[k] = p
        for new, old in (("R303", "L301"), ("R304", "L302")):          # their names in the copy solved on 2026-12-24
            for k in (".1", ".2"):
                if old + k in self.pads:
                    self.pads[new + k] = self.pads.pop(old + k)
        self.vias = [v for v in d["vias"]]
        self.jack = kind == "jack"
        self.open = kind == "topopen"
        self.rect = (46.0, -6.4, PL.LENGTH, 6.4) if self.jack else WINDOWS.get(kind, (8.3, -5.4, 47.2, 5.4))
        self.ports = dict(PORTS_JACK if self.jack else PORTS_TOP)
        self.win = kind in WINDOWS
        if self.win:
            self.ports = {n: q for n, q in self.ports.items() if (self.inside(*(self.pads[s]["box"] for s in q)) if isinstance(q, tuple) else self.has(q))}
        self.over = over or {}
        r = box(*self.rect)
        got = {}
        for layer, net, (o, holes), what in d["shapes"]:
            if not self.jack and layer != "F.Cu":
                continue
            g = Polygon(o, holes)
            g = (g if g.is_valid else g.buffer(0)).intersection(r)
            if not g.is_empty:
                got.setdefault((layer, net), []).append(g)
        self.copper = {k: unary_union(v).simplify(0.004) for k, v in got.items()}

    def inside(self, *boxes):
        x0, y0, x1, y1 = self.rect
        return all(x0 + 0.1 < b[0] and b[2] < x1 - 0.1 and y0 + 0.1 < b[1] and b[3] < y1 - 0.1 for b in boxes)

    def has(self, ref):
        return self.inside(self.pads[ref + ".1"]["box"], self.pads[ref + ".2"]["box"])

    # ---- where the ports are
    def gap(self, s, g):
        """The box between a signal pad and a ground pad that face each other: (x0, y0, x1, y1), direction, +1 when the ground lies on the greater side."""
        a, b = self.pads[s]["box"], self.pads[g]["box"]
        assert self.pads[g]["net"] == "GND", (s, g, self.pads[g]["net"])
        ox, oy = min(a[2], b[2]) - max(a[0], b[0]), min(a[3], b[3]) - max(a[1], b[1])
        if oy > 0.05:
            y0, y1 = max(a[1], b[1]), min(a[3], b[3])
            return ((a[2], y0, b[0], y1), "x", 1) if a[2] <= b[0] + 1e-6 else ((b[2], y0, a[0], y1), "x", -1)
        assert ox > 0.05, (s, g, a, b)
        x0, x1 = max(a[0], b[0]), min(a[2], b[2])
        return ((x0, a[3], x1, b[1]), "y", 1) if a[3] <= b[1] + 1e-6 else ((x0, b[3], x1, a[1]), "y", -1)

    def part(self, ref):
        """A two-ended part: middle, direction, half pitch, body (length, width, height)."""
        a, b = self.pads[ref + ".1"]["at"], self.pads[ref + ".2"]["at"]
        k = 0 if abs(a[0] - b[0]) > abs(a[1] - b[1]) else 1
        big = abs(a[k] - b[k]) > 0.8
        return ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), k, (b[k] - a[k]) / 2, (1.0, 0.5, 0.45) if big else (0.6, 0.3, 0.28)

    # ---- mesh
    def lines(self):
        """The mesh lines wanted, the important first. A copper edge has to lie a sixth of a step outside a line, and never near the middle between two: there
        the edge is metal for the electric field and none for the current, and a 50 ohm line came out at 47 ohm and a fifth too slow (test())."""
        x, y = [], []
        sixth = lambda c, w, g: [c + k * v for k in (-1, 1) for v in (w / 2 - 0.015, w / 2 + 0.075, w / 2 + g - 0.075, w / 2 + g + 0.015)]      # noqa: E731
        lane = lambda c: [c + k * v for k in (-1, 1) for v in (0.12, 0.21, 0.27, 0.35, 0.425)]     # lines 0.25 to 0.32 wide in one row    # noqa: E731
        if self.jack:
            y += [k * v for k in (-1, 1) for v in (0.735, 0.825, 1.425, 1.515)] + lane(2.35) + [0.0]
            x += sixth(47.1, 0.32, 0.25) + [47.785, 47.875, 47.3, 53.0]
        else:
            y += lane(2.75) + lane(-3.4) + sixth(0.77, 0.32, 0.25) + [-2.5 + 0.12, -2.5 - 0.12, -3.3 + 0.12]
            x += sixth(28.3, 0.32, 0.25) + sixth(44.2, 0.32, 0.25)
        if self.win:
            x, y = [v for v in x if self.rect[0] < v < self.rect[2]], [v for v in y if self.rect[1] < v < self.rect[3]]
        for n, q in self.ports.items():                                 # the ports' gaps, then their widths
            if isinstance(q, tuple):
                (x0, y0, x1, y1), d, _ = self.gap(*q)
                (x if d == "x" else y).extend([x0, x1] if d == "x" else [y0, y1])
        for n, q in self.ports.items():
            if isinstance(q, tuple):
                (x0, y0, x1, y1), d, _ = self.gap(*q)
                (y if d == "x" else x).extend([y0, y1] if d == "x" else [x0, x1])
        return x, y

    def build(self, CSX, FDTD, excite, res=0.1):
        x0, y0, x1, y1 = self.rect
        pec = CSX.AddMetal("PEC")
        kappa = lambda er: 2 * math.pi * F0 * 8.854e-12 * er * TAND     # noqa: E731
        nx, ny = self.lines()
        W = 5.0 if self.open else 0
        X0, X1 = x0 - 3.2, x1 + (3.2 if not self.jack else 0)
        Y0, Y1 = (-WALL - W, WALL + W)
        if self.jack:
            Y0, Y1, X1 = -6.9, 6.9, PL.LENGTH + 9.0                   # the shell's nose, mech/shell.py
        fine = lambda lo, hi: (lambda v: min(0.35, res + 0.25 * max(0, lo - v, v - hi)))     # noqa: E731
        e0, e1 = (y0, y1) if self.win else (-5.7, 5.7)
        if self.win:                                                    # the wall of the shell where the window reaches it, else a wall in the ground copper
            Y0, Y1 = (max(Y0, y0 - 0.45), min(Y1, y1 + 0.45))
        xs, ys = grade(nx + [x0, x1], X0, X1, fine(x0, x1), 0.045), grade(ny + [e0, e1], Y0, Y1, fine(e0, e1), 0.045)
        z = {"F.Cu": (SUB, ZT)}
        if self.jack:
            zz, bot = SUB, []
            for name, k, t in stack.STACKUP[1:]:                        # downward from the top laminate
                if k == "copper":
                    z[name] = (zz - t, zz)
                else:
                    bot.append((zz - t, zz, stack.ER["prepreg" if "prepreg" in (t, k) or k == "prepreg" else "core"]))
                zz -= t
            zb = zz
            for k, (a, b, er) in enumerate(bot):
                CSX.AddMaterial("lam%d" % k, epsilon=er, kappa=kappa(er)).AddBox([X0, -PL.NOSE_W / 2, a - 0.008], [PL.LENGTH, PL.NOSE_W / 2, b + 0.008], priority=1)
            ax = ZT + 0.38                                              # the pin lies on its pad
            zc = sorted({round(v, 4) for n, (a, b) in z.items() for v in ((a + b) / 2,)} - {round((SUB + ZT) / 2, 4)})
            zneed = [SUB, ZT] + [round(v, 4) for v in zc] + [ax, ax + 0.38, ax + 2.05, ax - 2.05, ax + 4.76, zb]
            zl, zh = zb - 2.2, ZT + LID + 1.2
            zs = grade(zneed, zl, zh, lambda v: min(0.35, 0.1 + 0.25 * max(0, zb - 0.1 - v, v - ZT - 0.8)), 0.03)
        else:
            CSX.AddMaterial("lam", epsilon=stack.ER["prepreg"], kappa=kappa(4.4)).AddBox([X0, max(Y0, -5.7), 0], [X1, min(Y1, 5.7), SUB], priority=1)
            zh = ZT + (6.0 if self.open else LID)
            zs = grade([SUB / 4, SUB / 2, SUB * 3 / 4, SUB, ZT, ZT + 0.07, ZT + 0.21, ZT + 0.35], 0, zh, lambda v: 0.055 if v <= SUB else min(0.4, 0.075 + 0.3 * max(0, v - ZT - 0.35)), 0.03)
        g = CSX.GetGrid()
        g.SetDeltaUnit(1e-3)
        for a, v in (("x", xs), ("y", ys), ("z", zs)):
            g.SetLines(a, v)
        near = lambda v, s: float(s[np.argmin(abs(s - v))])             # noqa: E731
        for (layer, net), g in self.copper.items():
            a, b = z[layer]
            for q in simple(g):
                p = np.array(q.exterior.coords)[:-1].T
                if layer == "F.Cu":
                    pec.AddLinPoly([list(p[0]), list(p[1])], norm_dir="z", elevation=a, length=b - a, priority=10)
                else:
                    pec.AddPolygon([list(p[0]), list(p[1])], norm_dir="z", elevation=near((a + b) / 2, zs), priority=10)
        if self.jack:                                                   # the planes run on to the left, through the absorber
            for layer in ("In1.Cu", "In2.Cu", "In3.Cu", "In4.Cu", "B.Cu"):
                zz = near(sum(z[layer]) / 2, zs)
                pec.AddBox([X0, -5.2, zz], [x0 + 0.02, 5.2, zz], priority=9)
        low = near(sum(z["B.Cu"]) / 2, zs) if self.jack else 0.0
        for net, vx, vy, size, drill in self.vias:
            if not (x0 + 0.05 < vx < x1 - 0.05 and y0 < vy < y1):
                continue
            ix, iy, h = near(vx, xs), near(vy, ys), 0.07
            if net == "GND":
                pec.AddBox([ix - h, iy - h, low], [ix + h, iy + h, ZT], priority=20)
            elif not self.jack:                                         # a line that goes on elsewhere: a loss instead of a resonance
                R = 5.0 if net in ("3V0", "3V3", "VHOST") else 50.0
                CSX.AddLumpedElement("v%d" % len(CSX.GetAllProperties()), ny=2, caps=True, R=R).AddBox([ix - h, iy - h, 0], [ix + h, iy + h, SUB], priority=20)

        def body(ref, kind, value=None, port=None):
            (cx, cy), k, hp, (L, wd, H) = self.part(ref)
            c = [cx, cy]
            g = 0.09 if L < 0.8 else 0.15
            sm = xs if k == 0 else ys
            ga, gb = near(c[k] - g, sm), near(c[k] + g, sm)
            if gb - ga < 1e-3:
                gb = float(sm[np.argmin(abs(sm - ga)) + 1])
            ot = ys if k == 0 else xs
            w0, w1 = near(c[1 - k] - wd / 2, ot), near(c[1 - k] + wd / 2, ot)
            za, zb_ = near(ZT + 0.07, zs), near(ZT + 0.21, zs)

            def bx(p, u0, u1, h0, h1, pr):
                s, e = [0, 0, h0], [0, 0, h1]
                s[k], e[k], s[1 - k], e[1 - k] = u0, u1, w0, w1
                p.AddBox(s, e, priority=pr)
            for sg, ge in ((-1, ga), (1, gb)):
                e1 = c[k] + sg * L / 2
                bx(pec, min(e1, e1 - sg * 0.15), max(e1, e1 - sg * 0.15), ZT, ZT + H, 30)
                bx(pec, min(e1, ge), max(e1, ge), za, zb_, 30)
            if kind == "short":
                bx(pec, ga, gb, za, zb_, 30)
            elif kind == "C":
                bx(CSX.AddLumpedElement("C" + ref, ny=k, caps=True, C=value), ga, gb, za, zb_, 31)
            elif kind == "R":
                bx(CSX.AddLumpedElement("R" + ref, ny=k, caps=True, R=value), ga, gb, za, zb_, 31)
            else:                                                       # a port: from pad 1's end to pad 2's
                s, e = [0, 0, za], [0, 0, zb_]
                s[k], e[k] = (ga, gb) if hp > 0 else (gb, ga)
                s[1 - k], e[1 - k] = w0, w1
                return FDTD.AddLumpedPort(port, 50.0, s, e, "xy"[k], excite=1.0 if port == excite else 0, priority=50)
        if not self.jack:
            for r in SHORTS if not self.win else [r for r in SHORTS if self.has(r)]:
                body(r, "short")
            for r in BLOCKS if not self.win else [r for r in BLOCKS if self.has(r)]:
                body(r, "C", self.over.get(r, BLOCK))
            for r, v in RES.items():
                if not self.win or self.has(r):
                    body(r, "R", v)
        out, num = {}, {n: k + 1 for k, n in enumerate(self.ports)}
        ex = excite
        excite = num.get(excite, excite)
        for n, q in self.ports.items():
            if isinstance(q, tuple):
                (gx0, gy0, gx1, gy1), d, sg = self.gap(*q)
                k = "xy".index(d)
                lo, hi = [gx0, gy0], [gx1, gy1]
                ms = (xs, ys)
                a, b = near(lo[k], ms[k]), near(hi[k], ms[k])
                w0, w1 = near(lo[1 - k], ms[1 - k]), near(hi[1 - k], ms[1 - k])
                if w1 - w0 < 1e-3:
                    w1 = float(ms[1 - k][np.argmin(abs(ms[1 - k] - w0)) + 1])
                for u0, u1 in ((a - 0.1, a), (b, b + 0.1)):             # metal up to the port's ends, whatever the mesh did to the pads
                    s, e = [0, 0, SUB], [0, 0, ZT]
                    s[k], e[k], s[1 - k], e[1 - k] = u0, u1, w0, w1
                    pec.AddBox(s, e, priority=12)
                s, e = [0, 0, SUB], [0, 0, ZT]
                s[k], e[k] = (a, b) if sg > 0 else (b, a)
                s[1 - k], e[1 - k] = w0, w1
                out[n] = FDTD.AddLumpedPort(num[n], 50.0, s, e, d, excite=1.0 if n == ex else 0, priority=50)
            elif q == "coax":
                out[n] = self.coax(CSX, FDTD, pec, num[n], ax, zs, X1, zb, n == ex)
            else:
                out[n] = body(q, "port", port=num[n])
        self.info = dict(cells=len(xs) * len(ys) * len(zs), grid=[len(xs), len(ys), len(zs)], least=[round(float(min(np.diff(v))), 4) for v in (xs, ys, zs)],
                         ratio=[round(float(max(max(np.diff(v)[1:] / np.diff(v)[:-1]), max(np.diff(v)[:-1] / np.diff(v)[1:]))), 2) for v in (xs, ys, zs)])
        return out

    def coax(self, CSX, FDTD, pec, num, ax, zs, X1, zb, ex):
        """Amphenol 132289: flange 1.65 thick against the board's edge, legs above and below the board, the pin on its pad, PTFE to the far end."""
        L, sq = PL.LENGTH, 9.52 / 2
        pec.AddBox([L, -sq, ax - 3.96], [L + 1.65, sq, ax + 3.96], priority=30)
        for sy in (-1, 1):
            c = sy * 4.25
            pec.AddBox([L - 4.75, c - 0.51, ZT], [L, c + 0.51, ZT + 1.02], priority=31)
            pec.AddBox([L - 4.75, c - 0.51, zb - 0.57 - 1.02], [L, c + 0.51, zb], priority=31)     # the 0.57 mm shims are in it
        pec.AddBox([L + 1.7, -6.9, zs[0]], [L + 4.7, 6.9, zs[-1]], priority=29)      # the shell's front wall
        CSX.AddMaterial("PTFE", epsilon=2.05).AddCylinder([L, 0, ax], [X1, 0, ax], radius=2.05, priority=35)
        pec.AddCylinder([L - 4.75, 0, ax], [L + 0.08, 0, ax], radius=0.38, priority=57)
        return FDTD.AddCoaxialPort(num, pec, None, [X1, 0, ax], [L, 0, ax], "x", 0.635, 2.05, 2.45, excite=1.0 if ex else 0, FeedShift=2.9, MeasPlaneShift=6.5, priority=40)

    # ---- a run
    def file(self, n):
        return os.path.join(BASE, "raw_" + self.kind, n + ".npz")

    def run(self, n, threads=10, nrts=60000, end=1e-5):
        from CSXCAD import ContinuousStructure
        from openEMS import openEMS
        os.makedirs(os.path.dirname(self.file(n)), exist_ok=True)
        sim = os.path.join(BASE, "tmp", "%s_%s_%d" % (self.kind, n, os.getpid()))
        shutil.rmtree(sim, ignore_errors=True)
        os.makedirs(sim)
        FDTD = openEMS(NrTS=nrts, EndCriteria=end)
        FDTD.SetGaussExcite(5.5e9, 4.5e9, dc_free=True)
        side = "PML_8" if self.open else "PEC"
        FDTD.SetBoundaryCond(["PML_8", "PML_8", side, side] + (["PEC", "PEC"] if self.jack else ["PEC", side]))
        CSX = ContinuousStructure()
        FDTD.SetCSX(CSX)
        t = time.time()
        ports = self.build(CSX, FDTD, n)
        if threads == 0:
            shutil.rmtree(sim, ignore_errors=True)
            return self.info
        FDTD.Run(sim, cleanup=True, numThreads=threads, verbose=0)
        f = np.arange(2e9, 10.001e9, 0.05e9)
        f = np.sort(np.append(f, [5.575e9, F0]))
        out = {}
        for m, p in ports.items():
            p.CalcPort(sim, f, ref_impedance=50)
            out[m + "_i"], out[m + "_r"] = p.uf_inc, p.uf_ref
        a = out[n + "_i"]
        S = {m: out[m + "_r"] / a for m in ports}
        ut = np.asarray(ports[n].ut_tot) if hasattr(ports[n], "ut_tot") else np.zeros(2)
        self.info.update(seconds=round(time.time() - t), tail_db=round(float(20 * np.log10(np.abs(ut[-40:]).max() / (np.abs(ut).max() + 1e-30) + 1e-12)), 1))
        np.savez_compressed(self.file(n), f=f, names=list(ports), info=json.dumps(self.info), back=np.array([out[m + "_i"] / a for m in ports]), S=np.array([S[m] for m in ports]))
        shutil.rmtree(sim, ignore_errors=True)
        return self.info


def test(a):
    """The impedance and length of plain lines on the model's own mesh at 5.8 GHz: on the lower lane (y 2.75, 0.32 and 0.28 wide) and one down the board (x 28.3)."""
    from CSXCAD import ContinuousStructure
    from openEMS import openEMS
    M = Model("top")
    c_ = float(os.environ.get("ENDCELL", "0.12"))
    END = lambda a, b: grade([a + 3.2, b - 3.2], a, b, lambda v: 0.12 if a + 3.2 < v < b - 3.2 else c_, 0.04)      # noqa: E731
    for w, gap, along in [((0.32, 0.25, "x"), (0.28, 0.2, "x"), (0.32, 0.25, "y"))[int(k)] for k in a or "012"]:
        nx, ny = M.lines()
        fine = lambda lo, hi: (lambda v: min(0.35, 0.1 + 0.25 * max(0, lo - v, v - hi)))      # noqa: E731
        if along == "x":
            xs, ys = END(14, 27), grade(ny + [-5.7, 5.7], -WALL, WALL, fine(-5.7, 5.7), 0.045)
        else:
            xs, ys = grade([v for v in nx if 24 < v < 33], 24, 33, fine(8, 47), 0.045), END(-5, 8)
        zs = grade([SUB / 4, SUB / 2, SUB * 3 / 4, SUB, ZT, ZT + 0.07, ZT + 0.21, ZT + 0.35], 0, ZT + LID, lambda v: 0.055 if v <= SUB else min(0.4, 0.075 + 0.3 * max(0, v - ZT - 0.35)), 0.03)
        FDTD = openEMS(NrTS=8000, EndCriteria=1e-3)
        FDTD.SetGaussExcite(5.5e9, 4.5e9, dc_free=True)
        FDTD.SetBoundaryCond(["PML_8", "PML_8", "PEC", "PEC", "PEC", "PEC"] if along == "x" else ["PEC", "PEC", "PML_8", "PML_8", "PEC", "PEC"])
        CSX = ContinuousStructure()
        FDTD.SetCSX(CSX)
        CSX.AddMaterial("lam", epsilon=4.4).AddBox([xs[0], ys[0], 0], [xs[-1], ys[-1], SUB], priority=1)
        pec, g = CSX.AddMetal("PEC"), CSX.GetGrid()
        g.SetDeltaUnit(1e-3)
        for q, v in (("x", xs), ("y", ys), ("z", zs)):
            g.SetLines(q, v)
        c = 2.75 if along == "x" else 28.3
        o = (ys if along == "x" else xs)
        for u0, u1, pr in ((c - w / 2, c + w / 2, 12), (o[0], c - w / 2 - gap, 10), (c + w / 2 + gap, o[-1], 10)):
            p0, p1 = ([xs[0], u0, SUB], [xs[-1], u1, ZT]) if along == "x" else ([u0, ys[0], SUB], [u1, ys[-1], ZT])
            q = [[p0[0], p1[0], p1[0], p0[0]], [p0[1], p0[1], p1[1], p1[1]]]
            pec.AddLinPoly(q, norm_dir="z", elevation=SUB, length=CU, priority=pr)
        m = [xs, ys]["xy".index(along)]
        for v in m[::6]:                                                # stitching, both sides
            for u in (c - w / 2 - gap - 0.3, c + w / 2 + gap + 0.3):
                k = float(o[np.argmin(abs(o - u))])
                p = [v, k] if along == "x" else [k, v]
                pec.AddBox([p[0] - 0.06, p[1] - 0.06, 0], [p[0] + 0.06, p[1] + 0.06, ZT], priority=20)
        P = []
        for k, (far, sh) in enumerate(((m[0], 1), (m[-1], -1))):
            mid = m[len(m) // 2]
            s, e = ([far, c - w / 2, SUB], [mid, c + w / 2, 0]) if along == "x" else ([c - w / 2, far, SUB], [c + w / 2, mid, 0])
            P.append(FDTD.AddMSLPort(k + 1, pec, s, e, along, "z", excite=1 if k == 0 else 0, FeedShift=1.5, MeasPlaneShift=4.0, priority=50))
            for prop in P[-1].port_props:                               # the strip is thick: the current probes span it
                if "_it" in prop.GetName():
                    for prim in prop.GetAllPrimitives():
                        u, v = list(prim.GetStart()), list(prim.GetStop())
                        u[2], v[2] = SUB, ZT
                        prim.SetStart(u)
                        prim.SetStop(v)
        sim = os.path.join(BASE, "tmp", "test_%s_%d" % (along, os.getpid()))
        shutil.rmtree(sim, ignore_errors=True)
        os.makedirs(sim)
        FDTD.Run(sim, cleanup=True, numThreads=4, verbose=0)
        fq = np.array([3e9, F0, 8e9])
        for q in P:
            q.CalcPort(sim, fq)
        d = abs(P[1].measplane_shift - 0) if False else (m[-1] - m[0]) - 8.0
        ph = np.unwrap(np.angle(P[0].uf_tot / P[1].uf_tot))
        ph = np.where(ph < 0, ph + 2 * math.pi, ph)
        print("  Z", np.round(P[0].Z_ref, 1), "er(beta)", np.round((np.real(P[0].beta) * 3e8 / 2 / math.pi / fq) ** 2, 2), "er(port to port)", np.round((ph / d * 1e3 * 3e8 / 2 / math.pi / fq) ** 2, 2),
              "v/i at port 2", np.round(np.abs(P[1].uf_tot / P[1].if_tot), 1), "ref1", np.round(np.abs(P[0].uf_ref / P[0].uf_inc), 3), flush=True)
        print("%.2f mm line, %.2f gap, along %s: %.1f ohm, er_eff %.2f" % (w, gap, along, np.real(P[0].Z_ref[1]), (np.real(P[0].beta[1]) * 3e8 / 2 / math.pi / F0) ** 2), flush=True)
        shutil.rmtree(sim, ignore_errors=True)


def one(kind, n, thr):
    """A child process under a watch: a run whose energy climbs 22 dB over its least is stopped."""
    os.makedirs(os.path.join(BASE, "log"), exist_ok=True)
    log = os.path.join(BASE, "log", "%s_%s.txt" % (kind, n))
    c = subprocess.Popen(["nice", "-n", "19", sys.executable, "-u", os.path.abspath(__file__), "child", kind, n, str(thr)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    least, peak, why = None, -1.0, ""
    with open(log, "w") as f:
        for ln in c.stdout:
            f.write(ln)
            f.flush()
            m = re.search(r"Energy: ~([\d.e+-]+)", ln)
            if m:
                e = float(m[1])
                peak = max(peak, e) if least is None else peak
                if e < peak / 2:
                    least = min(e, least or e)
                if least and e > 160 * least or e != e:
                    why = "unstable"
                    c.kill()
                    break
    c.wait()
    last = [ln for ln in open(log) if ln.startswith("{")]
    return why or (last[-1].strip() if last and not c.returncode else "FAILED: " + open(log).read()[-500:])


def main(a):
    if a[0] == "export":
        import kienv
        r = subprocess.run(list(kienv.python()) + [os.path.join(HERE, "export.py"), os.path.join(BASE, "board.kicad_pcb"), os.path.join(BASE, "copper.json")], capture_output=True, text=True)
        print(r.stdout[-300:], r.stderr[-300:] if r.returncode else "")
    elif a[0] == "dry":
        m = Model(a[1])
        print(m.run(next(iter(m.ports)), threads=0), len(m.ports), "ports")
    elif a[0] == "test":
        test(a[1:])
    elif a[0] == "child":
        print("\n" + json.dumps(Model(a[1]).run(a[2], int(a[3]))), flush=True)
    elif a[0] == "run":
        m = Model(a[1])
        want = a[3:] or DRIVE.get(a[1]) or list(m.ports)
        for n in want:
            if not os.path.exists(m.file(n)):
                print(time.strftime("%H:%M"), a[1], n, one(a[1], n, int(a[2])), flush=True)
        print("ALL DONE", len([n for n in want if os.path.exists(m.file(n))]), "of", len(want), flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
