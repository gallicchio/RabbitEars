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
 *   d LANE MAX [1]         the newest records since the last d, or with 1 also those handed out before, MAX of them at most (0: none, all are forgotten): 12 words from the lane's buffer, then the carrier's
 *                          and the code's rate (L_NCO, L_INC) that held while the record was made. A record during which one of them changed has 0 words
 *   n LANE NCO INC         both rates at once
 *   t LANE PIECE N FC FW SLOPE FULL ...   from now on this program follows the sender's clock by itself, every 4 ms, from the rates that stand: records of PIECE words
 *                          count, N words are a code, FC the carrier and FW the word clock in Hz, SLOPE words of the code's place for one of (E - L) / (E + L), FULL the
 *                          correlator's sum for one word; all decimal. With AIM RX0 LEN SLOTS behind them the lane's slots are kept in line as well: a frame of SLOTS
 *                          slots of LEN words should begin at word count AIM, RX0 is where a slot's first record begins
 *   t LANE                 no longer. Answers with how often it corrected, and how often there was no code
 *   s US                   wait
 *   a MS                   keep the watchdog fed with MS milliseconds from now on; 0 stops that. It also stops when no command came for 3 seconds
 *   x LANE 0|1             on the way out, raise ARM_N in this lane's module (or not)
 *
 * When the input ends, or on a signal, or when nobody has taken any of an answer for 10 s, it withdraws the permission to send in both lanes and disarms the modules it was told of.
 * The gateware's guard stops the sender by itself if this program dies without doing so (kill -9); ARM_N then stays as it was, which alone sends nothing.
 * One copy at a time has a pair of cages: a second one waits 15 s for the first to leave, then says whose process it is and ends.
 *
 *   rabbit_io BASE gpio             I2C on the gateware's pins (Brain-1)
 *   rabbit_io BASE mux ADDR CH CH   I2C through a kernel-driven multiplexer at ADDR, its channel for lane 0 and lane 1 (ZCU102: 80000000 mux 75 7 5 for the
 *                                   upper two cages, 80008000 mux 75 6 4 for the lower two; both may run at once)
 * The same file is compiled into the simulator (gateware/sim/rsim.cpp), which supplies the four functions of the platform.
 */
#include <math.h>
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
#define L_SLIP 0x24
#define L_NCO 0x28
#define L_INC 0x2C
#define L_POS 0x30
#define L_LEVEL 0x38
#define L_DATA 0x3C
#define ADC_ADDR 0x10

/* the platform */
uint32_t rd(uint32_t off);
void wr(uint32_t off, uint32_t val);
void wait_us(unsigned us);
int i2c_dev(int lane, int addr, const uint8_t *w, int nw, uint8_t *r, int nr); /* -2: use the gateware's pins */

/* what the program keeps of a lane: its last records, which outlive the gateware's 512 (8 ms at 5 Gb/s), and how it follows the sender */
#define RING 16384u
#define REC 14
struct lane {
    uint32_t ring[RING][REC];
    uint64_t made, given;             /* records so far, and how many of them d has dealt with */
    uint32_t nco, inc, nco_was, inc_was, changed; /* the rates; those before the last change, and the word count of that change */
    int change;                       /* records of before the change may still come */
    int on, keep, slots;
    uint32_t piece, words, rx0, len;
    double fc, fw, slope, full, nudge, aim, slipped;
    unsigned done, dark;
};
struct io_state { unsigned feed_ms; uint32_t side; int disarm[2]; struct lane lane[2]; };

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
    s->lane[0].on = s->lane[1].on = 0;
    for (n = 0; n < 2; n++) wr(LANE(n) + L_CTRL, rd(LANE(n) + L_CTRL) & ~4u);
    for (n = 0; n < 2; n++)
        if (s->disarm[n]) { i2c(s, n, ADC_ADDR, up, 3, 0, 0); s->disarm[n] = 0; }
}
void io_feed(struct io_state *s) { if (s->feed_ms) wr(WATCHDOG, s->feed_ms); }

/* ---- the lane's records, and following the sender's clock. Two free crystals run apart by a third of a chip in 200 ms (measured 2026-12-26), and a PC on a network is
 * sometimes silent for longer: a packet lost is 200 ms. So the loop is closed here. */
