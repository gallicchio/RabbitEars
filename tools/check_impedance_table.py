#!/usr/bin/env python3
"""check_impedance_table.py - the impedance table sent to the fab must say what the copper is: width, gap and stack-up.

    python3 check_impedance_table.py BOARD.kicad_pcb TABLE.txt|GERBERS.zip [FABRICATION_NOTES.txt] [--nets 0.3=REGEX]     exit 0: ok; 1: a FAIL for each fault
    python3 check_impedance_table.py --self-test                                                                          planted faults must be found

RabbitEars, 2026-12-25: a 50 ohm line was chosen as 0.32 mm beside ground at 0.25 mm. The pour was then filled at 0.20 mm, the table still said 0.25, and the
generator's own check compared only the width. JLCPCB's engineers measured the Gerbers (12.6 mil, 7.9 mil), found the impedance off, and the order waited for an answer.

It reads the filled copper of the saved board, not the design rules. For each row of the table it looks sideways from every such track, each 0.2 mm, and takes the
median distance to the pour (a single line) or to the other line (a row that says pair or differential). It fails when
  - the row's width is on no track of its layer;
  - the median gap is more than 0.015 mm from the table's;
  - the table names another stack-up than the "Layer Stackup" line of the order notes, or none.
A row: a line of the table with a layer's name (F.Cu, In2.Cu, ...), then the width, then the gap (or "-"), both in mm with a decimal point, and "ohm" or "+-10%" somewhere.
Limits: tracks of the same width that are not controlled count too, unless --nets says which nets are meant. It does not know the impedance: solve or look up
the width AND the gap that are drawn (JLCPCB's own calculator is what its engineers use). Standard library only; copy it into a board's tools/.
"""
import collections
import math
import os
import re
import sys
import zipfile

FAR, STEP, TOL = 1.5, 0.2, 0.015                                        # mm: how far to look, how often, how far off is a fault
LAYER = r"\b(F|B|In\d+)\.Cu\b"
STACK = r"JLC\d{5}[A-Z]?-[0-9A-Z]+"


def arc(a, m, b):
    """Three points of an arc as short chords."""
    d = 2 * (a[0] * (m[1] - b[1]) + m[0] * (b[1] - a[1]) + b[0] * (a[1] - m[1]))
    if abs(d) < 1e-9:
        return [a, b]
    s = [p[0] ** 2 + p[1] ** 2 for p in (a, m, b)]
    cx = (s[0] * (m[1] - b[1]) + s[1] * (b[1] - a[1]) + s[2] * (a[1] - m[1])) / d
    cy = (s[0] * (b[0] - m[0]) + s[1] * (a[0] - b[0]) + s[2] * (m[0] - a[0])) / d
    r = math.hypot(a[0] - cx, a[1] - cy)
    t0, tm, t1 = (math.atan2(p[1] - cy, p[0] - cx) for p in (a, m, b))
    turn = (t1 - t0) % (2 * math.pi)
    if (tm - t0) % (2 * math.pi) > turn:
        turn -= 2 * math.pi
    n = max(2, int(abs(turn) * r / 0.2))
    return [(cx + r * math.cos(t0 + turn * k / n), cy + r * math.sin(t0 + turn * k / n)) for k in range(n + 1)]


def read(text):
    """tracks: (layer, net, width, a, b); fills: (layer, net, points)."""
    tracks, fills = [], []
    pt = r"\((?:start|mid|end) ([-\d.]+) ([-\d.]+)\)"
    for m in re.finditer(r"\n\t\((segment|arc)\n(.*?)\n\t\)", text, flags=re.S):
        b = m[2]
        p = [(float(x), float(y)) for x, y in re.findall(pt, b)]
        layer, net, w = re.search(r'\(layer "([^"]+)"', b)[1], re.search(r'\(net ("[^"]*"|\d+)', b), float(re.search(r"\(width ([\d.]+)\)", b)[1])
        p = arc(*p) if m[1] == "arc" else p
        tracks += [(layer, net[1].strip('"') if net else "", w, u, v) for u, v in zip(p, p[1:]) if u != v]
    for z in re.finditer(r"\n\t\(zone\n(.*?)\n\t\)", text, flags=re.S):
        net = re.search(r'\(net_name "([^"]*)"', z[1]) or re.search(r'\(net "?([^")]*)"?\)', z[1])
        for f in re.finditer(r'\(filled_polygon\s*\(layer "([^"]+)"\)(.*?)\n\t\t\)', z[1], flags=re.S):
            fills.append((f[1], net[1] if net else "", [(float(x), float(y)) for x, y in re.findall(r"\(xy ([-\d.]+) ([-\d.]+)\)", f[2])]))
    return tracks, fills


