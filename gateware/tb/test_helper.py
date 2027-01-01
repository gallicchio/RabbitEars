"""test_helper.py - does the program on the board (sw/board/rabbit_io.c) leave in order, whatever becomes of the one who reads its answers? Runs the real program on a file in place of the registers.

    python3 gateware/tb/test_helper.py [SOURCE]        about 20 s. SOURCE: another rabbit_io.c, to see that the test finds its faults
"""
import fcntl
import multiprocessing
import os
import signal
import struct
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "sw"))
import rabbit                                                          # noqa: E402

SOURCE = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "sw", "board", "rabbit_io.c"))
CTRL = (0x100, 0x200)
bad = []


def check(what, ok, more=""):
    print("  %-4s %s%s" % ("ok" if ok else "BAD", what, " (%s)" % more if more else ""), flush=True)
    if not ok:
        bad.append(what)


def peek(off):
    with open("mem.bin", "rb") as f:
        f.seek(off)
        return struct.unpack("<I", f.read(4))[0]


def poke(off, v):
    with open("mem.bin", "r+b") as f:
        f.seek(off)
        f.write(struct.pack("<I", v))


def fresh():
    with open("mem.bin", "wb") as f:
        f.write(bytes(0x10000))
    poke(0, 0x52425445)
    poke(0x8000, 0x52425445)


def run(base="0", sending=True, **kw):
    """Starts the program, checks its greeting, and lets both lanes want to send as a host would."""
    p = subprocess.Popen(["../rabbit_io", base, "gpio"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, **kw)
    if sending:
        assert p.stdout.readline().startswith(b"rabbit_io "), p.stderr.read()
        p.stdin.write(b"a 500\nw 100 4\nw 200 4\n")
        p.stdin.flush()
        for _ in range(3):
            assert p.stdout.readline() == b"ok\n"
        assert peek(int(base, 16) + 0x100) & 4 and peek(int(base, 16) + 0x200) & 4
    return p


def quiet(base=0):
    return not any(peek(base + c) & 4 for c in CTRL)


def ends(p, within):
    """Seconds until it has ended, or None. What it answers is not read."""
    t = time.time()
    try:
        p.wait(within)
        return time.time() - t
    except subprocess.TimeoutExpired:
        return None


def over(p):
    if p.poll() is None:
        p.kill()
        p.wait()
    for f in (p.stdin, p.stdout, p.stderr):
        try:
            f.close()
        except BrokenPipeError:
            pass


def clog(p):
    """Asks for 2 MB, and reads none of it. Returns when the pipe is full."""
    p.stdin.write(b"R 0 200000\n")
    p.stdin.flush()
    time.sleep(.5)


def case_ends():
    p = run()
    p.stdin.close()
    t = ends(p, 2)
    check("the input ends: it leaves, both lanes off", t is not None and quiet(), t is not None and "%.2f s" % t)
    over(p)
    for s in (signal.SIGTERM, signal.SIGHUP, signal.SIGINT):
        p = run()
        p.send_signal(s)
        t = ends(p, 2)
        check("%s while it waits: it leaves, both lanes off" % s.name, t is not None and quiet())
        over(p)


def case_stuck_signal():
    p = run()
    clog(p)
    p.send_signal(signal.SIGTERM)
    t = ends(p, 2)
    check("SIGTERM while nobody reads a long answer: it leaves, both lanes off", t is not None and quiet())
    over(p)


def case_stuck():
    p = run()
    clog(p)
    t = ends(p, 14)
    check("nobody reads a long answer, and no signal comes: it leaves by itself, both lanes off", t is not None and quiet(), t is not None and "after %.0f s" % t)
    over(p)


def case_reader_gone():
    p = run()
    clog(p)
    p.stdout.close()
    t = ends(p, 2)
    check("the reader goes in the middle of a long answer: it leaves, both lanes off", t is not None and quiet())
    p.stdout = open(os.devnull)
    over(p)


def case_slow():
    p = run()                                                          # slow is not gone: 2 MB in small bites with pauses, then short answers again
    p.stdin.write(b"R 0 200000\nr 0 2\nw 104 7\nr 104\n")
    p.stdin.flush()
    got, want = b"", b" ".join([b"52425445"] * 200000) + b"\n52425445 0\nok\n7\n"
    while len(got) < len(want):
        b = os.read(p.stdout.fileno(), 30000)
        if not b:
            break
        got += b
        time.sleep(.01)
    check("a slow reader gets a long answer whole, and the short ones behind it", got == want, "%d bytes" % len(got))
    p.stdin.close()
    ends(p, 2)
    over(p)


def case_two():
    a = run()
    b = run(sending=False)
    time.sleep(1)
    check("a second copy on the same registers waits, and the first one's lanes stay as they are", b.poll() is None and not quiet())
    c = run("8000")
    check("a copy on the other pair of cages starts all the same", c.poll() is None and not quiet(0x8000))
    a.stdin.close()
    ends(a, 2)
    fcntl.fcntl(b.stdout.fileno(), fcntl.F_SETFL, os.O_NONBLOCK)
    time.sleep(1)
    hello = b.stdout.read() or b""
    check("the second copy starts when the first has gone", hello.startswith(b"rabbit_io ") and quiet())
    for q in (a, b, c):
        over(q)


def case_two_stay():
    a = run()
    b = run(sending=False)
    for _ in range(36):                                                # keeps the first one in use
        time.sleep(.5)
        if b.poll() is not None:
            break
    err = b.stderr.read() if b.poll() is not None else b""
    check("or it gives up and says whose process is there", str(a.pid).encode() in err and not quiet(), err.decode().strip())
    over(a)
    over(b)


def case_ctrl_c():
    # Ctrl-C goes to every process of the terminal's group. The PC's program must still be able to put things back, so its link must outlive it
    me = signal.signal(signal.SIGINT, lambda *_: None)
    link = rabbit.SshLink(["../rabbit_io", "0", "gpio"])
    link.cmd("w 100 4")
    link.p.send_signal(signal.SIGINT)
    time.sleep(.3)
    try:
        link.cmd("w 104 55")
        said = peek(0x104) == 0x55
    except (rabbit.Fault, OSError):
        said = False
    check("Ctrl-C leaves the link alive for the program's own orderly end", said and not quiet())
    try:
        link.send(["R 0 200000"])                                      # an answer that the interrupted program never fetched
        link.close()
        done = quiet()
    except (subprocess.TimeoutExpired, OSError):
        done = False
    check("close() ends the helper although an answer was left unread", done)
    over_link = link.p
    if over_link.poll() is None:
        over_link.kill()
    signal.signal(signal.SIGINT, me)


def one(case, d):
    os.mkdir(os.path.join(d, case.__name__))                           # its own registers
    os.chdir(os.path.join(d, case.__name__))
    fresh()
    case()
    sys.stdout.flush()
    os._exit(bool(bad))


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as d:
        subprocess.run(["gcc", "-O2", "-Wall", "-Wextra", "-DSOURCE=\"%s\"" % SOURCE, "-o", os.path.join(d, "rabbit_io"), os.path.join(HERE, "helper_double.c"), "-lm"], check=True)
        cases = [multiprocessing.get_context("fork").Process(target=one, args=(c, d)) for n, c in list(globals().items()) if n.startswith("case_")]
        for c in cases:
            c.start()
        for c in cases:
            c.join(60)
        wrong = sum(c.exitcode != 0 for c in cases)
    print("test_helper: %s" % ("%d of %d cases BAD" % (wrong, len(cases)) if wrong else "ok, %d cases" % len(cases)))
    sys.exit(bool(wrong))
