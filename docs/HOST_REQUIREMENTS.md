# What RabbitEars needs from the board it plugs into

RabbitEars is a 5.8 GHz radio in an SFP module. It has no FPGA and no oscillator: the host's own
transceiver plays the radio signal as a one-bit pattern, and takes the received signal back as one
bit. So the host's cage, clock and FPGA are half of the radio. This page says what that half must
do. It was written for the ECP5 White Rabbit node (`~/pcbs/ECP5-white-rabbit`) and applies to any
host.

**These are hard requirements from Jason for the ECP5 node's rev A.** His words, 2026-12-23
(Prompt 2 in `CLAUDE_CODE_CHAT.md` here): "Yes, pass your ECP5 requirements to the other agent as
a hard requirement from me."

Version 5, 2026-12-24 (version 1 was sent at about 22:45). Changes are listed at the end. Numbers marked (est.) come from a
budget, not a data sheet, and may only get easier.

## The nine requirements

| # | Requirement | Why |
|---|---|---|
| H1 | **Each cage on its own dual.** One SFP cage on DCU0 and the other on DCU1. The radio goes in the DCU1 cage; that cage must still work as an ordinary fibre port | A dual has one transmit PLL for both its channels (TN-02206 1.8, sections 8.2 and 8.3). The radio lane runs at 5 Gb/s while the fibre runs at 1.25. The 45F and the 85F have both duals in the 381-ball package; the 25F does not |
| H2 | **DCU1's reference clock is phase-locked to the node's steered main oscillator, and gives a 5.0 Gb/s line rate:** 200 MHz x25 or 250 MHz x20 on the dedicated EXTREF1 pins, from a clean source outside the FPGA. The same two clocks also give 4.0 Gb/s (x20, x16), the fallback for bench work. **3.75, 3.125 and 2.5 Gb/s do not work** | The radio's carrier is this clock times a ratio of integers, so the carrier's phase *is* the node's time. A one-bit pattern repeats its spectrum about every multiple of the line rate. At 5.0 Gb/s the nearest copy of the 5787.5 MHz carrier is 1.6 GHz away, and the module's filters remove it. At 4.0 it is 425 MHz away and the output misses the FCC's 20 dB out-of-band limit (simulated: -11 dB). At 3.75 it is at 5462.5 MHz, inside every 5 GHz filter's passband and as strong as the signal. A 100 or 125 MHz reference cannot reach 4.0 Gb/s: the largest multiplier is x25 |
| H3 | **That reference's jitter: 0.5 ps rms or less, 1 kHz to 20 MHz**, and its phase against the main oscillator the same after every power-up, or measured by the board | 0.5 ps is 1 degree of the carrier. A phase that is new at each start would be read as time |
| H4 | **The radio cage's RD pair reaches two places:** the DCU1 receiver, and an ordinary LVDS input pair of the FPGA with a double-data-rate input register (IDDRX2F) that runs at 800 Mb/s or more. Use a small 1:2 buffer beside the cage, not a stub | What comes back is not NRZ data. It is a square wave near 200 MHz (100 to 300 MHz) whose edges carry the received phase. The ECP5's clock recovery would chase it: its guide has no way to hold the recovery on the reference; after a loss of lock it always returns to the data (TN-02206 section 8.8). The DCU has a bypass from the input buffer to the fabric (RXD_LDR, section 8.30), which is worth trying first in gateware, but no speed is given for it |
| H5 | **Every side-band line of the radio cage on its own FPGA pin, 3.3 V, with a series resistor and no transistor in between:** TX_DISABLE, RS0, RS1, TX_FAULT, RX_LOS, MOD_ABS, SCL, SDA. **TX_DISABLE must be driven both high and low, with edges under 100 ns at the cage** | TX_DISABLE is the transmit/receive switch: it changes every 100 µs or so, thousands of times a second. An open-drain transistor with a pull-up is too slow. SDA and SCL need 400 kHz |
| H6 | **3.3 V at the radio cage: 600 mA continuous and in 100 µs steps, 3.20 to 3.45 V at the cage's contacts.** VccT and VccR each through its own inductor of 0.1 ohm or less, with 100 µF or more after them | The transmitter's amplifier turns on and off with the slots. The step must not move the oscillator's supply: feed the cage from the switching 3.3 V, never from the clocks' quiet rail. An SFP host promises only 300 mA (1 W); this module declares Power Level II (1.5 W) (est.) |
| H7 | **The TD and RD pairs good to 6 GHz:** an SFP+ connector and cage (not SFP), 100 ohm pairs, no AC-coupling capacitors on the host (they are in the module, by the SFP rules), no stubs, and at most 2 dB of loss at 5.8 GHz from the FPGA's ball to the cage | The module remakes the edges with a limiting amplifier, but it can only keep the timing it is given |
| H8 | **The DCU1 transmit word clock goes to the DDMTD** (one more input of the phase detector) | The transmit FIFO's delay changes at each reset when 2:1 gearing is used (DroneChirp-ECP5's gateware README, section 4), and 5 Gb/s needs that gearing. The node must know where its pattern starts to a fraction of 86 ps. The module can also loop its own transmitter to its receiver, which measures the whole path |
| H9 | **Gateware, no change to the board: be quiet around each switch, and disarm before a reset.** (a) From 1 µs before to 1 µs after TX_DISABLE falls, and from 1 µs before it rises until 1 µs after, play a pattern with nothing near 5.8 GHz: 1010... at 5 Gb/s, whose lines are at 2.5 and 7.5 GHz. (b) Use what is received only from 4 µs after TX_DISABLE rises. (c) Before the FPGA is reconfigured or reset, write ARM_N high over I2C, or cut the cage's 3.3 V; and TX_DISABLE must rest high, never low, while the FPGA has no configuration | (a) The power amplifier takes up to 0.8 µs to turn off and asks for its input to be removed first (TQP5525 sheet, page 2), and the receive slot's tone at 5575 MHz must never reach the antenna. (b) The module holds its receiver off for 1.5 to 3 µs after a transmit slot, until that amplifier is silent (computed). (c) Arming is a bit in a chip of the module: it outlives a host's reset. The module's own pull-up on TX_DISABLE is 4.7 k, which wins against the ECP5's pull-down (up to 150 µA) in an unconfigured FPGA; a stronger pull-down on the host's board would not be safe |

