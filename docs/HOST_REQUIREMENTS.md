# What RabbitEars needs from the board it plugs into

RabbitEars is a 5.8 GHz radio in an SFP module. It has no FPGA and no oscillator: the host's own
transceiver plays the radio signal as a one-bit pattern, and takes the received signal back as one
bit. So the host's cage, clock and FPGA are half of the radio. This page says what that half must
do. It was written for the ECP5 White Rabbit node (`~/pcbs/ECP5-white-rabbit`) and applies to any
host.

**These are hard requirements from Jason for the ECP5 node's rev A.** His words, 2026-12-23
(Prompt 2 in `CLAUDE_CODE_CHAT.md` here): "Yes, pass your ECP5 requirements to the other agent as
a hard requirement from me."

Version 17, 2026-12-29 (version 1 was sent at about 22:45). Changes are listed at the end. Numbers marked (est.) come from a
budget, not a data sheet, and may only get easier.

## The eleven requirements

| # | Requirement | Why |
|---|---|---|
| H1 | **Each cage on its own dual.** One SFP cage on DCU0 and the other on DCU1. The radio goes in the DCU1 cage; that cage must still work as an ordinary fibre port | A dual has one transmit PLL for both its channels (TN-02206 1.8, sections 8.2 and 8.3). The radio lane runs at 5 Gb/s while the fibre runs at 1.25. The 45F and the 85F have both duals in the 381-ball package; the 25F does not |
| H2 | **DCU1's reference clock is phase-locked to the node's steered main oscillator, and gives a 5.0 Gb/s line rate:** 200 MHz x25 or 250 MHz x20 on the dedicated EXTREF1 pins, from a clean source outside the FPGA. The same two clocks also give 4.0 Gb/s (x20, x16), the fallback for bench work. **3.75 and 3.125 Gb/s do not work; 2.5 does, with a pattern searched for it** (corrected in version 7) | The radio's carrier is this clock times a ratio of integers, so the carrier's phase *is* the node's time. A one-bit pattern repeats its spectrum about every multiple of the line rate. At 5.0 Gb/s the nearest copy of the 5812.5 MHz carrier is 1.6 GHz away, and the module's filters remove it. At 4.0 it is some 400 MHz away, and a plain pattern misses the FCC's 20 dB out-of-band limit (simulated: -11 dB); a searched one meets it (-24 dB). At 2.5 Gb/s a searched pattern gives -24.4 dB. At 3.75 the copy is near 5440 MHz, inside every 5 GHz filter's passband and as strong as the signal. A 100 or 125 MHz reference cannot reach 4.0 Gb/s: the largest multiplier is x25 |
| H3 | **That reference's jitter: 0.5 ps rms or less, 1 kHz to 20 MHz**, and its phase against the main oscillator the same after every power-up, or measured by the board | 0.5 ps is 1 degree of the carrier. A phase that is new at each start would be read as time |
| H4 | **The radio cage's RD pair reaches two places:** the DCU1 receiver, and an ordinary LVDS input pair of the FPGA with a double-data-rate input register (IDDRX2F) that runs at 800 Mb/s: that is its limit, and only in the -8 speed grade. Use a small 1:2 buffer beside the cage, not a stub. **Do not gate on RX_LOS and do not wait for a clean clock: at range this is a noisy one-bit stream, and the correlator finds the signal in it** | What comes back is not NRZ data. It is a square wave at 187.5 MHz (130 to 250 with the filter's skirts) whose edges carry the received phase. At 1 km the signal is weaker than the noise beside it (computed), so most single edges are noise. The ECP5's clock recovery would chase it: its guide has no way to hold the recovery on the reference; after a loss of lock it always returns to the data (TN-02206 section 8.8). The DCU has a bypass from the input buffer to the fabric (RXD_LDR, section 8.30), which is worth trying first in gateware, but no speed is given for it |
| H5 | **Every side-band line of the radio cage on its own FPGA pin, 3.3 V, with a series resistor and no transistor in between:** TX_DISABLE, RS0, RS1, TX_FAULT, RX_LOS, MOD_ABS, SCL, SDA. **TX_DISABLE must be driven both high and low, with edges of about 20 ns or less at the cage's contact** (up to version 5: under 100 ns) | TX_DISABLE is the transmit/receive switch: it changes every 100 µs or so, thousands of times a second. An open-drain transistor with a pull-up is too slow, and a slow edge into the module's logic gate can switch it more than once. SDA and SCL: 100 kHz to read the identity, as for any SFP, then up to 400 kHz, with pull-ups that meet the bus's rise time at that speed |
| H6 | **3.3 V at the radio cage: 650 mA continuous and in 100 µs steps, 3.20 to 3.45 V at the cage's contacts; aim at 3.35 V.** The cage and the FPGA pins that drive it lose power together. VccT and VccR each through its own inductor of 0.1 ohm or less, with 100 µF or more after them | The transmitter's amplifier turns on and off with the slots. The step must not move the oscillator's supply: feed the cage from the switching 3.3 V, never from the clocks' quiet rail. The module takes about 550 mA sending and 300 receiving, 1.4 W on average, and up to 635 while sending with every chip at its maximum (est.), which is 2.1 W for that slot. An SFP host promises only 300 mA (1 W); this module declares Power Level III (2 W). A driven pin feeding a module without power would push current through its protection diodes |
| H7 | **The TD and RD pairs good to 6 GHz:** an SFP+ connector and cage (not SFP), 100 ohm pairs, no AC-coupling capacitors on the host (they are in the module, by the SFP rules), no stubs, and at most 2 dB of loss at 5.8 GHz from the FPGA's ball to the cage. **TD between 500 and 1200 mV peak to peak, differential, at the cage, and still (no pattern) until 50 ms after the cage's 3.3 V is up** | The module remakes the edges with a limiting amplifier, but it can only keep the timing it is given. Its supplies rise slowly, about 13 ms, and no maker promises that its input may be driven before that |
| H8 | **The DCU1 transmit word clock goes to the DDMTD** (one more input of the phase detector) | The transmit FIFO's delay changes at each reset when 2:1 gearing is used (DroneChirp-ECP5's gateware README, section 4), and 5 Gb/s needs that gearing. The node must know where its pattern starts to a fraction of 86 ps. **Withdrawn: up to version 5 this said that the module can loop its transmitter back to its receiver. It cannot:** sending turns the receiver off. Calibrate a pair against each other over a known cable and attenuators |
| H9 | **Gateware, no change to the board: be quiet around each switch, and disarm before a reset.** (a) From 1 µs before to 1 µs after TX_DISABLE falls, and from 1 µs before it rises until 1 µs after, play a pattern with nothing near 5.8 GHz: 1010... at 5 Gb/s, whose lines are at 2.5 and 7.5 GHz. (b) Use what is received only from 4 µs after TX_DISABLE rises. (c) Before the FPGA is reconfigured or reset, write ARM_N high over I2C, or cut the cage's 3.3 V; and TX_DISABLE must rest high, never low, while the FPGA has no configuration. (d) Reset the transmitters only through `re_core`'s register 008, with GATE = 1 (its default), and load the radio's patterns again afterwards (`Host.load()`). After a loss of the word clock that did not come from there, load the FPGA again | (a) The power amplifier takes up to 0.8 µs to turn off and asks for its input to be removed first (TQP5525 sheet, page 2), and the receive slot's tone at 5625 MHz must never reach the antenna. The antenna switch needs up to 0.5 µs, no less than the amplifier takes to turn on: full power in that moment could reach the first receive amplifier above its +1 dBm limit (computed). Do not shorten the 1 µs. (b) The module holds its receiver off for 1.5 to 3 µs after a transmit slot, until that amplifier is silent (computed). (c) Arming is a bit in a chip of the module: it outlives a host's reset. The module's own pull-up on TX_DISABLE is 4.7 k, which wins against the ECP5's pull-down (up to 150 µA) in an unconfigured FPGA; a stronger pull-down on the host's board would not be safe. (d) A block RAM that is read while its clock glitches loses words for good, write enable low or not: ECP5-white-rabbit measured 959 wrong words on an LFE5U-25F on 2026-12-29, and none with the read port off. The correlators' sine tables come with the bitstream and nothing writes them again; one wrong word is a small phase error that no alarm shows. The core stops those reads first |
| H10 | **Software, no change to the board: arm in this order.** (a) TX_DISABLE high. (b) In the ADS7128 (U503), write the output values **first** (ARM_N and CHAIN_OFF high, attenuator lines low), and only then make those pins push-pull outputs: its output register wakes as 0, so an output made first **arms the module**. (c) Attenuator at its greatest setting. (d) Limiter U101's registers for its full output swing (AMP = 11), then CHAIN_OFF low. (e) The TMP117 thermometer, if its own memory does not hold them yet: bits POL and T/nA of its configuration, high limit 80 °C, low limit 70 °C. (f) ARM_N low last, **the first time with CHAIN_OFF high and the attenuator at its end, and read TX_ON (GPIO7) at once: it must be low while TX_DISABLE is high.** If not, ARM_N and CHAIN_OFF high again and stop. To disarm: TX_DISABLE high, then ARM_N high. When anything looks wrong: TX_DISABLE, ARM_N **and CHAIN_OFF** high | The module radiates only when ARM_N and TX_DISABLE are both low. This order keeps one of them high until everything else is right |
| H11 | **Gateware: make the exchange symmetric in time.** Take each direction's phase as a line through several slots and compare both at one epoch, or order the slots so that their middles coincide (A, B, B, A). Allow for the flight time, 3.3 µs a kilometre, in the slots' edges. Leave the attenuator alone while timing. **Correct the code as well as the carrier for the time in flight:** the two clocks run apart by (rate x path / 2) meanwhile. **Keep the slots in line all the time,** not once: move them after every measurement by what the clocks' rate says. **Close the loop that follows the other clock on the host itself, every few ms,** not in a program at the other end of a network (version 10). **The word count must begin again on a whole code,** at 2^40 - 3776 words and not at 2^40 (gateware version 3, version 12). **Give no time while either side does not hear the code** (version 13) | At 30 m/s the path changes by 100 ps in 1 ms: slots 100 µs apart that are simply subtracted are wrong by 5 ps. Each attenuator step has its own delay. In flight: 34 ps at 1 km and 20 ppm, enough to pick the wrong one of the carrier's 86 ps steps. Slots: 20 ppm use up their margins in 0.2 s. The loop: two free crystals ran apart by 0.34 chips rms (11 ns) in 200 ms, a ZCU102 against a Brain-1, and a lost packet silences a network for as long: 18 lost links in a night |

