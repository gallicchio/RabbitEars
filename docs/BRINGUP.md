# Bringing up a RabbitEars module

Only section 0, without a module, has been done (2026-12-25). Every figure is computed or from a data sheet unless it says measured, and each step says what
to expect and when to stop. Log what is measured in `bringup/BRINGUP_LOG.md`, with the module's serial number.

**Four rules**

- **Conducted first.** A 50 ohm load or an attenuator on the jack until section 5 is passed. The amplifier has never been seen working into an open jack.
- **Plug and unplug the four modules of rev A only with the host's power off.** They have a strip of ground copper in front of the 3.3 V contacts (section 1). They carry no printed name; a board marked "A.1 2026-12" has no such strip.
- **Passive antennas only.** The jack is no source of supply, and the filter behind it is not made for DC.
- **Two modules facing each other over a cable need 60 dB or more between them:** +17 dBm on one side, and a receiver that wants -45 dBm or less on the other.

## 0. Before the modules come: a plain cable

**The bench since 2026-12-25, two ZCU102s and two Brain-1s with SZG-DUALSFP pods** (results: [`bringup/BRINGUP_LOG.md`](../bringup/BRINGUP_LOG.md)):

| Link | From | To | What it is for |
|---|---|---|---|
| 1 | ZCU102 1, upper right (SFP0) | Brain-1 B | two clocks, unlike hosts |
| 2 | ZCU102 2, upper right (SFP0) | Brain-1 A | the same, a second sample |
| 3 | Brain-1 A | Brain-1 B | two clocks, like hosts |
| 4 | ZCU102 1, upper left (SFP2) | ZCU102 2, upper left (SFP2) | the two quiet clocks |
| 5 | ZCU102 1, lower left (SFP3) | ZCU102 2, lower left (SFP3) | fibre, with a 10G optical module at each end: a second path between the same two clocks, and modules with a real transmitter to switch off |

- Links 1 to 4 are passive copper cables and close a ring of four clocks. Four differences measured at one time must add up to a constant: whatever is left is our error and not a clock's.
- Link 5 is reached as `zcu102lower:...`, links 1, 2 and 4 as `zcu102:...`: one bitstream serves all four cages of a ZCU102, as two halves of two cages that count one word clock alike. All five links can run at once.
- `rabbitears.py cages BOARD BOARD ...` reads the identity chips and says which cages each cable joins. It cannot see whether a fibre is crossed: light at the far end shows that.
- **No RJ45 modules:** a Gigabit Ethernet chip sits in them and passes only Ethernet's own code, not our bits. **No 25G optical modules:** they mostly contain retimers that will not lock at 2.5 or 5 Gb/s.
- **An optical module with diagnostics reports what it sees on TX_DISABLE:** `gateware/sw/board/sfp_line.py CHANNEL SECONDS`, on the board. It was high with the boards' standard design and through every load of ours.
- **If the word clock is 20 % low,** something else has set the ZCU102's Si570: CERN's White Rabbit design does, to 124.98 MHz, and loading ours does not undo it. Switch the board off and on.


A passive SFP cable between two cages carries the hosts' bits from one to the other. This tests the bitstream, the board program, the transceivers held on their reference, the joining and the
two-way arithmetic: everything but the radio. Jason's 2 m cable (FS S28-PC02) will do. Nothing is radiated; the commands refuse a cage that holds a RabbitEars.

```bash
export RABBIT_SUDO=...                                                  # the ZCU102's sudo password
rabbitears.py load   zcu102:petalinux@ADDRESS
rabbitears.py bits   zcu102:petalinux@ADDRESS/0                         # no cable: the transceiver's own loopback. Then /1
rabbitears.py bits   zcu102:petalinux@ADDRESS/0 zcu102:petalinux@ADDRESS/1       # SFP0 to SFP2. Then the other way round
rabbitears.py cable  zcu102:petalinux@ADDRESS/0 zcu102:petalinux@ADDRESS/1 n=100
rabbitears.py cable  zcu102:petalinux@ADDRESS/0 brain1:root@ADDRESS/0 n=1000     # the cable from one board to the other: two clocks
```

| Step | Expect (simulated) | If not |
|---|---|---|
| `load` | word clock 250.00 MHz (125.00 on the Brain-1), no lane "not ready" | another reference clock, or a transceiver out of reset too early |
| `bits` | "right way up", 0 wrong elsewhere; some hundred bits of delay. Wrong bits beside an edge are no fault: the sampling point does not follow the signal | INVERTED: a pair is swapped on the board; set the polarity bit of register GT |
| `bits`, after each reset | the delay moves within one word of 20 bits: every reset leaves the receiver at another bit (measured on four boards, 2026-12-25). No fault: `link` and `cable` read the place and take it off | |
| `cable`, one board | a - b constant within 1.5 ps. The phase stands on one of 1024 steps of 5.2 ps, because both ends have one clock | it wanders: the two receivers' delays do |
| `cable`, two boards | the clocks' difference in ppm; scatter 0.1 to 0.7 ps, which is the one-bit sampling itself. A turn of the "carrier" is 5.3 ns here and 172 ps on the air | **what is above that is the hosts' own clocks and serializers.** Nobody has given a figure for it, and it decides whether 5 ps can be had |

