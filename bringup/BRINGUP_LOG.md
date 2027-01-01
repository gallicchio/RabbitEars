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
- **Rule until that was mended (the same evening, below): what must keep a calibration goes into lane 0** (SFP0 of a ZCU102, SFP1 of the pod). Its receiver's place is read in loopback and subtracted; nothing else moves.
- For lane 1 the window can be measured in 2 s and subtracted as well, but a reading that is one bit out is worth 0.1 ns between the clocks on a ZCU102 and 0.2 ns on a Brain-1. Better to mend the gateware: the transmit buffer
  bypassed and each lane's phase aligned to the word clock [UG576, UG482].
- The first run on Brain-1 A went from 491 to 517, wider than one window. Its cause is not found; it used lane 1, whose sender moves with each reset of everything, and that is enough to explain it.

The old run on ZCU102 1 from SFP2 to SFP0, 456 to 504 bits, fits only if two words slipped in during its third "everything" reset: the same two words as in the fault that has not come back.
The counters could do that: count, code, oscillator and IF phase were four counters on a clock that such a reset cuts. They now wait at 0 until the clock is steady (`rtl/re_core.v`, `tb/tb_rest.v`: 300 cuts, 0 of 601 checks wrong; 600 wrong without it). In the bitstreams since 16:27 that day; in their starts on the boards the fault has not shown.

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
- **Open when this was written, mended below:** lane 1's sender. The flight time is right on lane 1, because the loopback holds the sender's share too; the clocks' difference there is wrong by it after a new load or a reset of the transmitters.

### Lane 1's sender, mended

Both designs now bypass the transmitters' elastic buffers, and the transceiver aligns each lane's serializer to the one word clock [UG576, UG482]. "Ready", and with it the permission to send, waits for the alignment. The same test as above
(`resets/tx.py`, 16 resets of the receivers each), first and last bit of the window:

| Board | Event | Lane 0 | Lane 1 |
|---|---|---|---|
| Brain-1 A | 6 resets of the transmitters | 460 to 464 ... 478 to 480 | 461 to 464 ... 477 to 480 |
| Brain-1 B | 3 loads | 461 to 463 ... 477 to 479 | 461 to 466 ... 479 to 480 |
| Brain-1 A, counters mended too | 6 resets of everything | 460 to 462 ... 478 to 479 | 460 to 463 ... 478 to 480 |
| **ZCU102 2**, counters mended too | 6 resets of everything | 327 to 329 ... 345 to 346 | 327 to 329 ... 345 to 346 |
| **ZCU102 1**, the same | 5 resets of everything | 327 to 328 ... 344 to 346 | 327 to 328 ... 345 to 346 |
| Brain-1 B, the same | 5 resets of everything | 461 to 462 ... 477 to 480 | 461 to 465 ... 477 to 480 |

- **Lane 1 now lies where lane 0 lies**, after every reset and load. Before, it began anywhere from 491 to 510 on Brain-1 A, and at 389 to 403 on ZCU102 2. (With 16 resets not every one of the ten places is seen, so a window that seems short at one end is no move; its true ends lie
  at 460 to 462 and 478 to 480.)
- **The window still begins a bit earlier or later from one reset to the next, on both lanes**, 0.4 ns on a Brain-1, 0.2 ns on a ZCU102. That bit is not the sender's: see the ring below.
- The delay through the loopback is shorter without the buffer: the middle of the places is 470 bits instead of 504 on a Brain-1, 337 instead of 407 on a ZCU102. `rabbit.py` knows both (`OWN`); **an old bitstream and the new
  program do not fit together**, and it says so when a place lies outside its window.
- ZCU102 2 to Brain-1 A with the new bitstreams, 12 fresh starts: flight time 139.186 ns, spread 18.5 ps (before the correction 2808 ps), as good as with the old ones. It is 14.7 ns shorter, by the buffers.
- `bits` now lets the clock recovery bring the sampling to the middle before it compares: 0 bits wrong, beside an edge or elsewhere, of 1052160 and 551680.

### The whole ring at once: do the clocks add up?

All four copper links at the same time, two lanes of each board in use. The clock differences round the ring, (Z1 - B) - (Z1 - Z2) - (Z2 - A) - (A - B), must add up to a constant: the clocks fall out, and what stays is what the two lanes of
each board delay differently. A sender or receiver that comes out of a reset at another place would move the sum (`ring/closure.py`). New bitstreams on all four boards.

| Before each start | Starts | The sum |
|---|---|---|
| Receivers reset | 7 | 28 to 65 ps |
| Everything reset | 7 | -42 to 1 ps |
| Receivers reset | 3 | -33 to -8 ps |
| All four boards loaded afresh | 3 | 30, 38, -11 ps |

- **All 20 starts lie between -42 and 65 ps**, sd 32 ps, without any calibration. A single bit is 200 ps on a ZCU102 and 400 ps on a Brain-1.
- **The odd bit is not the senders'.** The place read in loopback is sometimes odd, sometimes even. If that bit were a sender's move, the sum would follow it with a slope of 1: it is 0.04 +- 0.02 over the 10 starts with new senders
  (`ring/parity.py`). So the correction takes the bit off, and it costs nothing.
- **What the ring cannot see:** a move that both lanes of a board make together, and any fixed error of a single link.
- **The links must be evaluated over the same few milliseconds.** Read 10 ms apart, the sum scattered by 900 ps, because the Brain-1s' clocks wander that much; over a common stretch it scatters by 2 to 39 ps from round to round. A ZCU102
  keeps only 8 ms of records, so only about a third of the rounds had a stretch in common, some starts only one round.
- **Lost codes:** with four links driven by one PC, a start failed again and again with "has lost the other one's code" (9 failures beside 7 good starts in one run), nearly always between the Brain-1s. With two links at a time: none in
  14 starts each. That fits a link left alone for too long, as suspected before; it is not proved. A host that tracks on the board itself would not have it.
- Second lanes alone, 14 fresh starts each: ZCU102 1 to 2 84.382 ns, spread 11 ps; Brain-1 A to B 198.936 ns, spread 84 ps, sd 23 ps.

### Lent to the ECP5-white-rabbit session, 15:52 to 17:00

