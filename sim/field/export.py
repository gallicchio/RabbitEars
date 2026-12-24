"""Inside KiCad's Python: the board's copper as polygons, board millimetres (x from the contacts' edge, y from the middle, down): build/field/copper.json.

    python3 sim/field/model.py export        # calls this"""
import json
import sys

import pcbnew

b = pcbnew.LoadBoard(sys.argv[1])
m, OX, OY = pcbnew.ToMM, 120.0, 80.0
P = lambda v: (round(m(v.x) - OX, 4), round(m(v.y) - OY, 4))            # noqa: E731
LAY = {n: getattr(pcbnew, n.replace(".", "_")) for n in ("F.Cu", "In1.Cu", "In2.Cu", "In3.Cu", "In4.Cu", "B.Cu")}


def polys(ps):
    out = []
    for i in range(ps.OutlineCount()):
        o = ps.Outline(i)
        holes = [[P(ps.Hole(i, h).CPoint(k)) for k in range(ps.Hole(i, h).PointCount())] for h in range(ps.HoleCount(i))]
        out.append([[P(o.CPoint(k)) for k in range(o.PointCount())], holes])
    return out


shapes, vias, pads = [], [], []
for name, l in LAY.items():
    for z in b.Zones():
        if not z.GetIsRuleArea() and z.IsOnLayer(l):
            shapes += [(name, z.GetNetname(), q, "zone") for q in polys(z.GetFilledPolysList(l))]
    for t in b.GetTracks():
        if t.Type() != pcbnew.PCB_VIA_T and t.GetLayer() == l:
            ps = pcbnew.SHAPE_POLY_SET()
            t.TransformShapeToPolygon(ps, l, 0, pcbnew.FromMM(0.003), pcbnew.ERROR_INSIDE)
            shapes += [(name, t.GetNetname(), q, "track") for q in polys(ps)]
    for f in b.GetFootprints():
        for p in f.Pads():
            if p.IsOnLayer(l) and p.GetNumber():
                ps = pcbnew.SHAPE_POLY_SET()
                p.TransformShapeToPolygon(ps, l, 0, pcbnew.FromMM(0.003), pcbnew.ERROR_INSIDE)
                shapes += [(name, p.GetNetname(), q, "pad") for q in polys(ps)]
                bb = p.GetBoundingBox()
                pads.append(dict(ref=f.GetReference(), num=p.GetNumber(), net=p.GetNetname(), layer=name, at=P(p.GetCenter()),
                                 box=[round(m(bb.GetLeft()) - OX, 4), round(m(bb.GetTop()) - OY, 4), round(m(bb.GetRight()) - OX, 4), round(m(bb.GetBottom()) - OY, 4)]))
for t in b.GetTracks():
    if t.Type() == pcbnew.PCB_VIA_T:
        vias.append((t.GetNetname(), *P(t.GetPosition()), round(m(t.GetWidth(pcbnew.F_Cu)), 3), round(m(t.GetDrillValue()), 3)))
for f in b.GetFootprints():
    for p in f.Pads():
        if p.GetDrillSize().x:
            vias.append((p.GetNetname(), *P(p.GetCenter()), round(m(p.GetSize(pcbnew.F_Cu).x), 3), round(m(p.GetDrillSize().x), 3)))
json.dump(dict(shapes=shapes, vias=vias, pads=pads), open(sys.argv[2], "w"))
print(len(shapes), "shapes", len(vias), "vias", len(pads), "pads")
