#!/usr/bin/env python3
"""shorten.py OUT FILE... - copies of the transceiver core's files with the long waits of its reset logic cut short, for simulation only (run.sh).

SPEEDUP=TRUE   the model's own short cut through the reset. UG482 page 54: on the GTP the DRP sequence of the wizard does not simulate rightly with it, so the default is FALSE.
OSCAL=00000    the wizard's value: the GTP's receiver waits without a limit for its offset calibration, which takes the model longer than we care to wait. Default 00001: the shortest limit.
"""
import os
import re
import sys

out, files = sys.argv[1], sys.argv[2:]
RULES = [
    (r"(WAIT_TIME_ADAPT +=).*;", r"\1 200;"),                                       # GTP: 15 ms for an equalizer that we hold
    (r"(EXAMPLE_SIMULATION +=) +0,", r"\1 1,"),
    (r'(EXAMPLE_SIM_GTRESET_SPEEDUP +\()"FALSE"', r'\1"%s"' % os.environ.get("SPEEDUP", "FALSE")),
    (r"(RXOSCALRESET_TIMEOUT +\()5'b00000", r"\g<1>5'b%s" % (os.environ.get("OSCAL") or "00001")),
    (r"(P_CDR_TIMEOUT_FREERUN_CYC +=)[^;,\n]*", r"\1 26'd2000"),                      # GTH: 7 ms for a clock recovery that we hold
]
os.makedirs(out, exist_ok=True)
for f in files:
    s = open(f, errors="replace").read()
    for a, b in RULES:
        s = re.sub(a, b, s)
    open(os.path.join(out, os.path.basename(f)), "w").write(s)
