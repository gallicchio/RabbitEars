#!/usr/bin/env python3
"""The module's shell: a tray that carries the board and the jack, and a cover. Writes the STEP files that are ordered, checks them, weighs them.

    freecadcmd mech/shell.py                 (FreeCAD 1.1; a few seconds)      then: python3 mech/drawing.py

Two parts, milled from 6061, two M2 x 5 screws, no moving piece. The tray's front wall holds the jack by the jack's own nut, so the antenna's pull goes
from the wall through the tray to the latch and never through the board. The cover hooks onto the tray at the rear and is screwed to it at the front:
set it on 2.2 mm to the rear, push it 2.2 mm forward, two screws. The catch is the plain post of the SFP agreement; to
take the module out, a strip 0.5 to 0.6 mm thick and at most 6 mm wide is pushed 2 mm in under the front, which lifts the latch's bar off the post (mech/ORDER.md).

Millimetres. x from the board's contact edge toward the antenna, y from the middle, down as on the board (the model turns it over: Y = -y), z from the
shell's underside up. Letters are those of INF-8074i table 1."""
import json
import os
import sys

import FreeCAD as App
import Part

HERE = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.path.join(os.getcwd(), "mech")
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "gen"))
import place as PL                                                      # noqa: E402
import stack                                                            # noqa: E402

V = App.Vector
N, T = 2.25, stack.THICKNESS                                            # the board's underside above the shell's (N); its thickness (P)
ZB, ZTOP = N, N + T
AXIS = ZTOP + 0.38                                                      # the jack's pin, 0.76 thick, lies on its pad
SHOULDER = 41.8                                                         # the latch post's face (U)
STOP = SHOULDER + 2.55                                                  # the cage's front (V, 2.5 +-0.05: a little long, so that the post is sure to pass its hole)
REAR = SHOULDER - 45.0                                                  # S
OPEN = SHOULDER - 34.6                                                  # T: no floor behind this
WIDE = 25.4                                                             # the front part, A wide and B high, starts here (28.5 from the rear at least, J)
# The shop's ordinary tolerance is ISO 2768 class m: +-0.1 to 6 mm, +-0.2 to 30, +-0.3 to 120. The two parts, the board and the cage clear one another at
# that class (check "tolerances" below). The few sizes that the SFP agreement, the thermal pad or the board's seat hold closer are marked on the
# drawings (MARKED, below): the shop applies a tighter tolerance only where a drawing shows it.
# What stops the cover when it is pushed home is the jack's washer, clamped to the front wall: the cover's front edge and the wall's front face are then in one
# plane. Two flat faces, so V hangs on two sizes that a caliper can measure. (The end of the hook's slot cannot do it: a cutter leaves it round.)
HW_R, HW_F, HW_N = 13.3 / 2, 13.6 / 2, 15.3 / 2                         # half widths: rear D, front A, outside the cage (A + 2 E = 15.7 at most)
CH_F, CH_R = 0.65, 0.4                                                  # the long edges, front and rear part: a cage's inner corners may be round to 0.65 (AT)
TOP_R, TOP_F = 8.5, 8.6                                                 # C, B
ROOF = 7.7                                                              # the roof's underside: 4.43 above the board
IN, IN_R, IN_N = 5.9, 6.05, 6.9                                         # half widths inside: 0.2 beside the board, which is cut to +-0.2 at worst; at the two rear skirts (R: 0.7 at most); round the front wall
TW, WW = 5.6, 6.65                                                      # half widths of the tray and of its front wall
FRONT0, FRONT1 = 55.0, 58.3                                             # the front wall: 3.3 mm, the jack takes 3.5 at most
SCREW = (56.65, 5.0)
SLIDE = 2.2
HOOK = (7.8, 9.8)                                                       # the tray's tabs, in x
SLOT = 0.9                                                              # the slot goes on behind them: it must never be the stop
PAD, PAD0 = 0.60, 1.0                                                   # room for a thermal pad of 1.0 mm under the power amplifier
HOLD = 0.20                                                             # the hold-down rails' play over the board
FLOOR = 0.8
# name, what, size, tolerance, and for a dimension line: view, from x, to x. mech/drawing.py puts them on the drawings in red
MARKED = {
    "cover": [("A", "shoulder to the front edge", FRONT1 - STOP, 0.05, ("side", STOP, FRONT1)),
              ("B", "underside of the 4 inner rails to the underside of the roof", ROOF - ZTOP - HOLD, 0.05, None),
              ("C", "between the centres of the 2 holes", 2 * SCREW[1], 0.05, None), ("D", "centres of the holes to the front edge", FRONT1 - SCREW[0], 0.05, None),
              ("E", "x 45 deg, the 4 long edges of the front part", CH_F, 0.1, None), ("F", "x 45 deg, the 4 long edges of the rear part", CH_R, 0.1, None),
              ("G", "width of the rear part", 2 * HW_R, 0.1, None)],
    "tray": [("A", "front face of the latch post to the front face of the front wall", FRONT1 - SHOULDER, 0.05, ("side", SHOULDER, FRONT1)),
             ("B", "front wall's thickness beside its slot (the 2 side ribs are 0.5 thicker)", FRONT1 - FRONT0, 0.05, None),
             ("C", "latch post, height below the floor", 0.45, 0.05, None), ("D", "latch post, width at its front", 2.6, 0.05, None),
             ("E", "top of the board supports to the top of the front wall", ROOF - ZB, 0.05, None), ("F", "top of the raised block to the top of the board supports", PAD, 0.05, None),
             ("G", "between the centres of the 2 threads", 2 * SCREW[1], 0.05, None), ("H", "centres of the threads to the front face", FRONT1 - SCREW[0], 0.05, None)],
}


