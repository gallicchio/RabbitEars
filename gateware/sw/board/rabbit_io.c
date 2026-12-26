/* rabbit_io.c - the small program that runs on the host board (Brain-1 or ZCU102, both Linux on Arm). It takes commands, one a line, on its standard
 * input, does register and I2C accesses, and answers with one line each. Everything clever is in sw/rabbit.py on the PC, which starts this over ssh.
 *
 *   r OFF [N]              read N registers from OFF on, 4 bytes apart         (numbers without a mark are hexadecimal, counts decimal)
 *   R OFF N                read the same register N times
 *   w OFF VAL              write
 *   W OFF VAL VAL ...      write the same register again and again
 *   i LANE ADDR N [B ...]  I2C: write the bytes B, then read N bytes; "nak" if nobody answers
 *   m OFF VAL              write between two readings of the word count: answers with both, high half and low half each
 *   p LANE N PHI AT DRIFT  put the lane's copy of the code in its place: at word count AT it should have stood at word (AT + PHI) mod N of the code, and it moves
 *                          by DRIFT words a word against this clock. Done here because a millisecond on the network is 5 words at 20 ppm; PHI, AT, DRIFT decimal.
 *                          The word count begins again at 0 after the last whole code below 2^40 (re_core.v), and any of the moments here may lie behind that
 *   d LANE MAX             up to MAX records of 12 words from the lane's buffer
 *   s US                   wait
 *   a MS                   keep the watchdog fed with MS milliseconds from now on; 0 stops that. It also stops when no command came for 3 seconds
 *   x LANE 0|1             on the way out, raise ARM_N in this lane's module (or not)
 *
 * When the input ends, or on a signal, it withdraws the permission to send in both lanes and disarms the modules it was told of.
 * The gateware's guard stops the sender by itself if this program dies without doing so.
 *
 *   rabbit_io BASE gpio             I2C on the gateware's pins (Brain-1)
 *   rabbit_io BASE mux ADDR CH CH   I2C through a kernel-driven multiplexer at ADDR, its channel for lane 0 and lane 1 (ZCU102: 80000000 mux 75 7 5 for the
 *                                   upper two cages, 80008000 mux 75 6 4 for the lower two; both may run at once)
 * The same file is compiled into the simulator (gateware/sim/rsim.cpp), which supplies the four functions of the platform.
 */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define SIDE_OUT 0x28
#define SIDE_IN 0x2C
#define WATCHDOG 0x10
#define COUNT 0x14
#define LANE(n) (0x100u + 0x100u * (unsigned)(n))
#define L_CTRL 0x00
#define L_POS 0x30
#define L_LEVEL 0x38
#define L_DATA 0x3C
#define ADC_ADDR 0x10

/* the platform */
uint32_t rd(uint32_t off);
void wr(uint32_t off, uint32_t val);
void wait_us(unsigned us);
int i2c_dev(int lane, int addr, const uint8_t *w, int nw, uint8_t *r, int nr); /* -2: use the gateware's pins */

struct io_state { unsigned feed_ms; uint32_t side; int disarm[2]; };

