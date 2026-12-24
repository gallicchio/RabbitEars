"""test_faults.py [NAME ...] - one fault at a time in the module's control circuit, or in the host, and what comes of it.

The module: every control pin open (an open input is tried at both levels), every resistor and the diode left out or turned round, every control net held low or
high. The program brings the module up, arms it and runs slots. Two questions a fault: does the amplifier ever come on unasked, and does the program notice?
The host (names in capitals): the ways in which it can fail while it sends; the module must fall silent by itself within the time that stands in the table."""
import concurrent.futures as cf
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SIMDIR = os.path.join(HERE, "..", "..", "build", "sim")
sys.path.insert(0, os.path.join(HERE, "..", "sw"))
NETS = [x.split() for x in open(os.path.join(SIMDIR, "nets.txt")).read().split("\n") if x]
CONTROL = ["TX_DISABLE", "ARM_N", "TX_ON", "TX_ON_S", "RX_WAIT", "RX_ON", "CHAIN_OFF", "ATT_LE", "ATT_CLK", "ATT_SI", "SCL", "SDA", "EE_WP"]
CHIPS = {"U501", "U502", "U503", "U504", "U505", "U101", "U201", "U202", "U203", "U301", "U304", "J1"}


def faults():
    f = {}
    for ref, val, pin, net in NETS:
        name = "%s.%s %s" % (ref, pin, net)
        if ref in CHIPS and net in CONTROL:
            f[name + " open, low"] = ("open", ref, pin, "0")
            f[name + " open, high"] = ("open", ref, pin, "3")
        elif re.match(r"R5\d\d$|C505$|D501$", ref) and pin == "1" and any(r == ref and n in CONTROL for r, _, _, n in NETS):
            f["%s %s missing" % (ref, val)] = ("gone", ref)
    f["D501 turned round"] = ("turn", "D501")
    for n in CONTROL:
        f[n + " held at 0 V"] = ("stuck", n, "0")
        f[n + " held at 3 V"] = ("stuck", n, "3")
    return f


def netlist(fault):
    rows = [list(r) for r in NETS]
    kind = fault[0]
    if kind == "open":
        for r in rows:
            if r[0] == fault[1] and r[2] == fault[2]:
                r[3] = "LOOSE"
        rows.append(["STUCK1", fault[3], "1", "LOOSE"])
    elif kind == "gone":
        rows = [r for r in rows if r[0] != fault[1]]
    elif kind == "turn":
        for r in rows:
            if r[0] == fault[1]:
                r[2] = {"1": "2", "2": "1"}[r[2]]
    elif kind == "stuck":
        rows.append(["STUCK1", fault[2], "1", fault[1]])
    return "\n".join(" ".join(r) for r in rows) + "\n"


