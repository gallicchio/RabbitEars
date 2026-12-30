// rsim.cpp - two hosts, each with the real gateware (Verilator) and two RabbitEars modules (module.h), and the air between them.
//
// It reads commands on its standard input. "A r 0" goes to host A as its board program would get it (sw/board/rabbit_io.c is compiled in), "B ..." to host B.
// The simulator's own commands begin with "!":
//   ! set NAME VALUE       a figure of the scene (list below)      ! get NAME      ! stats      ! run US
// Time stands still between commands: it moves while a register is read or written (2 register clocks) and while a program waits.
//
// The radio: the pattern's bits become an envelope about 5625 MHz at 1.25 GS/s behind the three band-pass filters; the module's switches, amplifier and
// attenuator act on it; it arrives late by the electronics and the distance; noise is added; the receiving pattern mixes it down; the IF filter, a sign,
// and 20 samples a word (4 on the ECP5 host) go back into the gateware. Every host has its own clock.
// Left out: the amplifiers' own delays and drifts, multipath, the limiter's offset (settable) and hysteresis, jitter of the transceivers (settable, white).
#include <complex>
#include <memory>
#include <random>
#include "Vcore5.h"
#include "Vcore25.h"
#include "Vcore5w.h"
#include "Vcore5___024root.h"
#include "Vcore25___024root.h"
#include "Vcore5w___024root.h"
#include "verilated.h"
#include "module.h"
extern "C" {
#include "../sw/board/rabbit_io.c"
}
typedef std::complex<float> cf;
typedef std::complex<double> cd;
static const double W0 = 2 * M_PI * 5625e6, FE = 1.25e9, C0 = 299792458.0;
static std::map<std::string, double> P = {
    {"distance", 30}, {"speed", 0}, {"accel", 0},                         // m, m/s, m/s2 at time 0
    {"prx", -60}, {"nf", 5},                                              // dBm at each jack with the other sending at full gain and 0 dB of attenuation; noise figure, dB
    {"ppmA", 0}, {"ppmB", 0}, {"offA", 0}, {"offB", 0}, {"rampA", 0}, {"rampB", 0},   // the clocks: ppm, s, ppm/s
    {"lockB", 0}, {"tauB", 5e-3},                                       // true time, s, from which B's clock is pulled to A's rate (White Rabbit), and how fast; 0: never
    {"wanderA", 0}, {"wanderB", 0},                                       // their noise: 1 for a clock like one of Jason's two Brain-1 pods, measured 2026-12-25 (bringup/)
    {"delay", 60e-9},                                                     // s in each direction's electronics at radio frequency
    {"offset", 0},                                                        // the last limiter's offset, in units of the noise at its input
    {"jitter", 0},                                                        // rms, s, white, on every sample the receiver takes
    {"slowdis", 0},                                                       // 1: TX_DISABLE from an open-drain transistor and a pull-up (ZCU102); time constant below
    {"taudis", 0.40e-6}, {"seed", 1}, {"modA0", 1}, {"modA1", 1}, {"modB0", 1}, {"modB1", 1}, {"air", 1},   // air 0: no radio at all, for speed while only the control lines matter
    {"gtA", 1}, {"gtB", 1}, {"haltA", 0}, {"haltB", 0},                   // faults of a host: transceiver not ready; word clock stopped
    {"leftA", 0}, {"leftB", 0},                                           // at the start only: us until the host's word count turns over (re_core.v), which takes 73 minutes from a load. 0: it was just loaded
    {"fadefrom", 0}, {"fadeto", 0},                                       // s of true time between which nothing of the other one arrives, only noise
    {"heldfrom", 0}, {"heldto", 0},                                       // s of true time between which the boards' programs do nothing, as when they are held up by a long answer
    {"link", 0},  // link 0: A0-B0 and A1-B1; 1: the two modules of each host
    {"cable", 0},  // 1: no modules and no air: each cage's bits arrive at the other's as they are, late by delay and distance
    {"placeA0", 0}, {"placeA1", 0}, {"placeB0", 0}, {"placeB1", 0}        // where the last reset left each receiver: bits late, 0 to 40; rabbit.py takes 13 at most for true. In the transceiver's own loopback (2 in register GT) as well
};

