#!/usr/bin/env python3
"""Part types for the model (gen/model.py): every part of RabbitEars rev A, its pins as its data sheet gives them, its
JLCPCB code. Data sheets are in datasheets/ (not in git). gen/model.py is BenchRF's, unchanged.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from model import PartType, Pin, Level, two_pin, PWR, GND, IN, OUT, OD, IO, PAS, ANA, NC, CMOS_IN   # noqa: E402

LIB = "RabbitEars"

# (value, size) -> (JLCPCB code, maker's number)
R_CODES = {
    ("0R", "0402"): ("C17168", "0402WGF0000TCE"), ("2R", "0402"): ("C270630", "0402WGF200KTCE"),
    ("18R", "0402"): ("C25084", "0402WGF180JTCE"), ("49R9", "0402"): ("C25120", "0402WGF499JTCE"),
    ("0R", "0201"): ("C106228", "RC0201JR-070RL"), ("75R", "0201"): ("C144811", "AC0201JR-0775RL"), ("100R", "0402"): ("C25076", "0402WGF1000TCE"),
    ("300R", "0402"): ("C25102", "0402WGF3000TCE"), ("1k", "0402"): ("C11702", "0402WGF1001TCE"), ("4k7", "0402"): ("C25900", "0402WGF4701TCE"),
    ("47R", "0402"): ("C25118", "0402WGF470JTCE"), ("100k", "0402"): ("C25741", "0402WGF1003TCE"),
    ("10k", "0402"): ("C25744", "0402WGF1002TCE"), ("27k", "0402"): ("C25771", "0402WGF2702TCE"),
}
C_CODES = {
    ("0p3", "0201"): ("C76927", "GRM0335C1HR30BA01D"), ("0p5", "0201"): ("C85920", "GRM0335C1HR50BA01D"),
    ("3p3", "0201"): ("C85872", "GJM0335C1E3R3BB01D"), ("4p3", "0402"): ("C56585", "0402CG4R3C500NT"),
    ("6p8", "0402"): ("C1576", "0402CG6R8C500NT"), ("27p", "0402"): ("C1557", "0402CG270J500NT"),
    ("220p", "0201"): ("C161418", "GRM0335C1H221JA01D"), ("1n", "0402"): ("C1523", "0402B102K500NT"),
    ("10n", "0402"): ("C15195", "CL05B103KB5NNNC"), ("100n", "0201"): ("C76934", "GRM033R61A104KE15D"),
    ("1u", "0201"): ("C76935", "GRM033R61A105ME44D"), ("1u", "0402"): ("C52923", "CL05A105KA5NQNC"),
    ("10u", "0603"): ("C19702", "CL10A106KP8NNNC"),
}
L_CODES = {
    ("0n8", "0201"): ("C156227", "LQP03TN0N8B02D"), ("10n", "0402"): ("C90642", "LQW15AN10NG00D"),
    ("20n", "0402"): ("C167469", "LQW15AN20NG00D"), ("82n", "0402"): ("C1012787", "LQW15AW82NG80D"),
    ("120n", "0402"): ("C113123", "LQW15ANR12J00D"), ("470n", "0402"): ("C913544", "LQW15CNR47K10D"),
}


def _two(kind, codes, value, size):
    code, mpn = codes[(value, size)]
    p = two_pin(kind, value, size, lcsc=code)
    p.mpn = mpn
    return p


def R(value, size="0402"):
    return _two("R", R_CODES, value, size)


def C(value, size="0201"):
    return _two("C", C_CODES, value, size)


def L(value, size="0402"):
    return _two("L", L_CODES, value, size)


def FB():
    p = two_pin("FB", "120R", "0402", lcsc="C76891")                    # 1.3 A, 90 mohm
    p.mpn = "BLM15PD121SN1D"
    return p


def _part(value, pins, lcsc, cite, desc, prefix="U", **kw):
    return PartType(value, sorted(pins, key=lambda p: int(p.num)), mpn=kw.pop("mpn", value), lcsc=lcsc, cite=cite, desc=desc,
                    prefix=prefix, provisional=kw.pop("provisional", False), footprint=kw.pop("footprint", ""), **kw)


def sfp_plug():
    """The 20 contacts, INF-8074i table 1. The host's names: TD into the module, RD out of it. Contact 9 is ground in an SFP host
    and RS1, driven, in an SFP+ host: so it is an input here and never tied to ground."""
    n = {2: "TX_FAULT", 3: "TX_DISABLE", 4: "SDA", 5: "SCL", 6: "MOD_ABS", 7: "RATE_SEL", 8: "LOS", 9: "RS1",
         12: "RD-", 13: "RD+", 18: "TD+", 19: "TD-"}
    drives = dict(voh=Level(below=0.0), vol=Level(v=0.4))   # what the host drives, from its own 3.3 V, before the module's supplies are up
    pins = [Pin(k, v, OUT, "VCCT", **drives) if v in ("TX_DISABLE", "RATE_SEL", "RS1", "SCL") else Pin(k, v, ANA) for k, v in n.items()]
    pins += [Pin(k, "GND", GND) for k in (1, 10, 11, 14, 17, 20)] + [Pin(15, "VCCR", PAS), Pin(16, "VCCT", PAS)]
    return _part("SFP plug", pins, "", "dl_inf8074/inf8074i.pdf, table 1", "gold fingers on the board's edge", "J")


def sma():
    """Amphenol 132289: a bulkhead jack, so that its nut hands the antenna's pull to the shell. Drawn for a 1.57 mm board: on
    this 1.0 mm one its lower legs stand 0.57 mm off and need shims."""
    return _part("SMA jack", [Pin(1, "SIG", ANA), Pin(2, "GND", GND)], "C3172723", "SMA_132289_C3172723.pdf",
                 "bulkhead end launch, DC to 18 GHz", "J", mpn="132289")


def tp():
    return _part("pad", [Pin(1, "1", PAS)], "", "", "test pad", "TP")


def onet8501p():
    d = dict(vih=Level(v=2.0), vil=Level(v=0.8), abs_v=4.0, above_rail=1e9)
    pins = [Pin(1, "GND", GND), Pin(4, "GND", GND), Pin(17, "GND", GND), Pin(2, "DIN+", ANA), Pin(3, "DIN-", ANA), Pin(5, "COC1", ANA),
            Pin(6, "COC2", ANA), Pin(7, "DIS", IN, "VCC", **d), Pin(8, "LOS", OD, "VCC"), Pin(9, "VCC", PWR), Pin(12, "VCC", PWR),
            Pin(10, "DOUT-", ANA), Pin(11, "DOUT+", ANA), Pin(13, "RATE1", IN, "VCC", **d), Pin(14, "RATE0", IN, "VCC", **d),
            Pin(15, "SCK", IN, "VCC", **d), Pin(16, "SDA", OD, "VCC", abs_v=4.0)]
    return _part("ONET8501P", pins, "C2058621", "ONET8501P: pin table, recommended conditions", "11 GHz limiting amplifier",
                 mpn="ONET8501PRGTR", supplies={"VCC": dict(vmin=2.95, vmax=3.6, absmax=4.0)}, current={"VCC": 48})


def bpf(antenna=False):
    """TDK DEA165538BT: 1 in, 2 ground, 3 out."""
    v, code = ("DEA165538BT-2263A1-H", "C2835388") if antenna else ("DEA165538BT-2236B1-H", "C2651072")
    return _part(v, [Pin(1, "IN", ANA), Pin(2, "GND", GND), Pin(3, "OUT", ANA)], code, v, "5.15 to 5.925 GHz band-pass", "FL")


def sky65404():
    """V_ENABLE: 2.5 to 3.5 V on, 0 to 0.2 V off (table 3). The data sheet puts 100 ohm before it, we 47 (gen/circuit.py, lna)."""
    pins = [Pin(1, "V_ENABLE", IN, "VCC", vih=Level(v=2.5), vil=Level(v=0.2), abs_v=5.0, above_rail=1e9), Pin(2, "GND", GND),
            Pin(3, "RF_IN", ANA), Pin(4, "RF_OUT", ANA), Pin(5, "GND", GND), Pin(6, "VCC", PWR), Pin(7, "GND", GND)]
    return _part("SKY65404-31", pins, "C210262", "SKY65404-31: tables 1 to 4, figure 10", "5 GHz LNA",
                 supplies={"VCC": dict(vmin=2.8, vmax=5.0, absmax=5.5)}, current={"VCC": 11})


def pe43711():
    d = dict(vih=Level(v=1.17), vil=Level(v=0.6), abs_v=3.6, above_rail=1e9)
    pins = [Pin(1, "D0", IN, "VDD", **d), Pin(2, "VDD", PWR), Pin(3, "P/S", IN, "VDD", **d), Pin(5, "RF1", ANA), Pin(14, "RF2", ANA),
            Pin(16, "LE", IN, "VDD", **d), Pin(17, "CLK", IN, "VDD", **d), Pin(18, "SI", IN, "VDD", **d)]
    pins += [Pin(n, k, IN, "VDD", **d) for n, k in ((19, "C16"), (20, "C8"), (21, "C4"), (22, "C2"), (23, "C1"), (24, "C0.5"))]
    pins += [Pin(n, "GND", GND) for n in (4, 6, 7, 8, 9, 10, 11, 12, 13, 15, 25)]
    return _part("PE43711", pins, "C470929", "pe43711.pdf", "31.75 dB step attenuator; starts at 31.75 dB", mpn="PE43711B-Z",
                 supplies={"VDD": dict(vmin=2.3, vmax=5.5, absmax=5.5)}, current={"VDD": 0.2})


def tqp5525():
    """PA_EN is on from 1.8 V, off to 0.45 V, and may not pass VCC1. Current: the PA's own, on, from the budget [est]."""
    pins = [Pin(3, "RF_IN", ANA), Pin(5, "PA_EN", IN, "VCC1", vih=Level(v=1.8), vil=Level(v=0.45), above_rail=0.0), Pin(7, "DET_ALT", NC),
            Pin(9, "VCC3", PWR), Pin(18, "VCC3", PWR), Pin(19, "VCC2", PWR), Pin(20, "VCC1", PWR), Pin(10, "DET", ANA), Pin(13, "RF_OUT", ANA)]
    pins += [Pin(n, "GND", GND) for n in (1, 2, 4, 6, 8, 11, 12, 14, 15, 16, 17, 21)]
    s = dict(vmin=3.15, vmax=5.25, absmax=6.0)
    return _part("TQP5525", pins, "C471153", "TQP5525: page 2, application circuit", "5 GHz power amplifier, 30.5 dB at 3.3 V",
                 supplies={"VCC1": s, "VCC2": s, "VCC3": s})


