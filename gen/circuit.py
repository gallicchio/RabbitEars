#!/usr/bin/env python3
"""RabbitEars rev A: the circuit, block by block, on the typed model of gen/model.py, and its checks.

    python3 gen/circuit.py          checks it in five states; writes build/model.json, build/RabbitEars.net, mfg/bom.csv

Blocks and references: 1xx the common chain (host's pattern to the 75 ohm tap), 2xx the transmit arm and the antenna,
3xx the receive arm to the mixer, 4xx the IF and the return to the host, 5xx control, 9xx supplies.

How it is kept silent: the power amplifier's enable is TX_ON = NOT(TX_DISABLE or ARM_N). TX_DISABLE rests high on R501,
ARM_N rests high on R502 until software makes that expander pin a low output. The first limiter's output rests off on
R503 as well (CHAIN_OFF), and the attenuator wakes at 31.75 dB.
"""
import collections
import csv
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import board_info as BI                                                 # noqa: E402
import footprints                                                       # noqa: E402
import lib                                                              # noqa: E402
import model                                                            # noqa: E402
from lib import C, FB, L, R                                             # noqa: E402

BLOCK = C("3p3")                # series-resonant near 5 GHz in 0201: the DC block of every 5.8 GHz line


def supplies(c):
    """H6: 3.20 V or more at the contacts. The load switch starts the module slowly: 10 nF gives 3.9 ms a volt by the data sheet's
    formula and 4.8 by its table for 3.3 V, both at 5 V bias where this has 3.3, so its 31 uF draw 8 mA at most, and the mixer's supply rises slower than the 1 ms its data sheet asks. The timing chain and the RF switches
    run from a quiet 3.0 V, so that little of the amplifier's 400 mA steps reaches them (some 80 dB less at 1 kHz, 70 at 10 kHz [ds]); so do the attenuator and the I2C parts,
    which draw 3 mA together, and the ADC measures against it."""
    c.block = "supplies"
    c.rail("VHOST", 3.3, lo=3.20, hi=3.45, source="the host, both contacts joined (H6); 3.45 is the IF amplifier's limit")
    c.regulator("U901", "VOUT", "3V3", 3.3, 0.05, "VHOST", kind="switch", dropout=0.015, imax=1000)
    c.regulator("U902", "OUT", "3V0", 3.0, 0.015, "3V3", dropout=0.10, imax=300)
    c.filtered("3V3_RX", "3V3", 0.02)
    c.filtered("3V3_LIM", "3V3", 0.01)
    c.add("U901", lib.tps22965(), VIN="VHOST", ON="VHOST", VBIAS="VHOST", GND="GND", CT="SS", VOUT="3V3")
    c.two("C901", C("1u"), "VHOST", "GND")
    c.two("C902", C("10n", "0402"), "SS", "GND")
    c.two("C903", C("10u", "0603"), "3V3", "GND")
    c.add("U902", lib.tps7a2030(), IN="3V3", GND="GND", EN="3V3", OUT="3V0")
    c.two("C904", C("1u"), "3V3", "GND")
    c.two("C905", C("1u"), "3V0", "GND")
    c.two("FB901", FB(), "3V3", "3V3_RX")
    c.two("C906", C("1u"), "3V3_RX", "GND")
    c.two("FB902", FB(), "3V3", "3V3_LIM")


def host(c):
    c.block = "host"
    c.add("J1", lib.sfp_plug(), GND="GND", VCCT="VHOST", VCCR="VHOST", TX_FAULT="TX_FAULT", TX_DISABLE="TX_DISABLE", SDA="SDA", SCL="SCL",
          MOD_ABS="GND", RATE_SEL="RATE_SEL", RS1="RS1", LOS="LOS", **{"TD+": "TD_P", "TD-": "TD_N", "RD+": "RD_P", "RD-": "RD_N"})


def limiter(c, ref, n, vcc, inp, inn, outp, outn, dis, rate1, rate0, bus):
    """RATE 1,0: 11 GHz. RATE 0,0: 2.2 GHz. Only the first is on the bus: both have the one address. The other's clock is held
    high, so nothing can write to it, and its SDA is left on the 100 k to VCC inside the chip (data sheet, "2-wire interface")."""
    u = dict(SCK="SCL", SDA="SDA") if bus else dict(SCK=vcc, SDA=None)
    c.add(ref, lib.onet8501p(), GND="GND", VCC=vcc, DIS=dis, RATE1=rate1, RATE0=rate0, LOS="LOS" if not bus else None,
          COC1="COC%s1" % n, COC2="COC%s2" % n, **{"DIN+": inp, "DIN-": inn, "DOUT+": outp, "DOUT-": outn}, **u)
    c.two("C%s1" % n, C("1n", "0402"), "COC%s1" % n, "COC%s2" % n)
    c.two("C%s2" % n, C("100n"), vcc, "GND")
    c.two("C%s3" % n, C("100n"), vcc, "GND")