## Which drifts cancel, and which do not

Two-way transfer removes the path between the antennas. **It does not remove a drift inside one
module or one host.** Whatever is shared by sending and by making the local oscillator (the host's
serializer, the module's limiter, its two filters and two amplifiers) enters both directions. It does
not cancel, because a delay there makes that module's whole clock late: **6 ps of drift in one
module's shared path is 5.9 ps of clock error** (half of 1 + 5625/5812.5). Only what both ends
drift alike is removed. So:

- Keep both modules and both transceivers at steady temperatures, log the module's thermometer and
  the host's, and expect to need a temperature correction. (On the ECP5 node that is U506, address 0x4A, on the
  board 7 to 8 mm from DCU1's balls; it measures the board there and not the chip. On the module the thermometer
  stands 6 mm from the power amplifier and 17 to 32 mm from the shared path. How well either follows is to be measured.)
- An experiment for the gateware, not a requirement: the local oscillator above the carrier, at
  6000 MHz, gives the mixer about 3.6 dB more drive and slightly less noise (computed), and turns the
  sign of the received phase over. It does not help the drift: the same 6 ps would be 6.1.

## Useful, not required

- **Leave the space in front of the radio cage clear:** 40 mm out from the panel, 20 mm wide and
  20 mm high, for the module's nose, its SMA nut and a wrench. The neighbouring cage stays usable:
  the module is no wider than an SFP. Its shell alone reaches 13.95 mm out of the cage, where the SFP agreement recommends 12.7 at most
  (INF-8074i, table 4, AV): a bezel made to that figure needs the 1.25 mm.