class Grid:
    """Edges by square millimetre."""
    def __init__(self):
        self.cell = collections.defaultdict(list)

    def add(self, a, b, what):
        n = max(1, int(math.dist(a, b) / 0.5) + 1)
        for c in {(math.floor(a[0] + (b[0] - a[0]) * k / n), math.floor(a[1] + (b[1] - a[1]) * k / n)) for k in range(n + 1)}:
            self.cell[c].append((a, b, what))

    def ray(self, p, d, seen_by):
        """The nearest edge from p in direction d whose net seen_by() accepts: (distance, what)."""
        best = None
        seen = set()
        for k in range(int(FAR / 0.4) + 2):
            x, y = math.floor(p[0] + d[0] * k * 0.4), math.floor(p[1] + d[1] * k * 0.4)
            seen |= {(x + i, y + j) for i in (-1, 0, 1) for j in (-1, 0, 1)}
        for c in seen:
            for a, b, what in self.cell.get(c, ()):
                if not seen_by(what[0]):
                    continue
                ex, ey = b[0] - a[0], b[1] - a[1]
                q = d[0] * ey - d[1] * ex
                if abs(q) < 1e-12:
                    continue
                t = ((a[0] - p[0]) * ey - (a[1] - p[1]) * ex) / q
                u = ((a[0] - p[0]) * d[1] - (a[1] - p[1]) * d[0]) / q
                if 1e-6 < t <= FAR and -1e-9 <= u <= 1 + 1e-9 and (best is None or t < best[0]):
                    best = (t, what)
        return best


def partners(a, b):
    """D+ and D-, CK_P and CK_N, USB_DP and USB_DM: names that differ in one such letter."""
    d = [(x, y) for x, y in zip(a, b) if x != y]
    return len(a) == len(b) and len(d) == 1 and set(d[0]) in ({"P", "N"}, {"p", "n"}, {"P", "M"}, {"p", "m"}, {"+", "-"})


def rows(table):
    """[(line, [layers], width, gap or None, is it a pair)] of the controlled lines."""
    out = []
    for line in table.splitlines():
        size, then = r"(?<![\d.+-])\d{1,2}\.\d+", r"\s*(?:mm)?\s*(-(?!\d)|\d{1,2}\.\d+)"
        first = re.search(size + "(?=" + then + ")", line) or re.search(size, line)       # "every pair of 0.16 mm lines   0.16 mm   0.16 mm": the second is the width
        if not first or not re.search(r"\bohms?\b|Ω|\+-\s?\d+\s?%", line):
            continue
        found = list(re.finditer(LAYER, line[:first.start()]))
        if not found:
            continue
        layers = [found[0][0]]                                          # a second one counts after "and", a comma or a stroke; otherwise it is the reference
        for u, v in zip(found, found[1:]):
            if not re.fullmatch(r"\s*(\([^)]*\))?\s*(and|,|/|\+|&)\s*(L?\d+\s*\(?)?\s*", line[u.end():v.start()]):
                break
            layers.append(v[0])
        gap = re.match(then, line[first.end():])
        out.append((" ".join(line.split()), layers, float(first[0]), float(gap[1]) if gap and gap[1] != "-" else None, bool(re.search(r"pair|differential", line, re.I))))
    return out


