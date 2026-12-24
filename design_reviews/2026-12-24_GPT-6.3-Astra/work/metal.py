"""Read the saved board's KiCad geometry export, independently of generator routing tables."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import math

import numpy as np
import shapely as sh

root = Path(__file__).resolve().parent
data = json.loads((root / "big/original.json").read_text())
placed = json.loads((root / "pads.json").read_text())
layers = ("F.Cu", "In1.Cu", "In2.Cu", "In3.Cu", "In4.Cu", "B.Cu")
vias = data["vias"]
tracks = placed["tracks"]
polys = defaultdict(list)
for layer, net, (o, holes), kind in data["shapes"]:
    g = sh.Polygon(o, holes)
    polys[layer, net].append(g if g.is_valid else g.buffer(0))
for net, x, y, size, drill in vias:
    for layer in layers:
        polys[layer, net].append(sh.Point(x, y).buffer(size / 2))
cu = {key: sh.union_all(value) for key, value in polys.items()}
F, B = layers[0], layers[-1]
rf = ("PAT_P PAT_1 PAT_N PAT_NT CH_1 CH_1A CH_2 CH_2A CH_3 CH_3A CH_4 CARRIER TX_1 TX_2 PA_IN "
      "PA_OUT PA_SW ANT_1 ANT RX_LOAD RX_1 RX_2 RX_3 RX_4 RX_4A RX_5 RX_5A RX_6 RX_7 "
      "MB_P MB_N MM_P MM_N MIX_P MIX_N LO_P LO_N TD_P TD_N TD_PA TD_NA RD_P RD_N RDL_P RDL_N").split()


def layout():
    for a, b in (("big/original.json", "big/generated.json"), ("pads.json", "rebuilt.json")):
        d, e = [json.loads((root / f).read_text()) for f in (a, b)]
        assert d.keys() == e.keys()
        for k, items in d.items():
            if isinstance(items, list):
                assert Counter(map(str, items)) == Counter(map(str, e[k]))
            else:
                assert items == e[k]
            print(a, k, "identical unordered", len(items))
    ground = cu["In1.Cu", "GND"]
    via_pts = sh.MultiPoint([(x, y) for n, x, y, *_ in vias if n == "GND"])
    print("Net: sum tracks mm, In1 missing (centerline mm; total top copper area mm^2),",
          "min GND gap top, longest center -> nearest GND copper/via center, closest non-RF top neighbor")
    other = [(n, g) for (l, n), g in cu.items() if l == F and n != "GND" and n not in rf]
    for n in rf:
        c = cu[F, n]
        lines = [sh.LineString([(x, y), (u, v)]) for m, l, x, y, u, v, w in tracks if n == m and l == F]
        trace = sh.MultiLineString(lines)
        ps = [p.interpolate(t, normalized=True) for p in lines for t in np.linspace(0, 1, 1 + math.ceil(p.length / .04))]
        gap = max(sh.distance(ps, cu[F, "GND"]))
        nearest = max(sh.distance(ps, via_pts))
        missing = trace - ground
        lost = c - ground
        clearance, net = min((c.distance(g), k) for k, g in other)
        print("%-9s %.3f  %.3f %.4f  %.3f %.3f %.3f  %.3f %s" % (
            n, trace.length, missing.length, lost.area, c.distance(cu[F, "GND"]), gap, nearest, clearance, net))
        if lost.area > .001:
            print("  In1 exception box", [round(v, 3) for v in lost.bounds])
    print("In2 under fingers, B.Cu under ANT: area missed mm^2")
    for n, layer in (("TD_P", "In2.Cu"), ("TD_N", "In2.Cu"), ("RD_P", "In2.Cu"), ("RD_N", "In2.Cu"), ("ANT", B)):
        print(n, round(((cu[F, n] - ground) - cu[layer, "GND"]).area, 5))
    print("Ground via centers within each GND land (zero: distance from pad rectangle to nearest center mm)")
    for r, part in placed["parts"].items():
        rows = []
        for num, net, x, y, w, h, layer in part["pads"]:
            if net != "GND" or (r == "U201" and w < .5 and num == 25):
                continue
            pad = sh.box(x-w/2, y-h/2, x+w/2, y+h/2)
            count = sum(pad.covers(p) for p in via_pts.geoms)
            rows.append(f"{num}{layer}:{count}" if count else f"{num}{layer}:0@{pad.distance(via_pts):.3f}")
        if rows:
            print(r, *rows)
    print("Via in pad check: ordinary drill centers or barrels touching nominal pad box on either surface")
    for mode in ("center", "barrel"):
        ids = defaultdict(list)
        for idx, (net, x, y, size, drill) in enumerate(placed["vias"]):
            point = sh.Point(x, y)
            for p in data["pads"]:
                if p["net"] == net and p["layer"] in (F, B) and sh.box(*p["box"]).distance(point) <= (0 if mode == "center" else drill/2):
                    ids[idx].append(p["ref"] + "." + p["num"])
        print(mode, len(ids), Counter(placed["vias"][k][0] for k in ids))
    print("Min via x", min(t[1] for t in vias))
    for n in ("SCL", "SDA", "ATT_LE", "ATT_CLK", "ATT_SI", "TX_DISABLE", "RX_ON", "TX_ON",
              "ARM_N", "CHAIN_OFF", "PA_DET", "RX_WAIT", "SS", "IF_N", "IF_P", *["IF_" + str(k) for k in range(1, 9)]):
        ll = [sum(math.hypot(x-u, y-v) for m, l, x, y, u, v, w in tracks if l == ly and n == m)
              for ly in (F, "In3.Cu", B)]
        q = [sh.Point(x, y) for m, x, y, *_ in vias if m == n]
        gap, which = min((cu[F, m].distance(g) if (g := cu.get((F, n))) is not None else math.inf, m) for m in rf)
        print("%-10s F/I3/B %.2f %.2f %.2f via %d, top RF %.3f %s" % (n, *ll, len(q), gap, which))
    for row in (rf[:19], rf[-8:-4]):
        vs = rf[19:-10] if row[0] == "PAT_P" else rf[-4:]
        print("closest lanes", sorted((round(cu[F, a].distance(cu[F, b]), 3), a, b) for a in row for b in vs)[:10])
    for l in (F, B):
        for b in ([38.0, 1.2, 40.7, 4.3],) if l == B else ():
            p = sh.box(*b)
            print("B patch", b, "not GND mm2", (p - cu[B, "GND"]).area,
                  "min to signal", min((p.distance(q), n) for (k, n), q in cu.items() if k == l and n != "GND"))
    from shapely.ops import nearest_points
    for n in ("PA_DET", "SDA", "SCL", "ARM_N", "TX_ON", "RX_ON", "3V3", "ATT_LE", "3V3_LIM"):
        for gap, m in sorted((cu[F, n].distance(cu[F, m]), m) for m in rf)[:3]:
            print(n, m, "%.3f" % gap, [(round(p.x, 3), round(p.y, 3)) for p in nearest_points(cu[F, n], cu[F, m])])
    print("Slices through pads, fanouts, long LO and switch lines")
    for x in (2.6, 4.7, 5.8, 7.7, 8.8, 25.75, 27.5, 44.2):
        line = sh.LineString([(x, -5.7), (x, 5.7)])
        for ly in (F, "In1.Cu", "In2.Cu" if x < 4 else "In3.Cu"):
            items = [(round(p.bounds[1], 3), round(p.bounds[3], 3), n) for (l, n), g in cu.items() if l == ly
                     for p in sh.get_parts(line & g) if p.length > .002]
            print(x, ly, sorted(items))


if __name__ == "__main__":
    layout()
