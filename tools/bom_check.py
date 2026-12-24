#!/usr/bin/env python3
"""mfg/bom.csv against JLCPCB's shelf: is there enough of every part, and what do the parts come to?

    python3 tools/bom_check.py [boards]        default 5
"""
import csv
import os
import sys
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import jlc_api as J                                                     # noqa: E402

boards = int(sys.argv[1]) if len(sys.argv) > 1 else 5
rows = list(csv.DictReader(open(os.path.join(os.path.dirname(HERE), "mfg", "bom.csv"))))
with ThreadPoolExecutor(6) as pool:
    parts = list(pool.map(lambda r: J.by_code(r["LCSC"])[0], rows))
total, extended, out = 0.0, 0, []
for r, p in zip(rows, parts):
    need = int(r["Quantity"]) * boards
    if not p:
        out.append("NOT FOUND  %s %s" % (r["LCSC"], r["Comment"]))
        continue
    stock = p.get("stockCount", 0)
    each = J.unit_price(p, max(need, 1))
    total += each * J.order_qty(p, need)
    extended += J.library_type(p) == "Extended"
    if stock < 2 * need:
        out.append("%s  %-22s %-10s need %d, stock %d" % ("SHORT" if stock < need else "low  ", r["Comment"], r["LCSC"], need, stock))
    if each * int(r["Quantity"]) > 2:
        out.append("       %-22s x%s is %.2f a board" % (r["Comment"], r["Quantity"], each * int(r["Quantity"])))
print("\n".join(out))
print("%d order lines, %d of them extended; parts for %d boards: $%.2f, $%.2f a board" % (len(rows), extended, boards, total, total / boards))
