"""order_form.py - what Jason selects at JLCPCB, line by line in the form's own order (mfg/make_release.py writes it at the top of FABRICATION_NOTES.txt).

tools/check_order_notes.py (a copy of ai-pcb-design/tools/order_form/) holds the form's order and fails the release when a line is missing, stands elsewhere, or
a remark is longer than the box. Jason, 2026-12-24: "If it goes line by line, saying what should be selected, I'm less likely to mess it up."
"""
import textwrap

REMARK = ("Gold fingers: the contacts on the LEFT edge, both faces, both boards. Bevel that edge only; trimming the contact tips is OK. "
          "Bare copper under the power amplifier (bottom side) is intended.")
# JLCPCB's preview has no drawing of the balun (its own notice, 2026-12-24: "will be completed after the order paid"), and no mark on the board shows its pin 1.
# Pads 1 and 6 are the right ones (gen/place.py: T301 at 180 degrees); the mark is at their end in TDK's top view.
ASSEMBLY = ("T301, T1301 (C531385, top): pin 1 is the pad at the upper right with the panel's text upright, toward the wide SMA pads. "
            "The mark on the part is at the end of pins 1 and 6, so it goes to the right.")


def form(b):
    """b: what the board and the release say. [(section, [(field, value, the form's default or None, why)])]"""
    no = lambda *f: [(x, "No", None, "") for x in f]                    # noqa: E731
    return [
        ("PCB", [
            ("Base Material", "FR-4", None, ""),
            ("Layers", "6", "2", "in the row High Precision PCB"),
            ("Dimensions", "%.1f x %g mm" % (b["w"], b["h"]), None, "if it says %g, Edge Rails below is still \"Added by JLCPCB\"" % (b["h"] + 10)),
            ("Panel Qty", "%d" % b["panels"], None, "called PCB Qty until Panel by Customer is chosen"),
            ("Product Type", "Industrial/Consumer electronics", None, "")]),
        ("PCB Specifications", [
            ("Different Design", "1", None, ""),
            ("Delivery Format", "Panel by Customer", "Single PCB", ""),
            ("Panel Format", "Column 1, Row 2", None, ""),
            ("PCB Thickness", "%.1fmm" % b["thickness"], "1.6mm", "the SFP connector takes nothing else"),
            ("PCB Color", "Green", None, ""),
            ("Silkscreen", "White", None, ""),
            ("Material Type", "FR4 TG155", None, "the form selects it by itself with the 0.2 mm vias"),
            ("Surface Finish", "ENIG", "OSP", ""),
            ("Gold Thickness", '2 U"', '1 U"', "the contacts are plugged in and out")]),
        ("High-spec Options", [
            ("Outer Copper Weight", "1 oz", None, ""),
            ("Inner Copper Weight", "0.5 oz", None, ""),
            ("Specify Layer Sequence", "No", None, ""),
            ("Specify Stackup", "Yes", "No", ""),
            ("Layer Stackup", "JLC06101H-7628A", "No requirement", "with the A at the end"),
            ("Impedance Control", "+-10%", "No requirement", "the table that it asks for is in the Gerber zip"),
            ("Impedance Test Report", "No", None, ""),
            ("Via Covering", "Epoxy Filled & Capped", None, "vias stand in pads"),
            ("Min via hole size/diameter", b["min_via"], "0.3mm/(0.4/0.45mm)", "ours are %s mm" % b["vias"]),
            ("Board Outline Tolerance", "+-0.1mm (Precision)", "+-0.2mm (Regular)", "the SFP agreement allows the contact tongue 9.2 +-0.1 mm"),
            ("Confirm Production file", "Yes", "No", ""),
            ("Mark on PCB", "Remove Mark", None, ""),
            ("Electrical Test", "Flying Probe Fully Test", None, ""),
            ("Gold Fingers", "Yes", "No", ""),
            ("Beveling", "45 degrees", "No", "")]
            + no("Castellated Holes", "Press-Fit Hole", "Edge Plating", "Blind Slots", "UL Marking", "Backdrill", "Humidity Indicator Card") + [
            ("(the bar Advanced Options)", "leave it folded", None, ""),
            ("PCB Remark", '"%s"' % REMARK, "empty", "%d of 200 characters: paste what stands between the quotes" % len(REMARK))]),
        ("PCB Assembly", [
            ("PCB Assembly", "On", "Off", ""),
            ("PCBA Type", "Standard", "Economic", ""),
            ("Assembly Side", "Both Sides", "Top Side", ""),
            ("PCBA Qty", "%d" % b["assembled"], "%d" % b["panels"], "%d panels are %d modules" % (b["assembled"], 2 * b["assembled"])),
            ("Edge Rails/Fiducials", "Added by Customer", "Added by JLCPCB", "rails, fiducials and tooling holes are on the panel already"),
            ("Confirm Parts Placement", "Yes", "No", ""),
            ("Stencil Storage", "No", None, ""),
            ("Fixture Storage", "No", None, ""),
            ("Parts Selection", "By Customer (Self-Service)", None, "")]),
        ("Advanced Options, row by row, left then right", [
            ("Bake Components", "No", None, ""), ("Photo Confirmation", "No", None, ""),
            ("Board Cleaning", "No", None, ""), ("Conformal Coating", "No", None, ""),
            ("Packaging", "Antistatic bubble film", None, ""), ("Special stencil", "No", None, ""),
            ("Depanel boards & edge rail before delivery", "No", None, "the sides are sanded by hand after breaking out"), ("Solder Paste", "High temp.", None, ""),
            ("Flying Probe Test", "No", None, ""), ("Nitrogen reflow soldering", "No", None, ""),
            ("Function test", "No", None, ""), ("Assembly remark", '"%s"' % ASSEMBLY, "No", "%d characters: choose Yes, then paste what stands between the quotes" % len(ASSEMBLY))]),
        ("Stencil", [("Stencil", "Off", None, "")]),
        ("NEXT: the page Bill of Materials", [
            ("BOM", b["bom"], None, ""),
            ("CPL", b["cpl"], None, "not the _kicad_native one"),
            ("Single Piece / Complete File", "Complete File", "Single Piece", "the menu beside Upload BOM/CPL: our files hold both boards of the panel")]),
    ]


