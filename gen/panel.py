#!/usr/bin/env python3
"""The panel that JLCPCB is asked to build and assemble: two RabbitEars, so that the smallest assembled order (two panels) is two pairs.

    python3 gen/panel.py                 # writes build/panel/RabbitEars-panel.kicad_pcb and checks it with KiCad

Why a panel: a board with parts on both sides goes through Standard assembly, whose smallest piece is 70 x 70 mm, and gold contacts are bevelled
only on a piece of 50 mm or more. Why our own: "we panel those PCB with rectangle and round shape only", with V-cuts (JLCPCB's page Instructions for
ordering, read 2026-12-24), and this board narrows from 11.4 to 9.2 mm at its contacts, which must also stand on the panel's outer edge. The contacts of both boards stand on the panel's own left edge, with nothing beyond them, so that the bevel's
cutter can run along it. Rails at the two long sides and behind the jacks; a bar between the boards. Mouse bites, no V-cut.

The copy is made in the text of the finished board file: nothing is routed or filled again, so the copper is the board's own to the last digit.
The second board's parts have 1000 added to their numbers (U101 -> U1101) and its nets "_2", since an assembly order wants every name once.
"""
import collections
import json
import math
import os
import re
import shutil
import sys
import uuid

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "tools"), os.path.join(ROOT, "gen"), os.path.join(ROOT, "mfg")]
import board_info as BI                                                 # noqa: E402
import footprint_check as FC                                            # noqa: E402
import kienv                                                            # noqa: E402
import place as P                                                       # noqa: E402

OUT = os.path.join(ROOT, "build", "panel")
PCB = os.path.join(OUT, BI.NAME + "-panel.kicad_pcb")
OX, OY = 120.0, 80.0                                                    # the board's middle at its contact edge (gen/board.py)
SLOT, BAR = 2.0, 8.0                                                    # the router's way round each board; the bar between them
STEP = P.BODY_W + 2 * SLOT + BAR                                        # from one board to the next
W, H = 70.4, 70.0
TOP = OY - (H - STEP) / 2                                               # the panel's top edge
RAIL = (H - STEP - P.BODY_W) / 2 - SLOT                                 # 15.6 mm
TAB_W, BITE_D, BITE_PITCH, BITE_OUT = 4.0, 0.5, 0.75, 0.15              # five holes; JLCPCB: 0.5 to 0.8 mm, 0.2 to 0.3 apart
TABS = ((28.5, -1), (48.5, -1), (15.5, 1), (48.5, 1))                   # where along each side no pad is within 1 mm; never at the jack or the contacts
PART_ROOM = 1.0                                                         # mm from a row of holes to the nearest pad (JLCPCB)
FID_EDGE, TOOL_EDGE = 3.85, 3.0
SPACE = uuid.UUID("7a0d5a3e-5b0e-4b43-9f5e-52414242e152")
_n = [0]


def uid(what=""):
    _n[0] += 1
    return str(uuid.uuid5(SPACE, "%s:%d" % (what, _n[0])))


def number(v):
    return ("%.6f" % v).rstrip("0").rstrip(".")


def moved(chunk, head, dy):
    """One top-level form of the board file for the second board: moved down, its nets and its part renamed, its identities new."""
    chunk = re.sub(r'\(net "([^"]+)"\)', r'(net "\1_2")', chunk)
    chunk = re.sub(r'\(uuid "[^"]+"\)', lambda m: '(uuid "%s")' % uid("copy"), chunk)
    down = lambda m: "(%s %s %s" % (m.group(1), m.group(2), number(float(m.group(3)) + dy))                        # noqa: E731
    if head == "footprint":                                             # its own place only: all else in it is relative to that
        chunk = re.sub(r"\((at) (-?[\d.]+) (-?[\d.]+)", down, chunk, count=1)
        return re.sub(r'(\(property "Reference" ")([A-Z]+)(\d+)"', lambda m: '%s%s%d"' % (m.group(1), m.group(2), int(m.group(3)) + 1000), chunk, count=1)
    return re.sub(r"\((start|mid|end|center|at|xy) (-?[\d.]+) (-?[\d.]+)", down, chunk)


def rounded(poly):
    return [(round(x, 6), round(y, 6)) for x, y in poly]


