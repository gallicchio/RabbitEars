"""The board's copper as it is now: exported afresh from hardware/RabbitEars.kicad_pcb at every call, so that no check reads an old board.

    import copper_now; d = copper_now.load()        d["shapes"], d["vias"], d["pads"] as in sim/field/export.py; about 2 s

FIELD_BASE=<folder> takes that folder's copper.json instead, and says so. (build/field holds the copper of the first field solves, not the ordered board's: on
2026-12-26 the shell check was found to read it.)"""
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import kienv                                                            # noqa: E402


def load():
    base = os.environ.get("FIELD_BASE")
    if base:
        print("copper of %s" % os.path.join(base, "copper.json"))
        return json.load(open(os.path.join(base, "copper.json")))
    out = os.path.join(ROOT, "build", "copper_now.%d.json" % os.getpid())                 # its own file: two checks may run at the same time
    r = subprocess.run(list(kienv.python()) + [os.path.join(ROOT, "sim", "field", "export.py"), os.path.join(ROOT, "hardware", "RabbitEars.kicad_pcb"), out], capture_output=True, text=True)
    if not os.path.exists(out):
        sys.exit("no copper came out of KiCad:\n" + r.stdout[-500:] + r.stderr[-500:])
    d = json.load(open(out))
    os.replace(out, os.path.join(ROOT, "build", "copper_now.json"))
    return d
