#!/usr/bin/env python3
"""The order for JLCPCB, all of it, in mfg/release/ (ignored by git: made again on the day of the order).

    python3 mfg/make_release.py [--panels 5] [--assembled 2] [--refresh]

    RabbitEars_gerbers.zip              the panel of two (gen/panel.py): Gerbers and drill files
    RabbitEars_bom.csv                  one line a code, both boards' designators
    RabbitEars_cpl_jlcpcb_upload.csv    the placements to upload: turned and moved to JLCPCB's own drawings of the parts
    RabbitEars_cpl_kicad_native.csv     the same as KiCad has them, for reference
    PLACEMENT_CHECKS.txt                what to look at in JLCPCB's placement preview
    FOOTPRINT_CHECK.txt                 JLCPCB's land pattern of each part against the copper
    FABRICATION_NOTES.txt               what to choose on the order form, and the stock
    RabbitEars_assembly_*.pdf           every designator

It stops when the board's or the panel's check is not clean, a code's record at JLCPCB has another part number or value, a part is short,
JLCPCB's own drawing of a part, laid down by the numbers in the upload file, does not land on our pads pin for pin, or the notes do not follow
JLCPCB's order form line by line with remarks of 200 characters at most (tools/check_order_notes.py). The placement
functions are HertzToHeart's (mfg/make_release.py there, 2026-12-24). --refresh asks JLCPCB for stock again.
"""
import argparse
import collections
import csv
import datetime
import json
import math
import os
import re
import shutil
import subprocess
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path[:0] = [HERE, os.path.join(ROOT, "tools"), os.path.join(ROOT, "gen")]
import board_info as BI                                                 # noqa: E402
import check_impedance_table                                            # noqa: E402
import check_order_notes                                                # noqa: E402
import footprint_check as FC                                            # noqa: E402
import jlc_api                                                          # noqa: E402
import jlc_rotation                                                     # noqa: E402
import kienv                                                            # noqa: E402
import order_form                                                       # noqa: E402
import panel as PA                                                      # noqa: E402

N, OUT = BI.NAME, BI.RELEASE
LAYERS = "F.Cu,In1.Cu,In2.Cu,In3.Cu,In4.Cu,B.Cu,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts"
MIN_VIA = {0.3: "0.3mm/(0.4/0.45mm)", 0.25: "0.25mm/(0.35/0.4mm)", 0.2: "0.2mm/(0.3/0.35mm)", 0.15: "0.15mm/(0.25/0.3mm)"}      # the form's buttons, by hole
IMPEDANCE = """RabbitEars: controlled impedance, both boards of the panel. Stack-up JLC06101H-7628A.

layer              line width    ground beside it, gap    reference layer    impedance
F.Cu (top, L1)     0.32 mm       0.20 mm on both sides    In1.Cu (L2)        50 ohm +-10 %, single-ended

These are all the 0.32 mm wide lines on the top layer. No other line is controlled: please build the others as drawn.
If your calculation wants another width or gap, please ask before changing it."""
HAND = {"J2": "the SMA jack: made for a 1.57 mm board, soldered by hand with 0.57 mm shims under its lower legs"}
TWO_ENDS = re.compile(r"^(R|C|L)_0\d\d\d_")                              # no way round to get wrong
MODEL = {"C548392": "74LVC1G57GW,125", "C114953": "BGS12SN6E6327XTSA1", "C2151367": "TRF37D73IDSGR", "C459909": "LTC5510IUF#PBF"}   # the full order code of the same part
BY_NUMBER = {"LQW15ANR12J00D": 120e-9}  # Murata R12; C113123's description omits the inductance
SI = {"p": 1e-12, "n": 1e-9, "u": 1e-6, "µ": 1e-6, "m": 1e-3, "": 1.0, "k": 1e3, "M": 1e6}


def stop(why):
    shutil.rmtree(OUT, ignore_errors=True)                              # a run that stops leaves nothing that could be uploaded
    raise SystemExit("FAILED: " + why)


