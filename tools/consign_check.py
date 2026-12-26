#!/usr/bin/env python3
"""Which parts must be bought elsewhere and sent to JLCPCB for the next order? For ~/pcbs/CONSIGNMENT.md: run this before anything on that list is bought.

    python3 tools/consign_check.py [modules]        without a number: PLANNED below, or what 4 would need if nothing is planned
    python3 tools/consign_check.py --lab            what Jason buys for the lab and solders himself (~/pcbs/BUY_FOR_LAB.md). Asks nobody. Exit 3: still to buy, 0: nothing

Reads the design itself (gen/circuit.py), asks JLCPCB for the stock now (half a minute at most), changes nothing in the design. Exit code 0: buy nothing; 1: something must be sent
in; 2: no answer. A part counts as short when JLCPCB can sell fewer than the modules and its spares take. Parts soldered on by hand are not JLCPCB's business and are left out.
**It cannot see what Jason has bought, sent or decided:** whoever learns of a new order writes it into PLANNED, and what was sent into SENT.
"""
import collections
import os
import re
import sys
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "tools"), os.path.join(ROOT, "gen")]
import circuit                                                          # noqa: E402
import jlc_api as J                                                     # noqa: E402

PLANNED = 0                                                             # modules that Jason wants beyond the orders in mfg/jlcpcb_order. 2026-12-24: none
ORDERED = 4                                                             # modules with parts on them that were ordered: 2026-12-24, two panels of two
LAB_BOUGHT = {}                                                         # maker's number: pieces that Jason has bought for the lab
SENT = {}                                                               # code: pieces of ours at JLCPCB, or on the way there
OTHER = {"C35740": "C354450"}                                           # the same chip under another code: SN74LVC1G14DCKR, on the small reel ...DCKT
HAND = {"J2"}                                                           # as in mfg/make_release.py
SPARES = 2                                                              # for a part that is sent in: one for JLCPCB's losses, one for the bench


def can_sell(p):
    """The shelf's count may be promised to others already; the free number is lower then, even negative."""
    return max(0, min(int(p[k]) for k in ("stockCount", "canPresaleNumber") if p.get(k) is not None))


def lab():
    need = collections.Counter()
    for ref, p in circuit.build().parts.items():
        if ref in HAND:
            need[p.type.mpn] += ORDERED
    todo = {m: k + SPARES for m, k in need.items() if LAB_BOUGHT.get(m, 0) < k}
    for m, k in todo.items():
        print("STILL TO BUY  %s: %d for %d modules, with %d spare" % (m, k, ORDERED, SPARES))
    if not todo:
        print("NOTHING TO BUY: the jacks are bought")
    print("The shell's parts and the measuring gear are not in the circuit: mech/ORDER.md, docs/BRINGUP.md sections 5 and 6")
    return 3 if todo else 0


def main():
    if "--lab" in sys.argv[1:]:
        return lab()
    asked = len(sys.argv) > 1
    n = int(sys.argv[1]) if asked else PLANNED or 4
    need = collections.defaultdict(list)
    for ref, p in circuit.build().parts.items():
        if p.type.lcsc and ref not in HAND:
            need[p.type.lcsc].append((ref, p.type.mpn))
    codes = list(need) + [c for c in OTHER.values() if c not in need]
    with ThreadPoolExecutor(4) as pool:
        got = dict(zip(codes, pool.map(lambda c: J.by_code(c, refresh=True), codes)))
    short, swap, lost = [], [], []
    for code, refs in need.items():
        p, when = got[code]
        k, where = n * len(refs), ", ".join(r for r, _ in refs)
        if not p:
            lost.append(code)
        elif can_sell(p) < J.order_qty(p, k) and SENT.get(code, 0) < k:
            o = got[OTHER[code]][0] if code in OTHER else None
            if o and can_sell(o) >= J.order_qty(o, k):
                swap.append("ORDER %s INSTEAD of %s (%s, %s): the same chip, and JLCPCB can sell %d of it, of ours %d" % (OTHER[code], code, refs[0][1], where, can_sell(o), can_sell(p)))
            else:
                short.append("SEND IN  %-9s %s, %s: %d a module, %d for %d modules, send %d; JLCPCB can sell %d (asked %s)" % (
                    code, refs[0][1] or p.get("componentModelEn"), where, len(refs), k, n, k + SPARES, can_sell(p), when[:16]))
    print("RabbitEars, %d modules, %d different parts:" % (n, len(need)))
    print("\n".join(short + swap) or "JLCPCB has enough of every part: nothing to send in")
    if lost:
        print("NO ANSWER from JLCPCB for " + ", ".join(lost))
    past = os.path.join(ROOT, "mfg", "jlcpcb_order")
    print("Placed orders, which need nothing more: " + ", ".join(sorted(d for d in os.listdir(past) if re.match(r"\d{4}-\d\d-\d\d", d))))
    if not asked and not PLANNED:
        print("NOT NEEDED NOW: no further order is planned (PLANNED = 0 in this script). The lines above say what %d more modules would take." % n)
        return 2 if lost else 0
    return 2 if lost else 1 if short else 0


if __name__ == "__main__":
    sys.exit(main())