def lna(c, ref, n, i, o, en):
    """Skyworks' figure 10 has 0.5 pF at the input's own pad; with our pads and lines 0.3 pF comes closest to it (sim/field/chain.py). 0.1 uF at VCC. The 0.6 nH is left out: a millimetre of line. In the
    enable 47 ohm, not its 100: two of them at 3 mA hang on one gate, and the pin asks 2.5 V. The sheet never says whether the RF pins
    carry DC, nor TDK's whether the filters pass it, so a block stands at every one of them."""
    c.add(ref, lib.sky65404(), V_ENABLE="EN%s" % n, GND="GND", RF_IN=i, RF_OUT=o, VCC="3V0")
    c.two("C%s1" % n, C("0p3"), i, "GND")
    c.two("C%s2" % n, C("100n"), "3V0", "GND")
    c.two("R%s1" % n, R("47R"), en, "EN%s" % n)


def common_chain(c):
    """The host's pattern, its edges remade, its 5.8 GHz part kept and amplified. In a transmit slot it is the signal; in a
    receive slot it is the mixer's local oscillator."""
    c.block = "common chain"
    c.two("C101", C("100n"), "TD_P", "TD_PA")
    c.two("C102", C("100n"), "TD_N", "TD_NA")
    limiter(c, "U101", "11", "3V0", "TD_PA", "TD_NA", "PAT_P", "PAT_N", "CHAIN_OFF", "3V0", "GND", bus=True)
    c.two("C103", BLOCK, "PAT_P", "PAT_1")
    c.two("C104", BLOCK, "PAT_N", "PAT_NT")
    c.two("R104", R("49R9"), "PAT_NT", "GND")
    c.add("FL101", lib.bpf(), IN="PAT_1", GND="GND", OUT="CH_1")
    c.two("C106", BLOCK, "CH_1", "CH_1A")
    lna(c, "U102", "12", "CH_1A", "CH_2", "3V0")
    c.two("C107", BLOCK, "CH_2", "CH_2A")
    c.add("FL102", lib.bpf(), IN="CH_2A", GND="GND", OUT="CH_3")
    c.two("C108", BLOCK, "CH_3", "CH_3A")
    lna(c, "U103", "13", "CH_3A", "CH_4", "3V0")
    c.two("C105", BLOCK, "CH_4", "CARRIER")
    c.two("R105", R("75R", "0201"), "CARRIER", "TX_1")


def transmit(c):
    """RX_ON high joins the antenna to the receiver (RF2 of both switches): the throws are chosen so that no lines cross.
    Attenuator, power amplifier (Qorvo's circuit, at 3.3 V: R7 is 0 ohm and is left out), switch, filter, jack. L201 bleeds
    static from the antenna; 10 nH is near its own resonance at 5.8 GHz, so the line hardly sees it."""
    c.block = "transmit"
    c.add("U201", lib.pe43711(), GND="GND", VDD="3V0", RF1="TX_1", RF2="TX_2", LE="ATT_LE", CLK="ATT_CLK", SI="ATT_SI",
          **{"P/S": "3V0", "D0": "GND", "C16": "GND", "C8": "GND", "C4": "GND", "C2": "GND", "C1": "GND", "C0.5": "GND"})
    c.two("C201", C("100n"), "3V0", "GND")
    c.two("C202", BLOCK, "TX_2", "PA_IN")
    c.add("U202", lib.tqp5525(), GND="GND", RF_IN="PA_IN", PA_EN="TX_ON", VCC1="3V3", VCC2="3V3", VCC3="3V3", DET="PA_DET", RF_OUT="PA_OUT")
    c.two("C203", C("100n"), "3V3", "GND")                               # VCC1
    c.two("C204", C("100n"), "3V3", "GND")                               # VCC2
    for k, side in ((5, "18"), (7, "9")):                                # VCC3, each side: 10 uF, and 220 pF in 2 ohm
        c.two("C20%d" % k, C("10u", "0603"), "3V3", "GND")
        c.two("C20%d" % (k + 1), C("220p"), "3V3", "DQ" + side)
        c.two("R20%d" % (k + 1), R("2R"), "DQ" + side, "GND")
    c.two("C209", C("220p"), "PA_DET", "GND")
    c.two("R209", R("27k"), "PA_DET", "GND")
    c.two("C210", BLOCK, "PA_OUT", "PA_SW")
    c.add("U203", lib.bgs12sn6(), GND="GND", VDD="3V0", RFIN="ANT_1", RF1="PA_SW", RF2="RX_1", CTRL="RX_ON")
    c.two("C211", C("100n"), "3V0", "GND")
    c.add("FL201", lib.bpf(antenna=True), IN="ANT_1", GND="GND", OUT="ANT")
    c.two("L201", L("10n"), "ANT", "GND")
    c.add("J2", lib.sma(), SIG="ANT", GND="GND")