def base(ref):
    """U1101 on the panel is the second board's U101."""
    m = re.match(r"([A-Z]+)(\d+)$", ref)
    return "%s%d" % (m.group(1), int(m.group(2)) % 1000)


def key(ref):
    m = re.match(r"([A-Z]+)(\d+)$", ref)
    return m.group(1), int(m.group(2))


def value(v):
    """0p3, 4u7, 49R9, 1k: in farad, henry or ohm, or None."""
    m = re.match(r"^(\d+)([pnumkMR])(\d*)(?:H|F)?$", v.split()[0])
    if m:
        return float("%s.%s" % (m.group(1), m.group(3) or "0")) * SI.get(m.group(2).replace("R", ""), 1.0)
    m = re.match(r"^([\d.]+)([pnumkM]?)(?:H|F|R)?$", v.split()[0])
    return float(m.group(1)) * SI[m.group(2)] if m else None


def codes(rows, assembled, refresh, short=()):
    """Every code at JLCPCB: the same part number, the same value, enough of it (but for the codes in `short`). Returns lines for the notes."""
    bad, lines, total = [], [], 0.0
    for r in rows:
        p, asked = jlc_api.by_code(r["LCSC"], refresh=refresh)
        if not p:
            bad.append("%s: JLCPCB does not know it" % r["LCSC"])
            continue
        flat = lambda s: re.sub(r"\s+", "", s or "").upper()            # noqa: E731
        if flat(p.get("componentModelEn")) != flat(MODEL.get(r["LCSC"], r["MPN"])):
            bad.append("%s is %s at JLCPCB, %s here" % (r["LCSC"], p.get("componentModelEn"), r["MPN"]))
        kind = "Ω" if r["Designator"].startswith("FB") else {"R": "Ω", "C": "F", "L": "H"}.get(r["Footprint"].split(":")[-1].split("_")[0])
        want = value(r["Comment"]) if kind else None
        if want is not None:
            d = (p.get("describe") or "").replace("µ", "u")
            have = [float(a) * SI[b] for a, b in re.findall(r"([\d.]+)\s*([pnumkM]?)" + kind + r"(?![a-zA-Z])", d)]
            if not have and r["MPN"] in BY_NUMBER:
                have = [BY_NUMBER[r["MPN"]]]
            if not any(abs(h - want) <= 1e-6 * max(h, want) for h in have):
                bad.append("%s: %s here, JLCPCB says %s" % (r["LCSC"], r["Comment"], d[:90]))
        n = int(r["Quantity"]) * 2 * assembled
        buy, stock = jlc_api.order_qty(p, n), int(p.get("stockCount") or 0)
        few = stock < buy
        if few and r["LCSC"] not in short:
            bad.append("%s %s: %d in stock, %d to buy" % (r["LCSC"], r["MPN"], stock, buy))
        cost = jlc_api.unit_price(p, buy) * buy
        total += cost
        lines.append((stock / float(buy), "  %-10s %-24s %-9s to buy %4d   in stock %7d   asked %s" % (r["LCSC"], r["MPN"][:24], jlc_api.library_type(p), buy, stock, asked[:10]) + ("   TOO FEW: not to be ordered like this" if few else "")))
    if bad:
        stop("the parts:\n  " + "\n  ".join(bad))
    return [t for _, t in sorted(lines)], total


def turned(x, y, deg):
    a = math.radians(deg)
    return x * math.cos(a) + y * math.sin(a), -x * math.sin(a) + y * math.cos(a)


def shift(f, fit):
    """Where JLCPCB's drawing has its zero from ours, in board mm: their zero goes where the file says."""
    if not fit or math.hypot(fit["dx"], fit["dy"]) <= FC.DATUM_OK or fit["worst"] > FC.LAND_OK:
        return 0.0, 0.0
    return turned(fit["dx"], fit["dy"], f["at"][2])