It ran CERN's White Rabbit design on both ZCU102s over the 3 m cable (they lock; the round trip came back within 16 ps over six reloads), and its own core on the Brain-1s against CERN's node over the 1 m cable (they lock, whichever leads).
**After its loads over JTAG, Linux answered on neither ZCU102.** ZCU102 2 had to be cut off without a clean shutdown: its root and the old system on partition 4 check clean, the boot partition had only its "not closed" mark. ZCU102 1 answered neither on its console nor to the kernel's emergency keys, and was cut off too; its system partition mounted without a repair, its boot partition had the same mark.
**It is that design, not JTAG:** at 17:15 the ECP5 session loaded it with `fpgautil` from a healthy Linux on ZCU102 1, and Linux was gone at once. Our own designs have done that in none of dozens of loads. A likely cause, not proved: CERN's
design does not contain the processor block (PS8), ours does. So a ZCU102 design without that block is loaded only after a clean shutdown.

### One bitstream for all four cages of a ZCU102 (18:30 to 18:50)

Until now a ZCU102 needed one bitstream for its upper two cages and another for the lower two. The new one holds two copies of the core, 0x8000 apart, on one word clock (`gateware/zcu102/zcu102_top.v`, `rtl/axil_split.v`). To the program they are
two boards, `zcu102:` and `zcu102lower:`, and may be used at once. Slack 0.948 ns. In Vivado's transceiver model both halves pass, and so does the Brain-1's top with the bypassed buffers, which had not been repeated since they came in.

On ZCU102 2 (`four_cages/halves.py`):
- **Both halves count the word clock alike**: the number kept at one common stamp agrees to the word after each of 12 resets, asked for by either half.
- **Each cage's TX_DISABLE follows its own lane alone**, as the optical modules in SFP1 and SFP3 see it.
- Loopback, 21 captures on each of the four lanes: 13 million bits compared, 0 wrong; every receiver between 327 and 346 bits.
- **The new design measures what the old one did:** SFP0 to Brain-1 A in three starts 139.181, 139.194 and 139.177 ns (139.186 ns in the afternoon, spread 18.5 ps).
- **Neighbours do not disturb.** With both lower cages sending the code all the time, or silent, 16 turns each: the flight time of SFP0's link moves by +0.05 +- 0.50 ps, and noise and level stay the same (`four_cages/neighbours.py`).

Not done yet: copper and fibre between the two ZCU102s at the same time (`four_cages/twin.py` is ready); ZCU102 1 was lent out.

### Do resets damage the FPGA's memories? (18:50 to 19:00)

The DroneChirp session found on Brain-1 A that a reset of the transmitters can change bits in a block RAM that is being read on their clock: up to 1 reset in 20, depending on the build. Our design reads two kinds that way: the code that a lane
sends, which is written again at every start, and the correlators' sine tables, **which nothing writes again until the next load, and whose damage nothing would show.**

`gateware/sw/memories.py` finds one wrong bit in either. The code is compared in loopback; for the tables the program feeds the raw bits that a lane captured into a model of the receiver in whole numbers and compares the sums. The model
met the simulator and both boards exactly at the first try, and a single bit changed in either memory is found.

| Board | Transmitters reset | Everything reset | Damage |
|---|---|---|---|
| ZCU102 2, four lanes | 24000 | 1200 | none |
| Brain-1 A, two lanes | 24000 | 1200 | none |

- So the rate is below 1 in 8000 for each of these two builds (95 %). The other session has since found what it is there (20:50): only copies read on the
  **receivers' recovered clock** are hit, while the PLL that both directions share locks again; none read on the transmit clock ever was. We have no memory on a recovered clock: all lanes run both ways on one transmit clock, and each build
  checks that. The test did meet the other conditions: the read addresses run on through a reset, and the PLL lost its lock in 100 of 100 resets looked at on each board.
- **What stays:** it also saw damage, in 8 of 832 cases, when the reference clock stopped for 1 ms without warning, and the PLL's lock bit stayed high through it. So after any doubt about the reference (another program set the Si570, a pod was
  switched), load the board again; the load checks the tables.
- **No gate was built in.** Only `bits` and the bench tests reset the transmitters at all. Instead `load` checks the tables each time, in about a second, with TX_DISABLE high; that finds damage from any cause. The rate depends on a build's wiring,
  so a new bitstream gets the long test once.

### One link left to itself, 18:57 to 19:41

ZCU102 2 to Brain-1 A over the 2 m cable, one start, 85200 two-way measurements in 43 minutes (`long/longrun.py`, `long/look.py`):
- **The flight time stays put:** 139.194 ns, every 10 s median within 3.3 ps, sd 0.63 ps, which is about what the scatter of the single measurements gives. Means over 30 s wander by 0.35 ps, over 1 min by 0.26, over 5 min by 0.04.
- The chips' temperatures moved by 3.6 K (ZCU102) and 0.7 K (Brain-1), too little to say more than: less than 0.2 ps/K and less than 0.9 ps/K. The run over a night will tell more.
- **The link was never lost,** although the PC twice left a lane without a look for more than 0.2 s, once for 0.45 s. The losses of the afternoon were between the two Brain-1s, and what loses those is still open.
- This is the flight time over a cable within one start. Between starts it moves by up to 26 ps (above), and the clocks' difference is another matter: the ring says what is known of it.

### The first run over a night, 20:51 to 23:12: every link fails from 73 minutes on, and why

The same two lanes again (`long/Z2_A_night.csv`, `.txt`). Good until 22:04: 171900 measurements in 1.21 h, flight time 139.184 ns, sd 0.51 ps, means over 5 min wander by 0.10 ps. One loss in that time, at 21:07:27, when the PC had left
both lanes alone for 0.24 and 0.26 s; joined again after 2 s. (Gaps up to 0.45 s did no harm in the evening, so such a gap can lose this link but need not.)

**At 22:04:10 the link was lost and did not come back:** 161 times "lane 0 did not pull in"; eight starts that seemed to work were lost within seconds or, once, gave nonsense for 100 s.

**The cause is ours, in gateware and program, and has nothing to do with the cable.** The gateware's word count had 40 bits, which last 4398.05 s at 250 MHz. The code table runs beside the count, 8000 words long, and everything that is measured supposes that the code
stands at the count modulo 8000. 2^40 is 3776 words more than whole codes. So from the first overflow on, the receiver's copy of the code was put 3776 words beside its place. Measured on ZCU102 2 before anything was touched, in its own loopback:

