#!/usr/bin/env python3
"""Does the shell's metal come near copper that is not ground? Every place within 0.45 mm of the board's faces (mech/shell.py) against the copper as laid.

    ~/.local/micromamba/envs/em/bin/python tools/check_shell.py       after gen/board.py and mech/shell.py; it reads the board as it is now"""
import json
import os
import sys

from shapely.geometry import Point, Polygon, box

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import copper_now                                                       # noqa: E402

touch = json.load(open(os.path.join(ROOT, "build", "mech_touch.json")))
cu = copper_now.load()
EDGE, SIDE = 5.7, 0.15                                                  # the board's half width; what the board may sit off its middle
bad, n = [], 0
for layer, rects in touch.items():
    for r in rects:
        y0, y1 = max(r[1], -EDGE), min(r[3], EDGE)
        if y1 - y0 < 1e-3:
            continue
        n += 1
        m = box(r[0] - SIDE, y0 - SIDE, r[2] + SIDE, y1 + SIDE)
        for la, net, (o, holes), what in cu["shapes"]:
            if la == layer and net != "GND":
                g = Polygon(o, holes)
                g = g if g.is_valid else g.buffer(0)
                if g.intersects(m):
                    bad.append((layer, net, what, [round(v, 2) for v in r]))
        for net, x, y, size, drill in cu["vias"]:
            if net != "GND" and Point(x, y).buffer(size / 2).intersects(m):
                bad.append((layer, net, "via", [round(v, 2) for v in r]))
for b in sorted(set(map(str, bad))):
    print("  near the shell:", b)
print("%d places where the shell is within 0.45 mm of the board, %d of them with a net that is not ground" % (n, len({b[3][0] for b in bad})))
sys.exit(1 if bad else 0)
