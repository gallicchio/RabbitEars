#!/usr/bin/env python3
"""docs/images/copper.png: four copper layers of hardware/RabbitEars.kicad_pcb, all seen from above, one under the other.

    ~/.local/micromamba/envs/em/bin/python tools/copper_picture.py [x0 x1 y0 y1 [out.png]]       a window in board millimetres
"""
import os
import subprocess
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt                                         # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import kienv                                                            # noqa: E402

PCB = os.path.join(ROOT, "hardware", "RabbitEars.kicad_pcb")
W = os.path.join(ROOT, "build", "copper")
OX, OY, DPI = 120.0, 80.0, 1000
LAYERS = [("F.Cu", "top: parts and every 5.8 GHz line"), ("In2.Cu", "In2: 3.3 V round the edge, 3.0 V in the middle"), ("In3.Cu", "In3: slow signals"), ("B.Cu", "bottom, seen through the board")]

if __name__ == "__main__":
    a = [float(v) for v in sys.argv[1:5]] or [-0.5, 53.8, -7.0, 7.0]
    out = sys.argv[5] if len(sys.argv) > 5 else os.path.join(ROOT, "docs", "images", "copper.png")
    os.makedirs(W, exist_ok=True)
    w, h = a[1] - a[0], a[3] - a[2]
    fig, ax = plt.subplots(len(LAYERS), 1, figsize=(15, 15 * h / w * len(LAYERS) + 1.6))
    for k, (layer, title) in enumerate(LAYERS):
        pdf = os.path.join(W, layer + ".pdf")
        kienv.run_cli(["pcb", "export", "pdf", "--layers", layer + ",Edge.Cuts", "--mode-single", "-o", pdf, PCB])
        px = [int(round(v * DPI / 25.4)) for v in (OX + a[0], OY + a[2], w, h)]
        subprocess.run(["pdftoppm", "-r", str(DPI), "-x", str(px[0]), "-y", str(px[1]), "-W", str(px[2]), "-H", str(px[3]), "-singlefile", "-png", pdf, pdf[:-4]], check=True)
        ax[k].imshow(plt.imread(pdf[:-4] + ".png"), extent=(a[0], a[1], a[3], a[2]))
        ax[k].set_title(title, fontsize=11, loc="left")
        ax[k].tick_params(labelsize=8)
    ax[-1].set_xlabel("mm from the contacts' edge", fontsize=9)
    fig.tight_layout()
    fig.savefig(out, dpi=110)
    print(out)