static const uint64_t LOOP5 = 337 - 80, LOOP25 = 470 - 80;               // bits: rabbit.py's OWN, less the four words that the gateware's registers take
static struct Scene { double distance, speed, accel, sig, nz, lat, offset, jitter, from, to, held, free; bool link, air, cable, fitted[2][2], gt[2], halt[2]; int place[2][2]; } S;
static void refresh() {
    S.distance = P["distance"]; S.speed = P["speed"]; S.accel = P["accel"]; S.lat = P["delay"]; S.offset = P["offset"]; S.jitter = P["jitter"]; S.from = P["fadefrom"]; S.to = P["fadeto"]; S.held = P["heldfrom"]; S.free = P["heldto"]; S.link = P["link"] > 0; S.air = P["air"] > 0; S.cable = P["cable"] > 0;
    S.sig = std::sqrt(std::pow(10, P["prx"] / 10)); S.nz = std::sqrt(std::pow(10, (-174 + 10 * std::log10(FE) + P["nf"]) / 10));
    for (int k = 0; k < 2; k++) { S.gt[k] = P[std::string("gt") + char('A' + k)] > 0; S.halt[k] = P[std::string("halt") + char('A' + k)] > 0; }
    for (int k = 0; k < 2; k++) for (int l = 0; l < 2; l++) S.place[k][l] = (int)P[std::string("place") + char('A' + k) + char('0' + l)];
    for (int k = 0; k < 2; k++) for (int l = 0; l < 2; l++) S.fitted[k][l] = !S.cable && P[std::string("mod") + char('A' + k) + char('0' + l)] > 0;
}

struct Clock { // the reading T at true time t, and back
    double x = 0, o = 0, r = 0, w = 0, lock = 0, tau = 5e-3;             // lock: from then on x dies away
    double run(double t) const { return lock > 0 && t > lock ? x * (lock - tau * std::expm1(-(t - lock) / tau)) : x * t; }
    // Noise: rate with a one-sided spectrum H0 + H2 / f^2, half of what two Brain-1s showed against each other from 15 Hz to 4 kHz. Made on a grid as time goes on.
    static constexpr double DT = 16e-6, H0 = 0.75e-18, H2 = 0.6e-14;
    mutable std::vector<double> g = {0.0}; mutable double rate = 0; mutable std::mt19937_64 rng{1}; mutable std::normal_distribution<double> d;
    double noise(double t) const {
        if (w == 0 || t <= 0) return 0;
        double k = t / DT; size_t i = (size_t)k;
        while (g.size() < i + 2) { rate += M_PI * std::sqrt(2 * H2 * DT) * d(rng); g.push_back(g.back() + rate * DT + std::sqrt(H0 / 2 * DT) * d(rng)); }
        return w * (g[i] + (k - (double)i) * (g[i + 1] - g[i]));
    }
    double T(double t) const { return t + o + run(t) + 0.5 * r * t * t + noise(t); }
    double t(double T_) const { double u = T_ - o; for (int k = 0; k < 3; k++) u = lock > 0 ? T_ - o - run(u) - 0.5 * r * u * u - noise(u) : (T_ - o - 0.5 * r * u * u - noise(u)) / (1 + x); return u; }
};

struct Host;
static Host *host[2];
static std::vector<cf> noise_table;

struct Radio { // one lane's radio side
    static const int LOG = 17;
    std::vector<cf> sent = std::vector<cf>(1 << LOG), lo = std::vector<cf>(1 << LOG);
    std::vector<float> ifs = std::vector<float>(128);                      // the last 64 samples, twice, newest first from if_at on
    uint64_t bits[4] = {0, 0, 0, 0};
    std::vector<uint64_t> words = std::vector<uint64_t>(1 << 12);          // the last words sent, for a cable and the loopback
    unsigned __int128 came = 0;                                            // the last bits received, the newest on top
    Module m;
    int if_at = 0;
    double pow_code = 0, pow_other = 0, t_pa_rx = 0; long n_code = 0, n_other = 0;
    long edges = 0; int last_tx = 0; double t_on = 0, t_low = 0, t_unasked = 0, t_radiated = 0, t_rx = 0; int last_dis = 1; double dis_rise = 0, dis_fall = 0, off_lag = 0, on_lag = 0;
};

