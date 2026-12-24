"""The board's copper layers, in one place for the copper, the router, the checks and the field solves.

JLCPCB's JLC06101H-7628A: six layers, 1.016 mm finished, no surcharge. From JLCPCB's own calculator (its public stack-up query for 6 layers,
1.0 mm, 1 oz outside and 0.5 oz inside, read 2026-12-23). INF-8074i table 1 asks 1.0 +- 0.1 mm at the contacts. Compare with the order page's
Layer Stackup dialog before ordering: JLCPCB changes its templates.

    F.Cu    parts and every 5.8 GHz line
    In1.Cu  ground, solid: the reference of every line on the top
    In2.Cu  supplies first, control lines
    In3.Cu  control lines, supplies
    In4.Cu  ground, solid
    B.Cu    parts, control lines, the IF's middle
"""
N = 6
NAME = "JLC06101H-7628A"
STACKUP = [("F.Cu", "copper", 0.035), ("dielectric 1", "prepreg", 0.2084), ("In1.Cu", "copper", 0.0152), ("dielectric 2", "core", 0.13),
           ("In2.Cu", "copper", 0.0152), ("dielectric 3", "prepreg", 0.2084), ("In3.Cu", "copper", 0.0152), ("dielectric 4", "core", 0.13),
           ("In4.Cu", "copper", 0.0152), ("dielectric 5", "prepreg", 0.2084), ("B.Cu", "copper", 0.035)]
ER = {"prepreg": 4.4, "core": 4.6}                    # JLCPCB's impedance page: 7628 prepreg and core
THICKNESS = round(sum(t for _, _, t in STACKUP), 4)
GROUND = ["In1.Cu", "In4.Cu"]
FILLS = ["F.Cu", "In2.Cu", "In3.Cu", "B.Cu"]
COPPER = ["F.Cu", "In1.Cu", "In2.Cu", "In3.Cu", "In4.Cu", "B.Cu"]
ROUTE = ["F.Cu", "In2.Cu", "B.Cu", "In3.Cu"]
VIA_D, VIA_DRILL = 0.45, 0.25


def xsec():
    """The stack in sim/em_lib/xsec.py's format: (name, "cu" or "d", mm, what fills round it, the etched face)."""
    face = {"F.Cu": "up", "In1.Cu": "up", "In2.Cu": "down", "In3.Cu": "up", "In4.Cu": "down", "B.Cu": "down"}
    out = []
    for name, kind, t in STACKUP:
        if kind == "copper":
            out.append((name, "cu", t, "mask" if name in ("F.Cu", "B.Cu") else "prepreg", face[name]))
        else:
            out.append((name.replace("dielectric ", "d"), "d", t, kind, None))
    return out