def receive(c):
    """A second switch, two amplifiers with a filter between, the balun and the mixer. The mixer's input is 41 + j22 ohm at
    5.8 GHz (its sheet's impedance table, between 5 and 6 GHz). On paper 0.8 nH in each leg and 0.3 pF across bring the balun's 200 ohm
    to it; the 4.4 mm of copper as laid does that by itself, and with those parts on top 5.5 dB would be lost (sim/field/chain.py). So
    links, and no capacitor. LO- is grounded for RF, as in the sheet's 6 GHz circuit."""
    c.block = "receive"
    c.add("U301", lib.bgs12sn6(), GND="GND", VDD="3V0", RFIN="RX_1", RF1="RX_LOAD", RF2="RX_2", CTRL="RX_ON")
    c.two("C301", C("100n"), "3V0", "GND")
    c.two("R301", R("49R9"), "RX_LOAD", "GND")
    c.two("C302", BLOCK, "RX_2", "RX_3")
    lna(c, "U302", "32", "RX_3", "RX_4", "RX_ON")
    c.two("C310", BLOCK, "RX_4", "RX_4A")
    c.add("FL301", lib.bpf(), IN="RX_4A", GND="GND", OUT="RX_5")
    c.two("C311", BLOCK, "RX_5", "RX_5A")
    lna(c, "U303", "33", "RX_5A", "RX_6", "RX_ON")
    c.two("C303", BLOCK, "RX_6", "RX_7")
    c.add("T301", lib.balun(), UNBAL="RX_7", GND="GND", BAL1="MB_N", BAL2="MB_P")          # turned over so that the pair does not cross
    c.two("C304", C("0p3"), "MB_P", "MB_N", dnp=True)                   # its pads stay, for trying values on the bench
    c.two("R303", R("0R", "0201"), "MB_P", "MM_P")
    c.two("R304", R("0R", "0201"), "MB_N", "MM_N")
    c.two("C305", BLOCK, "MM_P", "MIX_P")
    c.two("C306", BLOCK, "MM_N", "MIX_N")
    c.two("C307", BLOCK, "CARRIER", "LO_P")
    c.two("C308", BLOCK, "LO_N", "GND")
    c.add("U304", lib.ltc5510(), LGND="GND", GND="GND", EN="RX_ON", VCC1="3V3_RX", VCC2="3V3_RX", IADJ="IADJ",
          **{"IN+": "MIX_P", "IN-": "MIX_N", "LO+": "LO_P", "LO-": "LO_N", "OUT+": "IF_P", "OUT-": "IF_N"})
    c.two("R302", R("1k"), "IADJ", "GND")                               # 3.3 V, 90 mA (page 22)
    c.two("C309", C("10n", "0402"), "3V3_RX", "GND")