def bgs12sn6():
    """CTRL low joins RFIN to RF1, high to RF2. CTRL may not pass VDD. The BGS12WN6 (C27749420) has the same pins, pads and truth table, 0.2 dB
    less loss and 8 dB more isolation at 5.8 GHz: fit it where it can be had. JLCPCB had one of it on 2026-12-24, and 31 000 of this."""
    pins = [Pin(1, "RF2", ANA), Pin(2, "GND", GND), Pin(3, "RF1", ANA), Pin(4, "VDD", PWR), Pin(5, "RFIN", ANA),
            Pin(6, "CTRL", IN, "VDD", vih=Level(v=1.35), vil=Level(v=0.43), above_rail=0.0)]
    return _part("BGS12SN6", pins, "C114953", "BGS12SN6_C114953: tables 2 to 7", "SPDT RF switch",
                 supplies={"VDD": dict(vmin=1.8, vmax=3.5, absmax=3.6)}, current={"VDD": 0.18})


def ltc5510():
    pins = [Pin(1, "TEMP", NC), Pin(2, "IN+", ANA), Pin(3, "IN-", ANA), Pin(4, "LGND", GND),
            Pin(5, "EN", IN, "VCC1", vih=Level(v=1.8), vil=Level(v=0.5), above_rail=0.3), Pin(6, "VCC1", PWR), Pin(7, "VCC2", PWR),
            Pin(8, "IADJ", ANA), Pin(10, "OUT-", ANA), Pin(11, "OUT+", ANA), Pin(14, "LO-", ANA), Pin(15, "LO+", ANA)]
    pins += [Pin(n, "GND", GND) for n in (9, 12, 13, 16, 17)]
    s = dict(vmin=3.1, vmax=3.5, absmax=6.0)
    return _part("LTC5510", pins, "C459909", "ltc5510.pdf: pages 2, 12, 17 to 19, 26", "active mixer",
                 supplies={"VCC1": s, "VCC2": s}, current={"VCC1": 90})                     # with 1 k at IADJ, page 22; 64 of it through the two outputs