static void drain(struct lane *l, int n) { /* from the gateware's buffer into ours */
    unsigned k, j, have = rd(LANE(n) + L_LEVEL) & 0xFFFF;
    for (k = 0; k < have; k++) {
        uint32_t *r = l->ring[l->made++ % RING];
        for (j = 0; j < 12; j++) r[j] = rd(LANE(n) + L_DATA);
        r[12] = l->nco; r[13] = l->inc;
        if (l->change) {
            uint32_t ago = l->changed - r[1]; /* words from the record's beginning to the change; the low 32 bits of the count do */
            if (ago > 1u << 31) l->change = 0; /* it began afterwards */
            else if (ago >= (r[0] & 0xFFFF)) { r[12] = l->nco_was; r[13] = l->inc_was; }
            else r[0] &= 0xFFFF0000u; /* a bit of both */
        }
    }
}
static void steer(struct lane *l, int n, uint32_t nco, uint32_t inc) {
    drain(l, n);
    l->nco_was = l->nco; l->inc_was = l->inc;
    if (nco != l->nco) wr(LANE(n) + L_NCO, nco);
    if (inc != l->inc) wr(LANE(n) + L_INC, inc);
    l->changed = rd(COUNT); l->change = 1; /* a word or two after it: read behind the write */
    l->nco = nco; l->inc = inc;
}
/* What the lanes' rates are when this program starts: the program before it left them, and steer() writes only what changes. Until 2026-12-30 it took them for 0, so that a rate of 0, ordered
 * first, was never written, and the copy of the code crept on at the old one: between hosts at one frequency the rate IS 0. memories.py found it, as sums that were not the model's. */
