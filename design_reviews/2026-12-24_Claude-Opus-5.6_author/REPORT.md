# RabbitEars rev A: the author's own review, 2026-12-24

By the model that designed the board, written before any outside review of the finished board was read. Computed and read, nothing measured.

## What it found, all repaired

| # | Severity | Finding | Repair |
|---|---|---|---|
| 1 | High | The mixer's match as drawn (0.8 nH, 0.3 pF) would have lost 5.5 dB: the 4.4 mm of copper before it already does the work [sim] | links and no capacitor: 0.2 dB (`d9fd327`) |
| 2 | High | The EEPROM (U504) would have been soldered a quarter turn wrong on every module: the package's usual correction is not this part's | found by laying JLCPCB's drawing on the pads pin for pin (`mfg/make_release.py`), per-part correction |
| 3 | High | The board could not be ordered as it was: assembly on both sides wants 70 x 70 mm, bevelled contacts 50 mm, and the board is 53.3 x 11.4 | a panel of two with the contacts on its open edge (`gen/panel.py`) |
| 4 | Medium | Five ground vias stood in seven of the gold contacts, where the host's springs slide and rest | behind the contacts now; the build stops on any via among them |
| 5 | Medium | The four amplifiers' input capacitors (0.5 pF, the data sheet's) lost 0.4 to 1.1 dB each on this copper [sim] | 0.3 pF: 0.1 to 0.3 dB |
| 6 | Medium | The bare patch under the power amplifier was reserved in the placement and never drawn in the solder mask | drawn |
| 7 | Medium | The board could not enter its shell with the jack soldered on | open slot in the front wall, straight board sides |
| 8 | Low | Solder paste on the jack's pads: domes would have kept the jack off the board | none now |

## If the first modules do not work, the likely reasons, in order

1. **The host's side.** 5.0 Gb/s patterns with a clock that stays in phase over the slots, on an ECP5 with open tools, have not been shown by anybody here. A Xilinx board can play the
   pattern first (`docs/HOST_REQUIREMENTS.md`).
2. **The LO at the mixer.** The one-bit image is a weak line, -20 dBm out of the limiter, brought up by 26 dB. Each dB lost in the chain is a dB of LO. At -2 dBm the mixer has 4 dB to its lower
   limit [ds, to 5 GHz].
3. **Oscillation** that the solved copper does not show, through the 3.0 V rail that all four amplifiers share or through the chips' own reflections. Look with a spectrum analyser at a module with no pattern first.
4. **The power amplifier below 3.15 V** at the far end of a slot. The module has no test point at the amplifier's supply: probe C205.
5. **The jack by hand** on 0.57 mm shims: the centre pin or the ground legs not wetted.

## What this review cannot see

The makers' S-parameters (none is published), the mixer's noise at 3.3 V and 5.8 GHz, the latch in a real cage, and any error that the author's own models share with the design.
