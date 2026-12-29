#!/usr/bin/env python3
"""Make hardware/RabbitEars.kicad_pcb: the outline of the SFP agreement and every part of gen/circuit.py where gen/place.py
puts it, with its nets; the planned copper (gen/copper.py) and the routed (gen/routes.json). Then measure the floorplan.

    python3 gen/board.py            writes the board, build/floorplan.json, prints the report; exit 1 on any fault
    python3 gen/board.py --router [stage ...]    writes build/route/in.kicad_pcb instead: the planned copper and those stages, for the router

Runs inside KiCad's own Python (it starts itself there through tools/kienv.py).
"""
import json
import math
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "tools"))
if "--inside" not in sys.argv:
    import kienv
    if subprocess.run([sys.executable, os.path.join(ROOT, "gen", "footprints.py")], cwd=ROOT).returncode:       # the library first: a change there must reach the board
        sys.exit(1)
    sys.exit(subprocess.run(kienv.python() + [os.path.abspath(__file__), "--inside"] + sys.argv[1:], cwd=ROOT, stderr=subprocess.DEVNULL if "-q" in sys.argv else None).returncode)

import pcbnew                                                           # noqa: E402
import board_info as BI                                                 # noqa: E402
import copper                                                           # noqa: E402
import stack                                                            # noqa: E402
import circuit                                                          # noqa: E402
import footprints as FP                                                 # noqa: E402
import project as PR                                                    # noqa: E402
import place as P                                                       # noqa: E402

OX, OY = 120.0, 80.0
mm = pcbnew.FromMM
V = lambda x, y: pcbnew.VECTOR2I(mm(OX + x), mm(OY + y))
RF = PR.RF_NETS
RF50 = [n for n in RF if n[-2:] not in ("_P", "_N") or n == "PAT_P"]    # the single lines; the pairs have widths of their own