def balun():
    """TDK HHM1752A2: 50 ohm to 200 ohm balanced, 4900 to 5950 MHz, 1.6 x 0.8 mm. Not recommended for new design."""
    pins = [Pin(1, "UNBAL", ANA), Pin(2, "GND", GND), Pin(3, "BAL1", ANA), Pin(4, "BAL2", ANA), Pin(5, "GND", GND), Pin(6, "NC", NC)]
    return _part("HHM1752A2", pins, "C531385", "HHM1752A2", "5 GHz balun, 50 to 200 ohm", "T")


def trf37d73():
    pins = [Pin(1, "VCC", PWR), Pin(2, "RFIN", ANA), Pin(5, "PWDN", IN, "VCC", vih=Level(v=2.0), vil=Level(v=0.8), above_rail=0.3),
            Pin(7, "RFOUT", ANA)] + [Pin(n, "GND", GND) for n in (3, 4, 6, 8, 9)]
    return _part("TRF37D73", pins, "C2151367", "TRF37D73: sections 5, 6.3, 8.2", "IF amplifier, 22 dB at 400 MHz",
                 supplies={"VCC": dict(vmin=3.0, vmax=3.45, absmax=3.6)}, current={"VCC": 53})


def gate(kind):
    """Inputs take 5.5 V whatever the supply. Levels at 3 V, light load. The NOR is a configurable gate, SOT-363, Y = In2 ? In1 : not In0, with In1 on
    ground (Nexperia 74LVC1G57, tables 3 and 4 and figure 8): its inputs are real Schmitt triggers, 0.50 V of hysteresis at least at 3.0 V (table 12). The
    plain 74LVC1G02 that stood here until 2026-12-24 wants edges faster than 10 ns/V; the ZCU102 pulls TX_DISABLE up through 4.7 k behind a
    transistor, about 240 ns/V (docs/HOSTS_XILINX.md)."""
    i = dict(vih=Level(v=2.0), vil=Level(v=0.8), abs_v=5.5, above_rail=1e9)
    o = dict(voh=Level(below=0.1), vol=Level(v=0.1))
    if kind == "nor":
        pins = [Pin(1, "In1", IN, "VCC", **i), Pin(2, "GND", GND), Pin(3, "A", IN, "VCC", **i), Pin(4, "Y", OUT, "VCC", **o), Pin(5, "VCC", PWR), Pin(6, "B", IN, "VCC", **i)]
        v, code = "74LVC1G57GW", "C548392"
    else:
        pins = [Pin(1, "NC", NC), Pin(2, "A", IN, "VCC", **i), Pin(3, "GND", GND), Pin(4, "Y", OUT, "VCC", **o), Pin(5, "VCC", PWR)]
        v, code = "SN74LVC1G14DCKR", "C35740"
    return _part(v, pins, code, v, {"nor": "NOR gate, Schmitt inputs", "inv": "Schmitt inverter"}[kind],
                 supplies={"VCC": dict(vmin=1.65, vmax=5.5, absmax=6.5)}, current={"VCC": 0.01})


