"""Check supplied STEP files directly with Gmsh/OCC. Run from the review directory with $EM."""
import json
import sys
from pathlib import Path

import gmsh as gm

base = Path(__file__).resolve().parent
proj = base.parent / "project"
parts = json.loads((base / "pads.json").read_text())["parts"]
yards = json.loads((proj / "build/floorplan.json").read_text())["courtyard"]
gm.initialize(["check", "-nopopup", "-nt", "2"])
gm.option.setNumber("General.Terminal", 0)
o = gm.model.occ


def load(name):
    (solid,) = o.importShapes(str(proj / "mech" / ("RabbitEars-"+name+".step")))
    assert solid[0] == 3
    print(name, "bounds", tuple(round(q, 4) for q in o.getBoundingBox(*solid)),
          "mass g", round(o.getMass(*solid)*.0027, 4))
    return solid


def box(x0, x1, y0, y1, z0, z1):
    return 3, o.addBox(x0, -y1, z0, x1-x0, y1-y0, z1-z0)


def common(a, b, bounds=False):
    shapes = o.intersect([a], [b], removeObject=False, removeTool=False)[0]
    if bounds:
        result = []
        for i in shapes:
            if i[0] == 3:
                x0, y0, _, x1, y1, _ = o.getBoundingBox(*i)
                result.append([round(q, 4) for q in (x0, -y1, x1, -y0)])
    else:
        result = sum(o.getMass(*i) for i in shapes if i[0] == 3)
    o.remove(shapes, recursive=True)
    return result


def dist(a, b):
    return o.getDistance(*a, *b)[0]


cover, tray = load("cover"), load("tray")
z, t = 2.25, 1.016
top = z+t
axis = top+.38
piece = {"tongue": box(0, 7.5, -4.6, 4.6, z, top),
         "pcb": box(7.5, 53.3, -5.7, 5.7, z, top),
         "flange": box(53.3, 54.95, -4.76, 4.76, axis-3.96, axis+3.96),
         "barrel": (3, o.addCylinder(54.95, 0, axis, 11.05, 0, 0, 3.175)),
         "pin": (3, o.addCylinder(48.55, 0, axis, 4.75, 0, 0, .38))}
for side, y in [("a", -4.25), ("b", 4.25)]:
    piece["upper"+side] = box(48.55, 53.3, y-.51, y+.51, top, top+1.02)
    piece["lower"+side] = box(48.55, 53.3, y-.51, y+.51, top-1.73-1.85, top-1.73)
    piece["shim"+side] = box(48.55, 53.3, y-.51, y+.51, z-.57, z)
print("cover/tray intersection mm3", common(cover, tray))
for k, p in piece.items():
    print(k, "cover/tray: overlap mm3, distance mm",
          [(round(common(p, s), 6), round(dist(p, s), 4)) for s in (cover, tray)])
longer = box(48.35, 53.3, 3.74, 4.76, top-1.73-1.85, top-1.73)
print("+0.2 leg vs tray", common(longer, tray))
heights = {"U902": 1.45, "U504": 1.45, "U501": 1.1, "U502": 1.1, "U503": .8,
           "U401": .8, "U505": .8, "U901": .8, "D501": .7, "TP501": .05, "C205": 1, "C207": 1, "C903": 1}
boxes = {}
for r, (x0, y0, x1, y1) in yards.items():
    if r in ("J1", "J2"):
        continue
    back = parts[r]["side"] == "B"
    h = heights.get(r, .6 if back else 1.)
    boxes[r] = box(x0+.1, x1-.1, y0+.1, y1-.1, *((z-h, z) if back else (top, top+h)))
for name, s in [("tray", tray), ("cover", cover)]:
    print("Closest", name, sorted((round(dist(s, b), 4), r) for r, b in boxes.items())[:10])

touch = {}
for layer, a, b in (("F.Cu", top, top+.45), ("B.Cu", z-.45, z)):
    strip = box(0, 53.3, -5.7, 5.7, a, b)
    touch[layer] = sorted(q for s in [cover, tray] for q in common(s, strip, True))
    print("OCC touch", layer, touch[layer])
(proj / "build/mech_touch.json").write_text(json.dumps(touch))

moving = {**piece, **boxes}
for lift in (8, 5.5, 3.5, 2, 1, .3):
    o.translate(list(moving.values()), 0, 0, lift)
    print("drop", lift, "overlap", [(r, round(common(tray, b), 6)) for r, b in moving.items()
                                   if dist(tray, b) < .00001])
    o.translate(list(moving.values()), 0, 0, -lift)
for offset, lift in [(-2.2, h) for h in (5, 3, 2, 1.5, 1, .75, .5, .25)] + [
        (-i/10, 0) for i in range(22, 0, -2)] + [(0, .4)]:
    c = o.copy([cover])[0]
    o.translate([c], offset, 0, lift)
    near = sorted((round(dist(c, b), 5), r) for r, b in moving.items())
    print("cover", offset, lift, "vs tray overlap", round(common(c, tray), 6),
          "closest", near[:1], "load hits",
          [(r, round(common(c, moving[r]), 6)) for d, r in near if d < .00001])
    o.remove([c], recursive=True)
gm.finalize()
