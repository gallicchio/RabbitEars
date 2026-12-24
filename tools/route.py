#!/usr/bin/env python3
"""Route the slow lines with KiCadRoutingTools and keep the result in gen/routes.json, so that a build needs no router.

    python3 tools/route.py                every stage in order
    python3 tools/route.py last           this stage; the ones before it are kept
    python3 tools/route.py mend NET ...   after the last stage: lift these nets and lay them again; every other signal may move for them

After BenchPower's tools/route.py (its tools/ROUTER.md says how the router was set up and why each option). Each stage starts from a board
that gen/board.py writes afresh with the planned copper, all locked; what the router adds is what is not locked in its answer.
The router is build/kct: github.com/drandyhaas/KiCadRoutingTools, MIT, commit f7229e7."""
import json
import os
import re
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path[:0] = [HERE, os.path.join(ROOT, "gen")]
import kienv                                                            # noqa: E402
import project                                                          # noqa: E402
from sexp import parse, kids, kid, val                                  # noqa: E402

# ROUTE_DIR=$PWD/build/route_b ROUTE_ORDER=near,rails,rest: a trial of its own beside the others, its routes.json there and not in gen/.
# The filtered supplies come last: laid first, they left several signals open. The router does not give the same answer twice, and no single run
# closed everything: gen/routes.json is a run of the default order followed by several "mend"s, and KiCad's check decided which to keep.
TRIAL = os.environ.get("ROUTE_DIR")
KCT, W = os.path.join(ROOT, "build", "kct"), os.path.abspath(TRIAL) if TRIAL else os.path.join(ROOT, "build", "route")
KEPT = os.path.join(W if TRIAL else os.path.join(ROOT, "gen"), "routes.json")
X0, Y0 = 120.0, 80.0
ONE = ["--layers", "F.Cu", "In3.Cu", "B.Cu", "--layer-costs", "1.6", "1", "1", "--track-width", "0.127", "--clearance", "0.1", "--via-size", "0.4",
       "--via-drill", "0.2", "--grid-step", "0.05", "--fab-tier", "standard", "--keep-input-copper", "--escalation", "board", "--max-iterations", "3000000"]
PLANNED = list(project.RF_NETS) + ["TD_P", "TD_N", "TD_PA", "TD_NA", "RD_P", "RD_N", "RDL_P", "RDL_N", "GND", "3V3", "3V0", "VHOST", "RX_LOAD", "SS", "IADJ"]
# the 212.5 MHz lines and the small loops first: they have the least room for a detour
NEAR = ["PAT_N", "PAT_NT", "IF_*", "LIM_*", "COC*", "EN*", "DECAP", "DQ9", "DQ18"]
RAILS = ["3V3_RX", "3V3_LIM"]
STAGES = {"near": (NEAR, ONE), "rails": (RAILS, ONE + ["--power-nets"] + RAILS + ["--power-nets-widths", "0.3", "0.25", "--rip-existing-nets", "*"]),
          "rest": (["*"] + ["!" + n for n in PLANNED + RAILS], ONE + ["--rip-existing-nets", "*"])}
STAGE_RAILS = STAGES["rails"][1]
STAGES["hard"] = (["ATT_*", "PA_DET", "CHAIN_OFF"], ONE)                  # what the router fails on when it comes last
STAGES["signals"] = (STAGES["rest"][0], ONE + ["--rip-existing-nets", "*"])
STAGES["last"] = (RAILS, STAGES["rails"][1])
MOVES = {"rails": ["near"], "rest": ["near", "rails"], "signals": ["near"], "last": ["near", "signals"]}   # the stages whose copper this one may move; it holds theirs too
ORDER = os.environ.get("ROUTE_ORDER", "near,signals,last").split(",")
STAGES = {s: STAGES[s] for s in ORDER}
MOVES = {s: [t for t in ORDER[:ORDER.index(s)]] for s in ORDER if s in MOVES}