/* ---- I2C on the gateware's pins: open drain, the pull-ups are the host's. Half a bit is 5 us: 100 kHz at most */
#ifdef SIMULATED
#define HALF 1
#else
#define HALF 5
#endif
static void pins(struct io_state *s, int lane, int scl, int sda) {
    uint32_t v = s->side & ~(3u << (8 * lane));
    v |= (uint32_t)((scl ? 0 : 1) | (sda ? 0 : 2)) << (8 * lane);
    s->side = v;
    wr(SIDE_OUT, v);
}
static int sda_in(int lane) { return (rd(SIDE_IN) >> (8 * lane + 1)) & 1; }
static int scl_up(struct io_state *s, int lane, int sda) { /* lets the clock go and waits for it: a chip may hold it */
    int k;
    pins(s, lane, 1, sda);
    for (k = 0; k < 200; k++) {
        wait_us(HALF);
        if ((rd(SIDE_IN) >> (8 * lane)) & 1) return 0;
    }
    return -1;
}
static int bit_out(struct io_state *s, int lane, int b) {
    pins(s, lane, 0, b);
    wait_us(HALF);
    if (scl_up(s, lane, b)) return -1;
    pins(s, lane, 0, b);
    return 0;
}
static int bit_in(struct io_state *s, int lane) {
    int b;
    pins(s, lane, 0, 1);
    wait_us(HALF);
    if (scl_up(s, lane, 1)) return -1;
    b = sda_in(lane);
    pins(s, lane, 0, 1);
    return b;
}
static int start(struct io_state *s, int lane) { /* also a repeated start */
    pins(s, lane, 0, 1);
    wait_us(HALF);
    if (scl_up(s, lane, 1)) return -1;
    if (!sda_in(lane)) return -1;
    pins(s, lane, 1, 0);
    wait_us(HALF);
    pins(s, lane, 0, 0);
    return 0;
}
static void stop(struct io_state *s, int lane) {
    pins(s, lane, 0, 0);
    wait_us(HALF);
    scl_up(s, lane, 0);
    pins(s, lane, 1, 1);
    wait_us(HALF);
}
static int byte_out(struct io_state *s, int lane, int v) { /* 0 if acknowledged */
    int k;
    for (k = 7; k >= 0; k--)
        if (bit_out(s, lane, (v >> k) & 1)) return -1;
    return bit_in(s, lane);
}
static int i2c_pins(struct io_state *s, int lane, int addr, const uint8_t *w, int nw, uint8_t *r, int nr) {
    int k, j, bad = 0;
    if (!sda_in(lane)) { /* a chip was left in the middle of a byte: clock it out */
        for (k = 0; k < 9; k++) bit_in(s, lane);
        stop(s, lane);
    }
    if (nw || !nr) {
        bad = start(s, lane) || byte_out(s, lane, addr << 1);
        for (k = 0; k < nw && !bad; k++) bad = byte_out(s, lane, w[k]);
    }
    if (!bad && nr) {
        bad = start(s, lane) || byte_out(s, lane, (addr << 1) | 1);
        for (k = 0; k < nr && !bad; k++) {
            int v = 0;
            for (j = 0; j < 8; j++) v = (v << 1) | (bit_in(s, lane) & 1);
            bit_out(s, lane, k == nr - 1);
            r[k] = (uint8_t)v;
        }
    }
    stop(s, lane);
    return bad ? -1 : 0;
}
static int i2c(struct io_state *s, int lane, int addr, const uint8_t *w, int nw, uint8_t *r, int nr) {
    int e = i2c_dev(lane, addr, w, nw, r, nr);
    return e == -2 ? i2c_pins(s, lane, addr, w, nw, r, nr) : e;
}

/* ---- leaving: TX_DISABLE high first, then ARM_N high (set bit 1 of the ADC chip's output register) */
void io_leave(struct io_state *s) {
    static const uint8_t up[3] = {0x18, 0x0B, 0x02};
    int n;
    s->feed_ms = 0;
    for (n = 0; n < 2; n++) wr(LANE(n) + L_CTRL, rd(LANE(n) + L_CTRL) & ~4u);
    for (n = 0; n < 2; n++)
        if (s->disarm[n]) { i2c(s, n, ADC_ADDR, up, 3, 0, 0); s->disarm[n] = 0; }
}
void io_feed(struct io_state *s) { if (s->feed_ms) wr(WATCHDOG, s->feed_ms); }