struct Host {
    char tag; int R, W = 20; // Gb/s: 5 or 2 (2.5); bits a word
    std::unique_ptr<VerilatedContext> ctx{new VerilatedContext};
    std::unique_ptr<Vcore5> v5; std::unique_ptr<Vcore25> v25; std::unique_ptr<Vcore5w> v5w;
    int per_env; double Tw, Rb;
    std::vector<cf> rf_lut; std::vector<float> iff; int nrf, ntap;
    uint64_t n = 0; int64_t base = 0; // words done; the word at which the gateware began to count
    Clock ck; Radio r[2]; std::unique_ptr<io_state> iop{new io_state()}; io_state &io = *iop;
    double cfg_t = 0;
    std::mt19937_64 rng{1};

    void load(const std::string &dir) {
        std::string s = R == 5 ? "5" : "2.5";
        Rb = R == 5 ? 5e9 : 2.5e9; Tw = W / Rb; per_env = R == 5 ? 4 : 2;
        std::ifstream a(dir + "/rf_" + s + ".txt"), b(dir + "/if_" + s + ".txt");
        std::vector<cd> g; double x, y; while (a >> x >> y) g.push_back(cd(x, y));
        while (b >> x) iff.push_back((float)x);
        nrf = (int)g.size(); ntap = (int)iff.size() / per_env;
        if (ntap != 48) { fprintf(stderr, "the IF filter must have 48 taps a sub-sample\n"); exit(2); }
        std::vector<float> turned(iff.size());                            // sub-sample by sub-sample, so that the sum runs over neighbours
        for (int j = 0; j < ntap; j++) for (int p = 0; p < per_env; p++) turned[(size_t)(p * ntap + j)] = iff[(size_t)(j * per_env + p)];
        iff = turned;
        // table: for each phase of the 5625 MHz against the bit count (8 bits at 5 Gb/s, 4 at 2.5: use 8), each byte of the window, each value
        rf_lut.assign((size_t)(8 * nrf / 8 * 256), cf());
        for (int ph = 0; ph < 8; ph++) for (int by = 0; by < nrf / 8; by++) for (int v = 0; v < 256; v++) {
            cd z = 0;
            for (int k = 0; k < 8; k++) { int d = by * 8 + k; // d bits before the newest, the newest at bit count = ph (mod 8)
                z += g[(size_t)d] * (((v >> k) & 1) ? 1.0 : -1.0) * std::polar(1.0, -W0 / Rb * (((ph - d) % 8 + 8) % 8 + 0.5)); }
            rf_lut[(size_t)((ph * (nrf / 8) + by) * 256 + v)] = cf(z);
        }
        if (W == 40) v5w.reset(new Vcore5w(ctx.get(), "a")); else if (R == 5) v5.reset(new Vcore5(ctx.get(), "a")); else v25.reset(new Vcore25(ctx.get(), "a"));
    }
    template <class F> auto with(F f) { return W == 40 ? f(*v5w) : R == 5 ? f(*v5) : f(*v25); }
    static uint64_t lane_out(const QData &d, int l) { return (d >> (20 * l)) & 0xFFFFF; }
    static uint64_t lane_out(const VlWide<3> &d, int l) { return l ? (uint64_t)(d[1] >> 8) | (uint64_t)(d[2] & 0xFFFF) << 24 : (uint64_t)d[0] | (uint64_t)(d[1] & 0xFF) << 32; }
    static void lanes_in(QData &d, uint64_t a, uint64_t b) { d = a | b << 20; }
    static void lanes_in(CData &d, uint64_t a, uint64_t b) { // the ECP5 host: 4 samples a word, 2 ns apart
        d = 0; for (int k = 0; k < 4; k++) d = (CData)(d | ((a >> (10 * k + 5)) & 1) << k | ((b >> (10 * k + 5)) & 1) << (4 + k)); }
    double now() const { return ck.t((double)n * Tw); }