def edges():
    """The panel's cuts as closed lines, in the file's millimetres. The slots open to the left at the contacts, so the outer line runs in and out."""
    h, (tl, tw) = P.BODY_W / 2, P.TONGUE
    q, L, x0, x1 = tw / 2, P.LENGTH, OX, OX + W
    outer, inner = [(x1, TOP), (x1, TOP + H), (x0, TOP + H)], []
    for k in (1, 0):                                                    # up the left edge: the lower board first
        cy = OY + k * STEP
        X = lambda x: OX + x                                            # noqa: E731
        for s in (1, -1):                                               # its lower side, then its upper
            t = sorted(x for x, side in TABS if side == s)
            first = [(X(0), cy + s * (h + SLOT)), (X(t[0] - TAB_W / 2), cy + s * (h + SLOT)), (X(t[0] - TAB_W / 2), cy + s * h), (X(tl), cy + s * h),
                     (X(tl), cy + s * q), (X(0), cy + s * q)]           # from the rail in along the slot, back along the board to its contacts
            outer += first if s == 1 else first[::-1]
            inner.append([(X(t[0] + TAB_W / 2), cy + s * h), (X(t[1] - TAB_W / 2), cy + s * h), (X(t[1] - TAB_W / 2), cy + s * (h + SLOT)),
                          (X(t[0] + TAB_W / 2), cy + s * (h + SLOT))])
        a, b = (max(x for x, side in TABS if side == s) + TAB_W / 2 for s in (-1, 1))
        inner.append([(X(a), cy - h), (X(L), cy - h), (X(L), cy + h), (X(b), cy + h), (X(b), cy + h + SLOT), (X(L + SLOT), cy + h + SLOT),
                      (X(L + SLOT), cy - h - SLOT), (X(a), cy - h - SLOT)])             # round the jack's end
    return [rounded(outer + [(x0, TOP)])] + [rounded(p) for p in inner]


def lines(poly):
    return ['\t(gr_line (start %s %s) (end %s %s) (stroke (width 0.05) (type default)) (layer "Edge.Cuts") (uuid "%s"))'
            % (*map(number, a), *map(number, b), uid("edge")) for a, b in zip(poly, poly[1:] + poly[:1]) if a != b]


def mark(ref, x, y, pads, descr):
    return "\n".join(['\t(footprint "RabbitEars:%s" (layer "F.Cu") (uuid "%s") (at %s %s) (descr "%s")' % (ref.rstrip("0123456789"), uid(ref), number(x), number(y), descr),
                      '\t\t(property "Reference" "%s" (at 0 0 0) (layer "F.Fab") (hide yes) (uuid "%s") (effects (font (size 1 1) (thickness 0.15))))' % (ref, uid(ref)),
                      '\t\t(attr board_only exclude_from_pos_files exclude_from_bom)'] + ["\t\t" + p for p in pads] + ["\t)"])


def hole(d):
    return ['(pad "" np_thru_hole circle (at 0 0) (size %g %g) (drill %g) (layers "*.Cu" "*.Mask") (uuid "%s"))' % (d, d, d, uid("hole"))]


def rows():
    """Every mouse bite: (x, y)."""
    n = int(TAB_W / BITE_PITCH + 1e-9)
    return [(OX + x + (i - (n - 1) / 2) * BITE_PITCH, OY + k * STEP + s * (P.BODY_W / 2 + BITE_OUT)) for k in (0, 1) for x, s in TABS for i in range(n)]


def marks():
    out = [mark("MB%d" % (i + 1), x, y, hole(BITE_D), "mouse bite") for i, (x, y) in enumerate(rows())]
    fid = ((12.0, FID_EDGE), (W - 12.0, FID_EDGE), (12.0, H - FID_EDGE))
    out += [mark("FID%d" % (i + 1), OX + x, TOP + y, ['(pad "" smd circle (at 0 0) (size 1 1) (layers "%s.Cu" "%s.Mask") (solder_mask_margin 0.5) (clearance 0.5) (uuid "%s"))'
                                                      % (s, s, uid("fid")) for s in "FB"], "fiducial on both faces, 1 mm, mask opening 2 mm") for i, (x, y) in enumerate(fid)]
    tool = [(a, b) for b in (TOOL_EDGE, H - TOOL_EDGE) for a in (TOOL_EDGE + 2, W - TOOL_EDGE)]
    return out + [mark("TOOL%d" % (i + 1), OX + x, TOP + y, hole(2.0), "tooling hole") for i, (x, y) in enumerate(tool)]


def text(s, x, y, size=1.5):
    return ('\t(gr_text "%s" (at %s %s 0) (layer "F.SilkS") (uuid "%s") (effects (font (size %g %g) (thickness %g)) (justify left)))'
            % (s, number(x), number(y), uid("text"), size, size, size * 0.15))


