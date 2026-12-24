"""Audit the delivered board and netlist, not the placement or component tables. Run with KiCad Python."""
from collections import Counter, defaultdict
import json
import math
from pathlib import Path
import sys

import pcbnew

root = Path(__file__).resolve().parent
project = root.parent / "project"
sys.path.insert(0, str(project / "tools"))
from sexp import parse, kids, kid, val


def xy(p):
    return round(p.x / 1e6 - 120, 5), round(p.y / 1e6 - 80, 5)


def net(s):
    return "-" if not s or s.startswith("unconnected-") else s


schem = parse((project / "hardware/checks/netlist.net").read_text())[0]
nets = {}
for n in kids(kid(schem, "nets"), "net"):
    for p in kids(n, "node"):
        key = val(kid(p, "ref")), val(kid(p, "pin"))
        assert key not in nets
        nets[key] = net(val(kid(n, "name")))
board = pcbnew.LoadBoard(sys.argv[1] if len(sys.argv) > 1 else str(project / "hardware/RabbitEars.kicad_pcb"))
vias = []
tracks = []
for t in board.GetTracks():
    if isinstance(t, pcbnew.PCB_VIA):
        vias.append((t.GetNetname(), *xy(t.GetPosition()), t.GetWidth(pcbnew.F_Cu) / 1e6, t.GetDrillValue() / 1e6))
    else:
        tracks.append((t.GetNetname(), t.GetLayerName(), *xy(t.GetStart()), *xy(t.GetEnd()), t.GetWidth() / 1e6))
parts, seen = {}, set()
types = defaultdict(list)
for f in sorted(board.GetFootprints(), key=lambda f: f.GetReference()):
    ref = f.GetReference()
    fp = str(f.GetFPID().GetLibItemName())
    part = parts[ref] = dict(origin=xy(f.GetPosition()), side=f.GetLayerName()[0],
                             rot=round(f.GetOrientationDegrees()) % 360, value=f.GetValue(), fp=fp, pads=[])
    types[fp].append(ref)
    for p in f.Pads():
        i = p.GetNumber()
        if not i:
            continue
        x, y = xy(p.GetCenter())
        a = p.GetOrientationDegrees()
        w, h = p.GetSize().x / 1e6, p.GetSize().y / 1e6
        assert a % 90 == 0
        if a % 180:
            w, h = h, w
        z = net(p.GetNetname())
        if (ref, i) not in nets or nets[ref, i] != z:
            print("mismatch", ref, i, nets.get((ref, i)), z)
        seen.add((ref, i))
        part["pads"].append([int(i), z, x, y, w, h, "F" if p.IsOnLayer(pcbnew.F_Cu) else "B"])
    part["pads"].sort()
    if ref[0] in "UFTJD":
        print(ref, part["side"], part["rot"], " ".join("%d:%s" % tuple(p[:2]) for p in part["pads"]))
print(len(parts), "parts;", len(nets), "pin identities; missing", sorted(set(nets)-seen))
print(len(vias), "vias", Counter(tuple(v[3:]) for v in vias))
print("pads in unrotated package top frame: x,y,w,h")
for fp, refs in types.items():
    r = refs[0]
    f = parts[r]
    x0, y0 = f["origin"]
    alpha = math.radians(f["rot"])
    s, c = math.sin(alpha), math.cos(alpha)
    print(fp, r, end=":")
    for i, _, x, y, w, h, layer in f["pads"]:
        if f["rot"] % 180:
            w, h = h, w
        dx, dy = x-x0, y-y0
        x, y = c*dx - s*dy, (s*dx + c*dy)*(-1 if f["side"] == "B" else 1)
        print(" %d(%g,%g;%g,%g)" % (i, round(x, 5), round(y, 5), w, h), end="")
    print()
out = dict(parts=parts, vias=vias, tracks=tracks)
(root / (sys.argv[2] if len(sys.argv) > 2 else "pads.json")).write_text(json.dumps(out, indent=1) + "\n")