def schottky():
    """KiCad's D_SOD-523: pad 1 is the cathode."""
    return _part("RB521S-30", [Pin(1, "K", PAS), Pin(2, "A", PAS)], "C8523", "JLCPCB's listing: 30 V, 200 mA", "Schottky diode", "D")


def ads7128():
    g = dict(vih=Level(frac=0.7), vil=Level(frac=0.3), above_rail=0.3, voh=Level(frac=0.8), vol=Level(v=0.4), hiz=True)
    pins = [Pin(n, "IO%d" % k, IO, "DVDD", **g) for k, n in enumerate((15, 16, 1, 2, 3, 4, 5, 6))]
    pins += [Pin(7, "AVDD", PWR), Pin(8, "DECAP", ANA), Pin(9, "GND", GND), Pin(10, "DVDD", PWR), Pin(11, "ADDR", NC), Pin(12, "ALERT", NC),
             Pin(13, "SCL", IN, "DVDD", **dict(CMOS_IN, abs_v=5.5, above_rail=1e9)), Pin(14, "SDA", OD, "DVDD", abs_v=5.5, above_rail=1e9), Pin(17, "GND", GND)]
    s = dict(vmin=2.35, vmax=5.5, absmax=5.5)
    return _part("ADS7128", pins, "C2867992", "ads7128.pdf: pin table, table 2", "8 pins, each an ADC input or a GPIO; address 0x10",
                 mpn="ADS7128IRTER", supplies={"AVDD": s, "DVDD": s}, current={"AVDD": 0.1})