    template <class V> void word(V &v) {
        // ---- the modules, and what goes out
        double t = now();
        uint64_t rxw[2] = {0, 0}; const uint64_t full_word = (1ull << W) - 1;
        for (int l = 0; l < 2; l++) {
            Radio &q = r[l];
            bool fitted = S.fitted[tag - 'A'][l];
            uint64_t w = lane_out(v.txdata, l);
            bool dis = (v.tx_dis >> l) & 1;
            q.words[(size_t)(n & (q.words.size() - 1))] = w;
            if (!fitted && q.m.t > 0) { q.m.unplug(); q.last_tx = 0; }
            if (fitted) {
                Module &m = q.m;
                if (n % 4 == 0) m.pattern = w != 0 && w != (1ull << W) - 1;
                if (n % 4 == 0) m.step(4 * Tw, dis);          // every 16 or 32 ns is often enough for its slow parts
                if (m.tx_on != q.last_tx) { q.edges++; q.last_tx = m.tx_on; if (m.tx_on) { q.t_on = t; q.on_lag = std::max(q.on_lag, t - q.dis_fall); } else { q.t_low = std::max(q.t_low, t - q.t_on); q.off_lag = std::max(q.off_lag, t - q.dis_rise); } }
                if (dis != q.last_dis) { (dis ? q.dis_rise : q.dis_fall) = t; q.last_dis = dis; }
                if (m.pa > 0.05 && (m.sw > 0.05 || m.sw2 > 0.05)) q.t_pa_rx += Tw;
                if (m.tx_on && dis) { q.t_unasked += Tw; if (m.chain > 0.1 && m.pattern) q.t_radiated += Tw; }
                if (m.sw > 0.5 && m.sw2 > 0.5 && m.mix_on && m.ifa > 0.3) q.t_rx += Tw;
            }
            if (!S.air || !fitted) { q.bits[0] = 0; continue; }
            // the envelope, per_env bits a step; the bit at count c has its centre at (c + 1/2) / Rb
            float drive = fitted ? (float)(q.m.chain * q.m.pa * (1 - q.m.sw) * std::pow(10.0, -q.m.att_db / 20)) : 0.f;
            float loamp = fitted ? (float)q.m.chain : 0.f;
            bool still = w == 0 || w == full_word;
            for (int e = 0; e < W / per_env; e++) {
                for (int k = 0; k < per_env; k++) { q.bits[0] = (q.bits[0] << 1) | ((w >> (e * per_env + k)) & 1); }
                uint64_t c = n * (uint64_t)W + (uint64_t)(e * per_env + per_env - 1);
                const cf *tab = &rf_lut[(size_t)((c & 7) * (uint64_t)(nrf / 8) * 256)];
                cf z = 0;
                for (int by = 0; by < nrf / 8; by++) z += tab[by * 256 + (int)((q.bits[0] >> (8 * by)) & 255)];
                if (still) z = 0;
                size_t at = (size_t)((n * (uint64_t)(W / per_env) + (uint64_t)e) & ((1u << Radio::LOG) - 1));
                q.lo[at] = z * loamp; q.sent[at] = z * drive;
            }
            // what leaves the jack when the pattern is not the code: must be nothing
            if (drive > 1e-4f) {
                size_t at = (size_t)((n * (uint64_t)(W / per_env)) & ((1u << Radio::LOG) - 1));
                double p = std::norm(q.sent[at]);
                q.pow_code = std::max(q.pow_code, p); q.n_code++;
            }
        }
        // ---- what comes in, 5 or so samples of the envelope, each per_env bits
        for (int l = 0; l < 2; l++) {
            uint64_t w = 0;
            int o = S.link ? tag - 'A' : 1 - (tag - 'A'), ol = S.link ? 1 - l : l;
            Radio &q = r[l];
            if (((v.gt_ctrl >> (23 * l + 20)) & 7) == 2) w = loopback(q);
            else if (!S.air) { rxw[l] = 0; continue; }
            else if (S.cable) w = wire(*host[o], host[o]->r[ol], t);
            else if (S.fitted[tag - 'A'][l]) w = receive(q, *host[o], host[o]->r[ol], t);
            q.came = (q.came >> W) | (unsigned __int128)w << (128 - W);
            rxw[l] = (uint64_t)(q.came >> (128 - W - S.place[tag - 'A'][l])) & full_word;
        }
        lanes_in(v.rxdata, rxw[0], rxw[1]);
        // ---- side band
        int scl = 0, sda = 0, abs = 0, fault = 0;
        for (int l = 0; l < 2; l++) {
            bool fitted = S.fitted[tag - 'A'][l];
            Module &m = r[l].m;
            int cl = !((v.scl_low >> l) & 1), da = !((v.sda_low >> l) & 1) && !(fitted && m.pull);
            if (fitted) { if (m.bus(cl, da) ) da = 0; else da = !((v.sda_low >> l) & 1); if (m.held("SCL") >= 0) cl = m.held("SCL"); if (m.held("SDA") >= 0) da = m.held("SDA"); }
            scl |= cl << l; sda |= da << l; abs |= (!fitted && !S.cable) << l; fault |= 0 << l;
        }
        v.scl = scl; v.sda = sda; v.mod_abs = abs; v.tx_fault = fault; v.los = 0; v.gt_ok = S.gt[tag - 'A'] ? 3 : 0; v.gt_status = 0xFFFF;
        // ---- the clocks: the register clock is 125 MHz
        if (!S.halt[tag - 'A']) v.clk = 1;
        v.eval();
        bool c = R == 5 && W == 20 ? (n & 1) : true;
        v.clk = 0; v.cfg_clk = c; v.eval();
        if (c) { v.cfg_clk = 0; v.eval(); }
        n++;
    }
    uint64_t loopback(Radio &q) { // as late as on the real boards in the middle of a receiver's places
        uint64_t w = 0, c = n * (uint64_t)W - (R == 5 ? LOOP5 : LOOP25);
        for (int k = 0; k < W; k++, c++) w |= ((q.words[(size_t)((c / (uint64_t)W) & (q.words.size() - 1))] >> (c % (uint64_t)W)) & 1) << k;
        return w;
    }
    uint64_t wire(Host &o, Radio &s, double t) { // the sender's bit that stands on the line at the middle of each of this word's bits
        if (t >= S.from && t < S.to) return rng() & ((1ull << W) - 1);
        double late = S.lat + S.distance / C0, T0 = o.ck.T(t - late), T1 = o.ck.T(ck.t((double)(n + 1) * Tw) - late);
        uint64_t w = 0;
        size_t nt = rng() & (noise_table.size() - 1);
        for (int k = 0; k < W; k++) {
            double T = T0 + (T1 - T0) * (k + 0.5) / W + (S.jitter > 0 ? S.jitter * noise_table[(nt + (size_t)k) & (noise_table.size() - 1)].real() : 0);
            int64_t c = (int64_t)std::floor(T * o.Rb);
            if (c >= 0) w |= ((s.words[(size_t)((c / o.W) & (int64_t)(s.words.size() - 1))] >> (c % o.W)) & 1) << k;
        }
        return w;
    }
    uint64_t receive(Radio &q, Host &o, Radio &s, double t) {
        const double lat = S.lat, sig = t >= S.from && t < S.to ? 0 : S.sig, nz = S.nz;
        static const double full = 0.0592;      // rms of the coded carrier's envelope: 10^(level/20), level -24.55 dB of a square wave (patterns' info.json)
        double d = S.distance + S.speed * t + 0.5 * S.accel * t * t;
        if (q.m.sw < 0.1 || q.m.ifa < 0.3) return rng() & ((1ull << W) - 1);       // the receiver is off: anything
        // the signal at the clock reading T of its sender, for this word's first and last sample
        int ne = W / per_env;
        double Tb0 = (double)n * Tw, Tb1 = Tb0 + Tw, Ta0, Ta1;
        {
            double te0 = t - lat - d / C0, dv = (S.speed + S.accel * t) / C0;
            if (tag == 'A') { double u = t - lat; for (int k = 0; k < 2; k++) { double dd = S.distance + S.speed * u + 0.5 * S.accel * u * u; u = t - lat - dd / C0; } te0 = u; }
            double t1 = ck.t(Tb1), te1 = te0 + (t1 - t) * (1 - dv);
            if (tag == 'A') te1 = te0 + (t1 - t) / (1 + dv);
            Ta0 = o.ck.T(te0); Ta1 = o.ck.T(te1);
        }
        double ph0 = W0 * (Ta0 - Tb0), dph = (W0 * ((Ta1 - Ta0) - (Tb1 - Tb0))) / ne;
        cf rot = cf(std::polar(1.0, std::fmod(ph0, 2 * M_PI))), dr = cf(std::polar(1.0, dph));
        double pos = Ta0 * FE - 1.0 / 2, dpos = (Ta1 - Ta0) * FE / ne;      // sample e sits at (e + 1) / FE - half a bit, near enough: a constant
        float gs = (float)(sig / full) * (float)q.m.sw, gn = (float)(nz / std::sqrt(2.0)) * 1.f;
        uint64_t w = 0;
        size_t nt = rng() & (noise_table.size() - 1);
        const float off = (float)(S.offset * nz * full * std::sqrt(2.0) * 0.4);
        const double jit = S.jitter;
        for (int e = 0; e < ne; e++, pos += dpos, rot *= dr) {
            long i0 = (long)std::floor(pos); float f = (float)(pos - (double)i0);
            // six-point Lagrange
            const float a = f + 2, b = f + 1, c = f, dd = f - 1, g = f - 2, h = f - 3;
            const float k[6] = {b * c * dd * g * h / -120, a * c * dd * g * h / 24, a * b * dd * g * h / -12, a * b * c * g * h / 12, a * b * c * dd * h / -24, a * b * c * dd * g / 120};
            cf z = 0;
            for (int j = 0; j < 6; j++) z += s.sent[(size_t)((i0 - 2 + j) & ((1 << Radio::LOG) - 1))] * k[j];
            z = z * rot * gs + noise_table[(nt + (size_t)e) & (noise_table.size() - 1)] * gn;
            cf l = q.lo[(size_t)((n * (uint64_t)ne + (uint64_t)e) & ((1u << Radio::LOG) - 1))];
            float y = q.m.ifa > 0.3 && q.m.sw > 0.1 ? (z * std::conj(l)).real() : 1e-9f * noise_table[(nt + (size_t)e + 7) & (noise_table.size() - 1)].real();
            if (jit > 0) { cf j2 = noise_table[(nt + (size_t)e + 77) & (noise_table.size() - 1)]; y += (float)(2 * M_PI * 187.5e6 * jit) * j2.real() * (float)(sig * 1.0) * std::abs(l); }
            q.if_at = (q.if_at - 1) & 63; q.ifs[(size_t)q.if_at] = q.ifs[(size_t)q.if_at + 64] = y;
            const float *past = &q.ifs[(size_t)q.if_at];
            for (int p = 0; p < per_env; p++) {
                float u = 0;
                const float *c0 = &iff[(size_t)(p * ntap)];
                for (int j = 0; j < 48; j++) u += c0[j] * past[j];
                w |= (uint64_t)(u > off) << (e * per_env + p);
            }
        }
        return w;
    }
    void step() { with([&](auto &v) { this->word(v); return 0; }); }
};

