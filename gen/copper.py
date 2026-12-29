"""The planned copper, inside KiCad's Python (gen/board.py calls it): the 5.8 GHz lines, the two 5 Gb/s pairs, the supply and ground
pours, a via for every pad of a net that owns a plane, the launch under the jack. What is left, the slow lines, is KiCadRoutingTools'
(tools/route.py), and is kept in gen/routes.json. After it, ground vias stitch the pours (stitch()).

Vias may stand in pads: the order asks for them filled and capped, which JLCPCB does on six layers. Board millimetres throughout."""
import json
import math
import os

import pcbnew

import place as PL
import stack

HERE = os.path.dirname(os.path.abspath(__file__))
ROUTES = os.path.join(os.environ["ROUTE_DIR"], "routes.json") if "ROUTE_DIR" in os.environ else os.path.join(HERE, "routes.json")
LAYER = {"F.Cu": pcbnew.F_Cu, "In1.Cu": pcbnew.In1_Cu, "In2.Cu": pcbnew.In2_Cu, "In3.Cu": pcbnew.In3_Cu, "In4.Cu": pcbnew.In4_Cu, "B.Cu": pcbnew.B_Cu}
W50 = 0.32                                              # 49.0 ohm beside ground at 0.20 mm, as the board has it; 50.3 at 0.25 (sim/line_study.py)
VIA = (0.4, 0.2)                                        # pad, drill
GAP = 0.1                                               # the rule (gen/project.py)
APART = 0.45                                            # centre to centre: 0.25 mm between holes
PLANE = {"GND": "In1.Cu", "3V3": "In2.Cu", "3V0": "In2.Cu"}   # a pad of one of these gets a via of its own

