#!/usr/bin/env python3
"""docs/images/floorplan.png: the two sides of hardware/RabbitEars.kicad_pcb as placed, both seen from above, coloured by block,
with the 5.8 GHz connections drawn straight. Read from the board file, not from the placement table.

    ~/.local/micromamba/envs/em/bin/python tools/floorplan_picture.py        (any Python with matplotlib)
"""
import json
import math
import os
import re
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt                                         # noqa: E402
from matplotlib.patches import Rectangle                                # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "gen"))
import place as P                                                       # noqa: E402

OX, OY = 120.0, 80.0
COLOR = {"host": "#8a6d1f", "common chain": "#2f6db3", "transmit": "#c0392b", "receive": "#2e8b57", "IF": "#7d5ba6", "control": "#6b7280", "supplies": "#c77d1e"}
fp = json.load(open(os.path.join(ROOT, "build", "floorplan.json")))
parts = json.load(open(os.path.join(ROOT, "build", "model.json")))["parts"]
pads, nets = [], {}
text = open(os.path.join(ROOT, "hardware", "RabbitEars.kicad_pcb")).read()
for blk in text.split("\n\t(footprint ")[1:]:
    ref = re.search(r'"Reference" "([^"]+)"', blk).group(1)
    at = re.search(r"\n\t\t\(at ([-\d.]+) ([-\d.]+)(?: ([-\d.]+))?\)", blk)
    x, y, r = float(at[1]) - OX, float(at[2]) - OY, math.radians(float(at[3] or 0))
    for p in blk.split("\n\t\t(pad ")[1:]:
        q = re.search(r'\(at ([-\d.]+) ([-\d.]+)(?: ([-\d.]+))?\)\s*\(size ([-\d.]+) ([-\d.]+)\)', p)
        px, py, pr, w, h = float(q[1]), float(q[2]), float(q[3] or 0), float(q[4]), float(q[5])
        cx, cy = x + px * math.cos(r) + py * math.sin(r), y - px * math.sin(r) + py * math.cos(r)
        if round(pr / 90) % 2:
            w, h = h, w
        lay = re.search(r'\(layers ([^)]*)\)', p)[1]
        net = re.search(r'\(net (?:\d+ )?"([^"]*)"\)', p)
        num = p.split('"')[1]
        side = "B" if "B.Cu" in lay else "T" if "F.Cu" in lay else None
        if side and num:
            pads.append((side, ref, cx, cy, w, h))
            if net:
                nets.setdefault(net[1], []).append((ref, cx, cy))

half = [(0, -P.TONGUE[1] / 2), (P.TONGUE[0], -P.TONGUE[1] / 2), (P.TONGUE[0], -P.BODY_W / 2), (P.BEZEL, -P.BODY_W / 2), (P.BEZEL, -P.NOSE_W / 2), (P.LENGTH, -P.NOSE_W / 2)]
edge = half + [(x, -y) for x, y in reversed(half)] + half[:1]
fig, axs = plt.subplots(2, 1, figsize=(15.5, 9.2), dpi=130)
for ax, side, name in zip(axs, "TB", ("Top", "Underside, seen through the board from above")):
    ax.add_patch(plt.Polygon(edge, closed=True, fc="#f3f5ef", ec="#222", lw=1.4))
    if side == "B":
        ax.add_patch(Rectangle(P.HEAT[:2], P.HEAT[2] - P.HEAT[0], P.HEAT[3] - P.HEAT[1], fc="#f6d5cf", ec="#c0392b", lw=0.8, ls="--"))
        ax.text((P.HEAT[0] + P.HEAT[2]) / 2, (P.HEAT[1] + P.HEAT[3]) / 2, "bare: the PA's\nheat to the shell", ha="center", va="center", fontsize=6.5, color="#7b241c")
    for s, ref, x, y, w, h in pads:
        if s == side:
            ax.add_patch(Rectangle((x - w / 2, y - h / 2), w, h, fc="#d9b44a", ec="none"))
    for ref, (x0, y0, x1, y1) in fp["courtyard"].items():
        if P.AT[ref][3] != side:
            continue
        k = COLOR[parts[ref]["block"]]
        ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc=k, ec=k, alpha=0.30, lw=0.6))
        big = min(x1 - x0, y1 - y0) > 1.3
        label = ref + ("\n" + parts[ref]["value"].replace("DEA165538BT-", "").replace("SN74LVC", "")[:11] if big and ref not in ("J1", "J2") else "")
        ax.text((x0 + x1) / 2, (y0 + y1) / 2, label, ha="center", va="center", fontsize=6.4 if big else 4.6, color="#111", rotation=90 if (y1 - y0) > 1.3 * (x1 - x0) else 0)
    if side == "T":
        for n in fp["lines"]:
            q = [p for p in nets[n]]
            done, todo = q[:1], q[1:]
            while todo:
                d, a, b = min((math.dist(a[1:], b[1:]), a, b) for a in done for b in todo)
                ax.plot([a[1], b[1]], [a[2], b[2]], color="#d10f3a", lw=1.5, solid_capstyle="round", zorder=5)
                done.append(b)
                todo.remove(b)
        ax.add_patch(Rectangle((P.LENGTH, -4.76), 1.65, 9.52, fc="#e4d19a", ec="#555", lw=0.7))
        ax.add_patch(Rectangle((P.LENGTH + 1.65, -3.2), 6.0, 6.4, fc="#e4d19a", ec="#555", lw=0.7))
        ax.text(P.LENGTH + 4.6, 0, "SMA", ha="center", va="center", fontsize=8)
    ax.axvline(P.BEZEL, color="#444", lw=0.9, ls=":")
    ax.text(P.BEZEL + 0.15, 7.25, "cage ends", fontsize=7, color="#444", va="center")
    ax.set_xlim(-1, P.LENGTH + 8.2)
    ax.set_ylim(7.6, -7.4)
    ax.set_aspect("equal")
    ax.set_title(name, loc="left", fontsize=10)
    ax.set_xlabel("mm from the contacts' edge", fontsize=8)
    ax.tick_params(labelsize=7)
hand = [Rectangle((0, 0), 1, 1, fc=v, alpha=0.4) for v in COLOR.values()] + [plt.Line2D([], [], color="#d10f3a", lw=1.5)]
fig.legend(hand, list(COLOR) + ["5.8 GHz, straight"], loc="upper right", ncol=8, fontsize=8, frameon=False)
fig.tight_layout(rect=(0, 0, 1, 0.97))
out = os.path.join(ROOT, "docs", "images", "floorplan.png")
os.makedirs(os.path.dirname(out), exist_ok=True)
fig.savefig(out)
print(out)
