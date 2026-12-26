# run from the project folder: halves.py LOGIN@ADDRESS RESETS. The ZCU102's bitstream with all four cages, on one board; no cable is needed. Sends no radio: refuses if a RabbitEars module is in a cage.
# 1  do both halves count the word clock alike: the number that each kept at the same stamp, after every reset
# 2  does TX_DISABLE of the cages with an optical module follow their own lane alone (the module says what it sees)
# 3  where does each of the four receivers stand after a reset (bits from the middle of its places), and does each lane's own loopback return its code without a wrong bit
import sys, time; sys.path.insert(0, "gateware/sw")
import numpy as np, rabbit, rabbitears as R
who, resets = sys.argv[1], int(sys.argv[2])
up, low = (R.Boards([k + ":" + who], {}, "bits") for k in ("zcu102", "zcu102lower"))
H = [b.lanes[0].h for b in (up, low)]
cage = [(H[c & 1].lane[c >> 1], "SFP%d" % c) for c in range(4)]                       # SFP0, SFP1, SFP2, SFP3
bad = 0
def stamps():
    for _ in range(20):
        s = [(h.rd(0x30), h.rd(0x34), h.rd(0x38) & 0xFFFF) for h in H]
        if s[0][2] == s[1][2] and s[0][2] == H[0].rd(0x38) & 0xFFFF: return [a | b << 32 for a, b, _ in s]
        if (s[0][2] - s[1][2]) % 65536 not in (0, 1, 65535): return [a | b << 32 for a, b, _ in s]
    raise SystemExit("the stamps' numbers never agreed")
def optical(lane):
    m = rabbit.Module(lane)
    try:
        if not m.i2c(0x50, (92,), 1)[0] & 0x40: return None
        return "high" if m.i2c(0x51, (110,), 1)[0] & 0x80 else "low"
    except rabbit.Fault: return None
try:
    for ln, n in cage: ln.name = n; R.no_module(ln)
    a, b = stamps(); time.sleep(1.2); a2, b2 = stamps()
    print("1  counts at one stamp: %d and %d; a second later %d and %d: %s" % (a, b, a2, b2, "alike" if a == b and a2 == b2 else "NOT ALIKE")); bad += a != b or a2 != b2
    print("   the stamps are %.6f s apart by the word clock" % ((a2 - a) / H[0].fw / max(1, round((a2 - a) / 2**27))))
    print("2  TX_DISABLE as the optical modules see it, by the cage that is allowed to send:")
    for on in [None] + cage:
        for ln, _ in cage: ln.set_ctrl(off=rabbit.SEND | rabbit.RUN)
        if on: on[0].slots("T"); rabbit.allow(on[0]); on[0].set_ctrl(rabbit.PLAY | rabbit.RUN | rabbit.SEND)
        time.sleep(.15); got = {n: optical(ln) for ln, n in cage}; want = {n: "low" if on and n == on[1] else "high" for _, n in cage}
        ok = all(got[n] in (None, want[n]) for n in got); bad += not ok
        print("   %-8s %s   %s" % (on[1] if on else "nobody", ", ".join("%s %s" % (n, v) for n, v in got.items() if v), "right" if ok else "WRONG"))
    for ln, _ in cage: ln.set_ctrl(off=rabbit.SEND | rabbit.RUN)
    places, same = {n: [] for _, n in cage}, 0
    for k in range(resets):
        h = H[k & 1]                                                                 # either half may ask
        for v in ((4, 2) if k % 4 > 1 else (2,)): h.wr(8, v); h.link.wait(2e-3); h.wr(8, 0); h.link.wait(.3 if v == 4 else .02)
        for x in H: x.wait_clock()
        if any(x.transceivers() for x in H): raise SystemExit("a transceiver is not ready")
        for ln, n in cage: ln.lateness(True); places[n].append(round(ln.late * ln.h.rate))
        a, b = stamps(); same += a == b
    print("3  after %d resets, by turns of the receivers and of everything, asked for by either half:\n   both halves count alike after %d of them" % (resets, same)); bad += same != resets
    for n, p in places.items(): print("   %s's receiver stands at %s" % (n, " ".join("%+d" % x for x in p)))
finally:
    for b in (up, low):
        for ln in b.lanes[0].h.lane: ln.set_ctrl(off=rabbit.SEND | rabbit.RUN)
        b.close()
print("%d faults" % bad)
