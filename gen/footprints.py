#!/usr/bin/env python3
"""Footprints: hardware/lib/RabbitEars.pretty, one file for each package on the board.

Drawn here from the makers' land patterns: the SFP contacts (INF-8074i figure 2), the SMA jack, TDK's filter and balun,
Infineon's switch, a test pad. Copied from KiCad 10's library or from Jason's other boards: the rest (SOURCE).

    python3 gen/footprints.py
"""
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "tools"))
OUT = os.path.join(ROOT, "hardware", "lib", "RabbitEars.pretty")
PCBS = os.path.expanduser("~/pcbs")
COSTAS, BENCH = PCBS + "/CostasLink-PYNQ-Z2/hardware/lib/CostasLink.pretty/", PCBS + "/BenchRF/hardware/lib/BenchRF.pretty/"

# part value -> footprint; two-pin parts by kind and size
OF = {"SFP plug": "SFP_Plug", "SMA jack": "SMA_Amphenol_132289", "pad": "TestPad_1mm", "ONET8501P": "VQFN-16-1EP_3x3mm_P0.5mm_EP1.68x1.68mm",
      "ADS7128": "VQFN-16-1EP_3x3mm_P0.5mm_EP1.68x1.68mm", "DEA165538BT-2236B1-H": "TDK_DEA165538", "DEA165538BT-2263A1-H": "TDK_DEA165538_2263",
      "SKY65404-31": "SKY65404-31_QFN-6_1.5x1.5mm", "PE43711": "pSemi_QFN-24-1EP_4x4mm_P0.5mm_EP2.75mm", "TQP5525": "QFN-20-1EP_4x4mm_P0.5mm_EP2.5x2.5mm",
      "BGS12SN6": "Infineon_TSNP-6", "LTC5510": "QFN-16-1EP_4x4mm_P0.65mm_EP2.15x2.15mm", "HHM1752A2": "TDK_HHM17",
      "TRF37D73": "Texas_DSG0008A_WSON-8-1EP_2x2mm_P0.5mm_EP0.9x1.6mm", "TPS22965": "Texas_DSG0008A_WSON-8-1EP_2x2mm_P0.5mm_EP0.9x1.6mm",
      "TMP117": "WSON-6-1EP_2x2mm_P0.65mm_EP1x1.6mm", "74LVC1G57GW": "SOT-363_SC-70-6", "SN74LVC1G14DCKR": "SOT-353_SC-70-5", "RB521S-30": "D_SOD-523",
      "AT24C02": "SOT-23-5", "TPS7A2030": "SOT-23-5"}
METRIC = {"0201": "0603", "0402": "1005", "0603": "1608"}


def name_of(inst):
    t = inst.type
    if ":" in t.footprint:                              # already named (gen/circuit.py build())
        return t.footprint.split(":")[1]
    if inst.type.value in OF:
        return OF[inst.type.value]
    k = {"FB": "L"}.get(t.prefix, t.prefix)
    return "%s_%s_%sMetric" % (k, t.footprint, METRIC[t.footprint]) + ("_NoPaste" if inst.dnp else "")      # a part that is not fitted gets no paste


SOURCE = {}
for _n in ("VQFN-16-1EP_3x3mm_P0.5mm_EP1.68x1.68mm", "SKY65404-31_QFN-6_1.5x1.5mm"):
    SOURCE[_n] = COSTAS
SOURCE["pSemi_QFN-24-1EP_4x4mm_P0.5mm_EP2.75mm"] = BENCH
STOCK = {"D_SOD-523": "Diode_SMD", "QFN-20-1EP_4x4mm_P0.5mm_EP2.5x2.5mm": "Package_DFN_QFN", "QFN-16-1EP_4x4mm_P0.65mm_EP2.15x2.15mm": "Package_DFN_QFN",
         "Texas_DSG0008A_WSON-8-1EP_2x2mm_P0.5mm_EP0.9x1.6mm": "Package_SON", "WSON-6-1EP_2x2mm_P0.65mm_EP1x1.6mm": "Package_SON",
         "SOT-353_SC-70-5": "Package_TO_SOT_SMD", "SOT-363_SC-70-6": "Package_TO_SOT_SMD", "SOT-23-5": "Package_TO_SOT_SMD"}
