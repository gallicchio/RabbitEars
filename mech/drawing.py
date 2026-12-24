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
              "General tolerance: ISO 2768 class m. TIGHTER ONLY for the sizes in red: +-0.05", "Outer edges broken 0.1 to 0.2. No burrs inside", "No threads. 2 plain holes, 2.3 through",
              "The 3D file (RabbitEars-cover.step) rules for the shape", "Thin walls are wanted: 0.6 at the two rear skirts and over the front pocket, sides 0.75, roof 0.8"],
    "tray": ["RabbitEars, part 2 of 2: TRAY", "Material: aluminium 6061-T6", "Finish: as machined. No anodising, no coating, no bead blasting, do not polish",
             "General tolerance: ISO 2768 class m. TIGHTER ONLY for the sizes in red: +-0.05", "Outer edges broken 0.1 to 0.2, but NOT the latch post: its front face stays sharp", "THREADS: 2 x M2 x 0.4, 6H, full thread 4.5 deep, drill 1.6 x 6.0 deep, from the top",
             "The 3D file (RabbitEars-tray.step) rules for the shape; the holes in it are drawn at 1.6", "Floor 0.8; two shallow pockets leave 0.5", "The small wedge under the floor (0.45 high) is wanted: it is the latch post"],
}

RED = "#c00000"
# the sizes that the shop must hold to +-0.05, from mech/shell.py's numbers: (view, along x or z, from, to, where the line lies) or words only
MARKED = {
    "cover": [("A", "end of the hook's slot to the shoulder", 44.35 - 7.8, ("side", 7.8, 44.35, -9)),
              ("B", "underside of the 4 inner rails to the underside of the roof", 7.7 - (2.25 + 1.016 + 0.15), None)],
    "tray": [("A", "rear face of the hook's tabs to the latch post's front face", 41.8 - 7.8, ("side", 7.8, 41.8, -9)),
             ("B", "latch post's front face to the rear face of the front wall", 55.0 - 41.8, ("side", 41.8, 55.0, -9)),
             ("C", "latch post, height below the floor", 0.45, None), ("D", "latch post, width at its front", 2.6, None),
             ("E", "board supports (6) to the top of the front wall", 7.7 - 2.25, None), ("F", "top of the raised block to the board supports", 0.35, None)],
}


def dim(ax, a, b, off, text, vert=False, color="#005a9c"):
    """A dimension between two values on one axis, off = where its line lies on the other."""
    kw = dict(arrowstyle="<->", lw=0.5, color=color, shrinkA=0, shrinkB=0, mutation_scale=6)
    if vert:
        ax.annotate("", (off, a), (off, b), arrowprops=kw)
        ax.text(off - 1.2, (a + b) / 2, text, fontsize=7, rotation=90, ha="right", va="center", color=color)
    else:
        ax.annotate("", (a, off), (b, off), arrowprops=kw)
        ax.text((a + b) / 2, off + 0.8, text, fontsize=7, ha="center", va="bottom", color=color)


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
        for name, what, size, at in MARKED[part]:
            if at and at[0] == v:
                a, b, y = ox + K * (at[1] - x0), ox + K * (at[2] - x0), oy + K * lo - 14
                for q in (a, b):
                    ax.plot([q, q], [y - 1.5, oy + K * lo + 2], color=RED, lw=0.4)
                dim(ax, a, b, y, "%s  %.2f \u00b10.05" % (name, size), color=RED)
    if part == "tray":
        x, y = 30 + K * (56.5 - 7.2), 250 + K * 5.0
        ax.annotate("2 x M2 x 0.4 - 6H, thread 4.5 deep\ndrill 1.6 x 6.0 deep", (x, y), (x + 40, y + 6), fontsize=8, color="#a00000", arrowprops=dict(arrowstyle="->", color="#a00000", lw=0.6))
        dim(ax, 250 - K * 5.0, 250 + K * 5.0, x + 12, "10.0", vert=True)
    ax.text(285, 152, "To \u00b10.05 (all else: ISO 2768 class m)", fontsize=10, weight="bold", color=RED)
    for k, (name, what, size, at) in enumerate(MARKED[part]):
        ax.text(285, 144 - 7.5 * k, "%s  %.2f \u00b10.05   %s" % (name, size, what), fontsize=8, color=RED)
    for k, t in enumerate(NOTES[part]):
        ax.text(200, 92 - 8 * k, t, fontsize=11 if k == 0 else 9, weight="bold" if k == 0 or t.startswith("THREADS") else "normal")
    ax.text(30, 14, "Millimetres. Scale 2.5:1 on A3. One solid per file. Open hardware, CERN-OHL-P-2.0.", fontsize=8)
    for f in ("pdf", "png"):
        fig.savefig(os.path.join(HERE if f == "pdf" else os.path.join(os.path.dirname(HERE), "build"), "RabbitEars-%s.%s" % (part, f)), dpi=90, metadata={"CreationDate": None} if f == "pdf" else None)
    plt.close(fig)


for p in ("cover", "tray"):
    sheet(p)
