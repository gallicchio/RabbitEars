#!/usr/bin/env python3
"""What ai-pcb-design's check_lands.py cannot see of the three footprints that JLCPCB's drawings do not cover: on the board as placed, the side,
the net and the distance from the board's edge of each SFP contact and of the jack's lands; and that C304's pads are those of the common 0201.

    python3 tools/lands_placed.py [BOARD.kicad_pcb]        exit 1 and a FAIL line for each fault; without a name, hardware/RabbitEars.kicad_pcb

The numbers here are read from INF-8074i figures 2 and 3 and from Amphenol's outline of the 132289, not from gen/footprints.py."""
import os
import sys
try:
    import pcbnew
except ImportError:                                                     # once more under KiCad's own Python
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import kienv
    py = kienv.python()
    if os.environ.get("LANDS_AGAIN"):
        raise
    os.execve(py[0], py + [os.path.abspath(__file__)] + [os.path.abspath(a) for a in sys.argv[1:]], dict(os.environ, LANDS_AGAIN="1"))

b = pcbnew.LoadBoard(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "hardware", "RabbitEars.kicad_pcb"))
mm = pcbnew.ToMM
fps = {f.GetReference(): f for f in b.GetFootprints()}
box = b.GetBoardEdgesBoundingBox()
w = max(mm(d.GetWidth()) for d in b.GetDrawings() if d.GetLayer() == pcbnew.Edge_Cuts)
X0, X1, Y0, Y1 = (mm(box.GetLeft()) + w / 2, mm(box.GetRight()) - w / 2, mm(box.GetTop()) + w / 2, mm(box.GetBottom()) - w / 2)
yc, bad, n = (Y0 + Y1) / 2, [], 0


def ask(what, got, want, tol=0.0):
    global n
    n += 1
    if (abs(got - want) > tol) if isinstance(want, float) else got != want:
        bad.append("FAIL %s: %s, not %s" % (what, got, want))


def lands(ref):
    for p in fps[ref].Pads():
        r = p.GetBoundingBox()
        yield p, [s for s, l in (("top", pcbnew.F_Cu), ("bottom", pcbnew.B_Cu)) if p.IsOnLayer(l)], mm(r.GetLeft()), mm(r.GetRight()), mm(r.GetTop()), mm(r.GetBottom())


# Figure 3, seen from above with the contacts to the RIGHT, from the top down; here the contacts are to the LEFT, so everything is turned by 180 degrees.
TOP = "20 VeeT,19 TD-,18 TD+,17 VeeT,16 VccT,15 VccR,14 VeeR,13 RD+,12 RD-,11 VeeR"
BOTTOM = "1 VeeT,2 TxFault,3 TxDisable,4 MOD-DEF2,5 MOD-DEF1,6 MOD-DEF0,7 RateSelect,8 LOS,9 VeeR,10 VeeR"
OURS = {"VeeT": "GND", "VeeR": "GND", "VccT": "VHOST", "VccR": "VHOST", "TxFault": "TX_FAULT", "TxDisable": "TX_DISABLE", "MOD-DEF2": "SDA", "MOD-DEF1": "SCL", "MOD-DEF0": "GND",
        "RateSelect": "RATE_SEL", "LOS": "LOS", "TD+": "TD_P", "TD-": "TD_N", "RD+": "RD_P", "RD-": "RD_N"}
first, last = {"top": 3.8, "bottom": 3.4}, {}
want = {}
for side, row in (("top", TOP), ("bottom", BOTTOM)):
    for k, c in enumerate(row.split(",")):
        num, name = c.split()
        start = 0.5 if name.startswith("Vee") else 0.9 if name.startswith("Vcc") else 1.3
        want[num] = (side, name, first[side] - 0.8 * k, start)
nets = {}
for p, sides, l, r, t, d in lands("J1"):
    side, name, y, start = want.pop(p.GetNumber())
    q = "J1.%s %s" % (p.GetNumber(), name)
    ask(q + " side", sides, [side]); ask(q + " y", (t + d) / 2 - yc, y, 0.01); ask(q + " width", d - t, 0.6, 0.01); ask(q + " from the edge", l - X0, start, 0.05)
    ask(q + " reaches 3.5", r - X0 >= 3.5, True)
    nets[p.GetNumber(), name] = p.GetNetname().split("/")[-1]
ask("contacts missing", sorted(want), [])
print("J1 nets:", ", ".join("%s %s=%s" % (a, c, v) for (a, c), v in sorted(nets.items(), key=lambda k: int(k[0][0]))))
for (num, name), v in nets.items():
    if (num, name) != ("9", "VeeR"):                                    # RS1 on an SFP+ host: an input here on purpose
        ask("J1.%s net" % num, v, OURS[name])

tongue = [mm(v.y) - yc for d in b.GetDrawings() if d.GetLayer() == pcbnew.Edge_Cuts for v in (d.GetStart(), d.GetEnd()) if mm(v.x) - X0 < 0.5]
ask("tongue above the middle", -min(tongue), 4.6, 0.05); ask("tongue below the middle", max(tongue), 4.6, 0.05)          # 9.2 +-0.1, datum D

# The jack: pin and upper legs on the top, the longer lower legs on the bottom; legs 1.02 wide at +-4.25, 4.75 long from the edge.
seen = []
for p, sides, l, r, t, d in lands("J2"):
    q = "J2.%s %s" % (p.GetNumber(), sides); y = (t + d) / 2 - yc; half = 0.38 if p.GetNumber() == "1" else 0.51
    seen.append((p.GetNumber(), sides[0], round(y, 2)))
    ask(q + " wide enough", (d - t) / 2 >= half, True); ask(q + " reaches the end of the 4.75", X1 - l >= 4.75, True); ask(q + " from the edge", X1 - r, 0.3, 0.02)
    ask(q + " net", p.GetNetname().split("/")[-1], "ANT" if p.GetNumber() == "1" else "GND")
ask("J2 lands", sorted(seen), sorted([("1", "top", 0.0)] + [("2", s, y) for s in ("top", "bottom") for y in (-4.25, 4.25)]))

# C304 against any 0201 of the compared footprint: sizes and places in the footprint's own frame, the paste apart.
def own(f):
    return sorted((p.GetNumber(), round(mm(p.GetFPRelativePosition().x), 4), round(mm(p.GetFPRelativePosition().y), 4), round(mm(p.GetSize().x), 4), round(mm(p.GetSize().y), 4)) for p in f.Pads() if p.GetNumber())
common = next(f for f in fps.values() if f.GetFPIDAsString().split(":")[-1] == "C_0201_0603Metric" and not f.IsFlipped())
ask("C304 against %s" % common.GetReference(), own(fps["C304"]), own(common))
print("C304", own(fps["C304"]))
print("board %.2f x %.2f mm; %d questions, %d faults" % (X1 - X0, Y1 - Y0, n, len(bad)))
print("\n".join(bad))
sys.exit(bool(bad))
