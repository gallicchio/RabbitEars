"""Independent placed-pad and panel upload audit. Reads raw cached package SVG centres."""
from collections import Counter, defaultdict
import csv
import json
import math
from pathlib import Path
import re

here = Path(__file__).resolve().parent
root = here.parent / "project"
saved = json.loads((here / "pads.json").read_text())
rebuilt = json.loads((here / "rebuilt.json").read_text())
for key in saved:
    assert (saved[key] == rebuilt[key] if key == "parts" else
            sorted(saved[key]) == sorted(rebuilt[key])), key
parts = saved["parts"]
bom = list(csv.DictReader((root / "mfg/bom.csv").open()))
codes = {}
for r in bom:
    refs = r["Designator"].split(",")
    assert len(refs) == int(r["Quantity"])
    for ref in refs:
        assert ref not in codes
        codes[ref] = r["LCSC"]
        assert r["Footprint"].split(":")[1] == parts[ref]["fp"]
        if r["Comment"] != parts[ref]["value"]:
            print("check value", ref, r["Comment"], parts[ref]["value"])
print("Outside BOM", sorted(set(parts)-set(codes)))
data = json.loads((root / "mfg/jlc_footprint_cache.json").read_text())


def local(code):
    svg = next(d["svg"] for d in data[code]["result"] if 'c_partid="part_pad"' in str(d.get("svg")))
    groups = [dict(re.findall(r'(\w+)\s*=\s*"([^"]*)"', tag))
              for tag in re.findall(r'<g\s+[^>]+>', svg)]
    def point(g):
        return complex(*map(float, g["c_origin"].split(",")))
    o = point(next(g for g in groups if "c_origin" in g))
    return [(g["number"], (point(g)-o)*.254) for g in groups if g.get("c_partid") == "part_pad"]


order = root / "mfg/release"
rows = list(csv.DictReader((order / "RabbitEars_cpl_jlcpcb_upload.csv").open()))
cpl = {r["Designator"]: r for r in rows}
assert len(cpl) == len(rows) == 2*(len(codes)-1)
upload = {}
for r in csv.DictReader((order / "RabbitEars_bom.csv").open()):
    for ref in r["Designator"].split(","):
        assert ref not in upload
        upload[ref] = r["LCSC Part #"]
assert set(upload) == set(cpl)
groups, misses, skipped = defaultdict(list), Counter(), set()
for ref, p in parts.items():
    side, angle = p["side"], p["rot"]
    r = p["pads"][0]
    assert r[0] == 1
    pos = f"{ref}({r[2]:g},{r[3]:g})"
    if ref in cpl:
        chips = ref.startswith(("U", "FL", "T", "D"))
        land = local(codes[ref])
        for k in (0, 1):
            ref2 = re.sub(r"\d+", lambda m: str(int(m[0])+1000*k), ref)
            row = cpl[ref2]
            assert upload[ref2] == codes[ref]
            assert row["Layer"] == {"B": "Bottom", "F": "Top"}[side]
            origin = complex(float(row["Mid X"][:-2]), 46.7-23.4*k-float(row["Mid Y"][:-2]))
            assert abs(origin-complex(*p["origin"])) < .002
            turn = int(row["Rotation"])
            assert turn == int(cpl[ref]["Rotation"])
            for num, v in land:
                loc = v * (-1j)**(turn/90)
                q = origin + (loc if side == "F" else -loc.conjugate())
                ds = [(abs(q-complex(x, y)), str(i)) for i, _, x, y, *_ in p["pads"]]
                dist = min(d for d, i in ds)
                if chips:
                    ds = [(d, i) for d, i in ds if i == num]
                    if not ds:
                        skipped.add((ref, num))
                        continue
                    dist = min(ds)[0]
                misses[ref] = max(misses[ref], dist)
        if chips:
            print(f"{pos:23s} {side}{angle:3d}/{turn:3d} {misses[ref]:.4f}")
        else:
            p2 = p["pads"][1]
            assert p2[0] == 2
            actual = complex(p2[2]-r[2], p2[3]-r[3])
            assert abs(actual/abs(actual)-(-1j)**(angle/90)) < .001
            groups[p["fp"][:6], side, angle, turn].append(pos)
    else:
        print(pos, side, angle, "hand/PCB")
for g, items in sorted(groups.items()):
    print(*g, " ".join(items))
print("Two-terminal worst unsigned centre distance",
      max((misses[re.match(r'\w+', s)[0]], s) for group in groups.values() for s in group))
print("Unmatched numbers", sorted(skipped))
print("Packages per panel", Counter(r["Layer"] for r in rows))
print("0201s", Counter(p["side"] for p in parts.values() if "0201" in p["fp"]))
for side in "FB":
    near = []
    for ref in cpl.keys() & parts.keys():
        p = parts[ref]
        if p["side"] != side:
            continue
        near.append((round(min((4.6 if x-w/2 < 7.5 else 5.7)-abs(y)-h/2
                               for _, _, x, y, w, h, _ in p["pads"]), 3), ref))
    print("Pad edge", side, sorted(near)[:6])
for drill in (order / "gerbers").glob("*.drl"):
    counts = Counter()
    for line in drill.read_text().splitlines():
        if re.fullmatch("T[0-9]+", line):
            tool = line
        if line.startswith("X"):
            counts[tool] += 1
    print(drill.name, counts)