def intermediate(c):
    """187.5 MHz. The mixer's 244 ohm balanced output meets 50 ohm in a lattice of 82 nH and 6.8 pF, whose inductors carry the
    mixer's 32 mA a side; a three-section band-pass about 212.5 MHz, designed 120 MHz wide, some 130 with the parts
    fitted (sim/networks.py); 22 dB; a 3 dB pad; the second limiter, at 2.2 GHz."""
    c.block = "IF"
    c.two("L401", L("470n"), "3V3_RX", "IF_P")                           # OUT+'s supply
    c.two("L402", L("82n"), "IF_P", "IF_1")
    c.two("C401", C("6p8", "0402"), "IF_1", "GND")
    c.two("L403", L("82n"), "3V3_RX", "IF_N")                            # OUT-'s supply, and the lattice's shunt arm
    c.two("C402", C("6p8", "0402"), "IF_N", "IF_1")
    c.two("C403", C("1n", "0402"), "IF_1", "IF_2")
    c.two("L404", L("20n"), "IF_2", "GND")
    c.two("C404", C("27p", "0402"), "IF_2", "GND")
    c.two("L405", L("120n"), "IF_2", "IF_3")
    c.two("C405", C("4p3", "0402"), "IF_3", "IF_4")
    c.two("L406", L("20n"), "IF_4", "GND")
    c.two("C406", C("27p", "0402"), "IF_4", "GND")
    c.two("C407", C("1n", "0402"), "IF_4", "IF_5")
    c.add("U401", lib.trf37d73(), GND="GND", VCC="3V3_RX", RFIN="IF_5", RFOUT="IF_6", PWDN="TX_ON")
    c.two("C408", C("100n"), "3V3_RX", "GND")
    c.two("L407", L("470n"), "3V3_RX", "IF_6")
    c.two("C409", C("1n", "0402"), "IF_6", "IF_7")
    c.two("R401", R("300R"), "IF_7", "GND")
    c.two("R402", R("18R"), "IF_7", "IF_8")
    c.two("R403", R("300R"), "IF_8", "GND")
    c.two("C410", C("1n", "0402"), "IF_8", "LIM_P")
    c.two("C411", C("1n", "0402"), "LIM_N", "LIM_T")
    c.two("R404", R("49R9"), "LIM_T", "GND")
    limiter(c, "U402", "42", "3V3_LIM", "LIM_P", "LIM_N", "RDL_P", "RDL_N", "GND", "GND", "GND", bus=False)
    c.two("C412", C("100n"), "RDL_P", "RD_P")
    c.two("C413", C("100n"), "RDL_N", "RD_N")


def control(c):
    c.block = "control"
    c.two("R501", R("4k7"), "3V0", "TX_DISABLE")                       # wins against the 150 uA pull-down of an ECP5 not yet configured
    c.two("R502", R("10k"), "3V0", "ARM_N")
    c.two("R503", R("10k"), "3V0", "CHAIN_OFF")
    c.two("R504", R("10k"), "TX_ON", "GND")
    c.two("R505", R("10k"), "ATT_LE", "GND")
    c.two("R506", R("10k"), "ATT_CLK", "GND")
    c.two("R507", R("10k"), "ATT_SI", "GND")
    c.two("R508", R("100k"), "RATE_SEL", "GND")                          # INF-8074i table 1, note 4: more than 30 k
    c.two("R511", R("100k"), "RS1", "GND")
    c.add("U501", lib.gate("nor"), A="TX_DISABLE", B="ARM_N", In1="GND", Y="TX_ON", VCC="3V0", GND="GND")     # Schmitt inputs: a host may drive TX_DISABLE slowly
    # RX_ON falls with TX_ON's rise (through D501) but rises 1.5 to 3 us after its fall: the power amplifier takes up to 0.8 us to fall
    # silent (TQP5525, page 2), and the switches move in 0.5 us (BGS12SN6, table 6)
    c.add("D501", lib.schottky(), K="RX_WAIT", A="TX_ON")
    c.two("R512", R("10k"), "TX_ON", "RX_WAIT")
    c.two("C505", C("220p"), "RX_WAIT", "GND")
    c.add("U502", lib.gate("inv"), A="RX_WAIT", Y="RX_ON", VCC="3V0", GND="GND")
    c.two("C501", C("100n"), "3V0", "GND")
    # IO6 stays open, an analog input at power-up: an earlier draft read RATE_SEL there, but a host at 3.45 V would lift it above its 3.0 V supply + 0.3
    c.add("U503", lib.ads7128(), AVDD="3V0", DVDD="3V0", GND="GND", DECAP="DECAP", SCL="SCL", SDA="SDA", IO0="PA_DET", IO1="ARM_N",
          IO2="CHAIN_OFF", IO3="ATT_LE", IO4="ATT_CLK", IO5="ATT_SI", IO6=None, IO7="TX_ON_S")
    c.two("R509", R("10k"), "TX_ON", "TX_ON_S")                          # software can read what the interlock decided, not drive it
    c.two("C502", C("1u"), "3V0", "GND")
    c.two("C503", C("1u"), "DECAP", "GND")
    c.add("U504", lib.eeprom(), SCL="SCL", SDA="SDA", VCC="3V0", GND="GND", WP="EE_WP")
    c.two("R510", R("10k"), "3V0", "EE_WP")
    c.add("TP501", lib.tp(), **{"1": "EE_WP"})                           # ground it to write the identity
    c.add("U505", lib.tmp117(), SCL="SCL", SDA="SDA", GND="GND", ADD0="GND", ALERT="TX_FAULT", **{"V+": "3V0"})
    c.two("C504", C("100n"), "3V0", "GND")
    c.must_rest_low("TX_ON", "the power amplifier's enable")
    for n in ("ATT_LE", "ATT_CLK"):
        c.must_rest_low(n, "the attenuator must keep its 31.75 dB")