def middle(v):
    v = sorted(v)
    return v[len(v) // 2]


def check(board, table, notes="", nets=None):
    """The faults, and what was measured. board: the .kicad_pcb's text; nets: {width: regular expression of the nets meant}."""
    bad, said = [], []
    tracks, fills = read(board)
    names = sorted(set(re.findall(STACK, table)))
    order = re.search(r"Layer Stackup[ .:]+(" + STACK + ")", notes)
    if not names:
        bad.append("the table names no stack-up")
    elif len(names) > 1:
        bad.append("the table names %d stack-ups: %s" % (len(names), ", ".join(names)))
    elif order and order[1] != names[0]:
        bad.append("the table says stack-up %s, the order notes %s" % (names[0], order[1]))
    R = rows(table)
    if not R:
        bad.append("no row of the table could be read (a layer such as F.Cu, a width, a gap, ohms)")
    pours, lines = {}, {}
    for l in {l for r in R for l in r[1]}:
        pours[l], lines[l] = Grid(), Grid()
        for layer, net, p in fills:
            if layer == l:
                for a, b in zip(p, p[1:] + p[:1]):
                    pours[l].add(a, b, (net, 0))
        for layer, net, w, a, b in tracks:
            if layer == l:
                lines[l].add(a, b, (net, w))
    for line, layers, width, gap, pair in R:
        for l in layers:
            want = next((re.compile(x) for w, x in (nets or {}).items() if abs(w - width) < 0.002), None)
            mine = [t for t in tracks if t[0] == l and abs(t[2] - width) < 0.002 and (want is None or want.search(t[1]))]
            what = "%s, %.4g mm%s" % (l, width, " pair" if pair else "")
            if not mine:
                bad.append("%s: no such track on the board" % what)
                continue
            got = []
            if pair:                                                    # only lines that have a partner by name, if any has
                names_ = {t[1] for t in mine}
                other = {x: {y for y in names_ if partners(x, y)} for x in names_}
                if any(other.values()):
                    mine = [t for t in mine if other[t[1]]]
                else:
                    other = {x: names_ - {x} for x in names_}
            for _, net, w, a, b in mine:
                ok = other[net].__contains__ if pair else lambda x: x != net        # noqa: E731, B023
                L = math.dist(a, b)
                d = ((b[1] - a[1]) / L, (a[0] - b[0]) / L)
                k = max(1, int(L / STEP))
                for i in range(k):
                    p = tuple(a[j] + (b[j] - a[j]) * (i + 0.5) / k for j in (0, 1))
                    hits = []
                    for s in (1, -1):
                        e = (d[0] * s, d[1] * s)
                        h = (lines if pair else pours)[l].ray(p, e, ok)
                        if h and (not pair or abs(h[1][1] - width) < 0.002):
                            hits.append((h[0] - w / 2 - (h[1][1] / 2 if pair else 0), net))
                    got += [min(hits)] if pair and hits else hits
            length = sum(math.dist(t[3], t[4]) for t in mine)
            got = [g for g in got if g[0] > 0.01]                       # less: tracks that touch
            off = collections.Counter(x for g, x in got if gap is not None and abs(g - gap) > TOL)
            got = [g for g, _ in got]
            if not got:
                (bad if gap is not None and length > 3 else said).append("%s: %.0f mm of line, nothing beside it within %.1f mm%s" % (what, length, FAR, "" if gap is None else ", the table says %.4g" % gap))
                continue
            m = middle(got)
            near = sum(abs(g - (gap if gap is not None else m)) <= TOL for g in got) / len(got)
            text = "%s: %.0f mm of line, gap on the board %.3f mm (median), the table says %s; %.0f %% of the places agree" % (what, length, m, "%.4g" % gap if gap is not None else "nothing", 100 * near)
            if gap is not None and abs(m - gap) > TOL:
                bad.append(text + ". Most often off: %s. If those are not controlled, say with --nets which are" % ", ".join(x for x, _ in off.most_common(4)))
            else:
                said.append(text)
    return bad, said


def table_of(path):
    if path.lower().endswith(".zip"):
        with zipfile.ZipFile(path) as z:
            n = [x for x in z.namelist() if re.search(r"impedance", x, re.I) and x.lower().endswith(".txt")]
            return z.read(n[0]).decode("utf-8", "replace") if n else ""
    return open(path, encoding="utf-8").read()


def self_test():
    def board(gap, w=0.32, pair=0.15):
        def seg(y, net, w):
            return '\n\t(segment\n\t\t(start 0 %g)\n\t\t(end 20 %g)\n\t\t(width %g)\n\t\t(layer "F.Cu")\n\t\t(net "%s")\n\t)' % (y, y, w, net)

        def fill(y0, y1):
            return '\n\t(zone\n\t\t(net "GND")\n\t\t(layer "F.Cu")\n\t\t(filled_polygon\n\t\t\t(layer "F.Cu")\n\t\t\t(pts\n\t\t\t\t(xy -1 %g) (xy 21 %g) (xy 21 %g) (xy -1 %g)\n\t\t\t)\n\t\t)\n\t)' % (y0, y0, y1, y1)
        return "(kicad_pcb" + seg(0, "ANT", w) + seg(10, "D+", 0.22) + seg(10.22 + pair, "D-", 0.22) + fill(-5, -w / 2 - gap) + fill(w / 2 + gap, 5) + "\n)\n"
    T = "Stack-up JLC06101H-7628A.\nlayer width gap ref ohm\nF.Cu (L1)  0.32 mm  0.20 mm on both sides  In1.Cu (L2)  50 ohm +-10 %\nF.Cu (L1)  0.22 mm  0.15 mm  In1.Cu  90 ohm, differential\n"
    N = "  >> Layer Stackup ............ JLC06101H-7628A      with the A\n"
    cases = [("as drawn", board(0.20), T, N, 0), ("the pour at 0.20, the table at 0.25 (RabbitEars)", board(0.20), T.replace("0.20 mm", "0.25 mm"), N, 1), ("the pour moved", board(0.25), T, N, 1),
             ("the line narrowed", board(0.20, 0.30), T, N, 1), ("the pair spread", board(0.20, pair=0.2), T, N, 1), ("another stack-up in the notes", board(0.20), T, N.replace("7628A", "7628 "), 1),
             ("no stack-up in the table", board(0.20), T.replace("JLC06101H-7628A", "as ordered"), N, 1), ("no table", board(0.20), "", N, 2), ("no gap in the table", board(0.20), T.replace("0.20 mm", "-"), N, 0),
             ("the reference named before the width", board(0.20), T.replace("F.Cu (L1)  0.32", "F.Cu (L1) In1.Cu (L2) 0.32"), N, 0),
             ("the width named twice", board(0.20), T.replace("F.Cu (L1)  0.32", "F.Cu (L1) all 0.32 mm lines  0.32").replace("0.20 mm on", "0.25 mm on"), N, 1),
             ("a stranger beside the pair", board(0.20).replace("(kicad_pcb", '(kicad_pcb\n\t(segment\n\t\t(start 0 9.7)\n\t\t(end 20 9.7)\n\t\t(width 0.22)\n\t\t(layer "F.Cu")\n\t\t(net "SLOW")\n\t)'), T, N, 0)]
    wrong = 0
    for name, b, t, n, want in cases:
        bad, _ = check(b, t, n)
        ok = len(bad) == want
        wrong += not ok
        print("%s %s: %s" % ("ok  " if ok else "WRONG", name, "; ".join(bad) or "no fault"))
    return 1 if wrong else 0


def main(argv):
    if "--self-test" in argv:
        return self_test()
    nets, files = {}, []
    it = iter(argv)
    for a in it:
        if a == "--nets":
            w, x = next(it).split("=", 1)
            nets[float(w)] = x
        else:
            files.append(a)
    if len(files) < 2:
        print(__doc__)
        return 2
    notes = files[2] if len(files) > 2 else os.path.join(os.path.dirname(os.path.abspath(files[1])), "FABRICATION_NOTES.txt")
    bad, said = check(open(files[0], encoding="utf-8").read(), table_of(files[1]), open(notes, encoding="utf-8").read() if os.path.exists(notes) else "", nets)
    for t in said:
        print("ok    " + t)
    for t in bad:
        print("FAIL  " + t)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
