#!/usr/bin/env python3
"""Pictures of the shell from the meshes that mech/shell.py leaves in build/mech: mech/shell.png."""
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt                                         # noqa: E402
import numpy as np                                                      # noqa: E402
from mpl_toolkits.mplot3d.art3d import Poly3DCollection                 # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
M = os.path.join(os.path.dirname(HERE), "build", "mech")
COL = dict(cover="#b9c2cc", tray="#8fa3b8", board="#2e7d4f", jack="#d6b25a")


def add(name, shift=(0, 0, 0)):
    d = json.load(open(os.path.join(M, name + ".json")))
    v = np.array(d["v"]) + np.array(shift)
    t = v[np.array(d["f"])]
    n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    n /= np.linalg.norm(n, axis=1)[:, None] + 1e-12
    light = np.array([0.35, -0.5, 0.8])
    s = 0.55 + 0.45 * np.abs(n @ (light / np.linalg.norm(light)))
    c = np.array(matplotlib.colors.to_rgb(COL[name]))
    return t, np.clip(s[:, None] * c, 0, 1)


def split(t, c, size=2.5):
    """Cuts long triangles, so that the painter's order comes out right."""
    for _ in range(8):
        e = np.linalg.norm(t - np.roll(t, -1, axis=1), axis=2)
        big = e.max(axis=1) > size
        if not big.any():
            break
        k = e[big].argmax(axis=1)
        q = t[big]
        i = np.arange(len(q))
        a, b, o = q[i, k], q[i, (k + 1) % 3], q[i, (k + 2) % 3]
        m = (a + b) / 2
        t = np.concatenate([t[~big], np.stack([a, m, o], 1), np.stack([m, b, o], 1)])
        c = np.concatenate([c[~big], c[big], c[big]])
    return t, c


def main():
    fig = plt.figure(figsize=(15, 13))
    for k, (what, el, az, title) in enumerate((
            ([("tray", (0, 0, 0)), ("board", (0, 0, 7)), ("jack", (0, 0, 7)), ("cover", (0, 0, 17))], 22, -62, "apart: tray, board with jack, cover"),
            ([("tray", (0, 0, 0)), ("cover", (0, 0, 0)), ("jack", (0, 0, 0))], 22, -62, "closed, from above"),
            ([("tray", (0, 0, 0)), ("cover", (0, 0, 0)), ("jack", (0, 0, 0)), ("board", (0, 0, 0))], -28, -62, "closed, from below: latch post, open rear"),
            ([("cover", (0, 0, 0))], -40, -62, "the cover's inside"),
            ([("tray", (0, 0, 0))], 35, -62, "the tray"),
            ([("tray", (0, 0, 0)), ("cover", (0, 0, 0)), ("jack", (0, 0, 0))], 8, 12, "the nose"))):
        ax = fig.add_subplot(3, 2, k + 1, projection="3d", proj_type="ortho", computed_zorder=False)
        got = []
        for n, s in what:
            got.append(add(n, s))
        t, c = split(np.concatenate([g[0] for g in got]), np.concatenate([g[1] for g in got]))
        ax.add_collection3d(Poly3DCollection(t, facecolors=c, edgecolors=c, linewidths=0.3, zsort="average"))
        ax.set_xlim(-4, 66), ax.set_ylim(-12, 12), ax.set_zlim(-3, 21)
        ax.set_box_aspect((70, 24, 24), zoom=1.25)
        ax.view_init(el, az)
        ax.set_axis_off()
        ax.set_title(title, fontsize=10, y=0.98)
    fig.tight_layout()
    fig.savefig(os.path.join(HERE, "shell.png"), dpi=110)


main()