def named(fit):
    return bool(fit) and fit.get("how") == "by name" and fit.get("n", 0) >= 3 and fit["worst"] <= FC.LAND_WARN


def misses(f, code, fit, row, aux):
    """Their drawing laid down by the row of the upload file: the worst distance to our pad of the same number, and what to allow."""
    ours = collections.defaultdict(list)
    for p in f["pads"]:
        ours[p["number"]].append(FC.to_board(p["x"], p["y"], f["at"], f["layer"]))
    X, Y, worst = row["X"] + aux[0], aux[1] - row["Y"], 0.0
    for p in FC.land_pattern(code)[0]["pads"]:
        u, v = turned(p["x"], p["y"], row["R"])                         # from below the board is seen turned over left to right
        x, y = X + (u if row["side"] == "top" else -u), Y + v
        if p["number"] in ours:
            worst = max(worst, min(math.hypot(x - a, y - b) for a, b in ours[p["number"]]))
    return worst, fit["worst"] + 0.02 + (0.0 if shift(f, fit) != (0.0, 0.0) else math.hypot(fit["dx"], fit["dy"]))


def place(parts, B):
    """{ref: native and upload row}, and what a person must still look at: {code: [ref]}."""
    out, look, proven, bad = {}, collections.defaultdict(list), set(), []
    for ref, (f, code) in parts.items():
        side = "bottom" if f["layer"].startswith("B.") else "top"
        X, Y, R = f["at"][0] - B["aux"][0], B["aux"][1] - f["at"][1], f["at"][2] % 360.0
        fit = FC.FITS.get((code, side == "bottom", f["short"]))
        said = (360 - fit["deg"]) % 360 if named(fit) else None
        dx, dy = shift(f, fit)
        row = dict(X=X + dx, Y=Y - dy, side=side, R=jlc_rotation.cpl_rotation(R, side, f["short"], code, predicted=said))
        out[ref] = dict(native=dict(X=X, Y=Y, side=side, R=R), jlc=row, moved=(dx, -dy))
        if TWO_ENDS.match(f["short"]):
            continue
        diode = f["short"] == "D_SOD-523"
        if diode and not (fit and fit["how"] == "by name" and fit["n"] == 2 and fit["worst"] <= FC.LAND_OK):
            stop("%s: cannot verify both diode ends by number" % ref)
        if named(fit) or diode:
            worst, allow = misses(f, code, fit, row, B["aux"])
            if worst > allow:
                bad.append("%s (%s, %s): JLCPCB's drawing as uploaded misses our pad by %.2f mm, %.2f allowed" % (ref, code, side, worst, allow))
            proven.add(ref)
        look[code].append(ref)
    if bad:
        stop("the placements:\n  " + "\n  ".join(bad))
    return out, look, proven


def kicad_agrees(rows):
    """KiCad's own position file must say what was read here."""
    pos = os.path.join(PA.OUT, "pos.csv")
    kienv.run_cli(["pcb", "export", "pos", "--format", "csv", "--units", "mm", "--side", "both", "--use-drill-file-origin", "-o", pos, PA.PCB])
    got = {r["Ref"]: r for r in csv.DictReader(open(pos, encoding="utf-8"))}
    for ref, v in rows.items():
        r, n = got.get(ref), v["native"]
        if not r or abs(float(r["PosX"]) - n["X"]) > 0.002 or abs(float(r["PosY"]) - n["Y"]) > 0.002 or abs((float(r["Rot"]) - n["R"] + 180) % 360 - 180) > 0.01 or r["Side"] != n["side"]:
            stop("KiCad's position file and this script differ on %s: %s and %s" % (ref, r, n))