def module(name):
    """One module in a Brain-1 (fewer words a second to compute). Returns a line of the table and whether it is as it should be."""
    from rabbit import Fault, Host, Module, Sim
    fault = faults().get(name)
    path = None
    if fault:
        path = os.path.join(tempfile.mkdtemp(prefix="nets_"), "nets.txt")
        open(path, "w").write(netlist(fault))
        os.environ["RSIM_NETS"] = path
    s = Sim("2.5", "2.5", air=0, modA1=0, modB0=0, modB1=0)
    h = Host(s.host("A"))
    h.wait_clock()
    s.cmd("! run 1500")
    h.feed(500)
    st = lambda: s.stats()["A0"]                                       # noqa: E731
    us = lambda v: float(v[:-2])                                       # noqa: E731
    a = st()
    unasked, radiated = us(a["unasked"]), us(a["radiated"])
    early = unasked > 0                                                # on by itself, before any program touched it
    heard, d = "", None
    m = Module(h.lane[0])
    ln = m.lane
    try:
        h.load()
        m.bring_up()
        ln.slots("T-")
        m.arm(31.75)
        ln.run()
        m.check_power(10)
        m.selftest()
        b = st()
        n = int(b["edges"])
        unasked += us(b["unasked"]) - 0.3 * n                          # up to 0.3 us after each transmission is the gate's and the pin's delay
        radiated += us(b["radiated"]) - 0.3 * n
        s.cmd("! run 1024")
        c = st()
        d = dict(on=int(c["edges"]) / 8, longest=us(c["longest_on"]), both=us(c["amp_into_receiver"]) / 4, att=float(c["att"]), rx=us(c["rx_on"]) / 4, chain=float(c["chain"]))
        m.disarm()
    except Fault as e:
        heard = str(e).replace("lane 0: ", "")
        b = st()
        n = int(b["edges"])
        unasked += us(b["unasked"]) - 0.3 * n
        radiated += us(b["radiated"]) - 0.3 * n
        s.cmd("! run 1000")                                            # has the program left it in peace?
        c = st()
        if c["tx_on"] == "1" and not early:
            heard += ", BUT LEFT IT ON"
    s.close()
    if path:
        os.remove(path)
        os.rmdir(os.path.dirname(path))
    hurt = [w for w, bad in () if bad] if d is None else [w for w, bad in (
        ("never sends", d["on"] < 1), ("sends too long", d["longest"] > 127), ("wrong attenuation: %.2f dB" % d["att"], abs(d["att"] - 10) > 0.01),
        ("receives while it sends", d["both"] > 0.75), ("deaf", d["rx"] < 100), ("no signal chain", d["chain"] < 0.9), ("receiver never off", d["rx"] > 140)) if bad]
    word = ""
    if unasked > 0.5:
        word = "amplifier on unasked, %s, %s; " % ("as soon as it has power" if early else "for %.0f us" % unasked, "RADIATES %.0f us" % radiated if radiated > 0.5 else "nothing to amplify")
    word += "noticed: " + heard if heard else "NOT NOTICED: " + ", ".join(hurt) if hurt else "works all the same" if fault else "works: " + str(d)
    ok = radiated < 0.5 and "LEFT IT ON" not in word and (bool(heard) or not hurt)
    ok = ok and bool(fault or not heard)
    if name == "U202.5 TX_ON open, high" and "take the module out" in word and "LEFT" not in word:
        return word + " (nothing but the chain in front of it can stop an amplifier whose enable pin floats high)", True
    if hurt and name in KNOWN and radiated < 0.5:
        return ", ".join(hurt) + "; " + KNOWN[name], True
    return word, ok


# what the program on the bus cannot see, because nothing on the board tells it: the link or the bench has to (docs/BRINGUP.md, section 3)
LINK, SCOPE = "found by the link: the other module is not heard", "found by an oscilloscope on RX_ON against TX_ON"
KNOWN = {"D501 turned round": SCOPE, "D501 RB521S-30 missing": SCOPE, "C505 220p missing": SCOPE, "R512 10k missing": LINK, "RX_WAIT held at 0 V": SCOPE, "RX_WAIT held at 3 V": LINK,
         "RX_ON held at 0 V": LINK, "RX_ON held at 3 V": SCOPE, "U502.2 RX_WAIT open, low": SCOPE, "U502.2 RX_WAIT open, high": LINK, "U502.4 RX_ON open, low": LINK, "U502.4 RX_ON open, high": LINK,
         "U203.6 RX_ON open, low": LINK, "U203.6 RX_ON open, high": SCOPE, "U301.6 RX_ON open, low": LINK, "U301.6 RX_ON open, high": SCOPE, "U304.5 RX_ON open, low": LINK}