def bx(x0, x1, y0, y1, z0, z1, r=0.0):
    """A box in board coordinates; r rounds its upright edges."""
    b = Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, -y1, z0))
    if r:
        b = b.makeFillet(r, [e for e in b.Edges if abs(e.Vertexes[0].Z - e.Vertexes[1].Z) > 1e-6])
    return b


def both(x0, x1, y0, y1, z0, z1, r=0.0):
    return bx(x0, x1, y0, y1, z0, z1, r).fuse(bx(x0, x1, -y1, -y0, z0, z1, r))


def prism(pts, z0, z1):
    """A polygon in plan (x, y as on the board), upright."""
    w = Part.makePolygon([V(x, -y, z0) for x, y in pts + pts[:1]])
    return Part.Face(w).extrude(V(0, 0, z1 - z0))


def wedge(pts, along, a, b):
    """A prism of (x, z) points along y, or of (x, y) points along z."""
    q = [V(x, a, w) if along == "y" else V(x, w, a) for x, w in pts]
    return Part.Face(Part.makePolygon(q + q[:1])).extrude(V(0, b - a, 0) if along == "y" else V(0, 0, b - a))


def cover():
    c = prism([(REAR, -HW_R), (WIDE, -HW_R), (WIDE + 0.5, -HW_F), (STOP, -HW_F), (STOP, -HW_N), (FRONT1, -HW_N), (FRONT1, HW_N), (STOP, HW_N), (STOP, HW_F), (WIDE + 0.5, HW_F), (WIDE, HW_R), (REAR, HW_R)], 0, TOP_F)
    c = c.cut(bx(REAR - 1, WIDE, -9, 9, TOP_R, TOP_F + 1))
    for x0, x1, hw, top, k in ((REAR - 1, WIDE, HW_R, TOP_R, CH_R), (WIDE, STOP, HW_F, TOP_F, CH_F)):         # the long edges, for the cage's round corners
        for s in (-1, 1):
            for z, u in ((0, 1), (top, -1)):
                w = Part.makePolygon([V(x0, s * (hw + 1), z - u), V(x0, s * (hw - k - 1), z - u), V(x0, s * (hw + 1), z + u * (k + 1)), V(x0, s * (hw + 1), z - u)])
                c = c.cut(Part.Face(w).extrude(V(x1 - x0, 0, 0)))
    # inside: the skirts beside the host's connector are 0.7 (R); a cutter of 3 mm leaves 1.5 mm in the corners, as the shop asks at this depth
    c = c.cut(bx(REAR + 1.0, OPEN + 3, -IN_R, IN_R, -1, ROOF, 1.5)).cut(bx(REAR + 1.0, STOP + 5, -IN, IN, -1, ROOF, 1.5)).cut(bx(STOP + 0.85, FRONT1 + 5, -IN_N, IN_N, -1, ROOF, 1.5))
    c = c.cut(bx(52.4, FRONT0 + 1.0, -5.4, 5.4, ROOF - 1, 8.0, 1.0))          # over the jack's flange, 7.92 high +-0.2
    c = c.cut(bx(REAR - 1, REAR + 2.6, -IN_R, IN_R, -1, ZB + 1.0 + 2.0))  # the rear shoulder, on which the cage's kick-out springs push: 2.0 above the board (M)
    # the rail that holds the board down: only where its edge has neither part nor track
    for x0, x1, s in ((12.4, 17.8, -1), (27.2, 28.0, -1), (12.4, 19.0, 1), (42.0, 43.8, 1)):      # and none sweeps over a part when the cover slides
        y = sorted((s * 5.4, s * (IN + 0.1)))
        c = c.fuse(bx(x0, x1, y[0], y[1], ZTOP + HOLD, ROOF + 0.1))
    # the hook: the tab goes in from below at the notch and then along the slot
    c = c.cut(both(HOOK[0] - SLOT, HOOK[1] + 0.25, 5.0, 9, 0.65, 1.75)).cut(both(HOOK[1] + 0.05, HOOK[1] + SLIDE + 0.25, 5.0, 9, -1, 1.75))
    for s in (-1, 1):
        c = c.cut(Part.makeCylinder(1.15, 5, V(SCREW[0], s * SCREW[1], TOP_F - 3)))
    # the edges that enter the cage: 0.4 off the rear's top and sides
    c = c.cut(wedge([(REAR - 1, TOP_R - 1.4), (REAR - 1, TOP_R + 1), (REAR + 1.4, TOP_R + 1)], "y", -9, 9))
    for s in (-1, 1):
        c = c.cut(wedge([(REAR - 1, s * (HW_R - 1.4)), (REAR - 1, s * (HW_R + 1)), (REAR + 1.4, s * (HW_R + 1))], "z", -2, 10))
    return c.removeSplitter()