for _k, _lib in (("R", "Resistor_SMD"), ("C", "Capacitor_SMD"), ("L", "Inductor_SMD")):
    for _s, _m in METRIC.items():
        STOCK["%s_%s_%sMetric" % (_k, _s, _m)] = _lib

TOP = '"F.Cu" "F.Mask" "F.Paste"'


def pad(num, x, y, w, h, layers=TOP):
    return '  (pad "%s" smd rect (at %.4g %.4g) (size %.4g %.4g) (layers %s))' % (num, x, y, w, h, layers)


def box(x0, y0, x1, y1, layer, w=0.05):
    return '  (fp_rect (start %.4g %.4g) (end %.4g %.4g) (stroke (width %g) (type solid)) (fill none) (layer "%s"))' % (x0, y0, x1, y1, w, layer)


def fp(name, descr, body, attr="smd"):
    head = ['(footprint "%s" (version 20240108) (generator "RabbitEars") (layer "F.Cu")' % name, '  (descr "%s")' % descr, "  (attr %s)" % attr,
            '  (property "Reference" "REF**" (at 0 0 0) (layer "F.Fab") (effects (font (size 0.4 0.4) (thickness 0.06))))',
            '  (property "Value" "%s" (at 0 1 0) (layer "F.Fab") hide (effects (font (size 0.4 0.4) (thickness 0.06))))' % name]
    return "\n".join(head + body + [")"]) + "\n"


def sfp_plug():
    """Origin: the middle of the contact edge; the board lies at +x. Seen from the top with the contacts on the left, pin 20 is
    lowest: 3.8 mm below the middle, pin 11 3.4 mm above it. Under them pin 1 is 3.4 below and pin 10 3.8 above (figures 2, 3)."""
    ground, power = (1, 9, 10, 11, 14, 17, 20), (15, 16)
    L = []
    for n in range(1, 21):
        y = 3.8 - 0.8 * (20 - n) if n > 10 else 3.4 - 0.8 * (n - 1)
        x0 = 0.5 if n in ground else 0.9 if n in power else 1.3
        side = "F" if n > 10 else "B"
        L.append(pad(n, (x0 + 4.0) / 2, y, 4.0 - x0, 0.6, '"%s.Cu" "%s.Mask"' % (side, side)))
    L += [box(0, -4.6, 4.3, 4.6, s + ".CrtYd") for s in "FB"]
    return fp("SFP_Plug", "SFP contacts, INF-8074i figure 2: 0.8 mm pitch, staggered; hard gold, 1.0 mm board, edges chamfered", L,
              "exclude_from_pos_files exclude_from_bom")


def sma():
    """Origin: the middle of the board's front edge; the board lies at -x."""
    bare = '"%s.Cu" "%s.Mask"'                                          # no paste: soldered by hand, and a dome of solder would keep the jack off the board
    L = [pad(1, -2.9, 0, 5.2, 1.5, bare % ("F", "F"))]
    for y in (-4.25, 4.25):
        L += [pad(2, -2.75, y, 4.9, 1.6, bare % (s, s)) for s in "FB"]
    L += [box(-5.7, -5.2, 0, 5.2, s + ".CrtYd") for s in "FB"] + [box(0, -4.76, 1.65, 4.76, "F.Fab"), box(1.65, -3.2, 12.7, 3.2, "F.Fab")]
    return fp("SMA_Amphenol_132289", "Amphenol 132289 bulkhead end-launch SMA, drawing rev B", L)


def tdk_filter():
    L = [pad(1, -0.575, 0, 0.25, 0.7), pad(3, 0.575, 0, 0.25, 0.7), pad(2, 0, -0.2275, 0.5, 0.245), pad(2, 0, 0.2275, 0.5, 0.245)]
    return fp("TDK_DEA165538", "TDK DEA165538BT, 1.6 x 0.8 mm, its land pattern", L + [box(-0.8, -0.4, 0.8, 0.4, "F.Fab"), box(-0.95, -0.55, 0.95, 0.55, "F.CrtYd")])