# ---- the lines laid by hand: net, width, points; "ref.pin" is a pad's centre
LINES = [
    ("PAT_P", 0.25, ["U101.11", "C103.1"]), ("PAT_1", W50, ["C103.2", "FL101.1"]), ("CH_1", 0.28, ["FL101.3", "C106.1"]),
    ("CH_1A", 0.28, ["C106.2", "U102.3"]), ("CH_1A", 0.3, ["C121.1", (17.8, 2.75)]), ("CH_2", 0.28, ["U102.4", "C107.1"]), ("CH_2A", 0.28, ["C107.2", "FL102.1"]),
    ("CH_3", 0.28, ["FL102.3", "C108.1"]), ("CH_3A", 0.28, ["C108.2", "U103.3"]), ("CH_3A", 0.3, ["C131.1", (24.7, 2.75)]), ("CH_4", 0.28, ["U103.4", "C105.1"]),
    ("CARRIER", W50, ["C105.2", "R105.1"]), ("CARRIER", W50, [(28.3, 2.75), (28.3, 1.07), (28.0, 0.77), "C307.1"]),
    ("TX_1", 0.3, ["R105.2", "U201.5"]), ("TX_2", 0.3, ["U201.14", "C202.1"]), ("PA_IN", 0.25, ["C202.2", "U202.3"]),
    ("PA_OUT", 0.25, ["U202.13", "C210.1"]), ("PA_SW", W50, ["C210.2", (43.7, 2.75)]), ("PA_SW", 0.22, [(43.7, 2.75), "U203.3"]),
    ("ANT_1", 0.22, ["U203.5", (44.85, 2.35)]), ("ANT_1", W50, [(44.85, 2.35), "FL201.1"]),
    ("ANT", W50, ["FL201.3", (47.1, 1.73), (47.1, 0.6), (47.7, 0.0), "J2.1"]),
    ("RX_1", 0.22, ["U203.1", (44.1, 1.6)]), ("RX_1", W50, [(44.1, 1.6), (44.2, 1.5), (44.2, -2.75), (43.95, -3.0)]), ("RX_1", 0.22, [(43.95, -3.0), "U301.5"]),
    ("RX_2", 0.22, ["U301.1", "C302.1"]), ("RX_3", 0.28, ["C302.2", "U302.3"]), ("RX_3", 0.3, ["C321.1", (40.35, -3.4)]), ("RX_4", 0.28, ["U302.4", "C310.1"]), ("RX_4A", 0.28, ["C310.2", "FL301.1"]),
    ("RX_5", 0.28, ["FL301.3", "C311.1"]), ("RX_5A", 0.28, ["C311.2", "U303.3"]), ("RX_5A", 0.3, ["C331.1", (33.45, -3.4)]), ("RX_6", 0.28, ["U303.4", "C303.1"]), ("RX_7", 0.3, ["C303.2", "T301.1"]),
    ("MB_P", 0.3, [(28.6, -2.5), "R303.1"]), ("MB_N", 0.3, [(28.6, -3.3), "R304.1"]), ("MM_P", 0.3, ["R303.2", "C305.1"]), ("MM_N", 0.3, ["R304.2", "C306.1"]),
    ("MIX_P", 0.25, [(25.03, -2.55), (23.84, -2.55)]), ("MIX_N", 0.25, [(25.03, -3.26), (23.84, -3.26)]),
    ("LO_P", 0.28, [(22.325, 0.13), (22.325, -1.06)]), ("LO_N", 0.25, [(21.65, 0.13), (21.65, -1.06)]),
    # 5 Gb/s, two 50 ohm lines side by side, the legs alike
    ("TD_P", 0.3, [(3.8, 2.25), "C101.1"]), ("TD_N", 0.3, [(3.8, 3.05), "C102.1"]),
    ("TD_PA", 0.2, ["C101.2", (8.0, 2.30), (8.45, 2.75), "U101.2"]), ("TD_NA", 0.2, ["C102.2", (8.25, 3.05), (8.45, 3.25), "U101.3"]),
    ("RD_P", 0.3, [(3.8, -1.85), "C412.2"]), ("RD_N", 0.3, [(3.8, -2.65), "C413.2"]),
    ("RDL_P", 0.2, ["U402.11", (8.2, -1.95), "C412.1"]), ("RDL_N", 0.2, ["U402.10", (8.45, -2.45), (8.25, -2.65), "C413.1"]),
]
# slow lines that the router found no way for: net, layer, width, points
SLOW = [("RX_LOAD", "F.Cu", 0.2, ["U301.3", (42.7, -2.35), "R301.1"]),
        ("3V0", "In3.Cu", 0.3, ["U302.6", (38.8, -1.8), (39.1, -1.5), (44.95, -1.5)]),      # the two switches, east of the 3.3 V
        ("IADJ", "F.Cu", 0.15, ["U304.8", "R302.1"]), ("VHOST", "B.Cu", 0.3, ["U901.1", "U901.4", (5.55, -0.35)]), ("3V0", "B.Cu", 0.2, ["R502.1", "U103.6"]),
        ("3V3_RX", "B.Cu", 0.25, ["C408.1", "U401.1"]), ("3V3_RX", "B.Cu", 0.25, ["C408.1", (20.5, -1.35)]), ("3V3_RX", "In3.Cu", 0.25, [(20.5, -1.35), (20.5, -4.2), (21.27, -4.95), (22.32, -4.95)]),
        ("3V0", "B.Cu", 0.25, ["U504.4", (31.1, -2.7)]),
        ("3V3_RX", "In3.Cu", 0.3, ["L407.1", (24.75, -4.95), (22.32, -4.95)]), ("3V3_RX", "F.Cu", 0.2, ["U304.6", "U304.7"]),
        ("SS", "In3.Cu", 0.15, ["U901.6", (9.78, -0.38), (11.55, -0.38), (12.1, -0.93)]),
        # the receive limiter's own supply, by the short way (rev A took it 24 mm round the transmit limiter): ferrite, pin 9, pin 12, and pin 15, which only wants to be high
        ("3V3_LIM", "B.Cu", 0.3, ["FB902.2", (10.1, -3.62), (9.85, -3.87), (9.5, -3.87), (9.2, -3.6), "C422.1"]), ("3V3_LIM", "F.Cu", 0.25, ["C422.1", (8.95, -2.95), "U402.9"]),
        ("3V3_LIM", "In3.Cu", 0.3, ["C422.1", (8.92, -1.5)]), ("3V3_LIM", "F.Cu", 0.25, [(8.92, -1.5), "U402.12"]),
        ("3V3_LIM", "F.Cu", 0.127, [(9.4, -1.45), (9.48, -1.2), (9.48, -0.8), (9.56, -0.56), (9.56, -0.155), (10.6, -0.155), (10.85, -0.405)])]
