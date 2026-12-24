#!/usr/bin/env python3
"""The two drawings that go with the STEP files, from the edges that mech/shell.py leaves in build/mech_views.json: mech/RabbitEars-cover.pdf, -tray.pdf.

    freecadcmd mech/shell.py && python3 mech/drawing.py"""
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt                                         # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
D = json.load(open(os.path.join(os.path.dirname(HERE), "build", "mech_views.json")))
W, H, K = 420.0, 297.0, 2.5                                             # A3, scale 2.5:1

NOTES = {
    "cover": ["RabbitEars, part 1 of 2: COVER", "Material: aluminium 6061-T6", "Finish: as machined. No anodising, no coating, no bead blasting, do not polish",
              "General tolerance: ISO 2768 class m. Nothing tighter is needed", "Outer edges broken 0.1 to 0.2. No burrs inside", "No threads. 2 plain holes, 2.2 through",
              "The 3D file (RabbitEars-cover.step) rules for the shape", "Thinnest wall 0.65 (the two rear skirts), side walls 0.8, roof 0.8"],
    "tray": ["RabbitEars, part 2 of 2: TRAY", "Material: aluminium 6061-T6", "Finish: as machined. No anodising, no coating, no bead blasting, do not polish",
             "General tolerance: ISO 2768 class m. Nothing tighter is needed", "Outer edges broken 0.1 to 0.2. No burrs", "THREADS: 2 x M2 x 0.4, 6H, full thread 4.5 deep, drill 1.6 x 6.0 deep, from the top",
             "The 3D file (RabbitEars-tray.step) rules for the shape; the holes in it are drawn at 1.6", "Floor 0.8; two shallow pockets leave 0.5", "The small wedge under the floor (0.45 high) is wanted: it is the latch post"],
}


def dim(ax, a, b, off, text, vert=False):
    """A dimension between two values on one axis, off = where its line lies on the other."""
    kw = dict(arrowstyle="<->", lw=0.5, color="#005a9c", shrinkA=0, shrinkB=0, mutation_scale=6)
    if vert:
        ax.annotate("", (off, a), (off, b), arrowprops=kw)
        ax.text(off - 1.2, (a + b) / 2, text, fontsize=7, rotation=90, ha="right", va="center", color="#005a9c")
    else:
        ax.annotate("", (a, off), (b, off), arrowprops=kw)
        ax.text((a + b) / 2, off + 0.8, text, fontsize=7, ha="center", va="bottom", color="#005a9c")


def sheet(part):
    fig = plt.figure(figsize=(W / 25.4, H / 25.4))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, W), ax.set_ylim(0, H), ax.set_aspect("equal"), ax.set_axis_off()
    ax.plot([8, W - 8, W - 8, 8, 8], [8, 8, H - 8, H - 8, 8], "k", lw=0.8)
    where = dict(top=(30, 250), side=(30, 180), bottom=(30, 130), front=(285, 185))
    for v, (ox, oy) in where.items():
        e = D["%s %s" % (part, v)]
        xs, ys = [p[0] for q in e for p in q], [p[1] for q in e for p in q]
        x0 = min(xs)
        T = lambda p: (ox + K * (p[0] - x0), oy + K * p[1])             # noqa: E731
        for q in e:
            a = [T(p) for p in q]
            ax.plot([p[0] for p in a], [p[1] for p in a], "k", lw=0.45, solid_capstyle="round")
        lo, hi = min(ys), max(ys)
        ax.text(ox, oy + K * hi + 11, {"top": "from above", "side": "from the side", "bottom": "from below", "front": "from the front"}[v], fontsize=8, weight="bold")
        if v != "front":
            dim(ax, ox, ox + K * (max(xs) - x0), oy + K * lo - 7, "%.1f" % (max(xs) - x0))
        else:
            dim(ax, ox, ox + K * (max(xs) - x0), oy + K * lo - 7, "%.1f" % (max(xs) - x0))
        dim(ax, oy + K * lo, oy + K * hi, ox - 4, "%.1f" % (hi - lo), vert=True)
    if part == "tray":
        x, y = 30 + K * (56.5 - 7.2), 250 + K * 5.55
        ax.annotate("2 x M2 x 0.4 - 6H, thread 4.5 deep\ndrill 1.6 x 6.0 deep", (x, y), (x + 40, y + 6), fontsize=8, color="#a00000", arrowprops=dict(arrowstyle="->", color="#a00000", lw=0.6))
        dim(ax, 250 - K * 5.55, 250 + K * 5.55, x + 12, "11.1", vert=True)
    for k, t in enumerate(NOTES[part]):
        ax.text(200, 92 - 8 * k, t, fontsize=11 if k == 0 else 9, weight="bold" if k == 0 or t.startswith("THREADS") else "normal")
    ax.text(30, 14, "Millimetres. Scale 2.5:1 on A3. One solid per file. Open hardware, CERN-OHL-P-2.0.", fontsize=8)
    for f in ("pdf", "png"):
        fig.savefig(os.path.join(HERE if f == "pdf" else os.path.join(os.path.dirname(HERE), "build"), "RabbitEars-%s.%s" % (part, f)), dpi=90, metadata={"CreationDate": None} if f == "pdf" else None)
    plt.close(fig)


for p in ("cover", "tray"):
    sheet(p)