def tdk_filter_2263():
    """The antenna's filter has a land pattern of its own (its sheet, page 5): one middle land, shorter ends."""
    L = [pad(1, -0.555, 0, 0.25, 0.55), pad(3, 0.555, 0, 0.25, 0.55), pad(2, 0, 0, 0.4, 0.6)]
    return fp("TDK_DEA165538_2263", "TDK DEA165538BT-2263A1-H, 1.6 x 0.8 mm, its land pattern", L + [box(-0.8, -0.4, 0.8, 0.4, "F.Fab"), box(-0.95, -0.55, 0.95, 0.55, "F.CrtYd")])


def tdk_balun():
    L = [pad(n, x, y, 0.3, 0.5) for n, x, y in ((1, -0.55, 0.5), (2, 0, 0.5), (3, 0.55, 0.5), (4, 0.55, -0.5), (5, 0, -0.5), (6, -0.55, -0.5))]
    return fp("TDK_HHM17", "TDK HHM1752A2, 1.6 x 0.8 mm, its land pattern", L + [box(-0.8, -0.4, 0.8, 0.4, "F.Fab"), box(-0.95, -0.9, 0.95, 0.9, "F.CrtYd")])


def tsnp6():
    L = [pad(n, x, y, 0.22, 0.22) for n, x, y in ((4, -0.2, -0.4), (5, -0.2, 0), (6, -0.2, 0.4), (1, 0.2, 0.4), (2, 0.2, 0), (3, 0.2, -0.4))]
    return fp("Infineon_TSNP-6", "Infineon PG-TSNP-6-10, 0.7 x 1.1 mm, 0.4 mm pitch; pads 0.02 mm over the terminals", L +
              [box(-0.35, -0.55, 0.35, 0.55, "F.Fab"), box(-0.5, -0.7, 0.5, 0.7, "F.CrtYd")])


def test_pad():
    return fp("TestPad_1mm", "a bare pad", [pad(1, 0, 0, 1, 1, '"F.Cu" "F.Mask"'), box(-0.65, -0.65, 0.65, 0.65, "F.CrtYd")], "exclude_from_pos_files exclude_from_bom")


DRAWN = {"SFP_Plug": sfp_plug, "SMA_Amphenol_132289": sma, "TDK_DEA165538": tdk_filter, "TDK_DEA165538_2263": tdk_filter_2263, "TDK_HHM17": tdk_balun, "Infineon_TSNP-6": tsnp6, "TestPad_1mm": test_pad}


def main():
    import circuit
    import kienv
    c = circuit.build()
    os.makedirs(OUT, exist_ok=True)
    share = os.path.join(kienv.share(), "footprints")
    need = sorted({name_of(i) for i in c.parts.values()})
    for n in need:
        to = os.path.join(OUT, n + ".kicad_mod")
        if n in DRAWN:
            open(to, "w").write(DRAWN[n]())
        else:
            base = n.removesuffix("_NoPaste")
            src = SOURCE[n] + n + ".kicad_mod" if n in SOURCE else os.path.join(share, STOCK[base] + ".pretty", base + ".kicad_mod")
            text = open(src, encoding="utf-8").read()
            if n != base:
                text = re.sub(r'\n\t\(pad "" smd roundrect\n(?:\t\t[^\n]*\n)+\t\)', "", text).replace(' "F.Paste"', "").replace('(footprint "%s"' % base, '(footprint "%s"' % n, 1)
                assert "F.Paste" not in text and text.count('(pad "') == 2, n
            if n.startswith("pSemi"):                   # its nine plated holes of 0.25: ordinary vias instead (gen/copper.py), filled and capped like all the others
                text, k = re.subn(r'\n\t\(pad "25" thru_hole [^\n]*', "", text)
                assert k == 9, k
            open(to, "w", encoding="utf-8").write(text)
    bad = []
    for i in c.parts.values():                          # every pin of the model has a pad, and every pad a pin
        text = open(os.path.join(OUT, name_of(i) + ".kicad_mod")).read()
        pads = {p for p in re.findall(r'\(pad "?([^" ]*)"? ', text) if p}
        if pads != {p.num for p in i.type.pins}:
            bad.append("%s %s: pads %s, pins %s" % (i.ref, name_of(i), sorted(pads - {p.num for p in i.type.pins}), sorted({p.num for p in i.type.pins} - pads)))
    print("%d footprints; %s" % (len(need), "every pad has its pin" if not bad else "\n".join(bad)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