static Host *cur;
static void both(Host *h) { // one word of h, the other host kept level with it
    Host *o = h == host[0] ? host[1] : host[0];
    while (o->now() < h->now()) o->step();
    h->step();
}
static void cfg_edge(Host *h) { both(h); if (h->R == 5 && h->W == 20) both(h); }
uint32_t rd(uint32_t off) {
    Host *h = cur;
    return h->with([&](auto &v) {
        v.s_axi_araddr = (uint16_t)off; v.s_axi_arvalid = 1; v.s_axi_rready = 1;
        for (int k = 0; k < 50 && !v.s_axi_arready; k++) cfg_edge(h);
        cfg_edge(h);
        v.s_axi_arvalid = 0;
        for (int k = 0; k < 50 && !v.s_axi_rvalid; k++) cfg_edge(h);
        uint32_t d = v.s_axi_rdata;
        cfg_edge(h); v.s_axi_rready = 0;
        return d;
    });
}
void wr(uint32_t off, uint32_t val) {
    Host *h = cur;
    h->with([&](auto &v) {
        v.s_axi_awaddr = (uint16_t)off; v.s_axi_awvalid = 1; v.s_axi_wdata = val; v.s_axi_wvalid = 1; v.s_axi_bready = 1;
        for (int k = 0; k < 50 && !v.s_axi_awready; k++) cfg_edge(h);
        cfg_edge(h);                                                   // the edge at which both are up
        v.s_axi_awvalid = 0; v.s_axi_wvalid = 0;
        for (int k = 0; k < 50 && !v.s_axi_bvalid; k++) cfg_edge(h);
        cfg_edge(h); v.s_axi_bready = 0;
        return 0;
    });
}
void wait_us(unsigned us) {
    Host *h = cur;
    static double feed = 0, tick = 0;                                  // the boards' programs work every 10 and every 4 ms, whoever waits
    double end = h->now() + us * 1e-6;
    while (h->now() < end) {
        both(h);
        if (h->now() >= S.held && h->now() < S.free) continue;
        if (h->now() > feed) { for (auto *x : {host[0], host[1]}) { cur = x; io_feed(&x->io); } cur = h; feed = h->now() + 10e-3; }
        if (h->now() > tick) { tick = h->now() + 4e-3; for (auto *x : {host[0], host[1]}) { cur = x; io_tick(&x->io); } cur = h; }
    }
}
int i2c_dev(int, int, const uint8_t *, int, uint8_t *, int) { return -2; }

