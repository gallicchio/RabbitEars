#!/usr/bin/env python3
"""KiCad's design-rule check of the board, with the board compared against the drawn schematic. Writes build/drc.json."""
import collections
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "tools"), os.path.join(ROOT, "gen")]
import board_info as BI                                                 # noqa: E402
import kienv                                                            # noqa: E402

out = os.path.join(ROOT, "build", "drc.json")
if os.path.exists(out):
    os.remove(out)
kienv.run_cli(["pcb", "drc", "--severity-all", "--schematic-parity", "--format", "json", "-o", out, os.path.join(BI.HW, BI.NAME + ".kicad_pcb")])
d = json.load(open(out))
n = {k: d[k] for k in ("violations", "unconnected_items", "schematic_parity")}
for k, v in n.items():
    print("%s: %d %s" % (k, len(v), dict(collections.Counter("%s (%s)" % (x["type"], x["severity"]) for x in v))))
    if k != "unconnected_items" or "-v" in sys.argv:
        for x in v[:40]:
            print("   %s: %s: %s" % (x["type"], x["description"], " | ".join("%s (%.2f, %.2f)" % (i["description"], i["pos"]["x"], i["pos"]["y"]) for i in x["items"])))
sys.exit(1 if n["violations"] or n["schematic_parity"] else 0)