def eeprom():
    pins = [Pin(1, "SCL", IN, "VCC", **dict(CMOS_IN, abs_v=6.5, above_rail=1e9)), Pin(2, "GND", GND), Pin(3, "SDA", OD, "VCC", abs_v=6.5, above_rail=1e9), Pin(4, "VCC", PWR), Pin(5, "WP", IN, "VCC", **CMOS_IN)]
    return _part("AT24C02", pins, "C565361", "AT24C02M5: figure 1-1", "the module's identity, address 0x50", mpn="AT24C02M5/TR",
                 supplies={"VCC": dict(vmin=1.8, vmax=5.5, absmax=6.0)}, current={"VCC": 0.1})


def tmp117():
    pins = [Pin(1, "SCL", IN, "V+", **dict(CMOS_IN, abs_v=6.0, above_rail=1e9)), Pin(2, "GND", GND), Pin(3, "ALERT", OD, "V+", abs_v=6.0, above_rail=1e9), Pin(4, "ADD0", IN, "V+", **CMOS_IN),
            Pin(5, "V+", PWR), Pin(6, "SDA", OD, "V+", abs_v=6.0, above_rail=1e9), Pin(7, "GND", GND)]
    return _part("TMP117", pins, "C699536", "TMP117: table 5-1", "thermometer, address 0x48", mpn="TMP117AIDRVR",
                 supplies={"V+": dict(vmin=1.8, vmax=5.5, absmax=6.0)}, current={"V+": 0.2})


def tps22965():
    pins = [Pin(1, "VIN", PWR), Pin(2, "VIN", PWR), Pin(3, "ON", IN, "VBIAS", vih=Level(v=1.2), vil=Level(v=0.5), abs_v=6.0, above_rail=1e9),
            Pin(4, "VBIAS", PWR), Pin(5, "GND", GND), Pin(6, "CT", ANA), Pin(7, "VOUT", PWR), Pin(8, "VOUT", PWR), Pin(9, "GND", GND)]
    return _part("TPS22965", pins, "C122837", "TPS22965: pin table, equation 1", "load switch, 16 mohm, slow start", mpn="TPS22965DSGR",
                 supplies={"VIN": dict(vmin=0.8, vmax=5.7, absmax=6.0), "VBIAS": dict(vmin=2.5, vmax=5.7, absmax=6.0),
                           "VOUT": dict(vmin=0.0, vmax=5.7, absmax=6.0)})


def tps7a2030():
    pins = [Pin(1, "IN", PWR), Pin(2, "GND", GND), Pin(3, "EN", IN, "IN", vih=Level(v=0.9), vil=Level(v=0.3), abs_v=6.5, above_rail=1e9),
            Pin(4, "NC", NC), Pin(5, "OUT", PWR)]
    return _part("TPS7A2030", pins, "C963429", "TPS7A2030: pin table", "3.0 V low-noise regulator, 300 mA", mpn="TPS7A2030PDBVR",
                 supplies={"IN": dict(vmin=1.6, vmax=6.0, absmax=6.5), "OUT": dict(vmin=0.0, vmax=5.5, absmax=6.5)})