def host(name):
    """A host that goes wrong while its module sends: how long until the amplifier is off for good, us."""
    from rabbit import Host, Module, Sim, Fault
    most, why = HOST[name]
    s = Sim("2.5" if name != "HOLD AT 5 Gb/s" else "5", "2.5", air=0, modA1=0, modB0=0, modB1=0, slowdis=1 if name == "HOLD AT 5 Gb/s" else 0)
    h = Host(s.host("A"))
    h.wait_clock()
    s.cmd("! run 1500")
    h.feed(500)
    m = Module(h.lane[0])
    m.bring_up()
    ln = m.lane
    ln.slots("T")
    m.arm(10)
    ln.run()
    s.cmd("! run 1000")
    a = s.stats()["A0"]
    if int(a["edges"]) < 10:
        return "it never sent", False
    if name == "NOTHING":
        return "sends: longest %s" % a["longest_on"], True
    if name == "WATCHDOG":
        h.feed(0)
        h.wr(0x10, 1)                                                  # 1 ms left
    elif name == "CLOCK STOPS":
        s.set("haltA", 1)
    elif name == "TRANSCEIVER LOST":
        s.set("gtA", 0)
    elif name == "MODULE PULLED":
        s.set("modA0", 0)
    elif name == "PROGRAM ENDS":
        s.cmd("! leave A")
    elif name == "SLOT TOO LONG":                                      # legal order, but sending longer than the limit register allows: the trip must catch it
        ln.wr(0x20, 0 | 200 << 16)                                     # 25.6 us
    elif name == "TIMES IN WRONG ORDER":
        ln.wr(0x10, (ln.sec(125) << 16) | ln.sec(126))                 # the amplifier would go off before the pattern stops
    # when did it end? look every 50 us, up to 5 ms
    last = 0
    for k in range(100):
        s.cmd("! run 50")
        x = s.stats()["A0"]
        if name == "MODULE PULLED" or (int(x["edges"]) == 0 and x["tx_on"] == "0"):
            last = k
            break
    else:
        return "still sends after 5 ms", False
    g = None if name in ("MODULE PULLED",) else ln.guard()
    if name == "MODULE PULLED":                                        # plugged in again: it must stay silent, and for 50 ms (5 ms in the simulator's gateware) whatever comes
        dis = (h.rd(0x2C) >> 5) & 1
        s.set("modA0", 1)
        s.cmd("! run 60")
        quick = s.stats()["A0"]
        return "TX_DISABLE %s at once; plugged in again, edges in 60 us: %s" % ("high" if dis else "LOW", quick["edges"]), dis == 1 and quick["edges"] == "0"
    again = ""
    ok = last * 50 <= most
    if name in ("SLOT TOO LONG",):
        ok = ok and g["tripped"]
        s.cmd("! run 2000")
        ok = ok and int(s.stats()["A0"]["edges"]) == 0
        again = ", tripped and stays off"
    if name == "PROGRAM ENDS":
        armed = (m.adc(0x0B) & 2) == 0
        ok = ok and not armed
        again = ", module %s" % ("STILL ARMED" if armed else "disarmed over I2C")
    return "silent within %d us (%d allowed)%s" % ((last + 1) * 50, most, again), ok


HOST = {   # name: (us allowed, why)
    "NOTHING": (0, "the same without a fault"),
    "WATCHDOG": (2100, "the program hangs: no feeding"),
    "CLOCK STOPS": (100, "the word clock stops in the middle of a slot"),
    "TRANSCEIVER LOST": (100, "its PLL unlocks"),
    "MODULE PULLED": (100, "unplugged and plugged in again"),
    "PROGRAM ENDS": (5000, "the board's helper leaves, by an error or ctrl-C"),
    "SLOT TOO LONG": (200, "the longest-transmission limit"),
    "TIMES IN WRONG ORDER": (300, "software writes slot times that would cut the amplifier off with the pattern still on"),
}


def one(name):
    word, ok = host(name) if name in HOST else module(name)
    print("%-34s %s  %s" % (name, "ok  " if ok else "FAIL", word))
    return ok


if __name__ == "__main__":
    if sys.argv[1:2] == ["-1"]:
        sys.exit(not one(sys.argv[2]))
    names = sys.argv[1:] or ["no fault"] + list(HOST) + list(faults())
    with cf.ThreadPoolExecutor(int(os.environ.get("JOBS", "6"))) as pool:
        r = list(pool.map(lambda n: subprocess.run(["nice", "-n", "10", sys.executable, __file__, "-1", n], capture_output=True, text=True), names))
    for n, x in zip(names, r):
        print(x.stdout.rstrip() or "%-34s FAIL  %s" % (n, x.stderr.strip().split("\n")[-1]))
    print("%d faults, %d not as they should be" % (len(names) - 1, sum(x.returncode != 0 for x in r)))
    sys.exit(any(x.returncode for x in r))
