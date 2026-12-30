# RabbitEars in a ZCU102 and in a Brain-1

Can the module work in two boards that Jason already has? **Yes, both, with gateware of our own.** Each asks for something. Nothing here is measured with a module, and only what says so on a board: it comes from the boards' and
chips' documents and from simulation (2026-12-24). The gateware is in [`gateware/`](../gateware/).

| | ZCU102 | Brain-1 with the SZG-DUALSFP pod |
|---|---|---|
| FPGA, transceiver | XCZU9EG-2, GTH, quad 230 | XC7Z012S-1, GTP, quad 112 |
| Line rate | **5.0 Gb/s** | **2.5 Gb/s.** 5.0 is impossible: a -1 GTP ends at 3.75 [DS187 table 87] |
| Reference clock | Si570, 156.25 MHz as it wakes, or the Si5328 | 125 MHz on the pod, fixed |
| Can its clock be steered? | yes, over I2C | no: measure the difference and correct in numbers |
| Out-of-band lines, ideal edges; the limit is -20 dB | -31.0 dB | -24.4 dB |
| Cages | four, all served by one bitstream | two |
| TX_DISABLE | inverted by a transistor, slow edge: **needs the new gate U501** | straight from the FPGA, 3.3 V |
| TX_FAULT, RX_LOS, MOD_ABS | only on test points: the FPGA cannot see them | on FPGA pins |
| 3.3 V at the cage | 22 uF where H6 asks for 100: enough if UTIL_3V3 is 3.24 V or more | the pod's circuit is not known here; the rail may be 3.135 to 3.465 V: **measure first** |

One board of either kind with two modules on its one clock is the first step of [`BRINGUP.md`](BRINGUP.md) section 6. A Brain-1 against a ZCU102 is the case of two clocks: the
two rates speak the same signal on the air.

## What changed because of these hosts

1. **2.5 Gb/s works.** [`HOST_REQUIREMENTS.md`](HOST_REQUIREMENTS.md) said until version 6 that it does not. That held for a plain one-bit pattern; with a pattern that is searched bit by
   bit (`gateware/sw/patterns.py`) the worst line outside the band is 24.4 dB down.
2. **The frequencies moved, in the host's patterns only:** carrier 5812.5 MHz, oscillator 5625, IF 187.5. At 2.5 Gb/s a 5575 MHz pattern has a line 200 MHz from itself that beats into the
   receiver. 5625 MHz is 9/4 of 2.5 Gb/s and has none. The levels change by 0.6 dB or less (`sim/chain_budget.py`), the IF filter loses 0.5 dB more.
3. **U501 is now a gate with Schmitt inputs** (74LVC1G57, wired as the same NOR). On the ZCU102 TX_DISABLE is pulled up by 4.7 k: about 0.35 us of rise, 210 ns/V, where the old gate allows
   10 ns/V (`sim/host_edges.py`). It could have switched more than once at the end of each transmit slot. An ordinary switch may drive the line the same way, so this repairs more than the ZCU102.

## ZCU102

- **TX_DISABLE** [UG1182 figure 3-27]: an NDS331N pulls the line down when the FPGA's pin is high, 4.7 k pulls it up to UTIL_3V3. So the pin is inverted: high sends. The jumpers J16, J17, J42
  and J54 must be **off**; each one ties a cage's line to ground. (Two boards of revision 1.1 have no J17: see `bringup/BRINGUP_LOG.md`.)
- **It falls fast and rises slowly:** the module sees "stop" 0.15 to 0.6 us late [computed, 100 to 250 pF est.]. The slot timer keeps the quiet pattern that much longer and uses the receiver
  from 4.5 us, not 4.
- **Nothing holds the transistor off while the FPGA has no configuration.** The figure shows no resistor at its gate. H9(c) cannot be promised by the board, so software disarms over I2C before
  it loads anything, and a module is armed only by the program that watches it.