def room():
    """The nearest pad to every row of holes, over both faces: [(mm, part, tab)]."""
    out = []
    for x, s in TABS:
        best = (99.0, "")
        for f in FC.read_board_full(BI.PCB)["fps"]:
            if f["ref"] == "J2":
                continue                                                # soldered on afterwards, by hand
            for p in f["pads"]:
                px, py = FC.to_board(p["x"], p["y"], f["at"], f["layer"])
                a = p["rot"] % 180
                w, h = (p["w"], p["h"]) if min(a, 180 - a) < 45 else (p["h"], p["w"])
                dx = max(abs(px - OX - x) - w / 2 - (TAB_W - BITE_PITCH) / 2, 0)
                dy = max(P.BODY_W / 2 + BITE_OUT - s * (py - OY) - h / 2, 0)
                best = min(best, (round(math.hypot(dx, dy), 2), f["ref"]))
        out.append((*best, (x, s)))
    return out


def main():
    src = open(BI.PCB, encoding="utf-8").read()
    head, body, second = [], [], []
    for name, chunk in FC.top_forms(src):
        if "Edge.Cuts" in chunk and name.startswith("gr_"):
            continue
        if name == "setup":
            chunk = re.sub(r"\(aux_axis_origin [^)]*\)", "", chunk)
            i = chunk.index("(setup") + len("(setup")
            chunk = chunk[:i] + "\n\t\t(aux_axis_origin %s %s)" % (number(OX), number(TOP + H)) + chunk[i:]    # the lower left corner: the files' zero
        if name in ("footprint", "segment", "arc", "via", "zone") or name.startswith("gr_"):
            body.append(chunk)
            second.append(moved(chunk, name, STEP))
        elif name != "embedded_fonts":
            head.append(chunk)
    E = edges()
    label = [text("RabbitEars rev %s" % BI.BOARD_REV, OX + 14, TOP + 9.5), text("panel of 2: bevel this end, 45 deg", OX + 14, TOP + 12.0, 1.2)]
    os.makedirs(OUT, exist_ok=True)
    with open(PCB, "w", encoding="utf-8") as f:
        f.write("(kicad_pcb\n" + "\n".join("\t" + c for c in head + body + second) + "\n" + "\n".join(l for p in E for l in lines(p)) + "\n"
                + "\n".join(marks() + label) + "\n)\n")
    pro = json.load(open(os.path.join(BI.HW, BI.NAME + ".kicad_pro"), encoding="utf-8"))
    pro["board"]["design_settings"].setdefault("rule_severities", {})["lib_footprint_issues"] = "ignore"       # the panel's holes are in no library; tools/drc.py asks it of the parts
    json.dump(pro, open(PCB[:-4] + "_pro", "w", encoding="utf-8"), indent=1)
    shutil.copy(os.path.join(BI.HW, "fp-lib-table"), OUT)
    lib = os.path.join(OUT, "lib")
    if os.path.isdir(lib):
        shutil.rmtree(lib)
    shutil.copytree(os.path.join(BI.HW, "lib"), lib)

    faults = []
    for mm, ref, tab in room():
        print("tab at %.1f, side %+d: nearest pad %.2f mm (%s)" % (*tab, mm, ref))
        if mm < PART_ROOM:
            faults.append("tab at %s is %.2f mm from %s" % (tab, mm, ref))
    rep = os.path.join(OUT, "drc.json")
    kienv.run_cli(["pcb", "drc", "--severity-all", "--format", "json", "-o", rep, PCB])
    d = json.load(open(rep))
    seen = collections.Counter("%s (%s)" % (v["type"], v["severity"]) for k in ("violations", "unconnected_items") for v in d[k])
    print("%.1f x %.1f mm, rails %.1f mm, %d closed cuts, %d mouse bites; KiCad's check: %s" % (W, H, RAIL, len(E), len(rows()), dict(seen) or "clean"))
    for v in d["violations"][:12] if seen else []:
        print("   %s: %s" % (v["type"], " | ".join("%s (%.2f, %.2f)" % (i["description"], i["pos"]["x"], i["pos"]["y"]) for i in v["items"])))
    faults += ["KiCad's check of the panel is not clean"] if seen else []
    print("\n".join("FAULT " + x for x in faults) or "panel ok: " + os.path.relpath(PCB, ROOT))
    return 1 if faults else 0


if __name__ == "__main__":
    sys.exit(main())
