# The module's radio copied onto another board

2026-12-26. Written because DroneChirp-ECP5's next revision may carry this radio, as a module in a cage or as its chips. **Do not copy anything before the modules have been measured**
([`BRINGUP.md`](BRINGUP.md), section 6b): the copy starts from the module as it is then. Nothing here is measured.

## Copper: what carries over to 8 layers, 1.6 mm (JLC08161H-7628)

The module is on JLC06101H-7628A. For a line on the top over a solid In1 only one thing differs: 0.2104 mm of 7628 instead of 0.2084.

| Width, ground 0.20 mm beside it | Module | 8 layers |
|---|---|---|
| 0.22 mm | 58.0 ohm | 58.2 |
| 0.25 mm | 54.9 | 55.1 |
| 0.28 mm | 52.2 | 52.4 |
| 0.30 mm | 50.6 | 50.8 |
| 0.32 mm | 49.0 | 49.2 |

(`sim/line_other_stack.py`, two dimensions.)

- **Carries over as it is:** every line on the top, every chip's and filter's land pattern, the two 5 Gb/s pairs, and the matches (the mixer's, the amplifiers' 0.3 pF). On four conditions: In1 is ground without a gap
  under all of it, the parts stand at the same distances, the ground on the top and its vias are copied with them, and the solder mask is the same.
- **Solve again:**
  - **the antenna jack and its launch.** The ground is cut away under the pad through all inner layers, down to the bottom, so it depends on the whole thickness. Amphenol's 132289 is drawn for a 1.57 mm board: it suits 1.6 mm better than our 1.0 mm;
  - **the loops under a cover.** Leaks and loops were solved for this shell and for no shell; a shield can is another room;
  - **the heat** of the power amplifier: longer vias, but more copper (`sim/heat.py`).
- **Lay out anew, nothing to solve at 5.8 GHz:** the supplies (3.3 V, and the quiet 3.0 V, on In2 here), the control lines on In3 and the bottom, the IF's middle on the bottom (187.5 MHz).
- **Falls away:** the SFP contacts and the cuts in In1 under them.
- **A last check** of the copied copper in three dimensions, windows w1 to w6 (`sim/field/README.md`): each takes 1 to 3 minutes a port.

## Parts at the end of their life

| Part | State | For a copy |
|---|---|---|
| Limiters U101, U402: TI ONET8501P | TI's notice of 2025-11-10: last orders 2025-12-07, last shipments 2026-12-07 | **must be replaced,** or bought from leftovers. Nearest: TI ONET1151P, same package and pins, but 13 and 14 must stay open (they set the bandwidth on ours), edges 30 ps instead of 25 (typical), 820 mV out at most instead of 900 (typical), about 33 dB of gain instead of 40 [ds]. **Not tried.** JLCPCB had none of either on 2026-12-29. A copy that is to be made soon: buy two a radio and two spare from leftovers, before the first module is measured if a request goes out anyway |
| Filters FL101, FL102, FL301: TDK DEA165538BT-2236B1-H | TDK's sheet: "not recommended for new design"; still sold (2980 free at JLCPCB on 2026-12-29, 3051 six days before) | **keep it** and buy the copy's need together with the order. No replacement found, see below |
| Mixer's balun T301: TDK HHM1752A2 | the same words on its sheet; 3921 free at JLCPCB on 2026-12-29 | keep it, buy it early |
| Antenna filter FL201: TDK DEA165538BT-2263A1-H | **no such mark on its sheet** (June 2018) | keep |

- **What a new filter for the chain must do:** pass 5437.5 to 5812.5 MHz with about 1.2 dB or less, and hold back at least 20 dB at 4187.5 MHz (the carrier pattern's copy) and 4375 MHz (the oscillator pattern's copy). The second is
  what rules out the usual Wi-Fi filters: the antenna filter 2263A1 loses only some 3 dB at 4.5 GHz [ds, curve], TDK's DEA165538BT-2208F1 6.5 dB typical from 4.0 to 4.5 GHz [ds].
- The other chips have not been checked for such notices. The mixer LTC5510 (24 free, and 18 under a second code, C688646) and the amplifier TQP5525 (95) were thin at JLCPCB on 2026-12-29, and the coil of 82 nH, LQW15AW82NG80D, had run out:
  LQG15HS82NJ02D may stand in, with 1.2 ohm instead of 0.87; not checked in the circuit.

## The returned signal on an ECP5

- **Any pair on the left or right side will do** (banks 2, 3, 6, 7), A/B or C/D. The top banks will not: they lack the 4:1 input register IDDRX2F and the inner 100 ohm [Lattice TN-02035, TN-02032].
- **No clock relation to the signal,** and no clock pin: it is a noisy square wave near 187.5 MHz, sampled as it comes. **But the sampling clock must come from the same oscillator as the transmitting lane,** in a fixed ratio to its
  125 MHz word clock. The gateware takes 4 samples a word, 500 Mb/s (`gateware/rtl/re_lane.v`); the limit is 800 Mb/s in speed grade -8.
- **After the capacitors the pair needs a bias** in the input's range: an LVDS input brings none of its own [from general knowledge, check the data sheet].
- **On a board of one's own the transceiver's receiver is not needed.** Our gateware for the ECP5 reads the LVDS input only. H4 asks for both because a cage must also take a fibre module. So the limiter can go straight to the pair, without
  the 1:2 buffer, and only the transmitting half of the lane is used.