def gerbers():
    g = os.path.join(OUT, "gerbers")
    os.makedirs(g)
    kienv.run_cli(["pcb", "export", "gerbers", "-o", g, "--layers", LAYERS, "--no-protel-ext", "--subtract-soldermask", "--use-drill-file-origin", PA.PCB])
    kienv.run_cli(["pcb", "export", "drill", "-o", g + os.sep, "--format", "excellon", "--drill-origin", "plot", "--excellon-units", "mm", "--excellon-zeros-format", "decimal",
                   "--excellon-separate-th", "--generate-map", "--map-format", "gerberx2", PA.PCB])
    open(os.path.join(g, "IMPEDANCE_TABLE.txt"), "w").write(IMPEDANCE + "\n")         # "+-10%" on the form obliges a table; without it the order waits on a question
    files = sorted(os.listdir(g))
    if sum(f.endswith(".gbr") and "drl_map" not in f for f in files) != len(LAYERS.split(",")) or sum(f.endswith(".drl") for f in files) != 2:
        stop("the Gerber folder holds " + ", ".join(files))
    with zipfile.ZipFile(os.path.join(OUT, N + "_gerbers.zip"), "w", zipfile.ZIP_DEFLATED) as z:
        for f in files:
            z.write(os.path.join(g, f), f)
    for side, layers in (("top", "F.Fab,F.Silkscreen,Edge.Cuts"), ("bottom", "B.Fab,B.Silkscreen,Edge.Cuts")):
        kienv.run_cli(["pcb", "export", "pdf", "-o", os.path.join(OUT, "%s_assembly_%s.pdf" % (N, side)), "--layers", layers, "--mode-single", "--exclude-value"]
                      + (["--mirror"] if side == "bottom" else []) + [PA.PCB])
    return files


