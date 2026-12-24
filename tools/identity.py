#!/usr/bin/env python3
"""The 128 bytes of the module's identity EEPROM (U504, I2C address 0x50), by INF-8074i table 3.1.

    python3 tools/identity.py <serial, e.g. A001> [YYMMDD]      writes build/identity_<serial>.bin and prints it
    python3 tools/identity.py --check <file>                    checks one that was read back

To write it: ground TP501 (write protect), send the bytes one at a time with 5 ms after each (AT24C02's longest write cycle [ds]), let TP501 go, read back, --check.

- The vendor name is what a host looks for: it must arm nothing in a module without it (docs/HOST_REQUIREMENTS.md).
- The transceiver codes (3 to 10) are all zero. The agreement wants at least one; none of its codes is a radio, and a switch that finds none refuses the module, as it should.
- Byte 64 declares power level III, 2 W (bits 1 and 5, as Linux's include/linux/sfp.h names them): about 550 mA sending [est]. INF-8074i has no such bits.
- Byte 94 (which SFF-8472 it follows) stays 0, because a host that finds it set goes on to write the module's second address, 0x51, which is not there.
  Linux (drivers/net/phy/sfp.c, read 2026-12-24) then ignores the power bits and allows 1 W. That is enough for the module unarmed, about 0.95 W [est];
  only our own gateware arms it, and it must know what its cage can give (docs/HOST_REQUIREMENTS.md, H6).
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VENDOR, PART, REV = "RabbitEars radio", "RABBITEARS", "A"


def text(s, n):
    b = s.encode("ascii")
    if len(b) > n:
        raise SystemExit("%r is longer than %d" % (s, n))
    return b.ljust(n)


def image(serial, date):
    b = bytearray(128)
    b[0], b[1], b[2] = 0x03, 0x04, 0x00                                 # an SFP; a serial identity; a connector (SMA) that the table does not have
    b[11], b[12] = 0x03, 50                                             # NRZ, 5.0 Gb/s: the pattern's rate
    b[20:36], b[40:56], b[56:60] = text(VENDOR, 16), text(PART, 16), text(REV, 4)
    b[64], b[65] = 0x22, 0x1A                                           # power level III; TX_DISABLE stops the sender, TX_FAULT and LOS as in the agreement's table 1
    b[68:84], b[84:92] = text(serial, 16), text(date, 8)
    b[63], b[95] = sum(b[0:63]) & 255, sum(b[64:95]) & 255
    return bytes(b)


def faults(b):
    out = []
    if len(b) < 128:
        return ["%d bytes" % len(b)]
    out += ["the base check code is %02x, not %02x" % (b[63], sum(b[0:63]) & 255)] if b[63] != sum(b[0:63]) & 255 else []
    out += ["the extended check code is %02x, not %02x" % (b[95], sum(b[64:95]) & 255)] if b[95] != sum(b[64:95]) & 255 else []
    out += ["the vendor is %r" % b[20:36]] if b[20:36] != text(VENDOR, 16) else []
    return out


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    if sys.argv[1] == "--check":
        f = faults(open(sys.argv[2], "rb").read())
        print("\n".join(f) or "ok")
        sys.exit(1 if f else 0)
    d = sys.argv[2] if len(sys.argv) > 2 else __import__("datetime").date.today().strftime("%y%m%d")
    b = image(sys.argv[1], d)
    assert not faults(b) and faults(b[:30] + b"x" + b[31:]) and faults(b[:70] + b"x" + b[71:])       # and the check can fail
    p = os.path.join(ROOT, "build", "identity_%s.bin" % sys.argv[1])
    open(p, "wb").write(b)
    for i in range(0, 128, 16):
        print("%02x: %s  %s" % (i, b[i:i + 16].hex(" "), "".join(chr(c) if 32 <= c < 127 else "." for c in b[i:i + 16])))
    print(os.path.relpath(p, ROOT))