## 1. Before power

| Measure | Expect |
|---|---|
| Resistance, contact 15 or 16 to contact 1 | more than 100 ohm once the capacitors are charged |
| Resistance across C201, the 3.0 V rail to ground, both directions | no short, and alike on all four modules. The regulator stands between this rail and the contacts, so the line above does not see it |
| **The contact edge under a glass, both faces**, with special care in front of contacts 15 and 16 (top, 5th and 6th from pin 11) | green solder mask from the bevel to the tips of the shorter contacts, or no copper there. **The four modules and six bare boards of the first order all have the strip** (JLCPCB took no corrected files): ground copper, 0.5 to 0.7 mm from the edge, 1.8 mm long, from contact 14 to contact 17, in front of 15 and 16, the host's 3.3 V. **If bare metal, copper or gold, shows there, scrape it away before the module goes into any host:** the host's spring would short 3.3 V to ground on its way in and out. The two contacts begin 0.2 mm behind it. Nothing else hangs on this strip. If mask covers it, leave it: the springs slide over that mask every time and may wear it through, so the host's power stays off for plugging and unplugging all the same. **On the bottom scrape nothing:** contact 6 needs its strip, see the next line |
| **Contact 6 to contact 1** (bottom) | a short. Contact 6 says "module present" to the host, and its only ground is the strip in front of the contacts on the bottom. Open: that strip was removed or bevelled away. Join contact 6 to the ground copper behind it with a thin wire |
| Jack's pin to its body | **a short**, below 1 ohm: L201 (10 nH) goes from the pin to ground. Open: L201 is missing or stands on end |
| The 53 parts of size 0201 and the coils, under a glass (C304's pads stay empty) | flat, both ends in solder. Many have wide ground copper at one end and a thin line at the other, which can pull a part upright in the oven. The four of 0.3 pF (C121, C131, C321, C331) no measurement at DC can find |
| D501's stripe, both boards of the panel | toward pad 1 |
| T301's mark, under a glass | at the end toward the jack. JLCPCB had no drawing of this part when it was ordered |
| Eight pins of each limiter, under a glass | no bridge |
| Pins 3 and 4 of U201, the step attenuator, under a glass | no bridge and no bare copper between them. The solder mask is 0.081 mm wide there and JLCPCB asks for 0.09 mm; pin 3 is on the 3.0 V rail, pin 4 is ground |

## 2. First power, bare board, no host

A supply at 3.35 V, limited to 100 mA, a load on the jack, TX_DISABLE open.

| Measure | Expect |
|---|---|
| Current | near 290 mA at the end: raise the limit in steps while the board stays cool (with a fan, see below) |
| 3.0 V rail | 2.955 to 3.045 V |
| TX_ON (R509) | low. **If it is high, stop** |
| Jack, spectrum analyser, 1 to 12 GHz | nothing above the analyser's noise |
| I2C, **with a resistor of 2.2 to 10 k from SCL and from SDA to 3.3 V**: the module has none, they are the host's | four addresses answer: identity 0x50, ADC 0x10, thermometer 0x48, first limiter 0x44 |
| 3.0 V rail on an oscilloscope, at C905 | still, below 20 mV p-p. Its regulator's capacitors stand 4 to 5 mm away along the copper, and the maker wants them close: a steady wave here would be the regulator itself |

**A fan blows on the bare board from the first moment on.** It draws 1 W even when it only listens, and in still air that alone makes it 50 to 70 K warmer than the room [computed, `sim/heat_bare.py`; good to a third].

### Without the shell in a host's cage

The first tests can be done this way. The connector holds the board, and nothing else does.

1. **Host's power off** (section 1), for putting in and for taking out.
2. **Tape (polyimide) over the underside's parts,** from the wide part's beginning to the jack, not over the contacts nor over the bare patch under the power amplifier. The tallest part there, U902, stands 0.8 mm above the cage's floor and carries 3.3 V.
3. **Not to the stop.** The shell would halt the board with 9.0 mm of it, without the jack, outside the cage's front. Mark a line on both faces 9.0 mm from the board's jack end and push until it stands at the cage's front, 9.0 to 9.5 mm out. 0.3 mm deeper, R511
   on the underside (0.35 mm tall) meets the connector's chamfer, and about 0.4 mm deeper C901 does [TE's drawing 1888247]. The board is 9.2 mm wide at its contacts and the slot 9.3: find it without force, the board level and 2.3 mm above the cage's floor.
