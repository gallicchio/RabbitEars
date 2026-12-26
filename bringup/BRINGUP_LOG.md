# Bring-up log

Measured on real hardware, newest last. No RabbitEars module exists yet: these are the hosts and plain cables ([`docs/BRINGUP.md`](../docs/BRINGUP.md), section 0).
Raw data in the folder of the day.

## 2026-12-25, two Brain-1s with SZG-DUALSFP pods

Board A: pod 2539001I3P. Board B: pod 2539001I46. Cable: FS SFPP-PC01, 1 m, from A's SFP2 to B's SFP1. `rabbit_brain1.bit` of 2026-12-24 15:12, unchanged. First load of this gateware on any board.

| What | Result |
|---|---|
| Load, word clock | both load; 124.997 and 124.998 MHz by each processor's clock; all four receivers ready, so the wait that the simulation had cut short does end |
| Bits, transceiver's own loopback, A SFP2 and B SFP1 | 866,560 bits compared on each, none wrong, right way up. An empty cage cannot be tested this way on a Brain-1: the guard holds TX_DISABLE when no module or cable is there |
| Delay after a reset | **moves**, over 5 resets of each kind by up to 8.8 ns (A) and 6.4 ns (B), in steps of one bit, 0.4 ns. A pair must be calibrated after every start, or the resets avoided |
| The two clocks against each other | about -10 ppm, and **noisy**: Allan deviation 8e-8 at 128 us, 2 to 3e-8 from 2 to 16 ms (12 stretches of 65 ms, 128 us a point). Frequency noise about 1e-18 /Hz from 120 Hz to 1 kHz, rising as 1/f2 below |
| What that does to a time | a stretch of 2 ms scatters 8 ps about a parabola, one of 16 ms 30 ps. Between two measurements 40 ms apart the clocks wander by nanoseconds |
| Two-way over the cable | first try: failed (below). After the repair 200 of 200 measurements, full level on both sides, flight time 205.73 ns, scatter 0.61 ns; code less carrier -7 ps in the mean |
| Four fresh starts, no reset between | flight time 205.77, 205.58, 205.77, 205.79 ns, each known to 0.08 to 0.15 |

Which clock is the noisy one was not known from the pair alone; the ring below tells: the Brain-1s' are.

**Two faults of our program, found here and not in the simulator:**

1. Nobody followed the clocks while the boards joined and named their frame, 0.1 to 0.3 s. The simulated clocks stood still; these wander 0.1 ppm in 45 ms and the code slid off. Now both lanes are
   looked after the whole time (`Lane.track`), and a lane that has lost the code says so.
2. The copy of the code was steered to its middle at a speed meant for 4 ms and kept going for the 39 ms that a round takes over the network. Now the speed follows from the measured interval.