## Useful, not required

- **Leave the space in front of the radio cage clear:** 40 mm out from the panel, 20 mm wide and
  20 mm high, for the module's nose, its SMA nut and a wrench. The neighbouring cage stays usable:
  the module is no wider than an SFP.
- **A thermistor or digital sensor beside DCU1.** The transmit driver's delay is inside the
  measurement on the transmit side and nothing in the exchange can see it drift.
- **Room in the FPGA for the radio's logic:** two pattern players of a few thousand bits (block
  RAM), a one-bit correlator for the received signal, and a 1 kHz loop. Small beside the White
  Rabbit core; a count will follow with the gateware.

## What the module does not care about: 10 MHz, 125 MHz or both

Jason asked on 2026-12-24 for at least 10 MHz and 125 MHz at the node's jacks. Nothing in the module
depends on which reference the node takes in or gives out: it has no oscillator, and its carrier and
local oscillator are made from the host's 5.0 Gb/s lane. H1 to H9 stand as they are, as long as the
250 MHz (or 200 MHz) of H2 stays.

- **The link's targets are times, so they are the same at both jacks:** 5 ps rms and 20 ps over a
  flight. In phase, 5 ps is 0.02 degrees at 10 MHz and 0.2 degrees at 125 MHz.
- **Make the 125 MHz as the 10 MHz is made:** a pattern from the FPGA, retimed by a flip-flop on the
  250 MHz oscillator. A free-running divide by 2 can start in two phases 4 ns apart, and at a 125 MHz
  jack that is a 4 ns step in time which this link neither sees nor corrects. A retimed pattern is
  where the FPGA put it, so its edge can be tied to the 1 pps (125 000 000 whole periods in a second).

## How the node uses it

- **Transmit slot (about 100 µs):** TX_DISABLE low. The DCU1 lane plays the coded carrier. At
  5.0 Gb/s a tone at 787.5 MHz in the pattern has its image at 5787.5 MHz, which is what the
  module filters out and sends.
- **Receive slot:** TX_DISABLE high. The lane plays a steady tone whose image is the module's
  local oscillator, about 200 MHz from the carrier. The received signal comes back on RD, moved
  down to about 200 MHz and squared up to one bit.
- **At power-up and in a host that does not know it, the module sends nothing.** It transmits only
  after a command over I2C *and* with TX_DISABLE low.
- **Identity:** an ordinary SFP EEPROM at I2C address 0x50, with a vendor name that tells the host
  this is a radio.
- **TX_FAULT reads "fault" on a new module** until the bring-up software has set one bit in the
  thermometer's own memory. After that it means "too hot".

## Changes

| version | when | what |
|---|---|---|
| 1 | 2026-12-23, about 22:45 | first |
| 2 | 2026-12-23, later the same evening | H2: 5.0 Gb/s is the working rate, 4.0 is a bench fallback only, and **3.75 is withdrawn** (version 1 wrongly said it works). The reference clocks asked for, 200 or 250 MHz, are the same |
| 3 | 2026-12-23, about 23:15 | H6: an upper limit, 3.45 V at the contacts (the module's IF amplifier is rated to that). Nothing else. For information: the module does not ground contact 9, so an SFP+ host may drive RS1 |
| 4 | 2026-12-23, about 23:45 | H9 is new: three rules for the gateware, found by an independent review of the module's circuit. H1 to H8 are unchanged, and the node's board needs nothing new if its TX_DISABLE line has no pull-down of its own |
| 5 | 2026-12-24, about 03:50 | no requirement changed; a section says that 10 MHz and 125 MHz jacks are both fine, and how to make the 125 MHz |