def lines(b):
    out = ["1. Upload %s with Add gerber file (or Re-Upload)." % b["zip"], "2. Set the form from top to bottom. A line marked >> is not the form's default.",
           "   Finish all of it, both remarks too, before NEXT: going back to the tab PCB from a later page cleared the whole form (2026-12-24).", ""]
    for section, rows in form(b):
        out.append("  " + section)
        for field, value, default, why in rows:
            say = " ".join(x for x in ("NOT %s." % default if default else "", why) if x)
            head = "  %s %s %s  " % (">>" if default else "  ", field + " " + "." * (46 - len(field)), value)
            if len(value) > 60:                                         # a remark: the text alone on its line, the reason under it
                out += [head.rstrip()] + ["  %53s%s" % ("", say)] * bool(say)
            else:
                out += [(head.ljust(85) + say).rstrip()]
        out.append("")
    return out


def after(b):
    """What the pages behind the form must say, and when to stop."""
    t = ["3. The parts page must say \"%d parts detected\", all confirmed, no shortage. These quantities prove that the menu is right:" % b["codes"]]
    t += ["      %-12s %-16s Qty %d    (%d would mean Single Piece)" % (c, mpn, n, 2 * n) for c, mpn, n in b["counts"]]
    t += textwrap.wrap("4. The page Component Placements: hold the preview against PLACEMENT_CHECKS.txt, both sides, pin 1 of every chip and the cathode stripe of D501 and D1501 against pad 1. "
                       "Stop if a part stands off its pads or anything is turned.", 150, subsequent_indent="   ")
    return t + [""]