/* ---- one command */
void io_line(struct io_state *s, char *line, FILE *out) {
    char *save = 0, *op = strtok_r(line, " \r\n", &save), *t;
    unsigned long v[4] = {0, 0, 0, 0};
    unsigned n = 0, k;
    io_feed(s);
    if (!op) { fprintf(out, "ok\n"); return; }
#define NEXT (t = strtok_r(0, " \r\n", &save))
#define HEX (NEXT ? strtoul(t, 0, 16) : 0)
#define DEC(d) (NEXT ? strtoul(t, 0, 10) : (d))
    switch (op[0]) {
    case 'r': case 'R':
        v[0] = HEX; v[1] = DEC(1);
        for (k = 0; k < v[1]; k++) fprintf(out, k ? " %x" : "%x", rd((uint32_t)(v[0] + (op[0] == 'r' ? 4 * k : 0))));
        fprintf(out, "\n");
        return;
    case 'w':
        v[0] = HEX; v[1] = HEX;
        wr((uint32_t)v[0], (uint32_t)v[1]);
        break;
    case 'm': {
        uint32_t c[4];
        v[0] = HEX; v[1] = HEX;
        c[1] = rd(COUNT); c[0] = rd(COUNT + 4);
        wr((uint32_t)v[0], (uint32_t)v[1]);
        (void)rd((uint32_t)v[0]); /* the write has arrived when this returns */
        c[3] = rd(COUNT); c[2] = rd(COUNT + 4);
        fprintf(out, "%x %x %x %x\n", c[0], c[1], c[2], c[3]);
        return;
    }
    case 'W':
        v[0] = HEX;
        while (NEXT) wr((uint32_t)v[0], (uint32_t)strtoul(t, 0, 16));
        break;
    case 'i': {
        uint8_t b[64], q[256];
        v[0] = DEC(0); v[1] = HEX; v[2] = DEC(0);
        while (n < sizeof b && NEXT) b[n++] = (uint8_t)strtoul(t, 0, 16);
        if (v[0] > 1 || v[2] > sizeof q) { fprintf(out, "bad\n"); return; }
        if (i2c(s, (int)v[0], (int)v[1], b, (int)n, q, (int)v[2])) { fprintf(out, "nak\n"); return; }
        fprintf(out, "ok");
        for (k = 0; k < v[2]; k++) fprintf(out, " %02x", q[k]);
        fprintf(out, "\n");
        return;
    }
    case 'p': {
        double phi, at, drift, ahead;
        uint32_t wpc = (rd(4) >> 12) & 15;
        uint64_t now, then, after, words, turn; /* the gateware takes the new place when its own code begins again, so: where will the sender's code stand then? */
        int64_t pos;
        v[0] = DEC(0) & 1; v[1] = DEC(0);
        phi = NEXT ? strtod(t, 0) : 0; at = NEXT ? strtod(t, 0) : 0; drift = NEXT ? strtod(t, 0) : 0;
        words = v[1];
        if (!words || !wpc) { fprintf(out, "bad\n"); return; }
        turn = (1ull << 40) - (1ull << 40) % words;
        for (k = 0; k < 20; k++) {
            now = rd(COUNT); now |= (uint64_t)rd(COUNT + 4) << 32;
            then = (now / words + 1) * words;
            if (then - now < 200u * wpc) { wait_us(8); continue; } /* less than 6.4 us left */
            ahead = (double)then - at;
            if (ahead < -0.5 * (double)turn) ahead += (double)turn;
            ahead = phi + drift * ahead;
            pos = (int64_t)(ahead < 0 ? ahead - 0.5 : ahead + 0.5) + 1 + wpc / 2; /* a clock later, and the early arm is half a chip ahead */
            pos %= (int64_t)words; if (pos < 0) pos += (int64_t)words;
            wr(LANE(v[0]) + L_POS, (uint32_t)(pos / wpc) | (uint32_t)(pos % wpc) << 10);
            after = rd(COUNT); after |= (uint64_t)rd(COUNT + 4) << 32;
            if (after < now) after += turn;
            if (after + 40u * wpc < then) { fprintf(out, "ok %d\n", (int)k); return; } /* in time, 1.3 us or more before */
            wait_us(40); /* this program was put aside in the middle: whatever was taken, do it again */
        }
        fprintf(out, "late\n");
        return;
    }
    case 'd': {
        v[0] = DEC(0) & 1; v[1] = DEC(1000000);
        n = rd(LANE(v[0]) + L_LEVEL) & 0xFFFF;
        if (n > v[1]) n = (unsigned)v[1];
        fprintf(out, "%u", n);
        for (k = 0; k < 12 * n; k++) fprintf(out, " %x", rd(LANE(v[0]) + L_DATA));
        fprintf(out, "\n");
        return;
    }
    case 's': wait_us((unsigned)DEC(0)); break;
    case 'a': s->feed_ms = (unsigned)DEC(0); if (!s->feed_ms) wr(WATCHDOG, 0); io_feed(s); break;
    case 'x': v[0] = DEC(0); v[1] = DEC(0); if (v[0] < 2) s->disarm[v[0]] = (int)v[1]; break;
    default: fprintf(out, "bad\n"); return;
    }
    fprintf(out, "ok\n");
}

#ifndef SIMULATED
#include <fcntl.h>
#include <glob.h>
#include <linux/i2c-dev.h>
#include <linux/i2c.h>
#include <poll.h>
#include <signal.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <time.h>
#include <unistd.h>

