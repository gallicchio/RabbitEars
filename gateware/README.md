# The host's gateware and programs

What a host needs to play the modem for RabbitEars modules, for three boards: a **ZCU102**, a **Brain-1** with the SZG-DUALSFP pod, and the open **ECP5 host**
(`~/pcbs/ECP5-white-rabbit`, which has its own top around the same core). Nothing here has touched hardware. What is simulated and what is not is listed below.
What each board asks for: [`docs/HOSTS_XILINX.md`](../docs/HOSTS_XILINX.md).

| Folder | What |
|---|---|
| `rtl/` | the core, plain Verilog, no vendor parts: `re_core.v` (registers, one time for two lanes), `re_lane.v` and what is in it: pattern player, slots, **guard** (the last word on TX_DISABLE), one-bit receiver, record buffer, capture |
| `brain1/`, `zcu102/` | each board's top, pins and Vivado 2024.1 script; `common.tcl` is their shared end and refuses a build that misses its timing or has more than one word clock |
| `patterns/` | the searched one-bit patterns and tables, by line rate; `sw/patterns.py make` writes them |
| `sw/rabbitears.py` | **the bench's command line**; every command also runs against the simulator |
| `sw/rabbit.py` | bringing a module up, arming it, finding and joining the other one, two-way measurements |
| `sw/board/rabbit_io.c` | the small program on the board: registers, I2C, watchdog, disarming on its way out |
| `sim/` | two hosts with the real core and the real board program, four modules made **from the board's netlist**, clocks, air |
| `tb/` | the tests: `test_link.py`, `test_faults.py`, `calibrate_code.py`, `xsim/` |

## Building

```bash
gateware/sim/build.sh                                                    # the simulator, half a minute
python3 gateware/tb/test_link.py; python3 gateware/tb/test_faults.py     # about a minute each
gateware/sw/board/build.sh                                               # rabbit_io for both boards -> build/out
vivado -mode batch -source gateware/brain1/build.tcl                     # -> build/out/rabbit_brain1.bit
vivado -mode batch -source gateware/zcu102/build.tcl                     # -> build/out/rabbit_zcu102.bin; needs an Enterprise licence
vivado -mode batch -source gateware/zcu102/build.tcl -tclargs build/zcu102_standin standin      # the same on a part that needs none: timing only
DEFS=EARLY gateware/tb/xsim/run.sh brain1 3170 3270 3370                 # the top with Vivado's transceiver model, for some cable delays: three minutes
gateware/tb/xsim/run.sh zcu102 3170 3270                                 # the same; needs the core made by either of the two lines above
iverilog -g2012 -s tb -o /tmp/a gateware/tb/tb_axil.v gateware/rtl/axil_regs.v && vvp -n /tmp/a      # the register bus against a strict master
iverilog -g2012 -s tb -o /tmp/m gateware/tb/tb_mul.v gateware/rtl/re_mul.v && vvp -n /tmp/m           # the multiplier; again with -DYOSYS for the ECP5's
```

Vivado 2024.1 because Jason's earlier transceiver projects for both boards were built and measured with it, and because it is the newest one installed.
**The ZCU102's chip needs the Enterprise edition's licence for the computer that builds.** The part of the Brain-1 needs none.

## At the bench

`docs/BRINGUP.md` says when to use which. The same lines with `sim2.5` or `sim5` in place of the board are the rehearsal.

```bash
rabbitears.py load    brain1:root@ADDRESS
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

- **Links** (`test_link.py`): eleven cases, every pair of hosts, 30 m/s with 3 g, 1 km at -87 dBm, two modules in one board. Ten measurements of 4 ms each scatter by 0.004 to 0.03 ps rms.
  **That is receiver noise only.** The transceivers' jitter, temperature, reflections and the amplifiers' drifts are not in it, and they will decide the real figure.
- **Unlike hosts have a constant offset** (4.35 ns between a ZCU102 and a Brain-1 as simulated), to be calibrated once.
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

## What the builds say (Vivado 2024.1, 2026-12-24)

| | Brain-1, XC7Z012S-1 | the ZCU102's design on an XCZU7EV-2 (stand-in) |
|---|---|---|
| Word clock | 125 MHz | 250 MHz |
| Worst slack, setup and hold | 0.313 ns, 0.022 ns | 0.909 ns, 0.010 ns |
| LUTs, flip-flops, RAM blocks of 36 kbit | 6396, 8039, 22.5 | 6374, 7647, 30.5 |
| File | `rabbit_brain1.bit` | none: the XCZU9EG waits for a licence |

Not simulated: the serial lines' analog side, the processors' real buses, Linux.