STATES = [dict(name="running"), dict(name="just plugged in", configured=False),
          dict(name="host unpowered", off=("VHOST",)), dict(name="regulator off", off=("3V0",), configured=False),
          dict(name="plugged in, U901 still rising", off=("3V3",), configured=False)]
# what the part types do not carry: the PA in a transmit slot, from sim/chain_budget.py [est]
EXTRA = {"3V3": [("U202, transmitting [est]", 420)]}


def build():
    c = model.Circuit(BI.NAME)
    for blk in (supplies, host, common_chain, transmit, receive, intermediate, control):
        blk(c)
    c.pair("TD", "TD_P", "TD_N")
    c.pair("RD", "RD_P", "RD_N")
    for i in c.parts.values():
        i.type.footprint = "%s:%s" % (BI.NAME, footprints.name_of(i))
    return c


# each coil's resistance at 20 C by its LCSC number (JLCPCB's records, 2026-12-24): another coil stops the run until its own is written here
DCR = {"C913544": 0.66, "C1012787": 0.87}
# what a chip draws through a coil: (coil, A, chip, pin, least volts there [ds])
FED = [("L401", 0.032, "U304", "OUT+", 3.1), ("L403", 0.032, "U304", "OUT-", 3.1), ("L407", 0.065, "U401", "RFOUT", 3.0)]


def collectors(c):
    """The outputs that are fed through a coil are supply pins too, and the rule check of model.py does not see them: at the lowest supply, each coil
    at 70 C and 10 mV for the copper on the way (sim/supply_path.py --rails: 5 of it behind the ferrites), do they keep their least voltage?"""
    out = []
    for coil, amp, chip, pin, least in FED:
        i, l = c.parts[chip], c.parts[coil]
        ohm = DCR.get(l.type.lcsc)
        if ohm is None:
            out.append("%s is %s, whose resistance is not in DCR" % (coil, l.type.lcsc))
            continue
        net = i.net[i.type.by_name[pin][0].num]
        rail = next(n for n in l.net.values() if n != net)
        assert net in l.net.values() and not l.dnp, coil
        v = c.rail_range(rail, STATES[0])[0] - 0.010 - amp * ohm * 1.2
        print("%s %s, through %s: %.3f V at least, needs %.2f" % (chip, pin, coil, v, least))
        if v < least:
            out.append("%s %s has %.3f V, needs %.2f" % (chip, pin, v, least))
    return out