- **A thermistor or digital sensor beside DCU1.** The transmit driver's delay is inside the
  measurement on the transmit side and nothing in the exchange can see it drift.
- **Room in the FPGA for the radio's logic:** two pattern players of a few thousand bits (block
  RAM), a one-bit correlator for the received signal, and a 1 kHz loop. Small beside the White
  Rabbit core; a count will follow with the gateware.

## What the module does not care about: 10 MHz, 125 MHz or both

Jason asked on 2026-12-24 for at least 10 MHz and 125 MHz at the node's jacks. Nothing in the module
depends on which reference the node takes in or gives out: it has no oscillator, and its carrier and
local oscillator are made from the host's 5.0 Gb/s lane. The requirements stand as they are, as long as the
250 MHz (or 200 MHz) of H2 stays.

- **The link's targets are times, so they are the same at both jacks:** 5 ps rms and 20 ps over a
  flight. In phase, 5 ps is 0.02 degrees at 10 MHz and 0.2 degrees at 125 MHz.
- **Make the 125 MHz as the 10 MHz is made:** a pattern from the FPGA, retimed by a flip-flop on the
  250 MHz oscillator. A free-running divide by 2 can start in two phases 4 ns apart, and at a 125 MHz
  jack that is a 4 ns step in time which this link neither sees nor corrects. A retimed pattern is
  where the FPGA put it, so its edge can be tied to the 1 pps (125 000 000 whole periods in a second).