def new_copper(path):
    """Tracks and vias of the router's board that are not locked, in board millimetres."""
    doc = parse(open(path, encoding="utf-8").read())[0]
    names = {val(n): val(n, 2) for n in kids(doc, "net")}

    def net(e):
        v = val(kid(e, "net"))
        return names.get(v, v)

    def locked(e):
        k = kid(e, "locked")
        return "locked" in [x for x in e if isinstance(x, str)] or (k is not None and val(k) != "no")

    def xy(e):
        return round(float(val(e)) - X0, 4), round(float(val(e, 2)) - Y0, 4)
    out = {"tracks": [], "vias": []}
    for s in kids(doc, "segment"):
        if not locked(s):
            out["tracks"].append([net(s), val(kid(s, "layer")), *xy(kid(s, "start")), *xy(kid(s, "end")), float(val(kid(s, "width")))])
    for v in kids(doc, "via"):
        if not locked(v):
            out["vias"].append([net(v), *xy(kid(v, "at")), float(val(kid(v, "size"))), float(val(kid(v, "drill")))])
    out["tracks"].sort(key=str)
    out["vias"].sort(key=str)
    return out


def write(kept):
    with open(KEPT, "w") as f:                                          # one track a line, so that a change can be read
        f.write("{\n" + ",\n".join('"%s": {"tracks": [\n%s],\n"vias": [\n%s]%s}' % (
            s, ",\n".join(map(json.dumps, d["tracks"])), ",\n".join(map(json.dumps, d["vias"])),
            ', "replaces": %s' % json.dumps(d["replaces"]) if "replaces" in d else "") for s, d in kept.items()) + "\n}\n")


def run(stage, lift=()):
    os.makedirs(W, exist_ok=True)
    kept, order = json.load(open(KEPT)) if os.path.exists(KEPT) else {}, list(STAGES)
    whole = dict(kept)
    if stage == "mend":
        stage = [s for s in order if s in kept][-1]
        kept[stage] = dict(kept[stage], **{k: [t for t in kept[stage][k] if t[0] not in lift] for k in ("tracks", "vias")})
        write(kept)
        nets, options, before = list(lift), ONE + STAGE_RAILS[len(ONE):], ["+" + stage]
    else:
        nets, options = STAGES[stage]
        before = [s for s in order[:order.index(stage)] if s in kept]
        gone = {r for s in before for r in kept[s].get("replaces", [])}
        before = [("+" if s in MOVES.get(stage, []) else "") + s for s in before if s not in gone]
    a, b, log = (os.path.join(W, n) for n in ("in.kicad_pcb", stage + ".kicad_pcb", stage + ".log"))
    if os.path.exists(b):
        os.remove(b)
    p = subprocess.run([sys.executable, os.path.join(ROOT, "gen", "board.py"), "--router"] + before, capture_output=True, text=True)
    if p.returncode:
        raise SystemExit("gen/board.py --router: %s" % (p.stdout + p.stderr)[-1500:])
    ki = os.path.join(W, "kicad_python.sh")
    with open(ki, "w") as f:
        f.write("#!/bin/sh\nexec " + " ".join("'%s'" % x for x in kienv.python()) + ' "$@"\n')
    os.chmod(ki, 0o755)
    t = time.time()
    with open(log, "w") as f:
        subprocess.run([os.path.join(KCT, ".venv", "bin", "python"), os.path.join(KCT, "py_router", "route.py"), a, b, "--nets"] + nets + options + os.environ.get("ROUTE_EXTRA", "").split(), stdout=f,
                       stderr=subprocess.STDOUT, env=dict(os.environ, PYTHONHASHSEED="0", KICAD_PYTHON=ki), cwd=ROOT)
    if not os.path.exists(b):
        write(whole)
        raise SystemExit("%s: the router wrote no board; see %s" % (stage, log))
    kept = {s: kept[s] for s in order[:order.index(stage)] if s in kept}
    kept[stage] = dict(new_copper(b), **({"replaces": MOVES[stage]} if stage in MOVES else {}))
    write(kept)
    print("%-6s %4d tracks, %3d vias, %.0f s" % (stage, len(kept[stage]["tracks"]), len(kept[stage]["vias"]), time.time() - t), flush=True)
    for line in open(log):
        if re.search(r"^\s+(Single-ended|Failed|Multi-point:|Unrouted)", line) or "FAILED:" in line:
            print("   ", line.strip()[:220])


if __name__ == "__main__":
    args = sys.argv[1:]
    if args[:1] == ["mend"]:
        run("mend", args[1:])
    else:
        for s in args or list(STAGES):
            run(s)