void io_start(struct io_state *s) {
    int n;
    for (n = 0; n < 2; n++) { s->lane[n].nco = rd(LANE(n) + L_NCO); s->lane[n].inc = rd(LANE(n) + L_INC); }
}
static uint64_t begins(const uint32_t *r) { return r[1] | (uint64_t)((r[0] >> 16) & 255) << 32; }
static double size_of(uint32_t re, uint32_t im) { return hypot((double)(int32_t)re, (double)(int32_t)im); }
#define TWO32 4294967296.0
#define WINDOW 5e-3 /* s: the newest records that say where the clocks are now */
#define HOLE 1e-3   /* s: no window reaches over a gap this long, left when the program was held up and the gateware's buffer ran over: a turn could be lost in it unseen */
#define SPAN 10e-3  /* s: in which the copy of the code is brought back to its middle */
#define MOST 1024   /* records that the window can hold */
static void line_up(struct lane *l, int n, const uint32_t *newest, double turn, double drift) { /* the slots: 20 ppm move them by their margin in 0.2 s, code or no code */
    double now = (double)begins(newest), at, period, by;
    if (!l->keep) return;
    at = now - l->rx0 - (double)((newest[0] >> 24) & 15) * l->piece - (double)(newest[0] >> 28) * l->len;
    period = (double)l->slots * l->len / (1 + drift);
    if (l->slipped >= 0) {
        double since = now - l->slipped;
        if (since < 0) since += turn;
        if (since < 2.2 * period) return;
        l->slipped = -1;
    }
    if (at < l->aim - 0.5 * turn) l->aim -= turn;
    l->aim += floor((at - l->aim) / period) * period;
    by = l->aim - at;
    if (by < -500) by += period;
    if (fabs(by) > 25) {
        if (by < -0.8 * l->rx0) by = -0.8 * l->rx0;
        wr(LANE(n) + L_SLIP, (uint32_t)(int32_t)lrint(by) & 0xFFFFF);
        l->slipped = now;
    }
}
static void follow(struct io_state *s, int n) {
    struct lane *l = &s->lane[n];
    const double turn = 1099511627776.0 - fmod(1099511627776.0, l->words), f = (double)(int32_t)l->nco / TWO32 * l->fw;
    static double xs[MOST], ts[MOST], as[MOST];
    double big = 0, before = 0, sw = 0, st = 0, sx = 0, stt = 0, stx = 0, off = 0, level = 0, re = 0, im = 0, last = 0, df, now, slope;
    unsigned k, got = 0, used = 0, wpc = (rd(4) >> 12) & 15;
    const uint32_t *newest;
    drain(l, n);
    if (!l->made) return;
    newest = l->ring[(l->made - 1) % RING]; now = (double)begins(newest);
    for (k = 1; k <= RING && k <= l->made; k++) { /* backwards, until they are too old */
        const uint32_t *r = l->ring[(l->made - k) % RING];
        double ago = now - (double)begins(r);
        if (ago < 0) ago += turn;
        if (ago > WINDOW * l->fw || k > MOST || ago - last > HOLE * l->fw) break;
        last = ago;
        got = k;
        if ((r[0] & 0xFFFF) == l->piece) { double a = size_of(r[5], r[6]); if (a > big) big = a; }
    }
    if (got < 4 || big < 0.3 * l->full * l->piece) { /* a fade: go on as before, without the creep. The PC finds the code again */
        l->dark++;
        if (l->nudge != 0) { l->nudge = 0; steer(l, n, l->nco, (uint32_t)(int32_t)lrint(f / l->fc * TWO32)); }
        line_up(l, n, newest, turn, f / l->fc);
        return;
    }
    for (k = got; k >= 1; k--) {
        const uint32_t *r = l->ring[(l->made - k) % RING];
        double a = size_of(r[5], r[6]), t, x, e, late;
        if ((r[0] & 0xFFFF) != l->piece || a < 0.5 * big) continue;
        t = (double)begins(r) - now;
        if (t > 0) t -= turn;
        t = (t + 0.5 * (l->piece - 1)) / l->fw;
        /* the phase of what came, less that of a carrier at f */
        x = atan2((double)(int32_t)r[6], (double)(int32_t)r[5]) / (2 * M_PI) + r[2] / TWO32 + 0.5 * (l->piece - 1) * (double)(int32_t)r[12] / TWO32 - f * t;
        xs[used] = x; ts[used] = t; as[used] = a;
        if (used && (t - ts[used - 1]) * l->fw < 1.5 * l->piece) { /* two pieces of one slot */
            re += a * as[used - 1] * cos(2 * M_PI * (x - xs[used - 1])); im += a * as[used - 1] * sin(2 * M_PI * (x - xs[used - 1]));
        }
        e = size_of(r[7], r[8]); late = size_of(r[9], r[10]);
        off += (e - late) / (e + late); level += a;
        used++;
    }
    /* The frequency from piece to piece first: across the slots, 256 us apart, a turn more or less is 4 kHz, and after a fade the clocks can be 2 kHz off (0.3 ppm) */
    df = re != 0 || im != 0 ? atan2(im, re) / (2 * M_PI) / (l->piece / l->fw) : 0;
    for (k = 0; k < used; k++) {
        double t = ts[k], x = xs[k] - df * t;
        x -= rint(k ? x - before : x);
        before = x; x += df * t;
        sw += 1; st += t; sx += x; stt += t * t; stx += t * x;
    }
    if (used < 4 || sw * stt - st * st <= 0) { l->dark++; return; }
    slope = f + (sw * stx - st * sx) / (sw * stt - st * st); /* the frequency now */
    off = off / used * l->slope * wpc;
    level = level / used / l->piece;
    l->full = level > 0.999 * l->full ? level : 0.999 * l->full;
    /* with one clock at both ends nothing creeps: the copy then stands on whole words and is left alone, or the code would read differently each time */
    l->nudge = fabs(slope / l->fc) * SPAN * l->fw < 0.25 && fabs(off) < 0.6 ? 0 : 0.6 * off / (SPAN * l->fw);
    if (l->nudge > 3e-6) l->nudge = 3e-6;
    if (l->nudge < -3e-6) l->nudge = -3e-6;
    steer(l, n, (uint32_t)(int32_t)lrint(slope / l->fw * TWO32), (uint32_t)(int32_t)lrint((slope / l->fc + l->nudge) * TWO32));
    l->done++;
    if (l->keep && (newest[0] & 0xFFFF) == l->piece) { /* a frame begins where the caller's code does: the sum of the rates alone would stray from there, above all in a fade */
        double place = (double)(newest[3] >> 22) * wpc + (double)((newest[3] >> 19) & 7) - wpc / 2, by = now - l->aim;
        if (by < -0.5 * turn) by += turn;
        by = place - by * (1 + slope / l->fc);
        l->aim -= by - rint(by / l->words) * l->words;
    }
    line_up(l, n, newest, turn, slope / l->fc);
}
int io_busy(const struct io_state *s) { return s->lane[0].on || s->lane[1].on; }
void io_tick(struct io_state *s) { /* the platform calls it every 4 ms or so while io_busy() */
    int n;
    for (n = 0; n < 2; n++) if (s->lane[n].on) follow(s, n);
}

