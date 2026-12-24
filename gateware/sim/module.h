// module.h - one RabbitEars module as the board's netlist has it: the control logic, the chips on the I2C bus and what they do to the radio path.
// The wiring comes from nets.txt (gen/circuit.py's model). Only what a chip does with its own pins is written here, by pin number, from its data sheet.
// A pin swapped or a net left open in the schematic therefore shows up as a module that does not answer, does not arm or does not send.
#pragma once
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <functional>
#include <map>
#include <sstream>
#include <string>
#include <vector>

struct Netlist {
    struct Part { std::string value; std::map<int, std::string> pin; };
    std::map<std::string, Part> part;
    void load(const std::string &path) {
        std::ifstream f(path);
        std::string l;
        while (std::getline(f, l)) {
            std::stringstream s(l);
            std::string r, v, p, n;
            if (s >> r >> v >> p >> n) { part[r].value = v; part[r].pin[atoi(p.c_str())] = n; }
        }
        if (part.empty()) { fprintf(stderr, "no netlist in %s\n", path.c_str()); exit(1); }
    }
};

static double ohms(std::string v) { // "4k7", "10k", "0R", "49R9", "120R"
    double m = 1;
    for (auto &c : v) if (c == 'k' || c == 'R' || c == 'M') { m = c == 'k' ? 1e3 : c == 'M' ? 1e6 : 1; c = '.'; }
    return atof(v.c_str()) * m;
}

struct Module {
    enum Drive { Z = 0, LOW = 1, HIGH = 2 };
    const Netlist *nl = nullptr;
    std::map<std::string, int> id;
    std::vector<std::string> name;
    struct Res { int a, b; double r; };
    std::vector<Res> res;
    std::vector<std::vector<int>> at;           // resistors at each net
    std::vector<double> rail;                   // volts, or NAN
    std::vector<int> drv;                       // strong drive on each net
    double t = 0;                               // s since power
    bool power = false;
    int serial = 0;
    // analog nodes
    double v_dis = 3.0, v_wait = 0, tau_rise = 20e-9 / 2.2, tau_fall = 20e-9 / 2.2;
    int tx_on = 0, rx_on = 0, tx_on_seen = 0;
    double pa = 0, sw = 0, att_db = 31.75, chain = 0, ifa = 0;      // 0..1: amplifier's gain, switch (1 = receive), limiter 101, IF amplifier
    int c_pa_to_rx = 0;
    std::vector<std::string> log;

    int net(const std::string &n) {
        auto i = id.find(n);
        if (i != id.end()) return i->second;
        int k = (int)name.size();
        id[n] = k; name.push_back(n); rail.push_back(NAN); drv.push_back(Z); at.emplace_back();
        return k;
    }
    int pin(const char *ref, int p) { // the net on a chip's pin; an open pin gets a net of its own
        auto i = nl->part.find(ref);
        if (i == nl->part.end()) return net(std::string("no part ") + ref);
        auto j = i->second.pin.find(p);
        return j == i->second.pin.end() ? net(std::string("open ") + ref + "." + std::to_string(p)) : net(j->second);
    }
    double level(int n, int from = -1, int depth = 0) { // volts by the strongest: a rail, a driven pin, or resistors to somewhere
        if (!std::isnan(rail[n])) return rail[n];
        if (drv[n] == HIGH) return vdd();
        if (drv[n] == LOW) return 0;
        if (depth > 3) return NAN;
        double g = 0, s = 0;
        for (int k : at[n]) {
            if (k == from) continue;
            int o = res[k].a == n ? res[k].b : res[k].a;
            double v = level(o, k, depth + 1);
            if (!std::isnan(v)) { g += 1 / res[k].r; s += v / res[k].r; }
        }
        return g > 0 ? s / g : NAN;
    }
    bool high(int n, double th = 1.5) { double v = level(n); return !std::isnan(v) && v > th; }
    double vdd() { return power ? 3.0 : 0; }

    // ---- the chips on the bus
    struct Dev { int addr; std::function<bool(int, uint8_t)> write; std::function<uint8_t(int)> read; int cnt = 0; };   // (byte's place, value)
    std::vector<Dev> devs;
    int scl_pin = 0, sda_pin = 0;
    uint8_t ee[256], adc[256], tlim[16];
    uint16_t tmp[16];
    int ptr_ee = 0, ptr_tmp = 0, ptr_lim = 0, adc_op = 0, adc_reg = 0;
    double ee_busy = -1;
    double celsius = 25;
    uint8_t att_sr = 0;
    int att_clk = 0, att_le = 0;
    // the bus engine
    int l_scl = 1, l_sda = 1, st = 0, nbit = 0, sh = 0, dev = -1, rw = 0, pull = 0, place = 0;