E = 0.3                                                 # copper to the board's edge
(TL, TW), H, N_ = PL.TONGUE, PL.BODY_W / 2 - E, PL.NOSE_W / 2 - E
Q = TW / 2 - E
BOARD = [(E, -Q), (TL + E, -Q), (TL + E, -H), (PL.BEZEL + E, -H), (PL.BEZEL + E, -N_), (PL.LENGTH - E, -N_)]
BOARD = BOARD + [(x, -y) for x, y in reversed(BOARD)]
box = lambda x0, y0, x1, y1: [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]       # noqa: E731
# both supplies on In2 and no signal there. 3.3 V: the west end, a finger to the regulator, the upper edge, then down to the power amplifier's
# corner. 3.0 V: the rest. (With the router let onto the supply layers, its tracks cut the 3.0 V into islands.) In3 is the signals'.
IN_3V3 = [(5.7, -5.4), (42.5, -5.4), (42.5, 5.4), (35.4, 5.4), (35.4, -0.85), (39.6, -0.85), (39.6, -3.8), (27.2, -3.8), (27.2, 0.4),
          (15.5, 0.4), (15.5, 4.3), (13.2, 4.3), (13.2, 1.0), (10.7, 1.0), (10.7, 5.4), (5.7, 5.4)]
# net, layer, polygon, priority, clearance
ZONES = [("GND", "F.Cu", BOARD, 0, 0.2), ("GND", "B.Cu", BOARD, 0, 0.15), ("GND", "In1.Cu", BOARD, 0, 0.15), ("GND", "In4.Cu", BOARD, 0, 0.15),
         ("GND", "In2.Cu", BOARD, 0, 0.15), ("GND", "In3.Cu", BOARD, 0, 0.15),
         ("3V3", "In2.Cu", IN_3V3, 3, 0.15), ("3V0", "In2.Cu", box(10.6, -5.4, 39.8, 5.4), 2, 0.15), ("3V0", "In2.Cu", box(42.4, -5.4, 46.9, 5.4), 2, 0.15),
         ("VHOST", "F.Cu", box(3.6, -0.5, 7.0, 1.12), 3, 0.15), ("VHOST", "B.Cu", box(4.75, -0.5, 7.75, 1.35), 3, 0.1),
         ("3V3", "B.Cu", box(8.93, -0.3, 11.05, 1.4), 3, 0.1), ("3V3", "F.Cu", box(37.3, -0.52, 39.95, 1.25), 3, 0.1)]
# a pad's via where it was when the router's copper (routes.json) was laid round it
HELD = {("U201", "6"): (30.385, 4.329), ("C404", "2"): (15.4, -0.07), ("C501", "2"): (31.228, 2.496),
        ("U201", "4"): (30.85, 2.25),                                   # 0.12 mm of solder mask to pin 3's opening (rev A: 0.081, JLCPCB asks 0.09)
        ("U203", "2"): (43.62, 2.17),                                   # the first switch's ground, 0.5 mm from its pin (rev A: 1.25)
        ("U901", "5"): (9.15, -0.35), ("U402", "13"): (9.9, -0.79)}     # they make room for 3V3_LIM's thin line to U402's pin 15