def tray():
    t = bx(OPEN, STOP + 4.0, -TW, TW, 0, FLOOR)
    t = t.fuse(bx(OPEN, OPEN + 1.3, -TW, TW, 0, 1.2))               # the rear lip, thick enough for its chamfer (L)
    t = t.fuse(bx(STOP + 1.0, FRONT1, -WW, WW, 0, FLOOR, 1.6)).cut(bx(47.4, FRONT0, -5.2, 5.2, -1, 3, 1.0))      # open under the jack's lower legs, which are 1.85 high
    # what the board lies on
    for x0, x1, s in ((12.4, 17.8, -1), (24.2, 28.0, -1), (41.7, 43.9, -1), (7.6, HOOK[1], -1), (7.6, 8.6, 1), (37.4, 40.4, 1)):
        y = sorted((s * 5.15, s * TW))
        t = t.fuse(bx(x0, x1, y[0], y[1], 0, ZB))
    t = t.fuse(both(STOP + 0.5, FRONT1, 5.2, TW, 0, ZB)).fuse(both(STOP + 2.6, FRONT1, 5.2, WW, 0, ZB))               # beside the jack: two rails to the front wall
    t = t.fuse(both(*HOOK, 5.45, 6.5, 0.75, 1.55))                     # the tabs of the hook
    t = t.fuse(bx(PL.BARE[0], PL.BARE[2], PL.BARE[1], PL.BARE[3], 0, ZB - PAD))                   # the power amplifier's heat
    t = t.cut(bx(52.3, FRONT0 + 1, -5.9, 5.9, -1, 3, 1.0))                                      # room for the flange's corners beside a cutter's radius
    w = bx(FRONT0, FRONT1, -WW, WW, -1.0, ROOF).fuse(both(FRONT0 - 0.5, FRONT0 + 0.5, 5.4, WW, 0, ROOF))
    t = t.fuse(w)
    # 6.60 for the jack by its drawing, open at the top: the board drops in with its jack soldered on, and washer and nut clamp the wall
    t = t.cut(Part.makeCylinder(3.3, 10, V(FRONT0 - 3, 0, AXIS), V(1, 0, 0))).cut(bx(FRONT0 - 3, FRONT1 + 1, -3.3, 3.3, AXIS, ROOF + 1))
    for s in (-1, 1):
        t = t.cut(Part.makeCylinder(0.8, 6.0, V(SCREW[0], s * SCREW[1], ROOF - 6.0)))          # M2, 1.6 drill, 6 deep, thread 4.5
    # thinner under the two tall parts, SOT-23-5 of 1.45 at most
    for r in ("U902", "U504"):
        x, y = PL.AT[r][:2]
        t = t.cut(bx(x - 2.4, x + 2.4, y - 2.1, y + 2.1, 0.5, 1.2, 1.0))
    # the latch post: 2.6 wide, 0.45 high, its face to the front, pointed and sloping to the rear (Z, AB, AF)
    p = prism([(SHOULDER, -1.3), (SHOULDER, 1.3), (SHOULDER - 2.2, 0.2), (SHOULDER - 2.2, -0.2)], -0.45, 0.1)
    slope = Part.Face(Part.makePolygon([V(SHOULDER - 2.21, -2, 0), V(SHOULDER - 0.8, -2, -0.451), V(SHOULDER - 2.21, -2, -0.6), V(SHOULDER - 2.21, -2, 0)])).extrude(V(0, 4, 0))
    t = t.fuse(p.cut(slope)).removeSplitter()
    e = [e for e in t.Edges if len(e.Vertexes) == 2 and all(abs(v.X - OPEN) < 1e-6 and abs(v.Z) < 1e-6 for v in e.Vertexes)]
    return t.makeChamfer(1.1, e)