## How the node uses it

- **Transmit slot (about 100 µs; 128 in our gateware):** TX_DISABLE low. The DCU1 lane plays the coded carrier. At
  5.0 Gb/s a tone at 812.5 MHz in the pattern has its image at 5812.5 MHz, which is what the
  module filters out and sends.
- **Receive slot:** TX_DISABLE high. The lane plays a steady tone whose image is the module's
  local oscillator, 187.5 MHz from the carrier. The received signal comes back on RD, moved
  down to 187.5 MHz and squared up to one bit.
- **At power-up and in a host that does not know it, the module sends nothing.** It transmits only
  after a command over I2C *and* with TX_DISABLE low.
- **Identity:** an ordinary SFP EEPROM at I2C address 0x50, with a vendor name that tells the host
  this is a radio.
- **TX_FAULT reads "fault" on a new module** until the bring-up software has written the thermometer's own memory: **both** bits POL = 1 and T/nA = 1, and the two limits,
  80 and 70 °C (our choice). After that it means "too hot", and clears again below 70. With POL alone it would be a window alarm that also reports a cool module
  (TMP117 data sheet, section 7.4.4).

## Changes

| version | when | what |
|---|---|---|
| 1 | 2026-12-23, about 22:45 | first |
| 2 | 2026-12-23, later the same evening | H2: 5.0 Gb/s is the working rate, 4.0 is a bench fallback only, and **3.75 is withdrawn** (version 1 wrongly said it works). The reference clocks asked for, 200 or 250 MHz, are the same |
| 3 | 2026-12-23, about 23:15 | H6: an upper limit, 3.45 V at the contacts (the module's IF amplifier is rated to that). Nothing else. For information: the module does not ground contact 9, so an SFP+ host may drive RS1 |
| 4 | 2026-12-23, about 23:45 | H9 is new: three rules for the gateware, found by an independent review of the module's circuit. H1 to H8 are unchanged, and the node's board needs nothing new if its TX_DISABLE line has no pull-down of its own |
| 5 | 2026-12-24, about 03:50 | no requirement changed; a section says that 10 MHz and 125 MHz jacks are both fine, and how to make the 125 MHz |
| 6 | 2026-12-24, about 06:30 | from two independent design reviews. **For the board:** H5 faster edges on TX_DISABLE (20 ns); H6 650 mA instead of 600, Power Level III, cage and driving pins powered together. **For gateware and software:** H4 (one-bit noise at range, do not gate on RX_LOS), H7 (the swing, and quiet until the module is up), H10 and H11 are new. **Withdrawn:** the loop inside the module (H8). **New section:** a drift in one module counts nearly in full |
| 7 | 2026-12-24, about 11:00 | **nothing new for a board.** For gateware: the carrier is 5812.5 MHz, the oscillator 5625, the IF 187.5 (they were 5787.5, 5575 and 212.5), so that hosts at 5.0 and at 2.5 Gb/s can talk to each other. H2 corrected: 2.5 Gb/s works with a searched pattern. The module's gate on TX_DISABLE now has Schmitt inputs, so a slow edge no longer switches it twice; H5's 20 ns stays the aim, because a slow edge is also a late one. Two Xilinx hosts: [`HOSTS_XILINX.md`](HOSTS_XILINX.md) |
| 8 | 2026-12-24, about 12:00 | **nothing new for a board.** Software: H10 (f) arms the first time with the chain off and looks at TX_ON, and shuts CHAIN_OFF too when something is wrong. From trying every open joint and stuck line in the simulator (`gateware/tb/test_faults.py`); `gateware/sw/rabbit.py` does it |
| 9 | 2026-12-24, about 21:15 | **nothing new for a board, nothing new in the gateware.** Software, H11: the code is corrected for the clocks' drift in flight as the carrier is, and the slots are kept in line. And two things that only show when the PC and the network take time: the receiver's copy of the code is put in place by the program on the board, not over the network (1 ms is 5 words at 20 ppm), and the clocks' rate is first measured by two looks at the code. `gateware/sw/rabbit.py` and `sw/board/rabbit_io.c` (command `p`) do it. The copy of the code is steered to its middle (`centre()`), or the choice of the carrier's step changes from start to start. **New: hosts can be tested with a plain SFP cable** ([`BRINGUP.md`](BRINGUP.md), section 0; `if.mem` beside each `code.mem`) |
| 10 | 2026-12-26, about 06:00 | **nothing new for a board.** (The gateware did change that night: see version 12.) Software, H11: the receiver's copy of the carrier and of the code is kept on the other one's clock by the host itself, every 4 ms, and so are the slots. Until now our PC did it over the network, and a night on real boards lost 18 links, each after a pause of a quarter of a second. `sw/board/rabbit_io.c` (command `t`) does it now, `hand_over()` in `rabbit.py` starts it. Also: ask a transceiver's receiver for its place in the word once after each reset and not before each link; the visit to the loopback lets the clock recovery stop somewhere else and moved the flight time by up to 4 ps |
| 11 | 2026-12-26, about 08:15 | **nothing new for a board, nothing new in the gateware.** Software, H11, from links that were made to fade: (a) go on at the last rate for up to 2 s without a signal, then look for the code at all its places, not only near the last one; (b) take the carrier's frequency from piece to piece within a slot before fitting a line across the slots, which are 256 us apart: a turn more or less there is 4 kHz, and two free clocks can be 2 kHz off after a fade; (c) take the code's time as the carrier's plus the mean difference of the two, not from a line of its own: with noisy clocks the latter chose the wrong 86 ps step in 2 of 480 simulated measurements |
| 12 | 2026-12-26, about 08:12 | **nothing new for a board. Gateware: a must for every host,** left out of versions 10 and 11 by mistake; the ECP5 session noticed. The 40-bit word count has to begin again at 2^40 - 3776 = 1099511624000 words, a whole number of codes (of 8000 and of 4000 words). With a count that runs to 2^40, no lane can be joined any more from the first overflow on: 73 minutes after a load at 5 Gb/s, 147 minutes at 2.5 Gb/s. In `gateware/rtl/re_core.v` (`TURN`) since commit 623f6dc; the version in register 004 is then 3 or more. Software that works with word counts has to use the same turn (`TURN` in `rabbit.py`; the place that command `p` of `sw/board/rabbit_io.c` works out) |
| 13 | 2026-12-26, about 11:45 | **nothing new for a board, nothing new in the gateware.** Software, H11: a link that lets a fade pass (version 11) must refuse to give a time meanwhile, in the measurement itself and not only in the loop around it. Ours did not: 5 of 747 starts on real boards gave a flight time that was wrong by 22 ns to 2.2 us, without a fault. `two_way()` now raises `Unheard` when the code of either side is below 0.4 of its usual level |
| 14 | 2026-12-27, about 23:45 | **nothing new for a board, the gateware or the software. A rule for hands:** the four modules of rev A go in and out of a cage only with the host's power off. A strip of ground copper lies in front of their contacts 15 and 16, under solder mask at best, and the cage's 3.3 V springs slide over it. Once the module is seated nothing touches. JLCPCB took no corrected files for this order; the design no longer has the strip ([`BRINGUP.md`](BRINGUP.md), section 1) |
| 15 | 2026-12-29, about 12:15 | **nothing new for a board, the gateware or the software.** Corrected: the ECP5 node has no thermometer beside DCU1 (its session measured 38 and 46 mm), and where the module's stands is said. The rule of version 14 holds for the ordered rev A, which carries no printed name; a board marked "A.1 2026-12" has no strip in front of its contacts |
| 16 | 2026-12-29, about 13:14 | **nothing new for a board, the gateware or the software.** The ECP5 node has a thermometer near its transceivers after all: its session added U506 (TMP117, 0x4A) the same day, so what version 15 says of its two others no longer decides |
| 17 | 2026-12-29, about 18:30 | **nothing new for a board. One rule for the gateware and the software,** H9 (d): reset the transmitters only through the core's register 008, which now stops the reading of its block RAMs first, and load the patterns again afterwards |