    void build(const Netlist &n, int number) {
        nl = &n; serial = number;
        for (auto &p : n.part) {
            char k = p.first[0];
            bool two = p.second.pin.size() == 2;
            if (p.first.rfind("STUCK", 0) == 0) { rail[net(p.second.pin.at(1))] = atof(p.second.value.c_str()); continue; }   // a fault put in by tb/test_faults.py: a net held at so many volts
            if (two && k == 'R' && p.second.pin.count(1) && p.second.pin.count(2)) {
                Res r{net(p.second.pin.at(1)), net(p.second.pin.at(2)), std::max(0.01, ohms(p.second.value))};
                at[r.a].push_back((int)res.size()); at[r.b].push_back((int)res.size());
                res.push_back(r);
            }
        }
        // contacts of the module, INF-8074i table 1: 2 TX_FAULT 3 TX_DISABLE 4 SDA 5 SCL 6 MOD_ABS 7 RATE_SEL 8 LOS
        for (int p : {2, 3, 4, 5, 6, 7, 8}) pin("J1", p);
        rail[net("GND")] = 0;
        reset();
    }
    void unplug() { // out of the cage: everything forgotten but the identity
        uint8_t keep[256]; memcpy(keep, ee, sizeof ee); reset(); memcpy(ee, keep, sizeof ee);
        t = 0; power = false; v_dis = 3; v_wait = 0; tx_on = rx_on = 0; pa = sw = chain = ifa = 0; att_db = 31.75; att_sr = 0; st = pull = 0; ee_busy = -1; inv = 1;
    }
    void reset() {
        memset(ee, 255, sizeof ee); memset(adc, 0, sizeof adc); memset(tlim, 0, sizeof tlim); memset(tmp, 0, sizeof tmp);
        adc[0] = 0x81;                                                  // SYSTEM_STATUS wakes with BOR set
        tmp[1] = 0x0220; tmp[2] = 0x6000; tmp[3] = 0x8000; tmp[15] = 0x0117;
        tlim[3] = 1;                                                    // ONET8501P: AMP = 01, 600 mV
        devs.clear();
        if (addressed("U504", 4, 2)) devs.push_back({0x50, [this](int k, uint8_t v) { return ee_write(k, v); }, [this](int) { uint8_t v = ee[ptr_ee]; ptr_ee = (ptr_ee + 1) & 255; return v; }});
        if (addressed("U503", 7, 9) && adc_address() > 0) devs.push_back({adc_address(), [this](int k, uint8_t v) { return adc_write(k, v); }, [this](int k) { return adc_read(k); }});
        if (addressed("U505", 5, 2)) devs.push_back({tmp_address(), [this](int k, uint8_t v) { return tmp_write(k, v); }, [this](int k) { return tmp_read(k); }});
        if (addressed("U101", 9, 1)) devs.push_back({0x44, [this](int k, uint8_t v) { return lim_write(k, v); }, [this](int) { return ptr_lim < 16 ? tlim[ptr_lim++] : (uint8_t)0; }});
    }
    bool addressed(const char *ref, int vcc, int gnd) { // supplied, and on the module's bus?
        static const std::map<std::string, std::pair<int, int>> bus = {{"U504", {1, 3}}, {"U503", {13, 14}}, {"U505", {1, 6}}, {"U101", {15, 16}}};
        auto b = bus.at(ref);
        return pin(ref, vcc) == net("3V0") && pin(ref, gnd) == net("GND") && pin(ref, b.first) == pin("J1", 5) && pin(ref, b.second) == pin("J1", 4);
    }
    int adc_address() { return at[pin("U503", 11)].empty() ? 0x10 : -1; }           // ADDR open: 001 0000b (table 2)
    int tmp_address() { int a = pin("U505", 4); return a == net("GND") ? 0x48 : a == net("3V0") ? 0x49 : 0x4A; }
    bool ee_write(int k, uint8_t v) {
        if (t < ee_busy) return false;                                  // no answer while it writes
        if (k == 0) { ptr_ee = v; return true; }
        if (high(pin("U504", 5))) return true;                          // write protect: takes the byte, keeps nothing
        ee[ptr_ee] = v; ptr_ee = (ptr_ee & ~7) | ((ptr_ee + 1) & 7); ee_busy = t + 5e-3;
        return true;
    }
    bool adc_write(int k, uint8_t v) {
        if (k == 0) { adc_op = v; return v == 0x10 || v == 0x08 || v == 0x18 || v == 0x20 || v == 0x30 || v == 0x28; }
        if (k == 1) { adc_reg = v; return true; }
        if (k > 2 && adc_op != 0x28) return true;
        if (adc_op == 0x10 || adc_op == 0x30) return true;
        uint8_t &r = adc[(adc_reg + (adc_op == 0x28 ? k - 2 : 0)) & 255];
        if (adc_op == 0x08 || adc_op == 0x28) r = v; else if (adc_op == 0x18) r |= v; else if (adc_op == 0x20) r &= (uint8_t)~v;
        if ((adc[1] & 1)) { memset(adc, 0, sizeof adc); }               // GENERAL_CFG bit 0: reset
        return true;
    }
    static constexpr int gpio_pin[8] = {15, 16, 1, 2, 3, 4, 5, 6};      // ADS7128's AIN0/GPIO0 to AIN7/GPIO7
    double detector = 0.36; bool pattern = false; int adc_code = 0;     // volts at PA_DET; the code is being played
    uint8_t adc_read(int k) {
        if (adc_op != 0x10 && adc_op != 0x30) { // no register asked for: a conversion of the chosen channel, sampled as the reading begins, 12 bits first
            if (k % 2 == 0) { int ch = adc[0x11] & 15; double v = ch == 0 && !(adc[5] & 1) ? (pin("U503", 15) == pin("U202", 10) ? detector : 0) : 0; adc_code = std::min(4095, (int)(v / 3.0 * 4096)) << 4; return (uint8_t)(adc_code >> 8); }
            return adc_code & 255;
        }
        if (adc_op == 0x10 || adc_op == 0x30) {
            if (adc_reg == 0x0D) { uint8_t v = 0; for (int k = 0; k < 8; k++) if ((adc[5] >> k) & 1) v |= (uint8_t)(high(pin("U503", gpio_pin[k])) << k); adc_op = 0; return v; }
            uint8_t v = adc[adc_reg]; if (adc_op == 0x30) adc_reg++; else adc_op = 0; return v;
        }
        return 0;
    }
    bool tmp_write(int k, uint8_t v) {
        if (k == 0) { ptr_tmp = v & 15; return true; }
        if (k == 1) tmp[ptr_tmp] = (uint16_t)((tmp[ptr_tmp] & 0xFF) | (v << 8)); else if (k == 2) tmp[ptr_tmp] = (uint16_t)((tmp[ptr_tmp] & 0xFF00) | v);
        return true;
    }
    uint8_t tmp_read(int k) { tmp[0] = (uint16_t)(int16_t)lround(celsius / 0.0078125); uint16_t v = tmp[ptr_tmp]; if (ptr_tmp == 1) v |= 0x2000; return k & 1 ? v & 255 : v >> 8; }
    bool lim_write(int k, uint8_t v) { if (k == 0) { ptr_lim = v; return true; } if (ptr_lim < 12) tlim[ptr_lim] = v; ptr_lim++; return true; }