def write(name, lines):
    open(os.path.join(OUT, name), "w", encoding="utf-8").write("\n".join(lines) + "\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--panels", type=int, default=5)
    ap.add_argument("--assembled", type=int, default=2)
    ap.add_argument("--refresh", action="store_true")
    ap.add_argument("--short", nargs="*", default=[], metavar="CODE", help="make the files although JLCPCB has too few of these; the notes say so")
    a = ap.parse_args()
    r = subprocess.run([sys.executable, os.path.join(ROOT, "gen/circuit.py")], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    if r.returncode:
        stop("gen/circuit.py:\n" + r.stdout[-1500:])
    if jlc_rotation.self_test():
        stop("mfg/jlc_rotation.py no longer fits the readings that it came from")
    runs = [(x, subprocess.Popen([sys.executable, os.path.join(ROOT, x)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)) for x in ("tools/drc.py", "gen/panel.py")]
    for script, r in runs:
        said = r.communicate()[0]
        if r.returncode:
            stop("%s:\n%s" % (script, said[-1500:]))
        print(script + ": " + said.strip().splitlines()[-1])
    if json.load(open(os.path.join(ROOT, "build", "drc.json")))["unconnected_items"]:
        stop("the board has unconnected items")
    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    os.makedirs(OUT)

    all_rows = list(csv.DictReader(open(os.path.join(HERE, "bom.csv"), encoding="utf-8")))
    listed = collections.Counter()
    for r in all_rows:
        refs = r["Designator"].split(",")
        if int(r["Quantity"]) != len(refs) or not r["LCSC"]:
            stop("missing code or wrong quantity: " + r["Designator"])
        listed.update(refs)
    for ref, count in listed.items():
        if count != 1:
            stop("duplicate designator in mfg/bom.csv: " + ref)
    rows = [r for r in all_rows if not set(r["Designator"].split(",")) & set(HAND)]
    if {x for r in all_rows for x in r["Designator"].split(",")} - {x for r in rows for x in r["Designator"].split(",")} != set(HAND):
        stop("a line of mfg/bom.csv mixes parts for JLCPCB and for the hand")
    stock, total = codes(rows, a.assembled, a.refresh, a.short)
    code = {ref: r["LCSC"] for r in rows for ref in r["Designator"].split(",")}
    B = FC.read_board_full(PA.PCB)
    if not B["filled"] or abs(B["thickness"] - 1.0) > 1e-6 or len(B["copper"]) != 6:
        stop("the panel: %d filled polygons, %.2f mm, %d layers" % (B["filled"], B["thickness"], len(B["copper"])))
    fps = {f["ref"]: f for f in B["fps"] if re.match(r"[A-Z]+\d+$", f["ref"]) and not f["ref"].startswith(("MB", "FID", "TOOL"))}
    expected = {ref for ref, f in fps.items() if not f["dnp"] and base(ref) not in {"J1", "TP501"}}
    ordered = set(listed) | {"%s%d" % (key(r)[0], key(r)[1] + 1000) for r in listed}
    if expected != ordered:
        stop("BOM vs fitted panel: missing %s, extra %s" % (sorted(expected - ordered), sorted(ordered - expected)))
    parts = {ref: (f, code[base(ref)]) for ref, f in fps.items() if base(ref) in code}
    if len(parts) != 2 * len(code) or any(f["dnp"] for f, _ in parts.values()):
        stop("%d placements for %d parts on two boards" % (len(parts), len(code)))
    for ref, (f, c) in parts.items():
        if f["props"].get("LCSC") != c:
            stop("%s: the board says %s, mfg/bom.csv %s" % (ref, f["props"].get("LCSC"), c))

    bom = os.path.join(OUT, N + "_bom.csv")
    with open(bom, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
        for r in rows:
            refs = r["Designator"].split(",")
            w.writerow([r["Comment"], ",".join(sorted(refs + ["%s%d" % (key(x)[0], key(x)[1] + 1000) for x in refs], key=key)), r["Footprint"].split(":")[-1], r["LCSC"]])
    _, text = FC.report(bom, a.refresh, False, pcb=PA.PCB, bom_label=N + "_bom.csv")
    write("FOOTPRINT_CHECK.txt", text)
    holes = [t.strip() for t in text if t.startswith("       HOLE")]
    unread = [t.strip() for t in text if t.startswith("  ?  ")]
    if holes:
        stop("a part wants a hole that the board lacks:\n  " + "\n  ".join(holes))

    cpl, look, proven = place(parts, B)
    kicad_agrees(cpl)
    for name, which in (("jlcpcb_upload", "jlc"), ("kicad_native", "native")):
        with open(os.path.join(OUT, "%s_cpl_%s.csv" % (N, name)), "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
            for ref in sorted(cpl, key=key):
                r = cpl[ref][which]
                w.writerow([ref, "%.3fmm" % r["X"], "%.3fmm" % r["Y"], r["side"].capitalize(), "%g" % r["R"]])
    L = ["%s rev %s: what to look at in JLCPCB's placement preview" % (N, BI.BOARD_REV), "",
         "Every chip below was laid on our pads by computer from JLCPCB's own drawing, with the numbers of the upload file, pin 1 on pin 1. In the preview of",
         "2026-12-24 every dot stood at our pad 1, both sides, measured from Jason's screenshots. After a change look again: each dot at the silkscreen's mark. The second board's parts are the same with 1000 added.", ""]
    for c, refs in sorted(look.items(), key=lambda t: key(sorted(t[1], key=key)[0])):
        refs = [r for r in sorted(refs, key=key) if key(r)[1] < 1000]
        f, mv = parts[refs[0]][0], cpl[refs[0]]["moved"]
        L.append("  %-22s %-10s %-34s %s%s" % (" ".join(refs), c, f["short"][:34], cpl[refs[0]]["jlc"]["side"], "" if refs[0] in proven else "   LOOK: NOT PROVEN by pin number")
                 + ("   moved (%+.2f, %+.2f) mm to their zero" % mv if mv != (0.0, 0.0) else ""))
    L += ["", "T301 and T1301 (C531385): JLCPCB shows a placeholder, since its assembly library has no drawing yet; its dot proves nothing. The Assembly remark says where pin 1 goes.",
          "Look at them again 4 to 6 hours after the order, in Order History, DFM Analysis, before confirming the placement: pin 1 at the upper right, the part's mark to the right."]
    L += ["", "Not asked of JLCPCB's drawings: " + ("; ".join(unread) or "none")]
    write("PLACEMENT_CHECKS.txt", L)
    files = gerbers()

    vias = collections.Counter((v[2], v[3]) for v in B["vias"])
    thermal = collections.Counter((f["ref"], p["number"], p["w"], p["drill"])
                                  for f in B["fps"] for p in f["pads"] if p["type"] == "thru_hole")
    if thermal:                                                         # the note below speaks of vias only: a plated hole in a land would drain its solder
        stop("plated holes that belong to a footprint: %s" % thermal)
    d_min = min(v[3] for v in B["vias"])
    said = {"zip": N + "_gerbers.zip", "bom": N + "_bom.csv", "cpl": N + "_cpl_jlcpcb_upload.csv", "w": PA.W, "h": PA.H, "panels": a.panels, "assembled": a.assembled, "thickness": B["thickness"],
            "min_via": MIN_VIA[round(d_min, 3)], "vias": " and ".join("%g/%g" % k for k in sorted(vias)), "codes": len(rows),
            "counts": [(r["LCSC"], r["MPN"].split(",")[0][:16], int(r["Quantity"]) * 2 * a.assembled) for r in rows if r["LCSC"] in ("C2058621", "C459909", "C471153", "C470929")]}
    F = ["%s rev %s: the order at JLCPCB (written %s)" % (N, BI.BOARD_REV, datetime.date.today()), ""] + order_form.lines(said) + order_form.after(said) + [
         "BY HAND AFTERWARDS"] + ["  %s: %s." % kv for kv in HAND.items()] + [
         "  Break the boards out and sand the sides flush: the shell leaves 0.2 mm beside the board. Order the jacks (%s) and the shims apart." % next(r["LCSC"] for r in all_rows if r["Designator"] == "J2"), "",
         "PARTS for %d modules: %d US$ at JLCPCB's catalogue prices, before setup, board, assembly, duty and post. Shortest first:" % (2 * a.assembled, round(total))] + stock[:8] + [
         "", "CHECKED: these notes against JLCPCB's form of %s, line by line; KiCad's check clean on the board and the panel; every code's part number and value; %d chips laid down from JLCPCB's drawings; no part wants a hole that is not there." % (check_order_notes.FORM_DATE, len(proven) // 2),
         "Files: " + ", ".join(files)]
    write("FABRICATION_NOTES.txt", F)
    r = subprocess.run([sys.executable, os.path.join(ROOT, "tools/mask_dams.py")], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)     # KiCad's rule measures from the pad, not from its opening
    if r.returncode:
        stop("tools/mask_dams.py, the solder mask in the plots:\n" + r.stdout[-1500:])
    print(r.stdout.strip().splitlines()[-1])
    faults, notes = check_order_notes.check("\n".join(F), files)
    notes = [n for n in notes if not n.startswith("Via Plating Method ")]                                   # seen on another board's form, not on this one's (Jason's pictures of 2026-12-24)
    if check_order_notes.self_test() or faults or notes:                # this board's form shows every other field: a note is a fault too
        stop("FABRICATION_NOTES.txt against JLCPCB's order form:\n  " + "\n  ".join(faults + notes))
    faults, measured = check_impedance_table.check(open(os.path.join(BI.HW, BI.NAME + ".kicad_pcb"), encoding="utf-8").read(), IMPEDANCE, "\n".join(F))
    if check_impedance_table.self_test() or faults:
        stop("the impedance table against the copper:\n  " + "\n  ".join(faults))
    print("\n".join(measured))
    print("\n".join(L[5:]))
    print("\n".join(F[4:]))
    print("release in " + os.path.relpath(OUT, ROOT))


if __name__ == "__main__":
    main()