VIAS = [("GND", 32.5 + i * 0.9, 2.0 + j * 0.9) for i in (-1, 0, 1) for j in (-1, 0, 1)] + [("GND", 45.9, 2.1225), ("GND", 45.9, 2.5775)] + [       # under U201, whose footprint came with holes of its own; in FL201's middle land
        ("IADJ", "R302.1"), ("3V0", 31.1, -2.7), ("3V0", "U103.6"), ("3V3_RX", 20.5, -1.35), ("3V3_RX", "L407.1"), ("3V3_RX", 22.32, -4.95), ("3V0", "U302.6"), ("3V0", 44.95, -1.5), ("3V3_LIM", "C422.1"), ("3V3_LIM", 8.92, -1.5), ("SS", 9.25, 0.15), ("SS", 12.1, -0.93)] + [("VHOST", *q) for q in ((4.95, -0.3), (4.95, 0.75), (5.55, -0.3))] + \
       [("3V3", *q) for q in ((9.95, 0.67), (9.95, 0.21), (10.4, 0.21), (10.4, 0.67), (37.9, 0.2), (38.37, 0.2), (38.85, 0.2), (39.32, 0.2))]
# no fill: under the jack's pad down to the bottom's ground, and under the fast contacts down to In2's ground
VOIDS = [(("In1.Cu", "In2.Cu", "In3.Cu", "In4.Cu"), box(47.55, -1.55, 53.3, 1.55)), (("In1.Cu",), box(1.1, 1.8, 4.1, 3.4)), (("In1.Cu",), box(1.1, -3.0, 4.1, -1.4)),
         (("F.Cu",), box(47.3, -1.5, 53.3, 1.5)),
         (("F.Cu", "B.Cu"), box(0.0, -4.6, 1.5, 4.6)), (("In1.Cu", "In2.Cu", "In3.Cu", "In4.Cu"), box(0.0, -4.6, 0.9, 4.6))]   # nothing in front of the contacts, where the host's
# springs slide and the edge is bevelled. Rev A, ordered on 2026-12-24, has a strip of ground there: in front of contacts 15 and 16 it shorts the host's 3.3 V, and it was contact 6's only way to ground
FRONT = 1.5
# no routed track on the top beside the long 5.8 GHz lines, and nothing of the router's in the jack's void
BARS = [(("F.Cu",), box(43.75, -2.4, 44.7, 1.2), False), (("F.Cu",), box(27.95, 0.3, 28.6, 2.3), False), (("F.Cu",), box(22.0, 0.3, 28.3, 1.2), False),
        (("F.Cu",), box(46.7, -0.5, 47.9, 2.8), False), (("F.Cu", "In1.Cu", "In2.Cu", "In3.Cu", "In4.Cu", "B.Cu"), box(47.3, -1.6, 53.3, 1.6), True),
        (("In1.Cu", "In4.Cu"), BOARD, False)]


# the router may cross these two necks of the supplies but not put a via in them
NO_VIA = [box(26.2, -5.6, 41.0, -3.85), box(12.5, 4.3, 16.7, 5.6)]
# no stitching via here: the supplies' narrow places on In2, where a row of them would cut the copper through
BEHIND = 4.25                                                          # the first x at which a via may stand behind the gold contacts, which end at 4.0
NECKS = [box(5.7, -5.6, 42.6, -3.6), box(34.6, -4.0, 37.0, -0.6), box(11.0, -1.3, 17.2, 1.4), box(12.5, 4.1, 16.6, 5.6), box(35.0, -0.9, 42.6, 5.6), box(42.5, -5.6, 44.0, -2.0)]


OVER_3V0 = [box(10.6, -5.4, 39.8, 5.4), box(42.4, -5.4, 46.9, 5.4)]


def within(p, pts):
    n, c = len(pts), False
    for i in range(n):
        (x0, y0), (x1, y1) = pts[i], pts[(i + 1) % n]
        if (y0 > p[1]) != (y1 > p[1]) and p[0] < (x1 - x0) * (p[1] - y0) / (y1 - y0) + x0:
            c = not c
    return c


def on_its_copper(net, x, y, r=0.33):
    """Does a supply's via at (x, y) stand in that supply's own shape on In2, all round?"""
    if net not in ("3V3", "3V0"):
        return True
    ring = [(x + r * math.cos(k * math.pi / 4), y + r * math.sin(k * math.pi / 4)) for k in range(8)]
    if net == "3V3":
        return all(within(q, IN_3V3) for q in ring)
    return all(any(within(q, b) for b in OVER_3V0) and not within(q, IN_3V3) for q in ring)