static volatile uint32_t *regs;
static int bus[2] = {-1, -1};
static volatile sig_atomic_t leaving;
uint32_t rd(uint32_t off) { return regs[off >> 2]; }
void wr(uint32_t off, uint32_t val) { regs[off >> 2] = val; __sync_synchronize(); }
void wait_us(unsigned us) {
    struct timespec a, b;
    if (us >= 200) { a.tv_sec = us / 1000000; a.tv_nsec = (long)(us % 1000000) * 1000; nanosleep(&a, 0); return; }
    clock_gettime(CLOCK_MONOTONIC, &a);
    do clock_gettime(CLOCK_MONOTONIC, &b); while ((b.tv_sec - a.tv_sec) * 1000000000LL + (b.tv_nsec - a.tv_nsec) < us * 1000LL);
}
int i2c_dev(int lane, int addr, const uint8_t *w, int nw, uint8_t *r, int nr) {
    struct i2c_msg m[2];
    struct i2c_rdwr_ioctl_data d;
    int n = 0;
    if (bus[lane] < 0) return -2;
    if (nw || !nr) { m[n].addr = (uint16_t)addr; m[n].flags = 0; m[n].len = (uint16_t)nw; m[n].buf = (uint8_t *)w; n++; }
    if (nr) { m[n].addr = (uint16_t)addr; m[n].flags = I2C_M_RD; m[n].len = (uint16_t)nr; m[n].buf = r; n++; }
    d.msgs = m; d.nmsgs = (unsigned)n;
    return ioctl(bus[lane], I2C_RDWR, &d) < 0 ? -1 : 0;
}
static int open_bus(const char *addr, const char *ch) { /* /sys/bus/i2c/devices/<bus>-00<addr>/channel-<ch> is a link to i2c-<n> */
    char pat[128], real[256];
    glob_t g;
    int fd = -1, len;
    snprintf(pat, sizeof pat, "/sys/bus/i2c/devices/*-00%s/channel-%s", addr, ch);
    if (glob(pat, 0, 0, &g) == 0 && (len = (int)readlink(g.gl_pathv[0], real, sizeof real - 1)) > 0) {
        char dev[64], *p;
        real[len] = 0;
        p = strstr(real, "i2c-");
        while (p && strstr(p + 1, "i2c-")) p = strstr(p + 1, "i2c-");
        if (p) { snprintf(dev, sizeof dev, "/dev/%.32s", p); fd = open(dev, O_RDWR); }
    }
    globfree(&g);
    return fd;
}
static void on_signal(int s) { (void)s; leaving = 1; }

int main(int argc, char **argv) {
    static char buf[1 << 16];
    struct io_state s = {0, 0, {0, 0}};
    struct pollfd p = {0, POLLIN, 0};
    struct timespec t, last;
    size_t have = 0;
    int fd;
    if (argc < 3 || (!strcmp(argv[2], "mux") && argc < 6)) { fprintf(stderr, "usage: rabbit_io BASE gpio | mux ADDR CH CH\n"); return 2; }
    fd = open("/dev/mem", O_RDWR | O_SYNC);
    if (fd < 0) { perror("/dev/mem"); return 1; }
    regs = mmap(0, 0x8000, PROT_READ | PROT_WRITE, MAP_SHARED, fd, (off_t)strtoul(argv[1], 0, 16));
    if (regs == MAP_FAILED) { perror("mmap"); return 1; }
    if (rd(0) != 0x52425445) { fprintf(stderr, "register 0 is %08x: this is not the RabbitEars bitstream\n", rd(0)); return 1; }
    if (!strcmp(argv[2], "mux")) {
        bus[0] = open_bus(argv[3], argv[4]); bus[1] = open_bus(argv[3], argv[5]);
        if (bus[0] < 0 || bus[1] < 0) { fprintf(stderr, "no I2C bus for channel %s or %s of the multiplexer at %s\n", argv[4], argv[5], argv[3]); return 1; }
    }
    signal(SIGINT, on_signal); signal(SIGTERM, on_signal); signal(SIGHUP, on_signal); signal(SIGPIPE, on_signal);
    io_leave(&s);
    printf("rabbit_io 3\n"); fflush(stdout);
    clock_gettime(CLOCK_MONOTONIC, &last);
    while (!leaving) {
        int e = poll(&p, 1, 50);
        clock_gettime(CLOCK_MONOTONIC, &t);
        if (e > 0) {
            ssize_t n = read(0, buf + have, sizeof buf - 1 - have);
            char *q;
            if (n <= 0) break;
            have += (size_t)n; buf[have] = 0;
            while ((q = memchr(buf, '\n', have))) {
                size_t len = (size_t)(q - buf) + 1;
                *q = 0;
                io_line(&s, buf, stdout);
                memmove(buf, buf + len, have - len);
                have -= len;
            }
            if (have == sizeof buf - 1) break; /* a line that never ends */
            fflush(stdout);
            last = t;
        }
        if (t.tv_sec - last.tv_sec < 3) io_feed(&s);
    }
    io_leave(&s);
    return 0;
}
#endif