    // open-drain bus: hosts and chips only pull down. Returns whether the module pulls SDA.
    int held(const char *n) { auto i = id.find(n); return i == id.end() || std::isnan(rail[i->second]) ? -1 : rail[i->second] > 1.5; }
    int bus(int scl, int sda) {
        if (held("SCL") >= 0) scl = held("SCL");
        if (held("SDA") >= 0) sda = held("SDA");
        if (!power) { l_scl = scl; l_sda = sda; st = 0; pull = 0; return 0; }
        if (scl && l_scl && l_sda && !sda) { st = 1; nbit = 0; sh = 0; pull = 0; dev = -1; }                 // start
        else if (scl && l_scl && !l_sda && sda) { st = 0; pull = 0; }                                        // stop
        else if (st && scl && !l_scl) {                                                                      // rising edge: sample
            if (nbit < 8 && (st == 1 || rw == 0)) sh = (sh << 1) | sda;
            if (nbit == 8 && st == 2 && rw && sda) st = 3;                                                   // the host wants no more
            nbit++;
        } else if (st && !scl && l_scl) {                                                                    // falling edge: change
            pull = 0;
            if (nbit == 8) {
                if (st == 1) {
                    for (size_t k = 0; k < devs.size(); k++) if (devs[k].addr == (sh >> 1)) { if (dev >= 0) log.push_back("two chips at one address"); dev = (int)k; }
                    rw = sh & 1; place = 0;
                    if (dev >= 0 && devs[(size_t)dev].addr == 0x50 && t < ee_busy) dev = -1;
                    if (dev < 0) st = 0; else pull = 1;
                } else if (st == 2 && !rw) pull = devs[(size_t)dev].write(place++, (uint8_t)sh);
            } else if (nbit == 9) {
                nbit = 0; sh = 0;
                if (st == 1) st = 2;
                if (st == 2 && rw) { sh = devs[(size_t)dev].read(place++); pull = !((sh >> 7) & 1); }
            } else if (st == 2 && rw && nbit < 8) pull = !((sh >> (7 - nbit)) & 1);
        }
        l_scl = scl; l_sda = sda;
        return pull;
    }

