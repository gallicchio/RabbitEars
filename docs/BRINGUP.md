# Bringing up a RabbitEars module

Nothing here has been done yet. Every figure is computed or from a data sheet, and each step says what
to expect and when to stop. Log what is measured in `bringup/BRINGUP_LOG.md`, with the module's serial number.

**Three rules**

- **Conducted first.** A 50 ohm load or an attenuator on the jack until section 5 is passed. The amplifier has never been seen working into an open jack.
- **Passive antennas only.** The jack is no source of supply, and the filter behind it is not made for DC.
- **Two modules facing each other over a cable need 60 dB or more between them:** +17 dBm on one side, and a receiver that wants -45 dBm or less on the other.

## 1. Before power

| Measure | Expect |
|---|---|
| Resistance, contact 15 or 16 to contact 1 | more than 100 ohm once the capacitors are charged |
| Jack's pin to its body | open or a short, by the filter's make; write it down |
| D501's stripe, both boards of the panel | toward pad 1 |
| T301's mark, under a glass | at the end toward the jack. JLCPCB had no drawing of this part when it was ordered |
| Eight pins of each limiter, under a glass | no bridge |

## 2. First power, bare board, no host

A supply at 3.35 V, limited to 100 mA, a load on the jack, TX_DISABLE open.

| Measure | Expect |
|---|---|
| Current | near 290 mA at the end: raise the limit in steps while the board stays cool |
| 3.0 V rail | 2.955 to 3.045 V |
| TX_ON (R509) | low. **If it is high, stop** |
| Jack, spectrum analyser, 1 to 12 GHz | nothing above the analyser's noise |
| I2C | four addresses answer: identity, ADC, thermometer, first limiter |

## 3. The interlock

Try all four combinations of TX_DISABLE and ARM_N, and watch TX_ON and the supply current. It must be high in one only: both low. Then arm it in the order of
[`HOST_REQUIREMENTS.md`](HOST_REQUIREMENTS.md), H10, and **once on purpose in the wrong order** (output before value) with a load on the jack, to see that the danger is real and the order cures it.
Pull the I2C cable while it is armed: it stays armed. That is known; the host rule H9 covers it.

**First on a Brain-1: does `look` say "transceiver ready yes"?** The simulation had to cut that wait short ([`gateware/README.md`](../gateware/README.md)).
**With a Xilinx host** ([`gateware/`](../gateware/README.md)) `rabbitears.py look` and then `rabbitears.py power`, into a load, do this section by themselves. They test every line at rest and
driven, each half of the interlock alone, and whether the power follows the attenuator, and they disarm at the first thing that is wrong. In the simulator every pin of the control circuit was
opened and every line held low or high, one at a time (`gateware/tb/test_faults.py`). What came of it:

| Fault | What happens |
|---|---|
| Any one open joint or stuck line, before a program has touched the module | nothing is radiated: TX_DISABLE, ARM_N and CHAIN_OFF all rest at "off" |
| The amplifier's enable pin loose (U202 pin 5) | **the amplifier may be on for ever, whatever the interlock says.** Only CHAIN_OFF, in front of it, then keeps the module silent. `power` finds it by the detector: throw the module out |
| TX_DISABLE does not reach U501 | found at the first arming, with the chain off |
| ARM_N does not reach U501 | found by `power`: TX_ON moves although ARM_N is high |
| An attenuator line | found at rest, or by the detector |
| **RX_ON, and the delay in front of it** (R512, D501, C505, U502, the enable pins of U203, U301, U304) | **no program can see these.** Too early: the receiver is switched on while the amplifier still works. Never: the module is deaf |

So on every module, once, with two probes: **RX_ON (U502 pin 4) against TX_ON (R509)**, while `rabbitears.py send` runs with slots `T-`. RX_ON must fall within 0.1 us of TX_ON's rise and rise 1.5 to
3 us after its fall.

## 4. The chain, a pattern on TD, still not armed

`rabbitears.py pattern BOARD/LANE what=lo` or `what=code`.

| Measure | How | Expect |
|---|---|---|
| Local oscillator at the mixer | a probe on the line beside L401's end, or the mixer's gain against the limiter's three swings | about -2 dBm at 900 mV |
| Image | 5437.5 and 5812.5 MHz at the jack, equal power | the same gain within 1 dB: the filters pass both |
| Receiver's noise figure | noise source at the jack, on and off | 5 dB; 8 with the image |
| 6000 MHz for the oscillator instead of 5625 | the host's pattern only | more drive at the mixer; judge by the noise figure |
| Signal at RD against input, -100 to -30 dBm | generator at the jack | clean above about -75 dBm, noise with the signal inside it below |

## 5. The transmitter, into a load

`rabbitears.py power BOARD/LANE` for the first line, `rabbitears.py send BOARD/LANE att=0 slots=T-` for the others.

| Measure | Expect | Stop if |
|---|---|---|
| Attenuator at 31.75 dB, armed, then down in steps | the jack follows, dB for dB, to +17 dBm | it goes above +20 dBm |
| Supply at the amplifier's pins while it sends (C207) | 3.15 V or more | below: raise the host's supply before anything else |
| Harmonic at 11.625 GHz | 25 dB or more below the amplifier's own | |
| Jack with TX_DISABLE high and a carrier played | below -50 dBm | it is above: the first gate of the next board matters more |
| Lines at 5.0 GHz and from 5350 to 5460 MHz, with the timing pattern | 20 dB or more below the strongest 100 kHz of the signal | above: the pattern's high and low bits are not equally long. 2 ps of difference is enough [`gateware/sw/patterns.py`; an outside reviewer had said 5] |
| Time from TX_DISABLE's rise to silence | under 1 µs | |
| Receiver, time from the end of sending | under 4 µs | |
| Everything again with 3 dB, then nothing on the jack, at reduced power | no tone that the pattern does not explain | any such tone: an oscillation |
| Any tone from 0.1 to 12 GHz, attenuator at both ends of its range, supply at 3.20 and 3.45 V | none | |

## 6. Two modules: what the project is about

1. **Both on one clock** (`rabbitears.py link BOARD/0 BOARD/1`), a known cable and 70 dB between them. The two-way difference should be constant. Its scatter in 100 µs slots is the noise.
2. **Warm one module by 10 K** and leave the other. The difference will move: this is the drift that two-way transfer does not remove
   ([`PLAN.md`](../PLAN.md), section 8, item 1). Fit it against the module's thermometer. Then warm both.
3. **Change the cable's length** by a known amount. The difference must not move; the sum must.
4. Then two clocks, two antennas, two rooms, and last something that moves.

## 7. The shell

- Empty, in a spare cage: in and out ten times, a firm pull on the nose, out with the strip (`mech/ORDER.md`).
- With the board in it and sending for ten minutes: the module's thermometer against the cage. Expect the shell 15 to 30 K above the air in a cage.
- The loops again (section 5's last line) with the cover off and on.
