# The host's gateware and programs

What a host needs to play the modem for RabbitEars modules, for three boards: a **ZCU102**, a **Brain-1** with the SZG-DUALSFP pod, and the open **ECP5 host**
(`~/pcbs/ECP5-white-rabbit`, which has its own top around the same core). It has run on two ZCU102s and two Brain-1s over plain SFP cables since 2026-12-25 ([`BRINGUP_LOG.md`](../bringup/BRINGUP_LOG.md)), never yet with a module; the ECP5 host has not run. What is simulated and what is not is listed below.
What each board asks for: [`docs/HOSTS_XILINX.md`](../docs/HOSTS_XILINX.md).

| Folder | What |
|---|---|
| `rtl/` | the core, plain Verilog, no vendor parts: `re_core.v` (registers, one time for two lanes), `re_lane.v` and what is in it: pattern player, slots, **guard** (the last word on TX_DISABLE), one-bit receiver, record buffer, capture |
| `brain1/`, `zcu102/` | each board's top, pins and Vivado 2024.1 script; `common.tcl` is their shared end and refuses a build that misses its timing or has more than one word clock |
| `patterns/` | the searched one-bit patterns and tables, by line rate; `sw/patterns.py make` writes them. `if.mem` is the same code on the 187.5 MHz that a module would deliver, for a cable without modules |
| `sw/rabbitears.py` | **the bench's command line**; every command also runs against the simulator |
| `sw/memories.py` | are the tables in the FPGA whole? bit for bit on the running board; `load` asks each time |
| `sw/rabbit.py` | bringing a module up, arming it, finding and joining the other one, two-way measurements |
| `sw/board/rabbit_io.c` | the small program on the board: registers, I2C, watchdog, disarming on its way out; once a link stands it follows the other one's clock and keeps the slots in line, every 4 ms |
| `sim/` | two hosts with the real core and the real board program, four modules made **from the board's netlist**, clocks, air |
| `tb/` | the tests: `test_link.py`, `test_faults.py`, `test_thresholds.py`, `test_helper.py`, `calibrate_code.py`, `xsim/` |

## Building

```bash
gateware/sim/build.sh                                                    # the simulator, half a minute
python3 gateware/tb/test_link.py; python3 gateware/tb/test_faults.py     # 37 cases: 10 minutes, nine at a time (JOBS=9); 109 faults: under 5
gateware/sw/board/build.sh                                               # rabbit_io for both boards -> build/out
vivado -mode batch -source gateware/brain1/build.tcl                     # -> build/out/rabbit_brain1.bit
vivado -mode batch -source gateware/zcu102/build.tcl                     # -> build/out/rabbit_zcu102.bin, all four cages; needs an Enterprise licence; ten minutes
vivado -mode batch -source gateware/zcu102/build.tcl -tclargs build/zcu102_standin standin      # the same on a part that needs none: timing only
DEFS=EARLY gateware/tb/xsim/run.sh brain1 3170 3270 3370                 # the top with Vivado's transceiver model, for some cable delays: three minutes
gateware/tb/xsim/run.sh zcu102 3170 3270                                 # the same; needs the core made by either of the two lines above
iverilog -g2012 -s tb -o /tmp/a gateware/tb/tb_axil.v gateware/rtl/axil_regs.v && vvp -n /tmp/a      # the register bus against a strict master
iverilog -g2012 -o /tmp/s -y gateware/rtl gateware/tb/tb_split.v && vvp -n /tmp/s                    # one register bus for the ZCU102's two halves
iverilog -g2012 -s tb -o /tmp/m gateware/tb/tb_mul.v gateware/rtl/re_mul.v && vvp -n /tmp/m           # the multiplier; again with -DYOSYS for the ECP5's
iverilog -g2012 -o /tmp/r -y gateware/rtl gateware/rtl/cdc.v gateware/tb/tb_rest.v && (cd gateware/patterns/5 && vvp -n /tmp/r)   # the counters begin together after the word clock was cut
iverilog -g2012 -s tb -o /tmp/g -y gateware/rtl gateware/rtl/cdc.v gateware/tb/tb_gate.v && (cd gateware/patterns/5 && vvp -n /tmp/g)   # no block RAM is read while a reset disturbs the word clock: half a minute; with -DOPEN it must fail
```

Vivado 2024.1 because Jason's earlier transceiver projects for both boards were built and measured with it, and because it is the newest one installed.
**The ZCU102's chip needs the Enterprise edition's licence for the computer that builds.** The part of the Brain-1 needs none.