def outline(b):
    (tl, tw), h, n = P.TONGUE, P.BODY_W / 2, P.NOSE_W / 2
    q = tw / 2
    half = [(0, -q), (tl, -q), (tl, -h)] + ([(P.BEZEL, -h), (P.BEZEL, -n)] if n != h else []) + [(P.LENGTH, -n)]
    pts = half + [(x, -y) for x, y in reversed(half)]
    for a, c in zip(pts, pts[1:] + pts[:1]):
        s = pcbnew.PCB_SHAPE(b, pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(V(*a))
        s.SetEnd(V(*c))
        s.SetLayer(pcbnew.Edge_Cuts)
        s.SetWidth(mm(0.05))
        b.Add(s)
    return pts


def bare(b):
    """The solder mask's opening under the power amplifier."""
    s = pcbnew.PCB_SHAPE(b, pcbnew.SHAPE_T_RECT)
    s.SetStart(V(P.BARE[0], P.BARE[1]))
    s.SetEnd(V(P.BARE[2], P.BARE[3]))
    s.SetLayer(pcbnew.B_Mask)
    s.SetWidth(0)
    s.SetFilled(True)
    b.Add(s)


def name(b):
    """The board's name, revision and month, printed on the underside beside the jack, where no part stands, and what TP501 is. Rev A carries none of it."""
    for x, y, turn, words in ((45.75, 0.0, 90, BI.NAME), (47.05, 0.0, 90, BI.BOARD_REV + " " + BI.BOARD_DATE[:7]), (35.75, -4.2, 0, "WP")):
        t = pcbnew.PCB_TEXT(b)
        t.SetText(words)
        t.SetPosition(V(x, y))
        t.SetLayer(pcbnew.B_SilkS)
        t.SetMirrored(True)
        t.SetTextSize(pcbnew.VECTOR2I(mm(1.0), mm(1.0)))
        t.SetTextThickness(mm(0.15))
        t.SetTextAngleDegrees(turn)
        b.Add(t)


def in_front(b):
    """Copper in front of the contacts: none on the outer layers up to copper.FRONT but the contacts themselves, none on the inner ones up to 0.9 mm.
    The host's springs slide over that strip, 3.3 V among them, and the edge is bevelled there. And each ground contact has a via of its own behind it."""
    out = []
    for n, layer in copper.LAYER.items():
        front = mm(OX + (copper.FRONT if n in ("F.Cu", "B.Cu") else 0.9)) - 2000
        for z in b.Zones():
            if not z.GetIsRuleArea() and z.IsOnLayer(layer):
                p = z.GetFilledPolysList(layer)
                if p.OutlineCount() and p.BBox().GetLeft() < front:
                    out.append("%s of %s reaches x = %.2f, in front of the contacts" % (n, z.GetNetname(), pcbnew.ToMM(p.BBox().GetLeft()) - OX))
        for t in b.GetTracks():
            if t.IsOnLayer(layer) and t.GetBoundingBox().GetLeft() < front:
                out.append("a track or via of %s on %s in front of the contacts" % (t.GetNetname(), n))
    grounds = [p for f in b.GetFootprints() if f.GetReference() == "J1" for p in f.Pads() if p.GetNetname() == "GND"]
    ends = [(t.GetStart(), t.GetEnd()) for t in b.GetTracks() if t.Type() != pcbnew.PCB_VIA_T and t.GetNetname() == "GND"]
    vias = [t.GetPosition() for t in b.GetTracks() if t.Type() == pcbnew.PCB_VIA_T and t.GetNetname() == "GND"]
    for p in grounds:
        box = p.GetBoundingBox()
        far = [q for a, c in ends for i, q in ((a, c), (c, a)) if box.Contains(i) and any((q - v).EuclideanNorm() < 1000 for v in vias)]
        if not far:
            out.append("contact %s has no ground via of its own" % p.GetNumber())
    return out


def width_at(x):
    return P.TONGUE[1] if x < P.TONGUE[0] else P.BODY_W if x < P.BEZEL else P.NOSE_W


def rect(fp, layer):
    """The part's outline on a layer, as (x0, y0, x1, y1) in board millimetres."""
    r = None
    for g in fp.GraphicalItems():
        if g.GetLayer() == layer and g.Type() == pcbnew.PCB_SHAPE_T:
            w = g.GetWidth() / 2
            x = g.GetBoundingBox()
            q = (x.GetLeft() + w, x.GetTop() + w, x.GetRight() - w, x.GetBottom() - w)
            r = q if r is None else (min(r[0], q[0]), min(r[1], q[1]), max(r[2], q[2]), max(r[3], q[3]))
    return None if r is None else tuple(round(pcbnew.ToMM(int(v)) - o, 3) for v, o in zip(r, (OX, OY, OX, OY)))


def overlap(a, b, gap=0.0):
    return min(a[2], b[2]) - max(a[0], b[0]) > gap and min(a[3], b[3]) - max(a[1], b[1]) > gap


def main():
    c = circuit.build()
    faults = []
    missing = [r for r in c.parts if r not in P.AT] + ["%s (not in the circuit)" % r for r in P.AT if r not in c.parts]
    if missing:
        print("no place for: " + " ".join(missing))
        return 1
    b = pcbnew.CreateEmptyBoard()
    b.SetCopperLayerCount(6)
    b.GetDesignSettings().SetBoardThickness(mm(1.0))
    tb = b.GetTitleBlock()
    tb.SetTitle(BI.NAME + ": " + BI.TAGLINE)
    tb.SetDate(BI.BOARD_DATE)
    tb.SetRevision(BI.BOARD_REV)
    outline(b)
    bare(b)
    name(b)
    nets = {}
    for n in c.nets:
        nets[n] = pcbnew.NETINFO_ITEM(b, n)
        b.Add(nets[n])
    fps, pads = {}, {}
    for ref, inst in c.parts.items():
        x, y, rot, side = P.AT[ref]
        f = pcbnew.FootprintLoad(FP.OUT, FP.name_of(inst))
        f.SetReference(ref)
        f.SetValue(inst.value + (" DNP" if inst.dnp else ""))              # as the drawn schematic writes it
        if inst.dnp:
            f.SetDNP(True)
        if inst.type.lcsc:
            f.SetField("LCSC", inst.type.lcsc)
            f.GetField("LCSC").SetVisible(False)
            f.GetField("LCSC").SetLayer(pcbnew.F_Fab)
        f.SetFPIDAsString("RabbitEars:" + FP.name_of(inst))
        f.SetPosition(V(x, y))
        b.Add(f)
        if side == "B":
            f.Flip(V(x, y), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
        f.SetOrientationDegrees(rot)
        f.Reference().SetVisible(False)
        names = {p.num: p.name for p in inst.type.pins}
        for p in f.Pads():
            net = inst.net.get(p.GetNumber())
            if net:
                p.SetNet(nets[net])
                q = p.GetPosition()
                pads.setdefault(net, []).append((ref, p.GetNumber(), pcbnew.ToMM(q.x) - OX, pcbnew.ToMM(q.y) - OY))
            elif p.GetNumber() in names:                 # an open pin: KiCad's own name for it, as in the drawn schematic
                n = "unconnected-(%s-%s-Pad%s)" % (ref, names[p.GetNumber()], p.GetNumber())
                if n not in nets:
                    nets[n] = pcbnew.NETINFO_ITEM(b, n)
                    b.Add(nets[n])
                p.SetNet(nets[n])
        fps[ref] = f
    os.makedirs(BI.HW, exist_ok=True)
    path = os.path.join(BI.HW, BI.NAME + ".kicad_pcb")
    router = "--router" in sys.argv
    cu = copper.Copper(b, nets, OX, OY, faults)
    cu.plan(RF)
    if router:
        cu.bars()
        cu.routed(sys.argv[sys.argv.index("--router") + 1:])
        path = os.path.join(os.environ.get("ROUTE_DIR") or os.path.join(ROOT, "build", "route"), "in.kicad_pcb")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        shutil.copy(os.path.join(BI.HW, BI.NAME + ".kicad_pro"), path.replace("_pcb", "_pro"))
    else:
        n = cu.routed()
        cu.contacts()
        print("routed: %d tracks; %d stitching vias" % (n, cu.stitch()))
    cu.pours()
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    pcbnew.SaveBoard(path, b)
    for k, n in cu.grids.items():                       # a chip's ground land with at least two ground vias in it, but for the two small slow ones
        if n < 2 and k.split(".")[0] not in ("J2", "U503", "U505"):
            faults.append("%s has %d ground vias in its land" % (k, n))
    if router:
        print("\n".join(faults))
        return 1 if faults else 0

    # ---- does it hold?
    faults += in_front(b)
    cy, body = {}, {}
    for r, f in fps.items():
        under = P.AT[r][3] == "B"
        cy[r] = rect(f, pcbnew.B_CrtYd if under else pcbnew.F_CrtYd)
        body[r] = rect(f, pcbnew.B_Fab if under else pcbnew.F_Fab) or cy[r]
    refs = list(fps)
    for i, r in enumerate(refs):
        for s in refs[i + 1:]:
            both = "J1" in (r, s) or "J2" in (r, s)
            if P.AT[r][3] != P.AT[s][3] and not both:
                continue
            if overlap(cy[r], cy[s], 0.011):
                if {(r, s), (s, r)} & (P.CLOSE | P.TIGHT):
                    g = tuple(v + d for v, d in zip(body[r], (-0.12, -0.12, 0.12, 0.12)))
                    if not overlap(g, body[s]):
                        continue
                    faults.append("%s and %s: bodies nearer than 0.12 mm" % (r, s))
                else:
                    faults.append("%s and %s: courtyards overlap by %.2f x %.2f" % (
                        r, s, min(cy[r][2], cy[s][2]) - max(cy[r][0], cy[s][0]), min(cy[r][3], cy[s][3]) - max(cy[r][1], cy[s][1])))
    for r, f in fps.items():                            # every pad 0.3 mm inside the edge
        if r in ("J1", "J2"):
            continue
        for p in f.Pads():
            q = p.GetBoundingBox()
            x0, y0, x1, y1 = (pcbnew.ToMM(int(v)) - o for v, o in zip((q.GetLeft(), q.GetTop(), q.GetRight(), q.GetBottom()), (OX, OY, OX, OY)))
            room = min(min(width_at(x0), width_at(x1)) / 2 - max(abs(y0), abs(y1)), P.LENGTH - x1, x0)
            if room < 0.299:
                faults.append("%s pad %s is %.2f mm from the edge" % (r, p.GetNumber(), room))
        if P.AT[r][3] == "B" and overlap(cy[r], P.HEAT):
            faults.append("%s stands under the power amplifier" % r)
    lines = {}
    for n in RF:
        at = [q for q in pads[n] if q[0] not in ("C121", "C131", "C321", "C331")]
        done, todo, tot, worst = [at[0]], at[1:], 0.0, 0.0
        while todo:                                     # the shortest tree through its pads
            d, k = min((math.dist(p[2:], q[2:]), q) for p in done for q in todo)
            tot, worst = tot + d, max(worst, d)
            done.append(k)
            todo.remove(k)
        lines[n] = round(tot, 2)
    shunt = {}
    for cap, u in P.CLOSE:
        n = c.parts[cap].net["1"]
        a = next(q for q in pads[n] if q[0] == cap)
        d = next(q for q in pads[n] if q[0] == u)
        shunt[cap] = round(math.dist(a[2:], d[2:]), 2)
        if shunt[cap] > 0.8:
            faults.append("%s is %.2f mm from its pin (CostasLink rev B, row 8)" % (cap, shunt[cap]))
    area = {s: sum((q[2] - q[0]) * (q[3] - q[1]) for r, q in cy.items() if P.AT[r][3] == s and r not in ("J1", "J2")) for s in "TB"}
    room = (P.BEZEL - P.TONGUE[0]) * P.BODY_W + (P.LENGTH - 5.7 - P.BEZEL) * P.NOSE_W + 3.2 * 9.2
    print("%d parts, %d on top, %d under" % (len(fps), sum(v[3] == "T" for v in P.AT.values()), sum(v[3] == "B" for v in P.AT.values())))
    print("courtyards fill %.0f %% of the top and %.0f %% of the underside" % (100 * area["T"] / room, 100 * area["B"] / room))
    print("5.8 GHz lines, straight from pad to pad, mm: " + ", ".join("%s %.1f" % (k, v) for k, v in lines.items()))
    print("  the longest: %s" % ", ".join("%s %.1f" % kv for kv in sorted(lines.items(), key=lambda kv: -kv[1])[:4]))
    print("input capacitors, centre to pin, mm: " + ", ".join("%s %.2f" % kv for kv in sorted(shunt.items())))
    os.makedirs(os.path.join(ROOT, "build"), exist_ok=True)
    # the 5.8 GHz lines as laid: only short pieces at the parts may leave 50 ohm (an outside reviewer narrowed them all to 0.2 mm and no check saw it)
    # The gap is the pour's own: this line said 0.25 while the pour stood at 0.20, and JLCPCB's engineers stopped the order to ask (2026-12-25)
    gap = max(pcbnew.ToMM(z.GetLocalClearance() or 0) for z in b.Zones() if z.GetNetname().lstrip("/") == "GND" and z.IsOnLayer(pcbnew.F_Cu) and not z.GetIsRuleArea())
    study = [(l["w"], l["z0"]) for l in json.load(open(os.path.join(ROOT, "sim", "line_study.json")))["lines"] if abs(l["gap"] - gap) < 0.001]
    if not study:
        raise SystemExit("sim/line_study.json has no line beside ground at %.3f mm, where the pour stands: solve it" % gap)
    off = {}
    for t in b.GetTracks():
        net = t.GetNetname().lstrip("/")
        if t.Type() != pcbnew.PCB_VIA_T and t.GetLayer() == pcbnew.F_Cu and net in RF50:
            w = pcbnew.ToMM(t.GetWidth())
            z = min((abs(w - q), v) for q, v in study)[1]
            if abs(z - 50) > 2.5:
                off[net] = off.get(net, 0) + pcbnew.ToMM(t.GetLength())
    for net, long in off.items():
        if long > 1.6:
            faults.append("%s runs %.1f mm at a width that is not 50 ohm (sim/line_study.json)" % (net, long))
    print("5.8 GHz lines off 50 ohm, mm: " + ", ".join("%s %.1f" % x for x in sorted(off.items(), key=lambda x: -x[1])[:6]))
    json.dump(dict(lines=lines, shunt=shunt, faults=faults, courtyard=cy), open(os.path.join(ROOT, "build", "floorplan.json"), "w"), indent=1)
    print("%d faults" % len(faults) + "".join("\n  " + f for f in faults))
    return 1 if faults else 0


if __name__ == "__main__":
    code = main()
    sys.stdout.flush()
    os._exit(code)                                      # KiCad's Python can fall over on the way out
