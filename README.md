# RabbitEars

**An open 5.8 GHz radio in an SFP module, for keeping two clocks together through the air.** Plug one into each of two hosts, screw on a drone FPV antenna,
and the hosts measure the time between them by sending in turn both ways, while one of them flies.

> **Status, 2026-12-29: rev A is ordered. It is not tested.** No module exists yet: four assembled ones and six bare boards are being made. No module has been
> powered, nothing has been transmitted, and the shell has never been in a cage. Every figure on this page is computed, simulated or from a data sheet. What does run
> is the hosts' side: two ZCU102s and two Brain-1s, joined by plain SFP cables instead of modules.
> **Please do not build from these files** until the measured column below is filled in. The limiter, two on each module, is also no longer made.

| top | underside |
|---|---|
| <img src="docs/images/board_top.png" alt="Drawing of the board's top: contacts at the left, SMA antenna jack at the right"> | <img src="docs/images/board_bottom.png" alt="Drawing of the board's underside: SMA antenna jack at the left, contacts at the right"> |

KiCad's drawings, not photographs, of the board as it stands in `hardware/` (rev A.1). Parts without a 3D model show their bare pads. The SMA jack is soldered on by hand; its nut, which holds it to
the shell, is not drawn.

**One circuit, two boards.** The board in these files has been corrected since the order. The circuit and the schematic are the same for both.

| | Rev A | Rev A.1 |
|---|---|---|
| State | ordered 2026-12-24, being made | drawn, not ordered |
| Files | the tag `RabbitEars-revA`; what the factory got is in [`mfg/jlcpcb_order/`](mfg/jlcpcb_order/README.md) | `hardware/`, `mfg/release/` |
| Printed on it | no name | "RabbitEars A.1 2026-12", on the underside |
| Copper in front of the contacts | **a strip of ground that can short the host's 3.3 V: plug and unplug only with the host's power off** | none |
| Else | | shorter supply to the second limiter, nearer grounds, [all of it](mfg/jlcpcb_order/README.md) |

## What it is

- **A radio head and nothing more.** It has no FPGA and no oscillator: the host's own transceiver is the modem. It plays one-bit patterns whose spectrum has the
  5.8 GHz signal in it, and the module filters, amplifies and switches.
- **It does not work in an ordinary White Rabbit switch.** The host needs a 5.0 or 2.5 Gb/s transceiver behind its SFP cage and the gateware in this repository.
  A module for unmodified switches would be a later board.
- **One antenna and one carrier, the two directions in turn,** so that reflections and the antenna's own phase cancel in the clock.
- **It is silent until told otherwise.** It transmits only if software has armed it over I2C and the host holds TX_DISABLE low.

## How it works

[![Block diagram: the host's pattern goes through the common chain to the transmitter and the antenna; what the antenna hears goes through the receiver and back to the host as one bit](docs/images/schematic.png)](docs/schematic.pdf)

The first page of the schematic. **[All seven pages as a PDF](docs/schematic.pdf)**: every section says what it does, why it is done that way, and what level to expect on the wire.

## What is expected, and what was measured

| | computed | measured |
|---|---|---|
| Carrier | 5812.5 MHz | |
| Power at the antenna jack | +17 dBm with typical parts, settable about 30 dB down | |
| Receiver's noise figure | 5 dB; 8 with the noise at the image frequency | |
| Timing noise at 1 km, two 2 dBi antennas | 0.12 ps in a 1 kHz loop | |
| Clock error, the target | 5 ps rms, 20 ps over a flight | |
| Supply at 3.3 V | 550 mA transmitting, 298 mA receiving | |
| Size | board 53.3 x 11.4 mm, shell 15.3 mm wide outside the cage | |

The noise allows the 5 ps. Whether the 20 ps holds depends on how far the parts' delay drifts with temperature, which no data sheet says. That is the first thing to
measure. [`PLAN.md`](PLAN.md), section 8, lists what else is open.

## The hosts

| Host | State of its gateware |
|---|---|
| Opal Kelly Brain-1 with the SZG-DUALSFP pod, 2.5 Gb/s | runs on two boards since 2026-12-25, over plain SFP cables; not yet with a module. Its receivers must have their thresholds set at each start, or they may not hear a module: the program does it (2026-12-29) |
| AMD ZCU102, 5.0 Gb/s | the same |
| ECP5-white-rabbit, an open node on open tools, 5.0 Gb/s | a board of its own, designed; has not run |

With modules the gateware has run only in simulation, against a model of this board made from its own netlist. What the four boards did over cables is in
[`bringup/BRINGUP_LOG.md`](bringup/BRINGUP_LOG.md). [`docs/HOST_REQUIREMENTS.md`](docs/HOST_REQUIREMENTS.md) says what
any other host must give.

## Where to read

| For | Read |
|---|---|
| how it works, and what was decided | [`PLAN.md`](PLAN.md) |
| the circuit | [`docs/schematic.pdf`](docs/schematic.pdf), `hardware/RabbitEars.kicad_pro` in KiCad 10, or [`gen/circuit.py`](gen/circuit.py), with the reasons beside the parts |
| what was sent to the factory | [`mfg/jlcpcb_order/`](mfg/jlcpcb_order/README.md) |
| the newest Gerber, parts and placement files, rev A.1 | [`mfg/release/`](mfg/release/) |
| the milled shell | [`mech/ORDER.md`](mech/ORDER.md) |
| switching it on for the first time | [`docs/BRINGUP.md`](docs/BRINGUP.md) |
| what has been measured, on the hosts so far | [`bringup/BRINGUP_LOG.md`](bringup/BRINGUP_LOG.md) |
| putting this radio onto another board | [`docs/COPY_ONTO_A_BOARD.md`](docs/COPY_ONTO_A_BOARD.md) |
| gateware, simulator and the bench's command line | [`gateware/README.md`](gateware/README.md) |
| the 5.8 GHz copper, solved as laid | [`sim/field/README.md`](sim/field/README.md) |
| what outside reviewers found | [`design_reviews/README.md`](design_reviews/README.md) |

The schematic, the board and the order's files are made by the Python in `gen/` and `mfg/`; [`AGENTS.md`](AGENTS.md) says which checks to run after a change.

## Before anyone transmits

This is an experimental transmitter and holds no approval. The rules for 5725 to 5850 MHz differ by country, and the patterns, the power and the antenna all count.
`PLAN.md`, section 8, item 10 has our reading of the American rules; it is not legal advice. Work into a cable or a load first.

## Licence and credit

CERN-OHL-P-2.0 for the hardware, MIT for the software: [`LICENSE`](LICENSE).

Designed by Jason Gallicchio and Claude (Anthropic). Every prompt and response is in [`CLAUDE_CODE_CHAT.md`](CLAUDE_CODE_CHAT.md).
"White Rabbit" is a mark of the White Rabbit Collaboration, which has neither tested nor approved this board.