def seg_dist(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    d = dx * dx + dy * dy
    t = 0.0 if d == 0 else max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / d))
    return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy)


def rect_dist(p, r):
    return math.hypot(max(r[0] - p[0], 0, p[0] - r[2]), max(r[1] - p[1], 0, p[1] - r[3]))


def seg_rect(a, b, r, n=24):
    return min(rect_dist((a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n), r) for k in range(n + 1))


class Copper:
    def __init__(self, board, nets, ox, oy, faults):
        self.b, self.nets, self.faults = board, nets, faults
        self.o = (ox, oy)
        self.P = lambda x, y: pcbnew.VECTOR2I(pcbnew.FromMM(round(ox + x, 5)), pcbnew.FromMM(round(oy + y, 5)))
        self.pads, self.at, self.vias, self.tracks = [], {}, [], []
        for f in board.GetFootprints():
            for p in f.Pads():
                q, m = p.GetBoundingBox(), pcbnew.ToMM
                r = (m(q.GetLeft()) - ox, m(q.GetTop()) - oy, m(q.GetRight()) - ox, m(q.GetBottom()) - oy)
                L = [n for n in ("F.Cu", "B.Cu") if p.IsOnLayer(LAYER[n])]
                drill = m(p.GetDrillSize().x)
                if not L and not drill:
                    continue                            # an opening for paste, no copper
                c = p.GetCenter()
                self.pads.append(dict(net=p.GetNetname(), r=r, layers=L, ref=f.GetReference(), num=p.GetNumber(), at=(m(c.x) - ox, m(c.y) - oy), drill=drill))
                self.at.setdefault("%s.%s" % (f.GetReference(), p.GetNumber()), self.pads[-1]["at"])
                if drill:
                    self.vias.append((p.GetNetname(), m(c.x) - ox, m(c.y) - oy, 2 * (min(r[2] - r[0], r[3] - r[1]) / 2), drill))

    # ---- laying
    def track(self, net, layer, a, b, w, lock=True):
        t = pcbnew.PCB_TRACK(self.b)
        t.SetStart(self.P(*a))
        t.SetEnd(self.P(*b))
        t.SetWidth(pcbnew.FromMM(w))
        t.SetLayer(LAYER[layer])
        t.SetNet(self.nets[net])
        t.SetLocked(lock)
        self.b.Add(t)
        self.tracks.append((net, layer, a, b, w))

    def via(self, net, x, y, size=VIA, lock=True):
        v = pcbnew.PCB_VIA(self.b)
        v.SetPosition(self.P(x, y))
        v.SetWidth(pcbnew.FromMM(size[0]))
        v.SetDrill(pcbnew.FromMM(size[1]))
        v.SetNet(self.nets[net])
        v.SetLocked(lock)
        self.b.Add(v)
        self.vias.append((net, x, y, size[0], size[1]))

    def zone(self, net, layer, pts, priority, clearance):
        z = pcbnew.ZONE(self.b)
        z.SetLayer(LAYER[layer])
        z.SetNet(self.nets[net])
        o = z.Outline()
        o.NewOutline()
        for p in pts:
            o.Append(self.P(*p))
        z.SetAssignedPriority(priority)
        z.SetLocalClearance(pcbnew.FromMM(clearance))
        z.SetMinThickness(pcbnew.FromMM(0.13))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
        self.b.Add(z)

    def area(self, layers, pts, fill=True, tracks=True, vias=True):
        """A rule area: True allows."""
        z = pcbnew.ZONE(self.b)
        z.SetIsRuleArea(True)
        s = pcbnew.LSET()
        for n in layers:
            s.AddLayer(LAYER[n])
        z.SetLayerSet(s)
        o = z.Outline()
        o.NewOutline()
        for p in pts:
            o.Append(self.P(*p))
        z.SetDoNotAllowZoneFills(not fill)
        z.SetDoNotAllowTracks(not tracks)
        z.SetDoNotAllowVias(not vias)
        z.SetDoNotAllowPads(False)
        z.SetDoNotAllowFootprints(False)
        self.b.Add(z)

    # ---- the exact tests
    def via_ok(self, net, x, y, size=VIA, extra=0.0, own_pads=False):
        """Is there room for a through via here? The copper's clearance, 0.2 mm from hole to copper, 0.25 mm from hole to hole. own_pads: not
        over a pad of its own net either."""
        r, h = size[0] / 2, size[1] / 2
        if not self.inside(x, y, r + 0.3 - 0.02):
            return False
        for p in self.pads:
            if p["net"] != net or own_pads:
                if rect_dist((x, y), p["r"]) < max(r + GAP + extra, h + 0.2) - 1e-6:
                    return False
        for n, vx, vy, vd, vh in self.vias:
            d = math.hypot(vx - x, vy - y)
            if d < h + vh / 2 + 0.25 - 1e-6 or (n != net and d < max(r + vd / 2 + GAP + extra, h + vd / 2 + 0.2, vh / 2 + r + 0.2) - 1e-6):
                return False
        for n, layer, a, b, w in self.tracks:
            if n != net and seg_dist((x, y), a, b) < max(r + GAP + extra + (0.1 if n in self.rf else 0), h + 0.2) + w / 2 - 1e-6:
                return False
        return not any(vias and min(p[0] for p in pts) - r < x < max(p[0] for p in pts) + r and min(p[1] for p in pts) - r < y < max(p[1] for p in pts) + r
                       for _, pts, vias in BARS)

    def inside(self, x, y, m):
        w = (PL.TONGUE[1] if x - m < PL.TONGUE[0] else PL.BODY_W if x - m < PL.BEZEL else PL.NOSE_W) / 2
        return m <= x <= PL.LENGTH - m and abs(y) <= w - m

    def track_ok(self, net, layer, a, b, w):
        for p in self.pads:
            if p["net"] != net and layer in p["layers"] and seg_rect(a, b, p["r"]) < w / 2 + GAP - 1e-6:
                return False
        for n, vx, vy, vd, vh in self.vias:
            if n != net and seg_dist((vx, vy), a, b) < max(vd / 2 + GAP, vh / 2 + 0.2) + w / 2 - 1e-6:
                return False
        for n, l2, c, d, w2 in self.tracks:
            if n != net and l2 == layer:
                k = 12
                if min(seg_dist((a[0] + (b[0] - a[0]) * i / k, a[1] + (b[1] - a[1]) * i / k), c, d) for i in range(k + 1)) < w / 2 + w2 / 2 + GAP - 1e-6:
                    return False
        return True

    # ---- the plan
    def pad_via(self, p):
        """A via for one pad of a net with a plane: in the pad, else beside it on a short track. A via already in the pad serves."""
        net, r, (cx, cy) = p["net"], p["r"], p["at"]
        L = p["layers"][0]
        if (p["ref"], p["num"]) in HELD:
            q = HELD[p["ref"], p["num"]]
            if self.via_ok(net, *q) and self.track_ok(net, L, (cx, cy), q, 0.15):
                self.via(net, *q)
                self.track(net, L, (cx, cy), q, min(0.3, max(0.15, min(r[2] - r[0], r[3] - r[1]))))
                return math.dist(q, (cx, cy))
            self.faults.append("the held via of %s.%s has no room" % (p["ref"], p["num"]))
        if any(n == net and r[0] - 0.05 <= x <= r[2] + 0.05 and r[1] - 0.05 <= y <= r[3] + 0.05 for n, x, y, d, h in self.vias):
            return 0.0
        w, h = r[2] - r[0], r[3] - r[1]
        inpad = [(cx + dx, cy + dy) for dx in ([0] + [s * k * 0.05 for k in range(1, int(max(0, w / 2 - 0.12) / 0.05) + 1) for s in (1, -1)])
                 for dy in ([0] + [s * k * 0.05 for k in range(1, int(max(0, h / 2 - 0.12) / 0.05) + 1) for s in (1, -1)])]
        inpad.sort(key=lambda q: math.dist(q, (cx, cy)))
        for q in inpad:
            if on_its_copper(net, *q) and self.via_ok(net, *q):
                self.via(net, *q)
                return 0.0
        for k in range(4, 37):                          # rings, 0.05 mm at a time, to 1.8 mm
            d = k * 0.05
            for j in range(32):
                a = 2 * math.pi * j / 32
                q = (round(cx + d * math.cos(a), 3), round(cy + d * math.sin(a), 3))
                near = [v for v in self.vias if v[0] == net and math.dist(v[1:3], q) < 0.05]
                w_ = min(0.3, max(0.15, min(w, h)))
                if (near or on_its_copper(net, *q) and self.via_ok(net, *q)) and self.track_ok(net, L, (cx, cy), q, w_):
                    if not near:
                        self.via(net, *q)
                    self.track(net, L, (cx, cy), q if not near else near[0][1:3], w_)
                    return d
        return None

    def plan(self, rf):
        self.rf = set(rf)
        n0 = len(self.vias)
        for net, w, pts in LINES:
            pts = [self.at[p] if isinstance(p, str) else p for p in pts]
            for a, b in zip(pts, pts[1:]):
                if not self.track_ok(net, "F.Cu", a, b, w):
                    self.faults.append("the planned line %s from (%.2f, %.2f) to (%.2f, %.2f) has no room" % (net, *a, *b))
                self.track(net, "F.Cu", a, b, w)
        for net, layer, w, pts in SLOW:
            pts = [self.at[p] if isinstance(p, str) else p for p in pts]
            for a, b in zip(pts, pts[1:]):
                if not self.track_ok(net, layer, a, b, w):
                    self.faults.append("the planned line %s from (%.2f, %.2f) to (%.2f, %.2f) has no room" % (net, *a, *b))
                self.track(net, layer, a, b, w)
        for net, *q in VIAS:
            x, y = self.at[q[0]] if isinstance(q[0], str) else q
            if not self.via_ok(net, x, y):
                self.faults.append("the planned via of %s at (%.2f, %.2f) has no room" % (net, x, y))
            self.via(net, x, y)
        for p in list(self.pads):                       # under each chip's own ground land, a grid
            w, h = p["r"][2] - p["r"][0], p["r"][3] - p["r"][1]
            if p["net"] == "GND" and min(w, h) >= 0.85 and w * h > 1.4 and p["ref"] not in ("J1",) and p["layers"]:
                nx, ny = max(2, int((w - 0.3) / 0.5) + 1), max(2, int((h - 0.3) / 0.5) + 1)
                k = 0
                for i in range(nx):
                    for j in range(ny):
                        x, y = p["at"][0] + (i - (nx - 1) / 2) * 0.5, p["at"][1] + (j - (ny - 1) / 2) * 0.5
                        if self.via_ok("GND", x, y):
                            self.via("GND", x, y)
                            k += 1
                p["grid"] = k
        for p in self.pads:                             # and the amplifiers' small ones: how many stand in each
            if p["net"] == "GND" and p["ref"] in ("U102", "U103", "U302", "U303") and p["num"] == "7":
                r = p["r"]
                for q in [(p["at"][0] + dx * 0.5, p["at"][1] + dy * 0.5) for dx, dy in ((0, 0), (0, 1), (0, -1), (1, 0), (-1, 0), (0.5, 0.5), (-0.5, -0.5), (0.5, -0.5), (-0.5, 0.5))]:
                    if r[0] + 0.05 < q[0] < r[2] - 0.05 and r[1] + 0.05 < q[1] < r[3] - 0.05 and self.via_ok("GND", *q):
                        self.via("GND", *q)
                p["grid"] = sum(n == "GND" and r[0] < x < r[2] and r[1] < y < r[3] for n, x, y, d, h in self.vias)
        self.grids = {"%s.%s" % (p["ref"], p["num"]): p["grid"] for p in self.pads if "grid" in p}
        far = {}
        order = sorted((p for p in self.pads if p["net"] in PLANE and p["layers"] and not p["drill"] and p["ref"] != "J1"), key=lambda p: (p["r"][2] - p["r"][0]) * (p["r"][3] - p["r"][1]))
        for p in order:                                 # the smallest pads first: they have the least choice
            d = self.pad_via(p)
            if d is None:
                far["%s.%s" % (p["ref"], p["num"])] = p["net"]
        self.stuck = far
        print("planned: %d vias; ground vias in lands: %s" % (len(self.vias) - n0, ", ".join("%s %d" % kv for kv in sorted(self.grids.items()))))
        if far:
            print("  no via of their own (the pour must reach them): " + ", ".join("%s (%s)" % kv for kv in sorted(far.items())))

    def contacts(self):
        """A ground via behind each ground contact, never in it: the host's springs slide over the contacts and rest about 2.5 to 3 mm in. After the
        routed copper, among which they must find room."""
        for p in [p for p in self.pads if p["ref"] == "J1" and p["net"] == "GND"]:
            end, best = (p["r"][2] - 0.15, p["at"][1]), None
            for i in range(37):
                for j in range(-18, 19):
                    q = (round(BEHIND + i * 0.05, 3), round(end[1] + j * 0.05, 3))
                    d = math.dist(q, end)
                    if (best is None or d < best[0]) and self.track_ok("GND", p["layers"][0], end, q, 0.3):
                        near = [v for v in self.vias if v[0] == "GND" and math.dist(v[1:3], q) < 0.06]
                        if near or self.via_ok("GND", *q):
                            best = (d, near[0][1:3] if near else q, bool(near))
            if best is None:
                self.faults.append("no room for a ground via behind contact %s" % p["num"])
                continue
            if not best[2]:
                self.via("GND", *best[1])
            self.track("GND", p["layers"][0], end, best[1], 0.3)
            print("  contact %s: its ground via %.2f mm from its end" % (p["num"], best[0]))
        for net, x, y, d, h in self.vias:
            if x < BEHIND - 1e-6:
                self.faults.append("a via of %s at (%.2f, %.2f), among the contacts" % (net, x, y))

    def pours(self):
        for net, layer, pts, pr, cl in ZONES:
            self.zone(net, layer, pts, pr, cl)
        for layers, pts in VOIDS:
            self.area(layers, pts, fill=False)

    def bars(self):
        for layers, pts, vias in BARS:
            self.area(layers, pts, tracks=False, vias=not vias)
        for pts in NO_VIA:
            self.area(list(LAYER), pts, vias=False)

    def routed(self, stages=None):
        """The router's copper, from gen/routes.json."""
        if not os.path.exists(ROUTES):
            return 0
        kept, n = json.load(open(ROUTES)), 0
        gone = {r for d in kept.values() for r in d.get("replaces", [])}
        for s in [s for s in kept if s not in gone] if stages is None else [s for s in kept if s in stages or "+" + s in stages]:
            lock = stages is None or "+" + s not in stages       # "+near": the router may move it
            for net, layer, x0, y0, x1, y1, w in kept[s]["tracks"]:
                self.track(net, layer, (x0, y0), (x1, y1), w, lock)
                n += 1
            for net, x, y, d, h in kept[s]["vias"]:
                self.via(net, x, y, (d, h), lock)
        return n

    def stitch(self, step=1.0):
        """Ground vias wherever there is room, so that no spot of a pour is far from one."""
        n, y = 0, -6.2
        ground = [v[1:3] for v in self.vias if v[0] == "GND"]
        while y <= 6.21:
            x = 0.6
            while x < PL.LENGTH - 0.4:
                if x > 4.4 and not any(q[0][0] < x < q[2][0] and q[0][1] < y < q[2][1] for q in NECKS) and all(abs(x - v[0]) > 0.75 or abs(y - v[1]) > 0.75 or math.hypot(x - v[0], y - v[1]) > 0.75 for v in ground) and \
                        self.via_ok("GND", round(x, 3), round(y, 3), extra=0.05, own_pads=True):
                    self.via("GND", round(x, 3), round(y, 3))
                    ground.append((x, y))
                    n += 1
                x += step / 4
            y += step / 4
        return n