int main(int argc, char **argv) {
    if (argc < 4) { fprintf(stderr, "usage: rsim DIR 5|2.5|5w40 5|2.5|5w40 [name=value ...]\n"); return 2; }
    std::string dir = argv[1];
    const char *other = getenv("RSIM_NETS");                           // a netlist with a fault in it
    Netlist nl; nl.load(other ? other : dir + "/nets.txt");
    for (int k = 4; k < argc; k++) { std::string s = argv[k]; size_t e = s.find('='); if (e != std::string::npos) P[s.substr(0, e)] = atof(s.c_str() + e + 1); }
    { std::mt19937_64 g((uint64_t)P["seed"]); std::normal_distribution<float> d; noise_table.resize(1 << 20); for (auto &z : noise_table) z = cf(d(g), d(g)); }
    Host h[2];
    auto clocks = [&] { for (int k = 0; k < 2; k++) { std::string c(1, h[k].tag); h[k].ck.x = P["ppm" + c] * 1e-6; h[k].ck.o = P["off" + c]; h[k].ck.r = P["ramp" + c] * 1e-6; h[k].ck.w = P["wander" + c]; } h[1].ck.lock = P["lockB"]; h[1].ck.tau = P["tauB"]; };
    for (int k = 0; k < 2; k++) {
        host[k] = &h[k]; h[k].tag = (char)('A' + k); h[k].R = atof(argv[2 + k]) > 4 ? 5 : 2; h[k].W = strstr(argv[2 + k], "w40") ? 40 : 20; h[k].rng.seed((uint64_t)P["seed"] * 77 + (uint64_t)k);
        h[k].load(dir);
        for (int l = 0; l < 2; l++) { Module &m = h[k].r[l].m; m.build(nl, k * 2 + l); m.wire(); m.ramp = 1e-3; }
        // the identity, as tools/identity.py writes it
        std::ifstream f(dir + "/identity.bin", std::ios::binary);
        std::vector<char> b((std::istreambuf_iterator<char>(f)), {});
        for (int l = 0; l < 2; l++) for (size_t j = 0; j < b.size() && j < 256; j++) h[k].r[l].m.ee[j] = (uint8_t)b[j];
    }
    for (int k = 0; k < 2; k++) h[k].ck.rng.seed((uint64_t)P["seed"] * 1009 + (uint64_t)k);
    clocks(); refresh();
    // a clock that starts late or early: the hosts' word counts begin at the reading 0 or later
    for (auto &x : h) { x.n = (uint64_t)std::max(0.0, std::ceil((x.ck.T(0)) / x.Tw / 40) * 40); x.base = (int64_t)x.n + 4; // its counters rest for four words first (re_core.v)
        x.with([&](auto &v) { v.cfg_rstn = 0; v.eval(); return 0; }); }
    auto slow = [&] { for (auto &x : h) for (auto &q : x.r) q.m.tau_rise = P["slowdis"] > 0 ? P["taudis"] : 20e-9 / 2.2; };
    slow();
    cur = &h[0];
    for (int k = 0; k < 40; k++) both(cur);
    for (auto &x : h) x.with([&](auto &v) { v.cfg_rstn = 1; return 0; });
    for (auto &x : h) x.with([&](auto &v) {
        double left = P[std::string("left") + x.tag] * 1e-6 / x.Tw;
        if (left > 0) { // forward by whole codes, as if it had been running for so long
            auto &count = v.rootp->re_core__DOT__count;
            while (count == 0) both(&h[0]);                            // the one whose clock is ahead still rests
            uint64_t by = ((1ull << 40) - 3776 - (uint64_t)left - count) / 8000 * 8000;
            count += by; x.base -= (int64_t)by;
        }
        return 0; });
    printf("rsim ready\n"); fflush(stdout);
    static char line[1 << 20];
    while (fgets(line, sizeof line, stdin)) {
        if (line[0] == 'A' || line[0] == 'B') { cur = host[line[0] - 'A']; io_line(&cur->io, line + 1, stdout); fflush(stdout); continue; }
        std::stringstream s(line);
        std::string a, b, c; s >> a >> b >> c;
        if (b == "set") { double x = 0; s >> x; P[c] = x; clocks(); slow(); refresh(); printf("ok\n"); }
        else if (b == "get") {
            double t = host[0]->now();
            if (c == "time") printf("%.15g\n", t);
            else if (c == "diff") printf("%.17g\n", h[0].ck.T(t) - h[1].ck.T(t));          // A's clock less B's, s, at A's time now
            else if (c == "base") printf("%.17g %.17g\n", (double)h[0].base * h[0].Tw, (double)h[1].base * h[1].Tw);      // each clock's reading at the gateware's word 0
            else if (c == "clocks") printf("%.17g %.17g %.17g %.17g %.17g %.17g\n", h[0].ck.x, h[0].ck.o, h[0].ck.r, h[1].ck.x, h[1].ck.o, h[1].ck.r);
            else printf("%.17g\n", P[c]);
        }
        else if (b == "at") { double u = h[1].ck.t(atof(c.c_str())); printf("%.17g\n", h[0].ck.T(u)); }      // A's clock when B's reads c
        else if (b == "run") { cur = host[0]; wait_us((unsigned)atoi(c.c_str())); printf("ok\n"); }
        else if (b == "leave") { cur = host[c == "B"]; io_leave(&cur->io); printf("ok\n"); }
        else if (b == "stats") {
            for (auto *x : host) for (int l = 0; l < 2; l++) {
                Radio &q = x->r[l]; Module &m = q.m;
                printf("%c%d tx_on=%d edges=%ld longest_on=%.3fus on_lag=%.3fus off_lag=%.3fus amp_into_receiver=%.3fus unasked=%.3fus radiated=%.3fus rx_on=%.3fus att=%.2f chain=%.2f pa=%.2f rx=%.2f peak=%.4g;", x->tag, l, m.tx_on, q.edges, q.t_low * 1e6, q.on_lag * 1e6, q.off_lag * 1e6,
                       q.t_pa_rx * 1e6, q.t_unasked * 1e6, q.t_radiated * 1e6, q.t_rx * 1e6, m.att_db, m.chain, m.pa, m.sw, std::sqrt(q.pow_code));
                for (auto &e : m.log) printf(" [%s]", e.c_str());
                q.edges = 0; q.t_low = q.on_lag = q.off_lag = q.t_pa_rx = q.t_unasked = q.t_radiated = q.t_rx = 0;
            }
            printf("\n");
        }
        else printf("bad\n");
        fflush(stdout);
    }
    return 0;
}
