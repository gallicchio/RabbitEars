#!/usr/bin/env python3
"""sfp_line.py - runs on the ZCU102 itself, as root, with or without a bitstream: what an optical module in a cage sees on TX_DISABLE.

    python3 sfp_line.py CHANNEL SECONDS        CHANNEL of the multiplexer 0x75: 7 6 5 4 for SFP0 1 2 3

Prints the state and every change of it with its time, and the module's own reading of its supply. It touches I2C only, never the FPGA, whose registers hang the
board when nothing is loaded. The module refreshes these bits up to 100 ms late [SFF-8472, table for byte 110], so a shorter glitch can pass unseen: that needs a probe on contact 3.
Plain file reads, because this board's Python has neither mmap nor ctypes."""
import fcntl
import glob
import os
import sys
import time

I2C_SLAVE = 0x0703


def bus(channel):
    for p in glob.glob("/sys/bus/i2c/devices/*-0075/channel-%d" % channel):
        n = os.path.basename(os.path.realpath(p))
        if n.startswith("i2c-"):
            return "/dev/" + n
    raise SystemExit("no multiplexer at 0x75 with a channel %d" % channel)


def read(fd, addr, reg, n):
    fcntl.ioctl(fd, I2C_SLAVE, addr)
    os.write(fd, bytes([reg]))
    return os.read(fd, n)


def main():
    channel, seconds = int(sys.argv[1]), float(sys.argv[2])
    dev = bus(channel)
    fd = os.open(dev, os.O_RDWR)
    try:
        i = read(fd, 0x50, 0, 96)
    except OSError as e:
        raise SystemExit("channel %d (%s): no module answers (%s)" % (channel, dev, e))
    t = lambda a, b: i[a:b].decode("ascii", "replace").strip()                               # noqa: E731
    print("channel %d (%s): %s %s, serial %s" % (channel, dev, t(20, 36), t(40, 56), t(68, 84)))
    if not i[92] & 0x40:
        raise SystemExit("this module has no diagnostics: a cable, or an old module. Another one is needed")
    if not i[93] & 0x40:
        print("the module does not claim to report TX_DISABLE (byte 93, bit 6): do not trust the line below unless it follows the pin once")
    v = read(fd, 0x51, 98, 2)
    print("supply by the module: %.3f V (3 %% at best)" % ((v[0] << 8 | v[1]) * 1e-4))
    t0, last, n, odd = time.time(), None, 0, 0
    while time.time() - t0 < seconds:
        try:
            v = read(fd, 0x51, 98, 13)                                  # in one go with the supply: when another program reads the same module between our two transfers,
            if not 30000 < (v[0] << 8 | v[1]) < 36000:                  # its byte arrives here, and looked like a pin that fell (2026-12-25). Then the supply is nonsense too
                odd += 1
                continue
            s = v[12] >> 7
        except OSError as e:
            s = "no answer (%s)" % e
        n += 1
        if s != last:
            print("%8.3f s  TX_DISABLE %s" % (time.time() - t0, {1: "HIGH, the module is silent", 0: "LOW, the module may send"}.get(s, s)), flush=True)
            last = s
    print("%8.3f s  end, %d readings, %d more thrown away because another program was reading the module" % (time.time() - t0, n, odd))


main()