#ifdef SIMULATED /* there wait_us() keeps the boards going, and nothing else takes time */
#define steady(s) (void)(s)
#else
#include <time.h>
static struct timespec ticked;
static void steady(struct io_state *s) { /* io_tick() when it is due. To be called wherever this program is busy for more than a millisecond: held up for 90 ms by a long answer, a Brain-1 lost the code (2026-12-26) */
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    if ((t.tv_sec - ticked.tv_sec) * 1000000000LL + (t.tv_nsec - ticked.tv_nsec) > 3500000) { io_tick(s); ticked = t; }
}
#endif
static char *hex(char *p, uint32_t v) { /* " %x" without printf: with it some 4096 records held a Brain-1 up for about 80 ms */
    int k = 28;
    *p++ = ' ';
    while (k && !(v >> k)) k -= 4;
    for (; k >= 0; k -= 4) *p++ = "0123456789abcdef"[v >> k & 15];
    return p;
}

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
        for (k = 0; k < 2; k++) {
            struct lane *l = &s->lane[k];
            if (v[0] == LANE(k) + L_NCO) { l->on = 0; steer(l, (int)k, (uint32_t)v[1], l->inc); break; }
            if (v[0] == LANE(k) + L_INC) { l->on = 0; steer(l, (int)k, l->nco, (uint32_t)v[1]); break; }
        }
        if (k == 2) wr((uint32_t)v[0], (uint32_t)v[1]);
        break;
    case 'n':
        v[0] = DEC(0) & 1; v[1] = HEX; v[2] = HEX;
        s->lane[v[0]].on = 0;
        steer(&s->lane[v[0]], (int)v[0], (uint32_t)v[1], (uint32_t)v[2]);
        break;
    case 't': {
        struct lane *l;
        double x[10];
        v[0] = DEC(0) & 1; l = &s->lane[v[0]];
        while (n < 10 && NEXT) x[n++] = strtod(t, 0);
        if (n == 0) { fprintf(out, "ok %u %u\n", l->done, l->dark); l->on = 0; return; }
        if ((n != 6 && n != 10) || x[0] < 1 || x[1] < 1 || x[2] <= 0 || x[3] <= 0) { fprintf(out, "bad\n"); return; }
        l->piece = (uint32_t)x[0]; l->words = (uint32_t)x[1]; l->fc = x[2]; l->fw = x[3]; l->slope = x[4]; l->full = x[5];
        l->keep = n == 10; l->slipped = -1; l->done = l->dark = 0; l->nudge = 0;
        if (l->keep) { l->aim = x[6]; l->rx0 = (uint32_t)x[7]; l->len = (uint32_t)x[8]; l->slots = (int)x[9]; }
        l->on = 1;
        break;
    }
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
        struct lane *l;
        uint64_t from, to;
        v[0] = DEC(0) & 1; v[1] = DEC(RING); v[2] = DEC(0);
        l = &s->lane[v[0]];
        drain(l, (int)v[0]);
        if (v[1] > RING) v[1] = RING;
        from = l->made - l->given > v[1] ? l->made - v[1] : l->given;
        if (v[2]) from = l->made > v[1] ? l->made - v[1] : 0; /* also those that were handed out before */
        to = l->made; /* more may come while they are printed */
        if (v[2] && to - from > RING - 2048) from = to - (RING - 2048);
        fprintf(out, "%u", (unsigned)(to - from));
        for (; from < to; from++) {
            char text[REC * 9], *p = text;
            for (k = 0; k < REC; k++) p = hex(p, l->ring[from % RING][k]);
            fwrite(text, 1, (size_t)(p - text), out);
            if (from % 32 == 0) steady(s);
        }
        l->given = to;
        fprintf(out, "\n");
        return;
    }
    case 's':
        v[0] = DEC(0);
#ifndef SIMULATED /* there wait_us() itself keeps both boards going */
        for (; io_busy(s) && v[0] > 5000; v[0] -= 4000) { wait_us(4000); steady(s); }
#endif
        wait_us((unsigned)v[0]);
        break;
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
#include <errno.h>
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
#define GIVE_UP 10 /* s */
/* Hands over an answer. Until 2026-12-31 printf() did, and when nobody read any more it waited for ever inside a write that no signal could end: the sender stopped, as the watchdog was not fed, but
 * io_leave() never came and the module stayed armed (found by CostasLink-FMC's reviewers in a copy). 4096 bytes are what a pipe takes whole once poll() says it takes any. Meanwhile the rest goes on. */