def interlock(c):
    """The truth table, from the netlist and not from the comments: TX_ON for each pair of inputs, and who listens."""
    nor, inv = c.parts["U501"], c.parts["U502"]
    n = lambda i, pin: i.net[i.type.by_name[pin][0].num]
    assert (n(nor, "A"), n(nor, "B"), n(nor, "Y")) == ("TX_DISABLE", "ARM_N", "TX_ON") and "1G57" in nor.type.value and n(nor, "In1") == "GND"
    d, r = c.parts["D501"], c.parts["R512"]
    assert (n(inv, "A"), n(inv, "Y")) == ("RX_WAIT", "RX_ON") and "1G14" in inv.type.value
    assert (n(d, "A"), n(d, "K")) == ("TX_ON", "RX_WAIT") and set(r.net.values()) == {"TX_ON", "RX_WAIT"}
    for ref, value, a, b in (
        ("R501", "4k7", "3V0", "TX_DISABLE"), ("R502", "10k", "3V0", "ARM_N"), ("R503", "10k", "3V0", "CHAIN_OFF"),
        ("R504", "10k", "TX_ON", "GND"), ("R505", "10k", "ATT_LE", "GND"), ("R506", "10k", "ATT_CLK", "GND"),
        ("R507", "10k", "ATT_SI", "GND"), ("R512", "10k", "TX_ON", "RX_WAIT"), ("C505", "220p", "RX_WAIT", "GND"),
        ("R321", "47R", "RX_ON", "EN32"), ("R331", "47R", "RX_ON", "EN33"),
        ("L401", "470n", "3V3_RX", "IF_P"), ("L403", "82n", "3V3_RX", "IF_N"),
    ):
        part = c.parts[ref]
        assert not part.dnp and part.value == value and set(part.net.values()) == {a, b}, ref
    # Check physical pin numbers independently of the library's function names.
    for ref, pins in {
        "D501": {"1": "RX_WAIT", "2": "TX_ON"},
        "J1": {"3": "TX_DISABLE", "12": "RD_N", "13": "RD_P", "18": "TD_P", "19": "TD_N"},
        "U101": {"7": "CHAIN_OFF"},
        "U202": {"5": "TX_ON", "8": "GND", "9": "3V3", "18": "3V3", "19": "3V3", "20": "3V3", "21": "GND"},
        "U203": {"1": "RX_1", "3": "PA_SW", "5": "ANT_1", "6": "RX_ON"},
        "U301": {"1": "RX_2", "3": "RX_LOAD", "5": "RX_1", "6": "RX_ON"},
        "U304": {"5": "RX_ON", "10": "IF_N", "11": "IF_P", "16": "GND", "17": "GND"},
        "U501": {"1": "GND", "2": "GND", "3": "TX_DISABLE", "4": "TX_ON", "5": "3V0", "6": "ARM_N"},
        "U502": {"2": "RX_WAIT", "4": "RX_ON"},
        "U503": {"16": "ARM_N", "1": "CHAIN_OFF"},
    }.items():
        part = c.parts[ref]
        assert not part.dnp and pins.items() <= part.net.items(), ref
    want = {"U202": ("PA_EN", "TX_ON"), "U203": ("CTRL", "RX_ON"), "U301": ("CTRL", "RX_ON"), "U401": ("PWDN", "TX_ON"), "U304": ("EN", "RX_ON")}
    for ref, (pin, net) in want.items():
        assert n(c.parts[ref], pin) == net, ref
    drivers = [(r, k) for r, k in c.nets["TX_ON"] if c.pin(r, k).kind in (model.OUT, model.IO)]
    assert drivers == [("U501", "4")], drivers
    return "TX_DISABLE, ARM_N -> transmit: " + ", ".join("%d%d %s" % (a, b, "ON" if not (a or b) else "off") for a in (0, 1) for b in (0, 1))


def bom(c, path):
    rows = collections.OrderedDict()
    for i in c.parts.values():
        if i.type.prefix == "TP" or not i.type.lcsc or i.dnp:
            continue
        rows.setdefault((i.type.lcsc, i.type.mpn or i.value, i.value, i.type.footprint), []).append(i.ref)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC", "MPN", "Quantity"])
        for (code, mpn, val, fp), refs in rows.items():
            w.writerow([val, ",".join(refs), fp, code, mpn, len(refs)])
    return rows


def main():
    c = build()
    found = c.check(STATES)
    tree = c.tree(EXTRA)
    for f in found + [x for x in c.findings if x not in found]:
        print("%-8s %-20s %s" % f)
    for k, v in tree.items():
        print("  %-6s %4.0f mA of its own, %4.0f in all" % (k, v["own"], v["total"]))
    print("interlock: " + interlock(c))
    fed = collectors(c)
    print("\n".join("FAULT: " + f for f in fed) or "every output fed through a coil keeps its supply")
    os.makedirs(os.path.join(ROOT, "build"), exist_ok=True)
    c.dump(os.path.join(ROOT, "build", "model.json"))
    c.netlist_kicad(os.path.join(ROOT, "build", BI.NAME + ".net"))
    rows = bom(c, os.path.join(ROOT, "mfg", "bom.csv"))
    err = sum(f[0] == "error" for f in c.findings)
    print("%d parts, %d nets, %d order lines, %d errors, %d other findings" % (len(c.parts), len(c.nets), len(rows), err, len(c.findings) - err))
    return 1 if err or fed else 0


if __name__ == "__main__":
    sys.exit(main())