# ---- what must not touch: every part as a box of its greatest height, the jack, the board
HEIGHT = {"SOT-23-5": 1.45, "SC-70": 1.1}


def heights():
    """{ref: greatest height}: by package from the data sheets, else by size [est]."""
    h = {"U902": 1.45, "U504": 1.45, "U501": 1.1, "U502": 1.1, "U503": 0.8, "U401": 0.8, "U505": 0.8, "U901": 0.8, "D501": 0.7, "TP501": 0.05, "C205": 1.0, "C207": 1.0, "C903": 1.0}
    return h


def main():
    C, Y = cover(), tray()
    ok = []

    def check(what, good):
        ok.append(bool(good))
        print("%-4s %s" % ("ok" if good else "BAD", what))

    def where(s):
        b = s.BoundBox
        return "" if s.Volume < 1e-3 else " [%.2f mm3 at x %.1f..%.1f, y %.1f..%.1f, z %.1f..%.1f]" % (s.Volume, b.XMin, b.XMax, -b.YMax, -b.YMin, b.ZMin, b.ZMax)
    fp = json.load(open(os.path.join(ROOT, "build", "floorplan.json")))["courtyard"]
    h = heights()
    B = prism([(0, -4.6), (7.5, -4.6), (7.5, -5.7), (PL.LENGTH, -5.7), (PL.LENGTH, 5.7), (7.5, 5.7), (7.5, 4.6), (0, 4.6)], ZB + 0.001, ZTOP)
    L = PL.LENGTH
    jack = bx(L, L + 1.65, -4.76, 4.76, AXIS - 3.96, AXIS + 3.96).fuse(Part.makeCylinder(3.175, 12.7, V(L, 0, AXIS), V(1, 0, 0)))
    for s in (-1, 1):
        jack = jack.fuse(bx(L - 4.75, L, s * 4.25 - 0.51, s * 4.25 + 0.51, ZTOP, ZTOP + 1.02)).fuse(bx(L - 4.75, L, s * 4.25 - 0.51, s * 4.25 + 0.51, ZTOP - 1.73 - 1.85, ZTOP - 1.73))
    nut = Part.makeCylinder(5.1, 0.5, V(FRONT1, 0, AXIS), V(1, 0, 0)).fuse(Part.makeCylinder(4.62, 1.6, V(FRONT1 + 0.5, 0, AXIS), V(1, 0, 0)))      # washer and nut, by its drawing
    for name, part in (("cover", C), ("tray", Y)):
        check("%s: one valid solid" % name, part.isValid() and len(part.Solids) == 1)
        check("%s keeps clear of the board" % name + where(part.common(B)), part.common(B).Volume < 0.02)
        check("%s keeps clear of the jack" % name, part.common(jack).Volume < 1e-3)
    near = {}
    for ref, (x0, y0, x1, y1) in fp.items():
        if ref in ("J1", "J2"):
            continue
        under = PL.AT[ref][3] == "B"
        hh = h.get(ref, 0.6 if under else 1.0)
        b = bx(x0 + 0.1, x1 - 0.1, y0 + 0.1, y1 - 0.1, *((ZB - hh, ZB) if under else (ZTOP, ZTOP + hh)))
        for name, part in (("cover", C), ("tray", Y)):
            d = part.distToShape(b)[0]
            if d < 0.2:
                near["%s %s" % (ref, name)] = round(d, 2)
    check("no part nearer than 0.2 to the metal: %s" % (near or "none"), not near)
    check("the cover and the tray do not run into each other" + where(C.common(Y)), C.common(Y).Volume < 1e-3)
    m = C.copy()
    m.translate(V(0.05, 0, 0))
    hit = m.common(nut)
    check("pushed home, the cover's front edge meets the washer: over %.1f mm of its width" % hit.BoundBox.YLength, C.common(nut).Volume < 1e-6 and hit.BoundBox.YLength > 4)
    m.translate(V(0.75, 0, 0))
    check("and the hook's slot has 0.8 to spare there", m.common(Y.common(bx(0, 20, -9, 9, -1, 3))).Volume < 1e-3)
    m = C.copy()
    m.translate(V(-SLIDE, 0, 0))
    check("nor when the cover is set on, %.1f to the rear" % SLIDE + where(m.common(Y)) + where(m.common(B)) + where(m.common(jack)), m.common(Y).Volume < 1e-3 and m.common(B).Volume < 1e-3 and m.common(jack.fuse(nut)).Volume < 1e-3)
    up = [m.copy() for _ in range(6)]
    for k, u in enumerate(up):
        u.translate(V(0, 0, 1.5 * (k + 1) / 2))
    check("nor on its way down", all(u.common(Y).Volume < 1e-3 and u.common(B).Volume < 1e-3 and u.common(jack).Volume < 1e-3 for u in up))
    d = C.copy()
    d.translate(V(0, 0, 0.4))
    check("the hook holds: the cover cannot lift 0.4 at the rear", d.common(Y).Volume > 0.05)
    a = Part.makeCompound([C, Y]).BoundBox
    inside = C.fuse(Y).common(Part.makeBox(STOP - REAR + 1, 40, 40, V(REAR - 1, -20, -20))).BoundBox
    check("inside the cage %.2f wide (13.7 + 0.1), %.2f high with the post (8.6 + 0.1 + 0.5)" % (inside.YLength, inside.ZLength), inside.YLength <= 13.8 and inside.ZLength <= 9.2)
    check("outside it %.2f wide (15.7 at most), %.2f below, %.2f above (2.0 each at most)" % (a.YLength, -a.ZMin, a.ZMax - 8.6), a.YLength <= 15.7 and -a.ZMin <= 2 and a.ZMax - 8.6 <= 2)
    # the shop's tolerance, worst on worst: the cage is 14.0 +-0.1 wide and 8.95 +-0.15 high inside [INF-8074i table 4]
    check("at +-0.2 the widest shell is %.1f and the tightest cage 13.9" % (2 * HW_F + 0.2), 2 * HW_F + 0.2 <= 13.9)
    check("at +-0.2 the highest shell is %.1f and the tightest cage 8.8" % (TOP_F + 0.2), TOP_F + 0.2 <= 8.8 + 1e-9)
    # the board drops in from above with its jack soldered on
    low = [bx(x0 + 0.1, x1 - 0.1, y0 + 0.1, y1 - 0.1, ZB - h.get(r, 0.6), ZB) for r, (x0, y0, x1, y1) in fp.items() if r not in ("J1", "J2") and PL.AT[r][3] == "B"]
    load = Part.makeCompound([B, jack] + low)
    stuck = []
    for lift in (0.3, 1.0, 2.0, 3.5, 5.5, 8.0):
        q = load.copy()
        q.translate(V(0, 0, lift))
        w = q.common(Y).Volume
        if w > 1e-3:
            stuck.append((lift, round(w, 3)))
    check("the board with its jack drops into the tray%s" % (": stuck at %s" % stuck if stuck else ""), not stuck)
    left = L + 12.7 - (FRONT1 + 0.5 + 1.6)
    check("thread left for the antenna behind washer and nut: %.1f" % left, left >= 5.5)
    for name, part in (("cover", C), ("tray", Y)):
        q = part.cut(bx(FRONT0 - 0.05, FRONT1 + 1, -9, 9, -3, 12)) if name == "tray" else part        # the flange is meant to touch the wall
        d = q.distToShape(jack)[0]
        check("%s: %.2f to the jack (its drawing allows +-0.2)" % (name, d), d >= 0.2)
    # the cover's way: set on from above, SLIDE to the rear (the notches let it be 2.05 to 2.45), and pushed home. No part under a rail or a wall
    boxes = {r_: bx(x0 + 0.1, x1 - 0.1, y0 + 0.1, y1 - 0.1, ZTOP, ZTOP + h.get(r_, 1.0)) for r_, (x0, y0, x1, y1) in fp.items() if r_ not in ("J1", "J2") and PL.AT[r_][3] != "B"}
    swept = set()
    for dx, dz in [(-SLIDE + e, 0.75 * k) for k in range(5) for e in (-0.3, 0)] + [(-SLIDE - 0.3 + 0.2 * k, 0) for k in range(13)]:
        q = C.copy()
        q.translate(V(dx, 0, dz))
        swept |= {r_ for r_, b_ in boxes.items() if q.distToShape(b_)[0] < 0.1 - 1e-6}
    check("no part nearer than 0.1 to the cover on its way: %s" % (sorted(swept) or "none"), not swept)
    # tolerances, worst on worst: class m, half of a width's on each side; +-0.05 where MARKED
    for what, nominal, worst in (("board (+-0.2) in the cover", IN - 5.7, 0.2), ("tray in the cover", IN - TW, 0.2), ("front wall in the cover", IN_N - WW, 0.2),
                                 ("screw in its hole, C, D, G and H at +-0.05", (2.3 - 2.0) / 2, (0.05 ** 2 + 0.10 ** 2) ** 0.5),
                                 ("the hook's slot behind its tab, +-0.3 in both and a cutter's radius of 0.55", SLOT, 0.6 + 0.23), ("flange under the roof", 8.0 - (AXIS + 3.96), 0.2)):
        check("tolerances: %s: %.2f, less %.2f at worst" % (what, nominal, worst), nominal - worst >= -1e-9)
    check("tolerances: V, latch post to shoulder: %.2f to %.2f. The cage's hole starts at 2.45 at most" % (STOP - SHOULDER - 0.1, STOP - SHOULDER + 0.1), STOP - SHOULDER - 0.1 >= 2.45 - 1e-9)
    # the pad pushes the board up. The jack clamps the board 14 mm away: 11.4 x 1 mm of FR4 gives 0.05 mm a newton there; two newtons [est] are 0.1, and the rails stop it at HOLD
    press = [100 * (1 - (PAD + q) / PAD0) for q in (0.1 + HOLD, 0.1, -0.1)]
    check("tolerances: the thermal pad is pressed by %.0f to %.0f %%, and by %.0f if it lifts the board to the rails" % (press[1], press[2], press[0]), press[0] >= 10 - 1e-6 and press[2] <= 55)
    check("tolerances: hold-down rails %.2f over the board, %.2f to %.2f (the board's thickness +-0.1, B and E)" % (HOLD, HOLD - 0.2, HOLD + 0.2), HOLD - 0.2 >= -1e-9)
    for name, hw, top, k in (("front", HW_F + 0.1, TOP_F + 0.2, CH_F), ("rear", HW_R + 0.05, TOP_R + 0.2, CH_R)):              # the widest shell against the cage's lower or upper corner
        gx = 13.9 / 2 - hw
        far = max(((0.65 - gx - u) ** 2 + (0.65 - v) ** 2) ** 0.5 if u < 0.65 - gx and v < 0.65 else 0 for u, v in ((k - 0.1, 0.0), (0.0, k - 0.1)))
        check("tolerances: %s edge in a cage corner of R0.65: %.3f from its middle" % (name, far), far <= 0.66)                      # 0.01 is what 0.25 mm of sheet gives
    solid = min(min(SCREW[1] - 1.0 - 3.3, WW - SCREW[1] - 1.0), FRONT1 - SCREW[0] - 1.0, SCREW[0] - FRONT0 - 1.0)
    check("metal round the M2 threads: %.2f at least" % solid, solid >= 0.5 - 1e-9)
    g = {n: p.Volume * 2.70e-3 for n, p in (("cover", C), ("tray", Y))}
    land = {n: hw - i - k for n, hw, i, k in (("front", HW_F, IN, CH_F), ("rear", HW_R, IN_R, CH_R))}
    check("the lower edges keep a flat of %.2f in front and %.2f at the rear" % (land["front"], land["rear"]), min(land.values()) >= 0.2 - 1e-9)
    print("mass: cover %.1f g, tray %.1f g, together %.1f g of 6061 (2.70 g/cm3)" % (g["cover"], g["tray"], sum(g.values())))
    print("overall %.1f long with the jack's thread" % (L + 12.7 - REAR))
    for n, p in (("cover", C), ("tray", Y)):
        q = p.copy()
        q.exportStep(os.path.join(HERE, "RabbitEars-%s.step" % n))
    os.makedirs(os.path.join(ROOT, "build", "mech"), exist_ok=True)
    import TechDraw
    views = dict(top=V(0, 0, 1), bottom=V(0, 0, -1), side=V(0, -1, 0), front=V(1, 0, 0))
    out = {}
    for n, p in (("cover", C), ("tray", Y)):
        for v, k in views.items():
            i = V(1, 0, 0) if v != "front" else V(0, 1, 0)
            q = p.copy()                                                # turn the shape so that the view looks down on x, y
            j = k.cross(i)
            m = App.Matrix(i.x, i.y, i.z, 0, j.x, j.y, j.z, 0, k.x, k.y, k.z, 0, 0, 0, 0, 1)
            q = q.transformGeometry(m)
            g = TechDraw.projectEx(q, V(0, 0, 1))
            out["%s %s" % (n, v)] = [[(round(w.x, 3), round(w.y, 3)) for w in e.discretize(2 if e.Curve.TypeId == "Part::GeomLine" else 24)] for s in g[:5] if s for e in s.Edges]
    out["marked"] = MARKED
    json.dump(out, open(os.path.join(ROOT, "build", "mech_views.json"), "w"))
    # where metal comes within 0.45 of the board's faces: tools/check_shell.py holds these places against the copper
    touch = {"B.Cu": [], "F.Cu": []}
    for part, side, z0, z1 in ((Y, "B.Cu", ZB - 0.45, ZB), (C, "B.Cu", ZB - 0.45, ZB), (Y, "F.Cu", ZTOP, ZTOP + 0.45), (C, "F.Cu", ZTOP, ZTOP + 0.45)):
        for q in part.common(bx(0, L, -5.7, 5.7, z0, z1)).Solids:
            b = q.BoundBox
            touch[side].append([round(v, 3) for v in (b.XMin, -b.YMax, b.XMax, -b.YMin)])
    json.dump(touch, open(os.path.join(ROOT, "build", "mech_touch.json"), "w"))
    for n, p in (("cover", C), ("tray", Y), ("board", B), ("jack", jack)):
        vs, fs = p.tessellate(0.05)
        json.dump(dict(v=[(round(q.x, 4), round(q.y, 4), round(q.z, 4)) for q in vs], f=fs), open(os.path.join(ROOT, "build", "mech", n + ".json"), "w"))
    print("ALL GOOD" if all(ok) else "%d FAULTS" % ok.count(False))


main()