    static double go(double v, double to, double dt, double tau) { return to + (v - to) * std::exp(-dt / tau); }

    // one step of dt seconds. dis: what the host's pin asks for on TX_DISABLE
    double pa_wait = 0, sw_wait = 0, ifa_wait = 0;
    void step(double dt, bool dis) {
        t += dt;
        power = t > ramp;
        rail[net3v0()] = vdd();
        // U503's outputs
        for (int k = 0; k < 8; k++) {
            int n = pin503[k];
            bool out = power && ((adc[5] >> k) & 1) && ((adc[7] >> k) & 1), v = (adc[0x0B] >> k) & 1;
            drv[n] = !out ? Z : v ? (((adc[9] >> k) & 1) ? HIGH : Z) : LOW;
        }
        // TX_DISABLE at the contact, then the gate U501: high only when both inputs are low
        v_dis = go(v_dis, dis ? vdd() : 0.05, dt, dis ? tau_rise : tau_fall);
        if (!std::isnan(rail[n_dis])) v_dis = rail[n_dis];
        bool a = n_dis == n501[0] ? v_dis > 1.5 : high(n501[0]), b = high(n501[1]);
        int on = power && !a && !b;
        drv[n501[2]] = !power ? Z : on ? HIGH : LOW;
        tx_on = high(n_pa);                                             // at the amplifier's enable pin, wherever that is wired
        // C505 is filled through D501 and emptied through R512
        double v = level(n501[2]);
        if (std::isnan(v)) v = 0;
        double target = v_wait < v - 0.3 ? v - 0.3 : v;
        if (diode == 0) target = v; else if (diode < 0) target = v_wait > v + 0.3 ? v + 0.3 : v;
        v_wait = go(v_wait, target, dt, (diode > 0 && v_wait < v - 0.3) || (diode < 0 && v_wait > v + 0.3) ? 30 * c_wait : r_wait * c_wait);
        if (!std::isnan(rail[n_wait])) v_wait = rail[n_wait];
        double u = n_502 == n_wait ? v_wait : level(n_502);
        if (u > vtp) inv = 0; else if (u < vtn) inv = 1;                // U502 with its hysteresis
        drv[n_rx] = !power ? Z : inv ? HIGH : LOW;
        rx_on = high(n_sw); rx_on2 = high(n_sw2); mix_on = high(n_mix);
        // the radio parts' own delays: half of the figure as dead time, the rest as a rise
        auto lag = [&](double &x, double &w, bool to, double up, double down) {
            double d = to ? up : down;
            if (to != (w > 0)) w = to ? 1e-12 : -1e-12;
            w += w > 0 ? dt : -dt;
            if (std::fabs(w) > d / 2) x = go(x, to ? 1 : 0, dt, d / 2 / 2.3);
        };
        lag(pa, pa_wait, tx_on, pa_up, pa_down);
        lag(sw, sw_wait, rx_on, 0.4e-6, 0.4e-6);
        lag(sw2, sw2_wait, rx_on2, 0.4e-6, 0.4e-6);
        lag(ifa, ifa_wait, power && !high(n_ifa), 0.6e-6, 1.4e-6);
        chain = power && !high(n_chain) && !(tlim[0] & 8) ? (tlim[3] & 3) == 3 ? 1.0 : (tlim[3] & 3) == 0 ? 0.33 : 0.67 : 0;
        // the amplifier's detector, TQP5525's plot at 5 V: volts against dBm; C209 and R209 and its own output behind it
        double dbm = pa * chain > 0.3 && pattern ? 19.5 - att_db + 20 * std::log10(pa * chain) : -30, idle = pa > 0.3 ? 0.36 : 0.0;
        static const double X[] = {-1, 0, 4, 8, 12, 16, 20, 24}, Y[] = {0, .003, .010, .030, .065, .130, .220, .370};
        double add = 0;
        for (int k = 0; k < 7; k++) if (dbm >= X[k]) add = Y[k] + (Y[k + 1] - Y[k]) * std::min(1.0, (dbm - X[k]) / (X[k + 1] - X[k]));
        detector = go(detector, idle + add, dt, 27e3 * 220e-12);
        // the attenuator's shift register: SI on CLK's rise, latched while LE is high, D0 first
        int ck = high(n_att[1]), le = high(n_att[0]);
        if (ck && !att_clk) att_sr = (uint8_t)((att_sr >> 1) | (high(n_att[2]) << 7));
        if (le && power) att_db = (att_sr & 127) * 0.25;
        att_clk = ck; att_le = le;
    }
    // looked up once
    double sw2 = 0, sw2_wait = 0; int rx_on2 = 0, mix_on = 0, n_sw2, n_mix, n_wait, n_502, diode = 0;
    int pin503[8], n501[3], n_dis, n_pa, n_rx, n_sw, n_ifa, n_chain, n_att[3], n30 = -1, inv = 1;
    double r_wait = 10e3, c_wait = 220e-12, vtp = 1.68, vtn = 1.0, pa_up = 0.4e-6, pa_down = 0.8e-6, ramp = 13e-3;
    int net3v0() { return n30; }
    void wire() {
        n30 = net("3V0");
        for (int k = 0; k < 8; k++) pin503[k] = pin("U503", gpio_pin[k]);
        bool six = nl->part.at("U501").value.find("1G57") != std::string::npos || nl->part.at("U501").value.find("1G58") != std::string::npos;
        nor_pins(six);
        n_dis = pin("J1", 3); n_pa = pin("U202", 5); n_rx = pin("U502", 4); n_sw = pin("U203", 6); n_ifa = pin("U401", 5); n_chain = pin("U101", 7);
        n_sw2 = pin("U301", 6); n_mix = pin("U304", 5); n_502 = pin("U502", 2);
        // what stands between the gate's output and the inverter: R512, D501 (1 is the stripe) and C505, wherever the netlist has them
        n_wait = net("RX_WAIT");
        r_wait = 1e9;
        for (int k : at[n_wait]) if ((res[k].a == n501[2]) != (res[k].b == n501[2])) r_wait = res[k].r;
        c_wait = nl->part.count("C505") && (pin("C505", 1) == n_wait || pin("C505", 2) == n_wait) ? 220e-12 : 5e-12;
        diode = !nl->part.count("D501") ? 0 : pin("D501", 1) == n_wait && pin("D501", 2) == n501[2] ? 1 : pin("D501", 2) == n_wait && pin("D501", 1) == n501[2] ? -1 : 0;
        n_att[0] = pin("U201", 16); n_att[1] = pin("U201", 17); n_att[2] = pin("U201", 18);
        if (pin("U502", 2) != pin("C505", 1) && pin("U502", 2) != pin("C505", 2)) log.push_back("U502 does not listen to C505");
        if (pin("U301", 6) != n_sw || pin("U304", 5) != n_sw) log.push_back("the two switches and the mixer do not share one enable");
    }
    // SN74LVC1G02: A 1, B 2, Y 4. SN74LVC1G57: Y 4 = In2 (pin 6) ? In1 (pin 1) : not In0 (pin 3), so In1 on ground makes a NOR of the other two
    void nor_pins(bool six) {
        n501[0] = pin("U501", six ? 3 : 1); n501[1] = pin("U501", six ? 6 : 2); n501[2] = pin("U501", 4);
        if (six && pin("U501", 1) != net("GND")) log.push_back("U501 is no NOR gate: its pin 1 is not on ground");
    }
};