## At the bench

`docs/BRINGUP.md` says when to use which. The same lines with `sim2.5` or `sim5` in place of the board are the rehearsal.

```bash
rabbitears.py load    brain1:root@ADDRESS
rabbitears.py cages   brain1:root@ADDRESS zcu102:petalinux@ADDRESS       # which cable joins which cages, by their identity chips
rabbitears.py bits    brain1:root@ADDRESS/0 brain1:root@ADDRESS/1       # no modules, a plain SFP cable: bit for bit
rabbitears.py cable   zcu102:petalinux@ADDRESS brain1:root@ADDRESS      # no modules, a plain SFP cable: the whole two-way measurement
memories.py           zcu102:petalinux@ADDRESS 120 200 1                 # do resets damage the FPGA's memories? once for each new bitstream, four minutes
rabbitears.py look    brain1:root@ADDRESS/0
rabbitears.py power   brain1:root@ADDRESS/0                      # into a load
rabbitears.py link    brain1:root@ADDRESS/0 brain1:root@ADDRESS/1 n=1000 log=one_board.csv
rabbitears.py link    zcu102:petalinux@ADDRESS brain1:root@ADDRESS att=10 n=1000
```

## How it works

The carrier is 5812.5 MHz, the oscillator 5625, the IF 187.5. A code of 1000 chips at 31.25 Mchip/s (32 us) is sent as MSK in slots of 128 us. The two ends take turns, and while an end listens it
plays the oscillator. Received bits are mixed to zero by tables, turned back by a numerically controlled oscillator, and added up against the code: early, prompt, late. Each piece of a slot
becomes a record; the PC fits both directions' phases to one moment. The code's place says which of the carrier's 86 ps steps is right, and one slot left out on purpose
says which frame is which.

**What keeps it silent:** the guard runs on the register clock and lets TX_DISABLE fall only while the program asks and feeds the watchdog, the slot times are legal, the word clock runs, the
transceiver is ready, and the module has been there for 50 ms. A transmission longer than its limit trips it for good. The module's own ARM_N is the second lock.

## What the simulations say (2026-12-24)

- **Links** (`test_link.py`): 37 cases, every pair of hosts, 30 m/s with 3 g, 1 km at -87 dBm, 2 km, two modules in one board, plain cables, a slow network, a PC that is silent for 0.3 s, a fade of 0.1 s, a word count that turns over. Ten measurements of
  4 ms each scatter by 0.004 to 0.04 ps rms with modules, and the result is within 20 ps of the truth, which a wrong one of the carrier's 86 ps steps would not be.
  **That is receiver noise only.** The transceivers' jitter, temperature, reflections and the amplifiers' drifts are not in it, and they will decide the real figure.
- **Five faults of our own program, found on 2026-12-24** when the simulator was made to let time pass while the PC computes and while a command travels (0.5 ms each), and when delays and distances
  were swept. All are mended: joining failed on any real network, because at 20 ppm the code runs away by 5 words a millisecond while the PC thinks (`p` in `rabbit_io.c`, `acquire()`); two modules on
  one clock joined or not by the length of the path; the slots were lined up once and never again, enough for 0.2 s (`keep()`); at 1 km the carrier's step was wrong by one;
  the receiver's copy of the code stood up to half a word off its middle, by chance, which moved the code's time by up to 40 ps from start to start and with it the carrier's step (`centre()`; found
  after the ECP5 node's session saw the step change between runs).
- **The word count turns over** 73 minutes after a load at 5 Gb/s and 147 minutes at 2.5 Gb/s (`TURN` in `re_core.v` and `rabbit.py`: 2^40 - 3776 words, a whole number of codes). `rabbit.py` counts on past it
  (`grow()`), and `leftA`, `leftB` start a simulated host shortly before it. Until 2026-12-25 it was 2^40, and no lane could be joined afterwards until the board was loaded again
  ([`BRINGUP_LOG.md`](../bringup/BRINGUP_LOG.md), 23:10). The program refuses a bitstream older than version 3.
- **The board follows the other's clock by itself** (`t` in `rabbit_io.c`, `hand_over()` in `rabbit.py`, since 2026-12-26). Before, the PC did it over the network; with clocks as noisy as the real ones, 0.3 s of silence
  loses the link then, in the simulator as on the bench ([`BRINGUP_LOG.md`](../bringup/BRINGUP_LOG.md), 2026-12-26). It takes 6 % of one core, on either board. If no command comes for 3 s the board stops sending, as before.