| | Code against count |
|---|---|
| 69 minutes after the overflow | 84817 bits |
| after a reset of everything, which starts both from 0 | 334 bits |
| difference | 84483 bits |
| expected, (8000 - 3776) words of 20 bits | 84480 bits, and up to 19 for the receiver's new place |

Brain-1 A, with half the word clock, had 5 minutes left and still read 463 bits as always. **With modules it would have been the same:** any session longer than 73 minutes (147 between two Brain-1s) would have failed until the next load. Nothing had
shown it, because every simulation lasts 0.2 s and the longest run before had 43 minutes.

**Mended:** the count turns over at 2^40 - 3776 = 1099511624000 words, whole codes for both rates; the program counts on past it; the program on the board takes a place that lies beyond it. The sums in `two_way()` now begin at the last whole code, because
a double that holds hours in seconds has no picoseconds left.
- Simulator: 22 pairs of moments between 4 and 125 ms after the start for the two overflows, from joining to the last measurement, all right. (Two more pairs, at 1 to 1.5 ms, came before the program's first look at the count; the link was right there too, but
  the clocks' difference is then a whole turn from what the test expects.) Four cases like these are now in `test_link.py`; three of them were tried with the old count and fail, one with "lane 0 did not pull in".
- `tb_rest.v` runs across it and finds a count that turns over one word late.
- Both bitstreams meet timing (0.973 ns ZCU102, 0.283 ns Brain-1); 24000 transmitter resets on each board damaged no memory.
- **On the boards:** loaded on ZCU102 2 and Brain-1 A at 23:35, the run started again at 23:39 (`long/Z2_A_night2.csv`). ZCU102 2's count turned over at 00:52:06, and the link went on: no loss, 139185.7 ps in the 10 s around it, 139185.9 and 139185.8 in the
  next two, with 0.5 ps of scatter from line to line. Five more followed until 05:12 (ZCU102 2 at 02:05, 03:19 and 04:32, Brain-1 A at 02:04 and
  04:31), none with a loss or a step. Afterwards, at 05:12, a new program joined the two boards three times out of three: that is what had failed.
- Vivado's transceiver models, whole tops: ZCU102, both halves, and Brain-1 at 3170 and 3270 ps, 0 errors.

### The second run over a night, 23:39 to 05:12: 18 losses, all after the PC had been silent for a quarter of a second

`long/Z2_A_night2.csv`, `.txt`: 890980 measurements in 5.54 h, 19 starts, 18 losses. Between losses the link is as good as before: lines of 10 s scatter by 0.3 to 0.5 ps.

**What loses it.** Before every one of the 18 losses the PC had left both lanes alone for 226 to 261 ms. There were 111 lines with such a gap, so about one in six costs the link.
- Made on purpose (05:15, the same two lanes, a pause put into the program): 0 of 39 lost after 0.10 s, 9 of 86 after 0.25 s, 21 of 57 after 0.40 s. The small rate by which `track()` brings the copy of the code back to the middle has no part in it: with it taken
  out before the pause, the losses are as many.
- **It is the clocks.** `long/free.py` lets the link run for 0.6 s with every record kept and nothing corrected, 58 times. The code wanders off the copy, by the same amount with opposite signs on the two boards, so it is the two clocks against each other:

| After the last correction | 50 ms | 100 ms | 200 ms | 250 ms | 300 ms | 400 ms | 590 ms |
|---|---|---|---|---|---|---|---|
| Code against copy, sd, chips of 32 ns (ZCU102) | 0.07 | 0.15 | 0.34 | 0.42 | 0.47 | more than early and late can tell | |
| Share of runs with less than 0.3 of the level (ZCU102 / Brain-1) | 0 | 0 | 0.02 / 0.02 | 0.05 / 0.03 | 0.12 / 0.19 | 0.28 / 0.29 | 0.57 / 0.50 |

- After a pause the program is late a second time: the FPGA keeps 512 records (8 ms on the ZCU102, 33 ms on the Brain-1) and then takes no more, so the first look after a pause sees the pause's beginning.
- This also fits the lost codes of 2026-12-25 with four links driven by one PC, where each lane has to wait for the others. Not tried again yet.
- **Where the pauses come from:** most last 250 ms, the 200 ms after which Linux sends a lost packet again and the program's usual 50. This PC's network card does count damaged frames (135 in 3 days), but not at the moments of the late answers: in 40 minutes from 05:18 on, ZCU102 2 gave 182582 answers, 9 of them 208 to 211 ms late, none of those with a damaged frame; the 2 damaged frames of that time delayed nothing. Where the packets get lost is not known.

**Modules would lose it the same way:** these are the hosts' own clocks. So the board has to follow the code itself, and not the PC over a network.

**Between two starts the flight time moves:** the medians of the 19 starts lie between 139179.3 and 139196.3 ps, sd 5.6 ps, though no transceiver was reset in between and each start holds its own value to 0.4 ps. The cause is below.

### Mended the same morning (2026-12-26, 05:19 to 05:50): the board follows the other clock by itself, and starts repeat

ZCU102 1 was restarted at 05:20 (Linux had been dead since CERN's design was loaded; power cut, boot partition's mark repaired, system partition clean, word clock 250.001 MHz) and has our four-cage bitstream.

**The loop now runs on the board.** The program on the board (`rabbit_io.c`, command `t`) reads the lane's records every 4 ms, sets the carrier's and the code's rates from the newest 5 ms, brings the copy of the code back to its middle and keeps the slots in line. The
PC hands the lanes over when it has joined them (`hand_over()`), and then only measures. The board also keeps the last 4096 records, each with the rates that held while it was made, and hands out the newest ones, where the gateware alone kept the oldest 512.
- Simulator: 29 of 29 links, 109 faults, 0 not as they should be. Two links are new: clocks twice as noisy as Jason's Brain-1s and a PC that says nothing for 0.3 s. Both fail when the board's loop is taken away ("lane 0 has lost the other one's code").
- ZCU102 1 to ZCU102 2 over the 3 m copper cable, silences of 0.1 to 1 s put in on purpose (`2026-12-26/silent.py`, 40 s each way): 0 of 71 lost, 7017 and 8913 corrections. With the PC following as before: 2 of 18 lost after 1 s, 0 of 45 after less (these two clocks are quieter than the
  Brain-1's).
- **ZCU102 1 to Brain-1 B over the 1 m cable, where it matters more (05:52):**

| The PC silent for | the boards follow | the PC follows, as before |
|---|---|---|
| 0.10 s | 0 of 15 lost | 0 of 13 lost |
| 0.25 s | 0 of 24 | 4 of 17 |
| 0.40 s | 0 of 12 | 3 of 8 |
| 1.00 s | 0 of 20 | 14 of 16 |

- It takes 6 % of one core while the PC is silent, on the ZCU102 as on the Brain-1; at 95 measurements a second 12 % and 16 %.
- By design the board still stops sending when no command has come for 3 s: a link does not outlive its PC.
- **43 minutes between ZCU102 1 and Brain-1 B** (`2026-12-26/Z1_B_board_follows.csv`, stopped by hand): 253170 measurements, no loss, 134510.0 ps, sd 0.30 ps, means over 5 min wander by 0.06 ps. The PC was never away for more than 87 ms in that time, so it
  says nothing about the pauses; the table above does.
- **Four links driven by one PC, which failed again and again on 2026-12-25, work** (`2026-12-26/ring/`): of 73 starts of the whole ring one had to be repeated, and that one before the lanes were handed over. Since then the listening lane is handed over as
  soon as its slots stand, before the PC searches for the answer: 60 of 60. So the lost codes of 2026-12-25 were the PC's.

### The ring again, now to a picosecond (06:37 to 06:41)

Same sum as on 2026-12-25, (Z1 - B) - (Z1 - Z2) - (Z2 - A) - (A - B). Each round now has 4 to 5 ms in common to all eight receivers (the board hands out its newest records), and rounds scatter by 1 to 3 ps; on 2026-12-25 it was 2 to 39 ps and two thirds of the rounds were lost.

| Between the starts | Starts | The sum |
|---|---|---|
| nothing | 11 | -0.4 to 1.0 ps |
| nothing, another program start | 40 | 1.6 to 8.7 ps, sd 1.4 ps |
| receivers reset | 10 | -15.9 to 15.6 ps, sd 8.8 ps |
| everything reset | 10 | -14.9 to 37.3 ps, sd 17.6 ps |

- **Four clocks and four links agree with each other within a picosecond or two as long as nothing is reset.** That is the electronics of the hosts and the cables alone; the radio comes on top.
- A reset of the receivers moves the sum by what the clock recovery's place within a bit does, and a reset of the senders by about as much again. A program's start moves it too, by some ps (`lateness()`). So tens of picoseconds are what a pair keeps without a
  calibration, and a calibration holds until the next reset.
- The first 11 starts gave 0.3 ps in the mean (a twelfth, after the lost link and with the places asked anew, -5.5 ps). That it is so near to 0 is chance: other program starts gave 5.7 and 14.5 ps.

**Why the flight time moved from start to start: our own look into the loopback.** At every start `lateness()` asks where in its word each receiver stands, in the transceiver's own loopback, and lets the clock recovery run there; it stops at another place within a bit each time.
`2026-12-26/starts.py`, copper between the ZCU102s, starts by twos with and without that look: without it a start repeats the one before within 0.8 ps, which is what the measurement can tell; with it the flight time jumps by up to 3.9 ps. Now it is
asked once after each reset, and after a lost link. 12 starts in a row then: sd 0.38 ps, the error of each being 0.23 to 0.59. **What it means for a calibration:** a reset, a load and a new program still each move it, by a few ps between ZCU102s and more with a Brain-1.

**The fibre cannot carry our slots as they are.** With both ZCU102s back, the link over the fibre failed with "no mark was seen". The optical modules need time after TX_DISABLE falls: some 10 us until there is code, which is then lost again for 20 to 30 us, so a third of
each 128 us slot is missing. Slots of 256 us were tried once and did not help at first sight. Left there: a RabbitEars module has no laser, and the comparison of copper and fibre was a check, not a need.

**83 minutes of the ring** (`2026-12-26/ring/long.csv`, 06:40 to 08:03, one start of all four links every 16 s): 307 starts, 2 more had to be repeated because a Brain-1's lane lost the code while the links were being joined. Between those two the sum stands still; at each of them it jumped, because
the places were asked anew after a lost code. Since 08:04 that is done only when a standing link is lost, not one that is being joined.

| | Starts | The sum |
|---|---|---|
| 06:40 to 06:58 | 65 | 0.6 ps, sd 1.0 ps |
| 06:58 to 07:54 | 207 | 7.3 ps, sd 1.0 ps; its quarters 7.5, 7.2, 7.2, 7.4 |
| 07:54 to 08:03 | 35 | -8.1 ps, sd 1.0 ps |

### A link outlives a fade (06:50 to 08:10)

A moving antenna has moments without a signal. Until now the first look without a code ended the link, and joining takes 2 s. Mended, in the simulator first (`fadefrom`, `fadeto`; cases fade-air and fade-cable in `test_link.py`), then on the boards. What was wrong, in the order found:
- **The program gave up at once.** Now it waits up to 2 s (`PATIENCE`), and the board goes on at the last rate and keeps the slots in line.
- **After 0.2 s and more the code is no longer where it was.** The PC looks at all places of the code in one recording (`find_again()`, the joining's own search) and puts the copy there. A search in small steps on the board was tried first and was too slow.
- **The frequency came back wrong by one turn a slot,** 4 kHz, when the clocks' rates had changed by 0.3 ppm meanwhile. The copy then stood 0.3 chips off its middle for good. The board now takes the frequency from piece to piece within a slot first.
- **Wrong carrier steps, fade or no fade:** with clocks as noisy as a Brain-1's, 2 of 480 simulated measurements stood on the wrong one of the carrier's 86 ps steps. The code's time came from a line of its own and missed the clocks' wandering by 17 to 22 ps rms. It is now taken as the carrier's time plus
  the mean difference of the two, in which the clocks fall out: 7 to 11 ps rms, and 0 of 480 wrong. A step needs 43.

Simulated clocks here are noisier than the real ones: over 0.2 s they run apart 2.3 times as far.

| Fades | Lost | Measuring again after the signal is back |
|---|---|---|
| Simulator, 0.3 to 1.2 s, modules and cable, 32 fades | 0 | 16 to 61 ms |
| ZCU102 1 to Brain-1 B, 0.1 to 1.5 s, 49 fades | 0 | 45 to 99 ms, at most 150 ms |
| Brain-1 A to Brain-1 B, 0.1 to 1.5 s, 40 fades | 0 | 61 to 135 ms, at most 163 ms |

On the boards both senders were told to send nothing for that time (`2026-12-26/fade.py`); a cable has no weak signal, only one or none. The flight time was the same before and after within 2 to 7 ps rms. All 31 simulated links and the 109 faults pass.


### A flight time that was only noise, and no word about it (2026-12-26, 08:10 to 11:32)

**The ring for 3.4 hours** (`2026-12-26/ring/day.csv`): 747 starts of all four links. In 742 of them the sum is -16.75 ps, sd 0.97 ps, its sixths between -17.0 and -16.5. **In the other 5 it was wrong by 32 ns to 2.2 us, and the program reported no fault.**
Each time the link between the two Brain-1s, once also the two others that end in a Brain-1.

- **The cause was made that same morning.** Since a lane lets a fade of up to 2 s pass, `track()` no longer stops when the code is gone. `follow()` looks for itself; the ring's program asks `two_way()` directly, and that measured the noise. Before, such a start was reported and repeated:
  2 of 307, now 5 of 747, the same share.
- **Mended:** `two_way()` refuses (`Unheard`) when a lane hears less than 0.4 of the level it is used to, whoever asks. New cases deaf-cable and deaf-air in `test_link.py`; on the two Brain-1s with the senders stopped it refused three times of three. The ring's program repeats such a start and writes down where the code
  really is.
- **A lost code no longer moves the ring's sum.** The 20 starts before and the 20 after each of the five agree within 0.6 ps; in `long.csv` the sum jumped by 7 and 15 ps at such moments. So asking for the receivers' places only once after a reset is right.
- Why a Brain-1's lane loses the code in one start of 150: next section.

### The board's program was held up by our own question (11:33 to 12:05)

The ring ran again with a start every 2.5 s (`2026-12-26/ring/deaf.csv`), and at a loss wrote down where the code was. Start 236 failed: the other one's code was there at full strength (28 dB) and at the right frequency, but the lane's copy stood 18 words (144 ns) off it. The sum before was -17.39 ps, after it
-17.20 ps: a repeated start does not move it any more. A second loss was 11 words off, and the frequency at which the board had stopped steering was about 150 Hz wrong.

- **What a healthy start shows as well:** some 100 ms after the hand-over the board's program stood still, with 80 and 84 ms missing from the records (the two starts looked at), and then the copy was 1.2 to 1.8 words off, the level down to 0.76. Four words are a chip.
- **Why:** `track()` asked for up to 4096 records and looks at 64. Printing them takes a Brain-1 about that long (inferred from the gap, not timed), and it does one thing at a time. In the ring two such programs share a Brain-1, so it takes longer still; a ZCU102 is faster and never lost a code this way.
- **Mended:** `track()` asks for 128; the board prints with a faster routine (not timed) and goes on steering while it prints; and the 5 ms from which it takes the frequency no longer reach over a gap in the records, in which a whole turn could be lost unseen.
- **After it,** on the Brain-1 pair, in the start looked at step by step: no gap over 2.8 ms after the hand-over, and the copy within 0.07 words of its middle.
- **In the simulator** (two new cases, `held-cable` and `held-air`): 84 ms without steering, with the clock noise measured on the Brain-1s, put the copy up to 1.7 words off, as on the boards, and the link lives (4 seeds). With four times that noise one seed of four lost the code for good. So such a
  hold-up can lose the code as a rare event; that it did so here is inferred.
- **The rule about gaps is not the mend.** Runs with it and without it give the same numbers to the last digit: the gateware's buffer holds 512 records (8.7 ms), and after a longer hold-up the 5 ms no longer reach back over the gap. It stays in, as it does no harm. What mends is that the program is no longer held up.
- **The proof: the ring ran 1006 starts in 32 minutes, one every 2 s, and lost no code** (`2026-12-26/ring/mended.csv`, 12:00 to 12:33). Before the change it was 7 of 1172; at that rate about 6 would have come, and none at all has a probability of 0.25 %. The sum: -27.49 ps, 0.90 ps rms from start to start.
  It was -17.4 ps before ZCU102 2 was loaded again at 12:00; a load resets senders and receivers, and that moves the sum by some tens of picoseconds, as before.
- **Not seen from its beginning:** the buffers of the real losses were too short for that.
- 3 of about 4000 joinings failed at the first try (twice "nothing heard", once "did not pull in"). The program repeats them, the sum does not mind. Next section.

### One joining in 2200 failed at the first try (12:33 to 13:25)

All four links were joined again and again, 20 minutes at a time, and at a failure each side looked again at once. The joinings in which another program on the same board began or ended do not count: that stops the senders of both lanes for a moment, by design.

| | joinings | "nothing heard" | "did not pull in" |
|---|---|---|---|
| before | 20171 | 7 | 2 |
| after the change | 19885 | 0 | 0 |

- **"Nothing heard":** the listener looks for the caller's code in recordings of one code length (32 us) and does not know the slots yet. Of 6000 looks on two links 47 % fell into a gap; which ones depends only on the place in the 256 us of a pair of slots. It gave up after 12. The looks sometimes keep step with
  the slots: 12 and more in a row fell into gaps four times in the 6000, by chance it would have been 0.4 times.
- **"Did not pull in":** the first line of both failures has an impossible frequency, 272 and 276 ppm, where the clocks are 10 and 22 ppm apart. The frequency comes from how far the code ran between two looks. A look that catches only the end of a slot knows the place well (none of 3200 was wrong) but the frequency only to one
  or two steps of 15.6 kHz, and with 120 ms between the looks that is enough to miscount one code length on a cable (83 ppm a step at 187.5 MHz). With modules a step is 2.7 ppm, so there it would hardly happen.
- **Mended in `acquire()`:** up to 40 looks; the waits between them go over the whole pair of slots; the frequency from the stronger one of the two looks; and a new first look when more than 60 ms lie between the two.

### The night in the ring: 4100 starts, none failed (2026-12-26, 13:25, to 2026-12-27, 07:31)

One start every 16 s for 18.1 hours, on the copper ring of four links between the two ZCU102s and the two Brain-1s. A start drops all four links and joins them again; the transceivers are not reset. Ten measurements each. Data: `2026-12-26/ring/night.csv`.

| | |
|---|---|
| Starts, and failures | 4100, and 0 (before the two repairs of 26 December: 7 of 1172). By chance alone 0 would still be seen in 1 of 20 such nights if 0.07 % of the starts failed |
| Sum round the ring | mean -10.13 ps, 0.88 ps rms from start to start, all between -13.7 and -5.7 ps |
| Means of 60 starts | -10.61 to -9.73 ps, 0.17 ps rms; the single starts alone would give 0.11 |
| Measurements left out | 170 of 41000, for too few records of one link in the stretch that all four share; at most 2 in one start |

- **What it says:** the hosts' gateware, the board program and `rabbit.py` join and measure through a night without help. The sum does not wander by more than 1 ps.
- **What it does not say:** nothing about the radio; no module has arrived. The sum's offset of -10 ps is not explained: it changes by some tens of picoseconds when a board is loaded or its transceivers are reset, as noted above.

## 2026-12-29: how small a signal do the hosts hear?

Why asked: the module's second limiter, U402, hands its host 600 mV peak to peak or 300, its data sheet does not say which, and nothing can be written to it. Until today every cable had been run at the full 743 to 765 mV.
The senders' swing is a register, so the ring's four copper cables can stand in for a weak module. Scripts and data: `2026-12-29/`.

**As found, the ZCU102s hear everything and the Brain-1s do not** (`swing.py`, `swing_as_found.csv`): Brain-1 A to B, 0 joinings of 12 at 377 mV, and B's lane 1 read 90 % ones at 316.

**Where the threshold stands** (`offset.py`): each sender plays ten ones and ten zeros, the receiver counts ones. After each reset of the receivers:

| | ones, at 743 mV and more | at 499 to 253 mV |
|---|---|---|
| ZCU102, 4 lanes | 49.9 to 50.1 % | 49.9 to 50.2 %; at 134 mV still 49.8 to 50.3 (the equaliser held, as we run it) |
| Brain-1, 4 lanes | 49.0 to 51.0 % | **another value after each reset: 50, or 70 to 95, or 5 to 30 %** |

- So a Brain-1's threshold (GTP) stands up to some 200 mV off, and a reset draws it anew. Holding or freeing the equaliser afterwards changes little.
- The count at 743 mV foretells it: of 104 resets within 0.1 % of a half 103 were good at 499 mV, of 37 that were 0.8 % off or more none was.
- The loopback shows nothing of it: 50.0 % at every swing after every reset (`own_offset.py`).
- **What arrives during the reset decides** (`reset_with.py`, `reset_in_loop.py`): the slower and stronger, the worse. A module sends noise around 187.5 MHz at all times, so choosing among resets alone does not do: with such a wave of 253 mV
  arriving, 60 resets in a row left B's lane 1 deaf.

**The cure, in the program only:** the receivers are reset while they listen to their own sender in the loopback, ten ones and ten zeros at 743 mV, the equaliser free. With another signal on the cable all the time:

| 16 resets each | good (48 to 52 % ones) at 499 mV, A / B | at 377 mV | at 253 mV |
|---|---|---|---|
| listening to the cable | 5 / 3 | 4 / 2 | 2 / 2 |
| **in the loopback, ten and ten, equaliser free** | **16 / 16** | **16 / 16** | 2 / 16 (A: 48 to 53 %) |
| in the loopback, 1010 or silence | 7 to 16 / 6 to 10 | 3 to 12 / 3 to 5 | 3 to 10 / 0 to 4 |

- `rabbit.py`: `Host.thresholds()` counts ones in what arrives and does this until they are half; `link` and `listen` call it when the modules are up and before anything is armed, `cable` through `square()`. TX_DISABLE stays high meanwhile. `tb/test_thresholds.py` holds it
  against an imitation of the fault. No new bitstream.
- **The links after it** (`swing_cured.csv`), all four cables, both senders turned down together: every start at 253 mV (ZCU102: 134) and above ended in a link of full strength, some after a second or third try; the flight time (means of two starts) stays within 16 ps of its value at
  full swing down to 316 mV (ZCU102: 199), and within 38 ps at 253. Between ZCU102s level and noise at 67 mV are those at 765. The Brain-1 pair fails at 126 mV.
- **For the modules:** 300 mV is enough for both hosts. Counting ones has to be the first look at a module in a Brain-1.
- **It does not creep, it hops:** over 20 s after four such resets each lane stood still, A's at 47.6, 50.2 or 53.0 % (at 253 mV), B's within 0.8 % (`settle.py`). Twice A's hopped by one such step in the first half minute of a longer run. All three hear well.
  How often that happens, and whether warmth moves it: a night of `drift.py`, under 2026-12-30.
- Not measured: a module's real signal, noise with edges of its own. A cable's square wave is kinder than that.

## 2026-12-29, evening: a block RAM can lose words when only its read clock glitches (measured by ECP5-white-rabbit, mended in our core)

- **Measured there** on the LFE5U-25F of an ECP5 board, 16 block RAMs, write enable low: short pulses laid over the read clock spoilt 959 words in some 790 rounds of 0.17 s; none with the address still or the read port off. A spoilt word stays until it is written or the FPGA is loaded.
  AMD's guide UG473, p. 12, says so of the 7 series (quoted by that session; we have not read it).
- **Ours:** the correlators' three sine tables a lane are read on the word clock at all times, and a reset of the transmitters stops that clock. On the ZCU102 and the Brain-1 this very case lost nothing in 24000 resets each (25 December, above), and `load` checks the tables.
  The ECP5 host has no such check: `memories.py` knows only 20-bit words.
- **Mended in `re_core.v`:** a reset of the transmitters (register 008, bit 0 or 2) first stops the reads, goes out 16 register clocks later, and the reads begin again 1024 clocks after the word clock is well. `tb/tb_gate.v`: 60 resets with a wild clock, 0 reads on 80668 edges, against 80445
  without the gate. The simulator's 35 link cases (the same figures as before the change), 109 faults and the threshold test pass with it. In Yosys' netlist for the ECP5 the enable reaches all 13 block RAMs that are read on that clock: the three tables, and the ten of the code's memory.
- **The Xilinx bitstreams stay as they are,** with the gate off in both tops (GATE = 0), so that source and bitstream agree. The ZCU102 has two cores on one word clock, and a reset from one would come without notice to the other: a gate there needs more than the parameter.
- **Not measured:** how the ECP5's word clock really stops in a reset, and the gate on a chip. It does not help when the clock fails without a reset from the core: load the FPGA again then.

## 2026-12-30: the night, the ring, and four faults of our own

**The receivers' thresholds stay where they were put** (`2026-12-29/drift.py`, `drift_night.csv`: 15.4 h, a look every 30 s, both chips warmed every other hour, no reset). Share of ones at 253 mV, the smallest swing:

| | over the night | with the chip's warmth |
|---|---|---|
| Brain-1 A, lane 1 | one hop in the first 30 s (49.9 to 53.0 %), then 52.94 to 53.10 % | +0.012 % per degree C, 54 to 58 degrees |
| Brain-1 B, lane 1 | 49.2 to 50.9 %, 50.07 in the mean | -0.016 % per degree C, 56 to 61 degrees |

At 743 mV both stay within 0.8 % of a half, at 499 within 1.2 %. A start with deaf receivers stays a matter of the start, not of the hours after it.

**The ring of four boards again,** now also with the thresholds set before each start (`2026-12-25/ring/closure.py`, `CURE=1`; data in `2026-12-30/ring/`). The sum round the ring should be the same after each start:

| before each start | thresholds set | starts | the sum: mean, sd, smallest to largest, ps |
|---|---|---|---|
| nothing | | 20 and 20 | -2.8, 0.9, -4.3 to -1.4; and +18.3, 0.8, 16.6 to 19.5 |
| the receivers reset | no | 20 and 20 | -14.1, 8.4, -31.7 to -2.2; and +18.6, 10.3, 4.4 to 40.6 |
| the receivers reset | yes | 20 | -5.4, 10.7, -22.6 to 15.1 |
| everything reset | no | 20 and 20 | +3.9, 28.2, -46.9 to 74.2; and -8.8, 23.1, -62.3 to 35.6 |
| everything reset | yes | 5 | -12.9 to 0.4 (then the fault below stopped it, twice) |

Setting the thresholds costs nothing in timing. Resets move the sum about as on 26 December (8.8 and 17.6 ps then).

**1. A Brain-1's word clock sometimes does not start** (`clock4.py`). After a reset of everything the second transmitter never ends its start-up, and all counters stand still for good. Board B: 18 of 1709 resets; board A: 0 of 1938. A reset of the receivers does not help, a second one of
everything did every time. Mended in `rabbit.py`, `transceivers()`: it looks, and resets everything again. In 4196 resets after that it had to do so 16 times (B 13, A 3), never twice running, and no start was left ill.

**2. The board's program did not write a rate of 0** (`trace.py`). `memories.py` reported one correlator sum in a hundred as wrong, on all four boards; on 25 December it had found none in 1200 looks. Neither the memories nor the arithmetic was at fault. `rabbit_io` writes only what changes, and at its
own start it took the lanes' rates for 0. So a rate of 0, ordered first, was never written, and the copy of the code crept on at the rate that the program before had left: register 0x17ed7, a word in 43,823, and the odd sums came every 43,904 words. Our links never order exactly 0, but
`rabbitears.py load` could call a good table damaged, and between hosts at one frequency the rate is 0. Mended: `io_start()` reads the rates that it finds. Afterwards 0 wrong in 600 looks at each Brain-1 and 300 at each ZCU102.

**3. Between hosts at ONE frequency the code chooses a wrong step of the carrier** (simulated, and computed a second time without the simulator, `exact.py`; not yet seen on a radio, there is none). That is White Rabbit's normal state, and also that of two modules in one host.

- Between free clocks everything was right to 0.1 ps. With the clocks alike the fraction of a step is right to 1 ps, but the step itself was wrong by up to 4 between ZCU102s and by up to 9 between Brain-1s; a step is 86 ps.
- Why: a one-bit receiver also gives a weak image of the code, which pushes early against late with the carrier's phase. Between free clocks that phase turns and the push averages out. Between locked ones it stands. Computed apart it has the same size: 381 ps sd at 2.5 Gb/s, 117 to 158 at 5; noise at 13 dB
  below the signal brings it to about 100. So it is worst on the bench, with strong signals.
- What did not cure it: turning the oscillator's pattern by whole bits (helps at 5 Gb/s only), the copy of the code on both neighbouring words, a carrier that sweeps by one turn a code.
- **How little difference is enough** (`one_frequency.py`, twelve measurements of 4 ms, 8 distances each): at 0 ppm 6 of 8 and 7 of 8 rows wrong; at 0.05, 0.1, 0.2, 0.5, 1, 2 and 5 ppm none of 112.
  What counts is how often the carrier turns while the code is averaged. Between Brain-1s means over 14 to 20 turns still missed by up to 61 ps (4 of 304 by more than half a step), over 30 and more by 31 at most (0 of 2384); between ZCU102s by 19. So the program asks for 30 turns: 0.1 ppm for 50 ms, 1 ppm for 5 ms.
- **So: choose the step while the clocks still differ, and carry it through their lock.** `rabbit.py`, `steps()` does it, and marks each measurement `sure` or not. No new gateware. `test_link.py` has two cases that lock (`locks-zz`, `locks-bb`): right to 0.1 ps, where the code alone was 31 ps off in the mean with
  62 ps of scatter. From one row of measurements to the next it goes only when the clocks are quiet and the pull is gentle (`carry.py`: 0.3 ppm with 0.1 s, all rows right to 0.4 ps); in quicker pulls and between clocks as
  noisy as the Brain-1s' it stops and says "not sure"; never was a wrong step called sure (16 runs). A host that follows the carrier every 4 ms by itself, as an ECP5 node would, has no such gaps.
  Two modules in one host stay "not sure".

**4. Vivado refused the core since the evening before.** One line of the new gate in `re_core.v` gave a value to one of two wires in one declaration; Verilator, Icarus and Yosys take that, Vivado does not (Synth 8-1577). The bitstreams on the boards are older and good, but neither Xilinx host could have been
built from the source. Mended, and `gateware/sim/build.sh` now lets Vivado's parser read the gateware first, which takes a second and finds it.

**The ring while each board is warmed at its own pace** (`2026-12-29/heat.py`, `2026-12-30/ring/warm.csv`, `heat.csv`, `warm_eval.py`): 1155 starts in 1.66 h, none failed, no reset between. The sum stayed within 24 to 35 ps, 1.3 ps rms. The chips moved by 3 to 5 degrees C. None of the four boards moves the sum or any
of the four links by more than 0.13 ps per degree, and that is no more than the error of the fit (0.05 to 0.15). It drifted by less than 0.25 ps an hour. Before that, a run right after resets, the senders by oversight still at their smallest swing, had failed 35 times in a minute: two of the Brain-1s' lanes stood at 81 and 95 % ones. That led to the next.

## 2026-12-30, noon: why a Brain-1's receiver was deaf, and its cure in one pin

The GTP's receiver has a port `RXLPMOSINTNTRLEN` that UG482 (v1.9) does not explain and that the wizard ties low, here as in Xilinx's other cores. **Low, nothing brings the receiver's threshold to the middle;** it stays where the reset happened to leave it. **High, the receiver does it by itself.**

| 12 resets with ten and ten arriving, two looks each at 253 mV, four lanes (`integrator/pins.py`, a trial bitstream with eleven of the receiver's inputs on register bits) | looks within 48 to 52 % ones |
|---|---|
| as the wizard has it | 11 of 48; the others 5 to 95 % |
| **`RXLPMOSINTNTRLEN` high,** from before the reset or only after it | **48 of 48 and 48 of 48, all 50.0 %** |
| offset loop held (`RXOSHOLD`) or fixed (`RXOSOVRDEN`), the equaliser's two overrides | 7 to 18 of 48 |
| `RXOSINTEN` low, `RXOSINTNTRLEN` high | 0 of 48, always the same wrong place |
| `RXOSINTHOLD`, `RXOSINTOVRDEN`, `RXOSINTPD`, `RXOSCALRESET` high during a reset | the receiver stays silent |

It still tells the truth (`integrator/honest.py`): of 10, 25, 50, 75 and 90 % ones sent it reads 11 to 15, 26, 50, 74 and 86 to 89 at 253 mV, where the old state left one or two of the four lanes at 5 or 90 to 95 whatever was sent. `brain1/build.tcl` ties it high since today. With the new bitstream, on both boards:

| | old bitstream, thresholds not set | new bitstream, thresholds not set |
|---|---|---|
| links that start, 108 tries over four cables and nine swings (`integrator/swing_*.csv`) | 94 | **108** |
| Brain-1 to Brain-1 at 377, 316, 253 and 126 mV, 3 starts each | 0, 2, 0, 0 | 3, 3, 3, 3 |
| their flight time at 316 mV against 743 | 110 ps longer in one of two starts | within 6 ps |
| the correlators' sum at 126 mV against full swing | no link | the same to 0.3 % |

- So a Brain-1 hears a module's 300 mV with room to spare. At 57 mV it still links, with 6 to 42 % of its strength lost and up to 230 ps off.
- Bit for bit in the loopback 561,920 bits, none wrong; the correlators' tables and the code's memory whole in 300 looks at each board.
- **The word clock** needs its restart as before: 3 of 1246 resets on board A, 0 of 1285 on B this time.
- **The ring's sum after resets is no steadier:** 11.4 and 10.1 ps sd with the receivers reset, 28.3 and 17.2 with everything (100 starts, none failed). The thresholds were not its cause.
- `Host.thresholds()` and `square()` stay as a check. They find nothing to do now.
- The night's `drift.py` and the thresholds' tables of 29 December describe the old bitstream.

**The ring at the weakest signal a module may give** (`integrator/ring_small.csv`, 12:04 to 15:34): senders at 253 mV (Brain-1) and 265 mV (ZCU102), all receivers reset before each start, no thresholds set.

- **2457 starts in 3.5 h.** Three failed and worked when repeated: the two directions of one link had less than the needed time in common (0.2, -0.1 and -0.6 ms where 5 to 6 are usual; two on ZCU102 to Brain-1 B, one between the Brain-1s). The program refused them by itself. Cause not known.
- **The sum:** mean -10.6 ps, sd 10.0, from -40.6 to 23.7. Each hour's mean lies within 0.5 ps of the others, its sd between 9.7 and 10.8. One start says nothing about the next (correlation 0.02), so the resets draw anew each time and the mean of many starts is worth more than one.
- The single links: 3.0 (ZCU102 to ZCU102) to 6.8 ps (Brain-1 to Brain-1) sd.
- Same spread as at full swing (8 to 11 ps, 20 starts each): the small signal costs nothing in timing.
- During it the USB hub that also carries ZCU102 2's JTAG and serial port was switched off and on by another project, again and again from 14:45. No start failed after that, and the board did not restart.

## 2026-12-31, night: the board's program now leaves in order even when nobody reads its answers

CostasLink-FMC's reviewers found faults in a program that descends from our `rabbit_io`. Three stood in ours too; `gateware/tb/test_helper.py` showed each on the old program first.

| | Before | Now |
|---|---|---|
| Nobody reads a long answer (the PC's program stopped, the network gone) | it hung inside a write that no signal could end, and never disarmed the module | it leaves after 10 s, or at once on a signal |
| A second copy on the same cages | took the registers over and switched the first one's lanes off | waits 15 s, then names the process that has them and ends. The ZCU102's two pairs of cages are locked apart |
| Ctrl-C at the PC | ended ssh at once, so the PC's program could put nothing back | the link stays until the program has closed it |

- **The module could not have gone on sending:** the gateware's watchdog takes TX_DISABLE high by itself. What was lost is the second lock, ARM_N.
- **Left as it is:** `kill -9` of the helper. The same watchdog stops the sender, ARM_N stays armed, and the next program takes TX_DISABLE high and lets ARM_N go back to rest before it does anything else with the module (`Module.bring_up`).
- **On both ZCU102s:** 7 runs of 100 measurements with each helper, in turn: flight time 84,382.8 (new) and 84,382.5 ps, scatter 3.1 to 4.4 and 3.1 to 5.9 ps rms. A command and its answer take 0.20 ms, 2 MB 0.18 s. A stopped reader behind ssh: gone after 13 s.
- **Not yet on the Brain-1s,** which are lent out until 2027-01-03: built, not run. `rabbitears.py` refuses the old helper there (version 5 is asked for), so `load` comes first.