The simulator has the measured noise since (`wanderA`, `wanderB`) and charges a transfer its real time (0.28 us a character for the answer, and the PC's work).

## The two ZCU102s

| | ZCU102 1 | ZCU102 2 |
|---|---|---|
| **Revision printed on the board** (white, under the XILINX name: "HW-Z1-ZCU102 REVISION ..."; read by Jason, 2026-12-25) | **1.1** | **1.1** |
| Revision in the board's ID chip (U23, I2C 0x54, byte 0xE0), and so what U-Boot and Linux say | 1.0 | 1.0 |
| Serial number, by the same chip (byte 0x00) | 881435731849-96646 | 881453732041-41284 |
| Jumpers J16, J42, J54 (Jason, 2026-12-25) | off | off |
| Jumper J17, for the lower right cage SFP1 (Jason, 2026-12-25) | **not on the board** | **not on the board** |

The print is what counts: the chip does not tell 1.0 from 1.1. UG1182 v1.7 still lists J17 and shows it, but the board in its photographs is a revision C. Without it the
manual does not say what holds SFP1's TX_DISABLE, so it was measured, with an FS SFP-10/25GSR-85 (dust plug in) in the lower right cage of each board:

| The lower right cage, SFP1 | ZCU102 1 | ZCU102 2 |
|---|---|---|
| TX_DISABLE after a restart, only the board's standard design loaded | high, silent | high, silent |
| while our designs are loaded, three times (upper, lower, upper) | stays high | stays high |
| when our lower-cage design is told to send | falls, in bursts | falls, in bursts |
| afterwards | high, silent | high, silent |
| Supply, by the module (3 % at best), two readings | 3.248, 3.246 V | 3.257, 3.242 V |

So all four cages behave as the manual says, J17 or not, as far as I2C can see (a module refreshes the bit up to 100 ms late). The two upper cages were not measured, only their jumpers seen to be off.

## 2026-12-25, the first ZCU102 by itself

`rabbit_zcu102.bin` of 2026-12-24, first load on this board. Cable: FS S28-PC02, 2 m, from SFP0 to SFP2.

| What | Result |
|---|---|
| Load, word clock | loads in 0.14 s; 250.0014 MHz |
| Bits, SFP2 to SFP0 | 1,688,320 compared, none wrong |
| Bits, SFP0 to SFP2 | **"0 bits compared"**: 18 % wrong, all in the first two or three bits after an edge. The held sampling point falls on the edges at this cable length. With clock recovery let loose none is wrong, so cable and pins are fine. The test should say so instead of comparing nothing |
| Delay after a reset | **moves** here too: 463 to 479 bits one way, 456 to 504 the other, up to 9.6 ns |
| Two-way with one clock at both ends, 2 x 300 measurements | a - b scatters 4.8 and 4.2 ps rms (2.7 ps by the median), the two runs agree to 1.1 ps; code less carrier +40 ps, noise 17 ps |
| The same fault once, not seen again | after a row of tests the code's position stood 2 words from the word count, and the lane "did not pull in". 915 resets and 36 loads later, on three boards, it has not come back. **Open** |

## 2026-12-25, four boards in a ring

Wiring: [`docs/BRINGUP.md`](../docs/BRINGUP.md), section 0. Raw data: `2026-12-25/ring/`.

| Link | Cable | Clocks, ppm | Allan deviation at 128 us, 1 ms, 4 ms, 16 ms |
|---|---|---|---|
| ZCU102 1 - ZCU102 2 | SFP-H25G-CU3M, 3 m | +3.2 | 7.0e-9, 3.5e-9, 3.9e-10, 3.0e-10 |
| ZCU102 1 - Brain-1 B | SFPP-PC01, 1 m | +16 | 1.2e-7, 1.5e-8, 1.1e-8, 1.0e-8 |
| ZCU102 2 - Brain-1 A | S28-PC02, 2 m | +23 | 6.9e-8, 1.5e-8, 1.2e-8, 6.4e-9 |
| Brain-1 A - Brain-1 B | SFPP-PC02, 2 m | -10 | 1.1e-7, 2.3e-8, 1.7e-8, 1.4e-8 |

- **The Brain-1s' clocks are the noisy ones.** The two ZCU102s against each other are twenty to forty-five times quieter over 4 ms and 16 ms. A test of a radio link's own noise belongs on the ZCU102s.
- All four links carry the signal both ways at full level (25 to 27.5 dB above the search's mean).
- **Two-way, 200 measurements on each link after the repair of point 5 below** (files `*_3.csv`; the others are from before it). The flight time is what tells of the link, because the clocks drop out of it:

| Link | Flight time, ns | its scatter, ps rms | before the repair | a - b about a parabola, 30 in a row, 0.6 to 1.1 s, ns rms |
|---|---|---|---|---|
| ZCU102 1 - ZCU102 2 | 96.800 | 3 | 5 | 0.04 to 0.12 |
| ZCU102 1 - Brain-1 B | 149.524 | 11 | 114 | 2.3 to 5.0 |
| ZCU102 2 - Brain-1 A | 153.787 | 9 | 142 | 1.6 to 2.5 |
| Brain-1 A - Brain-1 B | 214.272 | 19 | 489 | 2.7 to 12.9 |

  The last column is the clocks' own wandering, not the link's error.
- The flight time between the ZCU102s was 95.70 ns before the second board was switched off, on and loaded again, and 96.80 ns after. Each run is steady to 6 ps. So a start moves it, as the resets do, and a calibration does not
  outlive one. Between the Brain-1s, not loaded again, it stayed: 214.30 and 214.23 ns, each known to about 0.06.

**The fibre** (two Mellanox MFM1T02A-SR, 5 m OM4, both lower left cages):

| What | Result |
|---|---|
| TX_DISABLE as the modules see it, the boards' standard design loaded | **high, silent**, on both boards |
| The same through five loads of our design on each board | never fell, 5000 readings a second at the start and 1900 later. A module refreshes this bit up to 100 ms late, so a short pulse could pass unseen: that wants an oscilloscope |
| Light, in bursts of 128 and 256 us | arrives both ways, 559 to 587 uW. So the fibre is not crossed, and the lasers follow the bursts. They were dark again after each test |
| Supply, by the modules | 3.30 and 3.31 V (3 % at best) |

One reading of "TX_DISABLE low" on the second board was false: two programs read one module at a time, and one got the other's byte. `sfp_line.py` throws such readings away now.

**Faults of our program found this day, continued:**

3. `follow()` chose the carrier's 86 ps step by the code alone each time. With the code 40 ps beside the carrier, as here, the choice can flip. Now the carrier is asked first whether it foretells the next measurement (`steps()`).
4. With one clock at both ends the code's copy was pushed to and fro over the edge of a word, and the code read 170 ps differently each time. Now it is left alone when nothing drifts.
5. The two boards were read one after the other, and the transfer took longer than the measurement: they had only 0.2 to 2 ms in common, and one side's curve was asked for a moment milliseconds outside of it. Now each board
   gets its whole order at once (clear, wait, read), both hear the same 6 ms, and only the common stretch counts (`gather()`, `two_way()`).

### What moves the delay at each reset, and how to take it out

Raw data and scripts: `2026-12-25/resets/`. The idea to look at buffer and bit slip came from the ECP5-white-rabbit session.

| Test | Result |
|---|---|
| Delay through each board's own loopback after 80 resets, four boards | every delay lies within one word of 20 bits (Z1 398 to 417, Z2 399 to 417, A 494 to 513, B 495 to 514), spread evenly over it. **A reset leaves one random bit position in the word, and nothing else** |
| Does the position survive switching the loopback off and on? | in 48 of 48 resets, four switchings each |
| ZCU102 1 to ZCU102 2 over the 3 m cable, both receivers reset 8 times, both positions read in loopback before each measurement | flight time as measured 97.40 to 100.40 ns; less half the sum of the two positions **16.900 to 16.902 ns, 0.7 ps rms** |

So a start need not spoil a calibration: read the position in loopback, subtract it. No change to the gateware.

**And the sending side?** The flight time is the sum of both directions; the clocks' difference needs each side's sending and receiving delay apart. `resets/tx.py` parts them: after each event it resets the receivers alone 24 to
30 times. Their places fill a window of 20 bits, every second bit of it, and where the window begins is the sending side's doing. First bit of the window:

| Board | Lane 0, 6 resets of the transmitters | Lane 0, 4 loads | Lane 1, 6 resets of the transmitters | Lane 1, 4 loads |
|---|---|---|---|---|
| ZCU102 1 (0.2 ns a bit) | 398 or 399 | 398 or 399 | 398, once 390 | 388, 388, 397, 388 |
| ZCU102 2 | 400 | 399, once 402 (only 7 of its 10 places seen) | 401, twice 389 | 399, 403, 402, 399 |
| Brain-1 A (0.4 ns a bit) | 494 or 495 | 494 or 495 | 491 to 510, anywhere | 503, 507, 510, 491 |
| Brain-1 B | 495 or 496 | 495 or 496 | 498 to 508 | 493, 508, 507, 502 |

- **Lane 0's sender stays**, over resets and loads. The one bit to and fro is the reading: the sampling point lies on an edge of the bit there.
- **Lane 1's sender moves.** The word clock is lane 0's TXOUTCLK in both designs, and lane 1's serializer starts anywhere against it. This is ours, not the chips'.
- **Rule until that is mended: what must keep a calibration goes into lane 0** (SFP0 of a ZCU102, SFP1 of the pod). Its receiver's place is read in loopback and subtracted; nothing else moves.
- For lane 1 the window can be measured in 2 s and subtracted as well, but a reading that is one bit out is worth 0.1 ns between the clocks on a ZCU102 and 0.2 ns on a Brain-1. Better to mend the gateware: the transmit buffer
  bypassed and each lane's phase aligned to the word clock [UG576, UG482].
- The first run on Brain-1 A went from 491 to 517, wider than one window. Its cause is not found; it used lane 1, whose sender moves with each reset of everything, and that is enough to explain it.

The old run on ZCU102 1 from SFP2 to SFP0, 456 to 504 bits, fits only if two words slipped in during its third "everything" reset: the same two words as in the fault that has not come back.

### The correction, built into the program and tried on every link

`rabbit.py` now does it by itself: `join()` reads both receivers' places (`Lane.lateness`), `two_way()` takes them off the flight time, the code and the carrier. **No start needs a new calibration because of the receivers any more.**

- **TX_DISABLE stays high while the place is read**, so it can be done with a RabbitEars in the cage. The code cannot be used for this: the gateware plays it only with permission to send. A mark of 40 bits is
  written in place of the oscillator's pattern instead, which a lane can hold with TX_DISABLE high. Mark and code agreed in 192 of 192 resets on all eight lanes, and the pin was high in all 192 (`resets/mark.py`).
- **The sampling point must be brought off the edge first.** ZCU102 1's lane 0 stands on an edge after every reset (22 % of the bits beside an edge wrong, 0.0 % on the seven other lanes), and its place was read one bit too high in half
  of them: 0.1 ns, seen as two values of the flight time, 149.22 and 149.32 ns. So the clock recovery runs for 3 ms in the loopback, settles in the middle of the lane's own bits and is held again: 0.0 % on all eight lanes, and every place the
  same 6 s later, so it does not creep (`resets/centre.py`).
- **Flight time over fresh starts**, each with a reset of both receivers and a new joining (`resets/starts.py`):

| Link | Starts | Spread before the correction | Spread with it | Standard deviation |
|---|---|---|---|---|
| ZCU102 1 to ZCU102 2 | 11 | 2795 ps | **9 ps** | 2.8 ps |
| ZCU102 1 to Brain-1 B | 11 | 3291 ps | **16 ps** | 5.6 ps |
| ZCU102 2 to Brain-1 A | 11 | 3002 ps | **20 ps** | 5.3 ps |
| Brain-1 A to Brain-1 B | 10, 11, 11 | 5196, 4391, 4403 ps | **35, 41, 25 ps** | 13, 12, 8 ps |

  Without the settling the lanes that stand off an edge did a little better (ZCU102 1 to 2: 3.6 ps over 14 starts, ZCU102 2 to A: 8.5 ps over 11): the recovery stops a few ps to either side. It is kept all the same, because a lane on an
  edge is 100 ps out without it. With modules a bit is worth 1/31 of that on the carrier.
- **The clocks' difference** is what a user wants. One receiver was reset again and again while the link ran, ZCU102 1 to 2. Before, the difference jumped by -0.975 times half the change of place (79 resets, 0.83 ns rms); with the correction
  by -0.004 times (59 resets), and what is left, 34 ps rms, is what the two clocks wander in the pause of 0.1 s (`resets/diff.py`, `diff_fit.py`).
- Two faults met on the way. A late answer on the network left the two boards with different stretches, which ended a measurement; `follow()` now asks again, up to three times. And one of 47 starts between the Brain-1s failed with "has lost
  the other one's code": not explained, most likely left alone for too long by a busy PC. Starting again helps.
- **Still open:** lane 1's sender, as above. The flight time is right on lane 1, because the loopback holds the sender's share too; the clocks' difference there is wrong by it after a new load or a reset of the transmitters.