- **A link outlives a fade** of up to 2 s (`PATIENCE`, `find_again()`): the board goes on at the last rate, the PC finds the code again, and it measures 20 to 160 ms after the signal is back, on the bench as in the simulator.
- **Hosts at one frequency** (White Rabbit's normal state, or two modules in one host): the code cannot choose the carrier's step, so it is chosen while the clocks still differ, over 30 turns of the carrier or more, and carried on (`steps()`, 2026-12-30; [`BRINGUP_LOG.md`](../bringup/BRINGUP_LOG.md)).
  Each measurement says whether its step is `sure`.
- **Unlike hosts have a constant offset** (4.35 ns between a ZCU102 and a Brain-1 as simulated), to be calibrated once. The code differs from the carrier by a constant too: +26 ps
  between a ZCU102 and a Brain-1, -45 between the ECP5 host and a ZCU102, and 43 is the limit. Give `link` that figure as `cal_ps`, once measured, before the choice of the carrier's step is
  trusted. Two like hosts: within 10 ps, no figure needed.
- **The helper's way out** (`test_helper.py`, 16 s): the real `rabbit_io` on a file in place of the registers. It takes the permission to send away when its input ends, on a signal, when its reader goes, and after 10 s in which nobody reads;
  a second copy on the same cages waits and is turned away; Ctrl-C leaves the link alive for the program's own end.
- **Thresholds** (`test_thresholds.py`): 200 starts of an imitated Brain-1 whose receivers come out of reset deaf, as measured on 2026-12-29 (the bitstream of 2026-12-30 mends the cause); and that a good receiver is left alone and a hopeless one refused.
- **Faults** (`test_faults.py`): 109, one at a time. [`BRINGUP.md`](../docs/BRINGUP.md) section 3 says what came of it.

- **The transceivers** (`tb/xsim/`), with Vivado's own models: each board's whole top, one lane's transmitter wired to the other's receiver. Out of reset with the clock recovery and the equalizer
  held; 1100 of 1100 bits right at every delay tried (Brain-1: 3.17, 3.27, 3.37, 3.47 ns; ZCU102: 3.17, 3.22, 3.27, 3.32 ns); the same delay every time; TX_DISABLE never low.
  **One thing is cut short there:** the GTP's receiver first calibrates its offset, for which the wizard sets no time limit, and the model had not ended that after 250 us in Xilinx's own example design either.
  A real GTP does end it: Jason's earlier Brain-1 design, made by the same wizard, reported its receivers ready and ran without errors (with nothing held). `rabbitears.py` says so if a transceiver is not ready.
- **The register bus** (`tb/tb_axil.v`): 800 writes and reads with a master that is ready always, late and at random.
- **The correlators' multipliers** (`tb/tb_mul.v`): every pair of factors, 524 288, right in both forms of `rtl/re_mul.v`: the plain one for Vivado and the simulators, and the ECP5's own multiplier
  by name for Yosys, there against a model of the cell. By name because in the full ECP5 node one placement of two reached 114 of 125 MHz: the multiplier stood 57 columns from its registers. The core alone does
  not show it (170 to 185 MHz with four seeds, before and after). The full node does: 158.7, 114.0, 126.4 and 158.5 MHz with seeds 1 to 4 before, 154.3 and 142.3 with seeds 1 and 2 after
  (built by the node's session, 2026-12-24). The slowest path there is now `slot` to `want` in `re_slots.v`, 7.0 of 8 ns.

## What the builds say (Vivado 2024.1, 2026-12-25)

| | Brain-1, XC7Z012S-1, two cages | ZCU102, XCZU9EG-2, four cages |
|---|---|---|
| Word clock | 125 MHz | 250 MHz |
| Worst slack, setup and hold | 0.399 ns, 0.036 ns | 0.948 ns, 0.012 ns |
| LUTs, flip-flops, RAM blocks of 36 kbit | 6422, 8124, 22.5 | 12438, 14953, 62 |
| File | `rabbit_brain1.bit` | `rabbit_zcu102.bin`, 9.5 MB |

The ZCU102's reports: no critical warning, no design-rule error. Vivado marks 286 clock crossings of ours as critical, and each kind was looked up: 256 are settings that software writes
while the lane stands still, or a result read when it is done; eight are TX_DISABLE's own read-back; 22 are flags, or the slow beat, that two or more synchronizers read, each for itself. On an XCZU7EV-2, which needs no licence,
the design with two cages had 0.909 ns.

Not simulated: the serial lines' analog side, the processors' real buses, Linux.