4. **A soft thermal pad, 3 mm thick and about 10 x 10 mm,** between the board's underside and the cage, in the last 10 mm before the cage's front. It carries the board and takes the power amplifier's heat to the cage.
5. **Nothing may hang on the jack:** lay the attenuator and the cable on a support, tape them down. No antenna on a bare board.
6. **Sending.** Without the pad the thermometer goes toward 65 K above the air with half of the slots sending: about a minute from listening to 80 C. With the pad it stays near 15 K [both computed]. `power`, `send` and `link` disarm the module at 80 C and stop.

What needs the shell: long runs, everything about drift with temperature, antennas, anything that moves.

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
| **The limiters' swing after power-up** | read register 3 of U101 before writing it; and RD, both sides, with -60 dBm at the jack | not in the sheet. Bits AMP 01 are 600 mV, 00 are 300. U402 cannot be written to: it keeps what it wakes with, and RD with it. Both are enough: over cables both hosts heard 253 mV as well as 743 (2026-12-29), a Brain-1 only after the next line |
| **How many ones the host reads** while the module only listens | `listen` and `link` count them by themselves and set the receivers' thresholds (`Host.thresholds`) | "thresholds stand in the middle", or no word because they did already. **On a Brain-1 this decides whether it hears a module at all:** after a plain reset its threshold may stand 200 mV off. A NOTE that a lane stays far from 50 %: look at RD with the oscilloscope, one side may be open |
| Local oscillator at the mixer | a probe at C307 (the oscillator's line into U304 pin 15), or the mixer's gain against the limiter's three swings | about -2 dBm at 900 mV |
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
| **Does the module's current move the host's clock?** It draws 250 mA more while it sends. Run `cable` on a copper cable between this host and a second one, in the cage beside the module, and let the module send (`slots=T-`) and rest by turns, 10 s each, six times | the clocks' difference the same in both, within 1 ppb. 10 ppb would be 1.3 ps over a slot of 128 µs | more than 4 ppb: a supply for the cage of its own. CostasLink rev A's reference moved by 7 to 16 ppb with a step of 76 mA beside it [measured there] |
| Time from TX_DISABLE's rise to silence | under 1 µs | |
| Receiver, time from the end of sending | under 4 µs | |
| Everything again with 3 dB, then nothing on the jack, at reduced power | no tone that the pattern does not explain | any such tone: an oscillation |
| Any tone from 0.1 to 12 GHz, attenuator at both ends of its range, supply at 3.20 and 3.45 V | none | |

## 6. Two modules: what the project is about

1. **Both on one clock** (`rabbitears.py link BOARD/0 BOARD/1`), a known cable and 70 dB between them. The two-way difference should be constant. Its scatter in 100 µs slots is the noise.
   **Which of the carrier's 86 ps steps it stands on is not known here** and may be wrong by several: with one clock at both ends the code cannot choose (column `sure` is 0; bring-up log, 2026-12-30). Two hosts with their own clocks, 0.2 ppm apart or more, do not have this.
2. **Warm one module by 10 K** and leave the other. The difference will move: this is the drift that two-way transfer does not remove
   ([`PLAN.md`](../PLAN.md), section 8, item 1). Fit it against the module's thermometer. Then warm both.
3. **Change the cable's length** by a known amount. The difference must not move; the sum must.
4. Then two clocks, two antennas, two rooms, and last something that moves.

## 6b. Over the air: the number that other boards wait for

DroneChirp-ECP5's next revision is not drawn before this is known (2026-12-26). Its tables rest on 1.6 mm of error in one range, which is 5.3 ps, assumed and never measured. The FCC's conditions ([`PLAN.md`](../PLAN.md), section 8, item 10)
come first. 1 mm is 3.34 ps. A wrong carrier step is 25.8 mm and cannot be mistaken for anything else.

| Step | How | What comes out |
|---|---|---|
| Range against a tape | one antenna on a slide, 5 mm steps over 300 mm; then on a pole at 2, 5, 10 and 20 m. The first place takes out the constant of cables and modules | the error of one range, mm rms, and any slope with distance |
| The same while it moves | the pole carried slowly, back to marks | whether moving adds an error |
| Reflections | the slide again: a reflection shows as a ripple along it, 26 mm long when the reflector stands in line, longer from the side. Then a metal sheet beside the path, and other heights | their level, dB below the direct signal |
| Two stations over the ground | both on poles at 1, 2 and 3 m, 10 to 50 m apart, for an hour | the offset from the tape, and how still it stays |
| Several stations answer in turn | **new gateware:** a lane follows one other end today. The moving end needs an oscillator and a copy of the code for each station. Four modules make one end and three stations | whether a round costs as little as simulated |

**Keep a list of what was changed on a module,** part, value or copper, in `bringup/BRINGUP_LOG.md`: a copy starts from it ([`COPY_ONTO_A_BOARD.md`](COPY_ONTO_A_BOARD.md)).

## 7. The shell

- Empty, in a spare cage: in and out ten times, a firm pull on the nose, out with the strip (`mech/ORDER.md`).
- With the board in it and sending for ten minutes: the module's thermometer against the cage. Expect the shell 15 to 30 K above the air in a cage.
- The loops again (section 5's last line) with the cover off and on.