static int tell(struct io_state *s, const char *b, size_t n, const struct timespec *heard) {
    struct pollfd p = {1, POLLOUT, 0};
    struct timespec t, moved;
    clock_gettime(CLOCK_MONOTONIC, &moved);
    while (n && !leaving) {
        ssize_t k = 0;
        if (poll(&p, 1, io_busy(s) ? 4 : 50) > 0) {
            k = write(1, b, n < 4096 ? n : 4096);
            if (k < 0 && errno != EINTR && errno != EAGAIN) return -1; /* the reader has gone */
        }
        clock_gettime(CLOCK_MONOTONIC, &t);
        if (k > 0) { b += k; n -= (size_t)k; moved = t; }
        else if (t.tv_sec - moved.tv_sec >= GIVE_UP) { fprintf(stderr, "rabbit_io: nobody reads the answer, leaving\n"); return -1; }
        if (t.tv_sec - heard->tv_sec < 3) io_feed(s);
        steady(s);
    }
    return n ? -1 : 0;
}
static int alone(int fd, off_t base) { /* the lock is on these registers only: the ZCU102 has two pairs of cages. It goes with the process, however that ends */
    struct flock l;
    int k;
    for (k = 0; k < 150 && !leaving; k++) {
        memset(&l, 0, sizeof l);
        l.l_type = F_WRLCK; l.l_whence = SEEK_SET; l.l_start = base; l.l_len = 0x8000;
        if (fcntl(fd, F_SETLK, &l) == 0) return 0;
        if (errno != EACCES && errno != EAGAIN && errno != EINTR) { perror("the lock on /dev/mem"); return -1; }
        wait_us(100000);
    }
    if (fcntl(fd, F_GETLK, &l) == 0 && l.l_type != F_UNLCK) fprintf(stderr, "rabbit_io: process %ld already drives these cages\n", (long)l.l_pid);
    return -1;
}

int main(int argc, char **argv) {
    static char buf[1 << 16];
    static struct io_state s;
    struct pollfd p = {0, POLLIN, 0};
    struct timespec t, last;
    struct sigaction sig;
    size_t have = 0, said_n = 0;
    char *said = 0;
    FILE *out = open_memstream(&said, &said_n); /* answers are made here and go out through tell() */
    int fd, heedless;
    if (!out) { perror("memory"); return 1; }
    if (argc < 3 || (!strcmp(argv[2], "mux") && argc < 6)) { fprintf(stderr, "usage: rabbit_io BASE gpio | mux ADDR CH CH\n"); return 2; }
    fd = open("/dev/mem", O_RDWR | O_SYNC);
    if (fd < 0) { perror("/dev/mem"); return 1; }
    heedless = sigaction(SIGINT, 0, &sig) == 0 && sig.sa_handler == SIG_IGN; /* who starts us with Ctrl-C ignored ends us himself */
    memset(&sig, 0, sizeof sig); sigemptyset(&sig.sa_mask); sig.sa_handler = on_signal; /* without SA_RESTART, which signal() sets: a signal must end a read or a write */
    sigaction(SIGTERM, &sig, 0); sigaction(SIGHUP, &sig, 0); sigaction(SIGPIPE, &sig, 0);
    if (!heedless) sigaction(SIGINT, &sig, 0);
    if (alone(fd, (off_t)strtoul(argv[1], 0, 16))) return 1;
    regs = mmap(0, 0x8000, PROT_READ | PROT_WRITE, MAP_SHARED, fd, (off_t)strtoul(argv[1], 0, 16));
    if (regs == MAP_FAILED) { perror("mmap"); return 1; }
    if (rd(0) != 0x52425445) { fprintf(stderr, "register 0 is %08x: this is not the RabbitEars bitstream\n", rd(0)); return 1; }
    if (!strcmp(argv[2], "mux")) {
        bus[0] = open_bus(argv[3], argv[4]); bus[1] = open_bus(argv[3], argv[5]);
        if (bus[0] < 0 || bus[1] < 0) { fprintf(stderr, "no I2C bus for channel %s or %s of the multiplexer at %s\n", argv[4], argv[5], argv[3]); return 1; }
    }
    io_leave(&s);
    io_start(&s);
    fprintf(out, "rabbit_io 5\n");
    clock_gettime(CLOCK_MONOTONIC, &last); ticked = last;
    while (!leaving) {
        int e;
        if (fflush(out)) break; /* now said and said_n are right */
        if (said_n) {
            if (tell(&s, said, said_n, &last)) break;
            rewind(out); fflush(out); /* empty again */
        }
        e = poll(&p, 1, io_busy(&s) ? 4 : 50);
        clock_gettime(CLOCK_MONOTONIC, &t);
        if (e > 0) {
            ssize_t n = read(0, buf + have, sizeof buf - 1 - have);
            char *q;
            if (n < 0 && errno == EINTR) continue;
            if (n <= 0) break;
            last = t;
            have += (size_t)n; buf[have] = 0;
            while ((q = memchr(buf, '\n', have))) {
                size_t len = (size_t)(q - buf) + 1;
                *q = 0;
                io_line(&s, buf, out);
                memmove(buf, buf + len, have - len);
                have -= len;
            }
            if (have == sizeof buf - 1) break; /* a line that never ends */
        }
        if (t.tv_sec - last.tv_sec < 3) io_feed(&s);
        steady(&s);
    }
    io_leave(&s);
    return 0;
}
#endif