- **The supply** (`sim/host_edges.py`): 4.7 uH and 22 uF ring with the module's own capacitors at about 17 kHz. In slots of 128 us the contacts move by -50 to +37 mV. The amplifier keeps its
  3.15 V if UTIL_3V3 is 3.24 V or more. **Never run steady slots of 25 to 40 us on this host:** they drive the resonance, and at 30 us the swing is 0.5 V.
- **One bitstream serves all four cages** (since 2026-12-25; 0.948 ns of 4 to spare), as two halves that count one word clock alike: SFP0 with SFP2, and SFP1 with SFP3. A reset of the transceivers reaches all four. Its pins are those of Jason's earlier design, which ran on this board; that design also measured
  the 156.25 MHz reference (156.2508 MHz) and passed 1.6 x 10^11 bits a lane at 8.125 Gb/s without error through a 2 m passive cable.
- **The XCZU9EG needs an Enterprise licence for Vivado on the computer that builds.** Without one, `build.tcl ... standin` builds the same design for an XCZU7EV, for its timing only.
- **I2C:** the processor's bus 1, multiplexer 0x75, channels 7, 6, 5, 4 for SFP0 to SFP3.

## Brain-1

- **The clock is free.** The pod's 125 MHz oscillator feeds the transceiver, so a second host's time against it is measured and not steered.
- **The pod's schematic** was not read: Opal Kelly gives it after a free sign-in. What it would settle: the coils and capacitors of the cages' 3.3 V, and pull-ups on the side-band lines.
  With 4.7 uH and 5 uF, a poor case, the rail would have to be 3.29 V.
- **SYZYGY's 3.3 V may be as low as 3.135 V,** below what the amplifier needs, or as high as 3.465, above the 3.45 of H6. Measure it with a module's load before arming.

## Both: the receiver as a one-bit sampler

What comes back on RD is a noisy square wave at 187.5 MHz, not data. Both transceivers can hold their clock recovery on the reference: `RXCDRHOLD` = 1 and `RXCDROVRDEN` = 0 [UG482 and UG576,
"lock to reference"]. The receiver then samples RD at the line rate, one bit a sample, and the correlator in the gateware does the rest. The equalizer is held too, since it would hunt. **The GTP needs one port that the wizard ties low:** with
`RXLPMOSINTNTRLEN` low its threshold lands somewhere else at each reset, up to some 200 mV off, and the receiver may be deaf to a module; high, it stands in the middle by itself ([`BRINGUP_LOG.md`](../bringup/BRINGUP_LOG.md), 2026-12-30). `brain1/build.tcl` sets it. `Host.thresholds()` looks once at each start. The GTH does not need it.
The second LVDS path that H4 asks of the ECP5 is not needed here.
Vivado's model of each transceiver comes out of reset with both held, gives the bits in the order that our patterns assume, and keeps its delay (`gateware/tb/xsim/`). The GTP's model stays in
its offset calibration for longer than was simulated, in Xilinx's own example too; there the wait is cut short, so **watch the GTP's "transceiver ready" at the first power-up.**

The receiver's delay is new at every reset and constant until the next. One bit period of it, 200 ps, is worth about 7 ps of the carrier's time (IF / carrier), so the program reads
where the receiver came out in the transceiver's own loopback, TX_DISABLE high, and takes it off (`Lane.lateness`, measured 2026-12-25: 3 to 5 ns from start to start become 9 to 41 ps over a cable).

## To check on the bench, in this order

0. **Both hosts' whole signal path, with nothing but a passive SFP cable:** [`BRINGUP.md`](BRINGUP.md), section 0. It needs no module and radiates nothing.
1. The 3.3 V at an empty cage, then with a resistor of 6 ohm switched in slots.
2. TX_DISABLE at the cage's contact: both levels, the edges, and what it does while the FPGA is loaded.
3. The transmitter's spectrum without a module: the line at the bit rate tells whether high and low bits are equally long. 2 ps of difference costs the 2.5 Gb/s pattern 6 dB [computed].
4. Only then a module, with 30 dB on its jack.
