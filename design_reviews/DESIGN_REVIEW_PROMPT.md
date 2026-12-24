# Design review of RabbitEars rev A: the brief for a reviewing model

**Only files count. Nothing you say in the chat will be read or kept: your review exists only if it is a file in your own directory.**

Your report is `design_reviews/<your directory>/REPORT.md`.

- **Write the report's skeleton first:** the headings of section 9, a provisional verdict and an empty findings table.
- **Write each finding into it the moment it is verified,** before the next check. A run can end at any moment, and only what is in the file counts.

You review the whole of it: the idea, the circuit, the 5.8 GHz copper, the shell and the order. The board has **not been ordered**, so anything can still
change. Written 2026-12-24 for one model working as an agent with a shell and file access, on the machine **bell**, in `~/pcbs/wireless-white-rabbit`.

---

## 1. Your directory, and the only place you write

1. **It was made for you and named to you:** `design_reviews/<YYYY-MM-DD>_<Model-Version>/`. Never write into a directory that was not made for you.
2. **Write `RUN.md` first:** your model and version and how you know them; the program that runs you and its settings; the start time; the commit you
   review (`git -C <your clone> log -1 --format='%h %ci %s'`). If nobody told you your name, say that it is not confirmed.
3. **Every file you create or change is inside your directory.** Everything else is read-only: this project, the other boards in `~/pcbs`, other reviewers'
   directories, your home directory's settings. In the main project run no `git` command that writes and no script. Scratch space is in your directory too, not `/tmp`.
4. **Run the project's scripts only in your own clone.** Set up once:

   ```
   M=~/pcbs/wireless-white-rabbit; D=$M/design_reviews/<your directory>
   git clone -q --no-hardlinks $M $D/project && cd $D/project
   mkdir -p build $D/work/big/tmp $D/patches
   ln -s $M/datasheets datasheets                     # read only: never write through a link
   cp $M/tools/jlc_cache.json tools/                  # JLCPCB's answers, for work without a network
   export TMPDIR=$D/work/big/tmp OMP_NUM_THREADS=4    # in every shell
   EM=~/.local/micromamba/envs/em/bin/python          # the scientific Python
   ```

   The clone is yours to change: try a value, move a part, break something to see whether a check notices. Say so in the report.
5. **Layout:** `RUN.md`, `REPORT.md`; `work/` for your scripts, logs and small results; `patches/` for each fix you propose, as a `git diff` made in your clone;
   `project/` and `work/big/` for your clone and anything over 300 kB (git ignores both).
6. **Your directory will be published.** No data sheet text, page images or crops: cite the page and the table. Paths as `~/...`. Nobody's personal details.
7. **Stay independent.** Read nothing else in `design_reviews/` until your report is written. Do not read `CLAUDE_CODE_CHAT.md`: it is a log of private
   conversations, and what the owner asked for is in section 3. Pass over any lesson in `~/pcbs/ai-pcb-design` that names RabbitEars.
8. **Switch nothing on.** `bell` is the lab's shared bench PC: do not open its serial ports, instruments or mains switch.

## 2. The machine and its tools

bell has 32 cores and 122 GB, shared with other long jobs, and tonight it is busy. Its disk is nearly full: keep your directory under 2 GB.

| Tool | How to run it |
|---|---|
| KiCad 10, no window | `~/.local/kicad10/AppDir/AppRun kicad-cli ...`; its Python with `pcbnew`: `~/.local/kicad10/AppDir/AppRun python3.11 script.py`. `tools/kienv.py` finds both |
| NumPy, SciPy, shapely, matplotlib, scikit-rf, openEMS | `$EM` |
| FreeCAD without a window | `~/.local/bin/freecadcmd script.py` |
| `pdftotext`, `pdftoppm`, ImageMagick | data sheets. **Look at a drawing as a picture:** pin tables and land patterns come out of `pdftotext` scrambled |

**Install nothing.** Say what you could not check and with what tool you would. ngspice comes only as KiCad's library. Commercial solvers are not there.

| Command, in your clone | It does | Time |
|---|---|---|
| `python3 gen/circuit.py` | builds the circuit's model and checks levels, supplies, loads and power states; writes `mfg/bom.csv` | 1 s |
| `python3 gen/draw.py` | `hardware/*.kicad_sch`, netlist, ERC, the drawing against the model | 20 s |
| `python3 gen/board.py` | `hardware/RabbitEars.kicad_pcb` from `gen/place.py`, `gen/copper.py`, `gen/routes.json`; `build/floorplan.json` | 10 s |
| `python3 tools/drc.py -v` | KiCad's design rules, unconnected items, parity | 10 s |
| `python3 gen/panel.py` | the panel of two that is ordered, in `build/panel/`, with KiCad's check | 10 s |
| `python3 mfg/make_release.py` | the whole order in `mfg/release/`. It reads JLCPCB's records from two files that git ignores: copy `tools/jlc_cache.json` and `mfg/jlc_footprint_cache.json` from the original folder first. The original's `mfg/release/` may be read as it is | 20 s |
| `freecadcmd mech/shell.py` | the shell's two STEP files and every check of fit (after `gen/board.py`) | 15 s |
| `$EM sim/field/chain.py` | the solved 5.8 GHz copper joined with the parts: matches, losses, leaks | 2 s |
| `python3 sim/chain_budget.py`, `sim/pattern_mask.py`, `sim/heat.py`, `sim/supply_drop.py` | levels, gain, noise, current; the spectrum of a one-bit pattern; heat; the drop on the 3.3 V copper | 1 to 30 s |
| `$EM sim/field/model.py ...` | solves the copper again (its head says how): 1 to 5 minutes a port on 2 threads for a window `w1` to `w6` | |

- Run long jobs as `nice -n 19` on 4 threads at most. Keep their PIDs in `work/pids.txt` and stop only your own, by PID.
- **You have no network.** Work from `datasheets/` and say in section 7 of the report what you would have looked up.

## 3. The board, and the claim to break

**RabbitEars is a 5.8 GHz radio head in an SFP module.** Two of them, each in a White Rabbit capable host with a drone's FPV antenna screwed on, are to keep the two
hosts' clocks together by two-way time transfer while one moves: 5 ps rms, 20 ps over a flight, 1 km between plain antennas, 30 m/s, 3 g.

- **There is no FPGA and no oscillator in it.** The host's transceiver plays a one-bit pattern at 5.0 Gb/s. A tone in the pattern has an image at 5812.5 MHz, which
  the module's filters keep: in a transmit slot it is the signal, in a receive slot the same chain makes the mixer's local oscillator (5625 MHz).
- **One antenna, one carrier, the two directions in turn,** in slots of about 100 µs, so that the path is the same both ways.
- **Chain:** limiting amplifier (ONET8501P), band-pass, LNA, band-pass, LNA, resistive tap; to the mixer's LO, or through a step attenuator (PE43711) and the power amplifier
  (TQP5525) to a switch, a filter and the SMA jack. Receive: two switches, LNA, filter, LNA, balun, mixer (LTC5510), a 187.5 MHz IF chain, a second limiter, and so to the host's receiver.
- **It must radiate nothing unless it was armed over I2C and the host holds TX_DISABLE low,** in any host, in every state.
- **48 x 11 mm of parts on both sides of a 53.3 x 11.4 x 1.0 mm board,** six layers, 135 parts, assembled by JLCPCB; contacts to the SFP agreement (INF-8074i). The shell is two milled parts.
- **All of it is made by scripts** in `gen/` and `mech/`: read them as well as what they make.

Read in this order: `PLAN.md`, `docs/HOST_REQUIREMENTS.md` (what the host's board and gateware promise), `gen/circuit.py`, `docs/RESEARCH_2026-12-23.md`, `gen/copper.py`, `mech/ORDER.md`,
`sim/field/chain.py`. The schematic: `kicad-cli sch export pdf hardware/RabbitEars.kicad_sch`.

**The claim to break.** Order five boards, four assembled, and two shells from these files. Then:

1. Each module is found by an SFP host, draws its power without upsetting the host, and radiates nothing until it is armed and enabled.
2. In a host that keeps `docs/HOST_REQUIREMENTS.md`, it sends +17 dBm (±3) at 5812.5 MHz at the jack, and stops within 1 µs.
3. It receives with a noise figure of 6 dB or better, and hands the host a clean square wave at 187.5 MHz.
4. Nothing oscillates, with the shell closed or open, with any antenna or none, in either slot and in the change between them.
5. Nothing in it is overstressed: by its own transmitter, by another module's a metre away, or by an open or shorted antenna jack.
6. Its delays are stable or symmetrical enough that the calibration `PLAN.md` describes can reach the 5 ps.
7. The shell fits an SFP or SFP+ cage, latches, comes out again, takes the heat and the antenna's pull, and can be assembled as `mech/ORDER.md` says.
8. JLCPCB can build and assemble the board, and a milling shop the shell, from the files as they are.

## 4. What every reviewer must do

Reviews have missed these before, on boards that were then dead, though each was plain in the netlist and the data sheets. Do them **from the data sheets themselves** and put the
tables in the report. "The model's check passes" is not an answer: `gen/lib.py`'s tables were typed by a model too.

1. **Every pin of every IC, filter, balun and switch:** number, the data sheet's name and viewpoint, the net on it (`hardware/checks/netlist.net`), the range or function it needs with page and table, the verdict. Include exposed pads.
2. **Every pad 1 and orientation, from the placed pads** in `hardware/RabbitEars.kicad_pcb`, against the maker's drawing. The filters, the balun and the 0201 parts too. Parts on the underside are mirrored: check two of them by hand.
3. **The twenty contacts** against INF-8074i table and figures: number, side, name, order of mating, the board's edge, thickness and width.
4. **Every state the module can enter by itself:** plugged into a live host; a host that is off, in reset, unconfigured or unknown to it; 3.3 V slowly rising, at 3.135 V and at 3.465 V; the I2C bus stuck; TX_DISABLE changing at any moment.
   For each: ARM_N, TX_ON, RX_ON, PA_EN, the switches, and what can reach the antenna.
5. **The level at every stage's input and output** against that part's compression point and absolute maximum, in a transmit slot, in a receive slot, and for a part that is switched off while another one is sending.

## 5. What has been checked, by which script, and what each one skips

| What | Script | It cannot see |
|---|---|---|
| levels, supplies and loads in each power state; the arming logic | `gen/model.py`, `gen/circuit.py` | limits typed wrongly in `gen/lib.py` |
| the schematic against the model, pin by pin; ERC | `gen/draw.py` | a fault in the model itself |
| design rules, unconnected items, parity | `tools/drc.py` | a rule that is too weak: `hardware/RabbitEars.kicad_pro` |
| parts' places, edges, the length of each 5.8 GHz line | `gen/board.py` | anything electrical |
| the 5.8 GHz copper between chips, as laid, in three dimensions; the jack; leaks inside the shell | `sim/field/` | the chips' own reflections: none has an S-parameter file, so 50 ohm or the data sheet's typical gain stands for them |
| the shell against board, parts, jack, cage and the SFP agreement; the way it goes together; its metal against copper that is not ground | `mech/shell.py`, `tools/check_shell.py` | tolerances beyond worst on worst of the widths and heights; strength |
| gain, noise, level, current | `sim/chain_budget.py` | matching errors, spread, temperature |

**Nothing is measured.** The simulations were written by the board's author: a model can be wrong in the same way as the design it checks. Recompute what matters with your own.

**New since the first round of reviews (2026-12-24, before 09:00), and so read by nobody but the author:**

- **U501 is another gate:** 74LVC1G57 in SOT-363, wired as a NOR with Schmitt inputs, because one host's TX_DISABLE rises at 210 ns/V (`sim/host_edges.py`). Its pins, its truth table, its footprint and the copper
  around it are new. Check the interlock again from the data sheet.
- **The frequencies moved** by the host's patterns alone: carrier 5812.5 MHz, oscillator 5625, IF 187.5 (they were 5787.5, 5575 and 212.5). Levels, filters and matches were computed again, not laid out again.
- **Two Xilinx hosts** are to run it, a ZCU102 and a Brain-1 with SYZYGY's pod: `docs/HOSTS_XILINX.md` says what they do to the contacts. Break it: is there a state of either host in which the module is hurt, or sends unasked?
- **The gateware** is in `gateware/` (its simulator, `gateware/sim/`, joins the module's own netlist with models of its chips). It is unfinished: judge the board, and the rules in `gateware/rtl/re_slots.v` and
  `re_guard.v` that protect it, not the rest.

The findings of the first round are in `design_reviews/GRADES_2026-12-24.md`. **Do not read that file until your own list is written;** then compare, and report only what is new or what was graded wrongly.

## 6. Known or decided: do not spend time finding these again

- **Decided by the owner:** a radio head only, no FPGA (a later board may be a full module); 5.8 GHz and SMA FPV antennas; one antenna; the limiting amplifier; the arming rule; two milled shell parts;
  four modules first, since the shop has eight limiters (two for each).
- **`PLAN.md` section 8** is the list of open points: the mixer's figures at 3.3 V near 6 GHz are a guess; the power amplifier's 3.15 V minimum leaves almost no room below the host's 3.20 V; the jack
  is made for a thicker board and gets shims; the FCC's mask is met by a small margin with ideal edges; the host's transmit PLL noise is unknown.
- **More power than SFP's level I** is drawn on purpose: the module declares level III.
- **A host's reset does not disarm the module;** host rule H9 covers it, and a timer comes on the next board.
- **Contact 9 is not grounded,** on purpose.
- **The licence to transmit** is the owner's affair.

You may still challenge any of these, with a number that shows that its cost is higher than the project thinks, or with a cheap fix.

## 7. What to attack: answer each by its number

In the order of what a mistake would cost.

**A. Would it be dead, or do harm?**
- **A1. Silence.** Break the arming logic (U501, U502, U503, D501, R501 to R513, C505): any state, order of supplies or bus traffic in which something is radiated unasked. What does the I2C expander do at power-up, at a brown-out, when its reset is short?
- **A2. The supplies.** Load switch, 3.0 V regulator, ferrites: start, inrush in a live cage, dropout at 3.135 V, the drop to the power amplifier in 100 µs steps, what the steps do to the limiter and the LO's phase.
- **A3. The power amplifier** at 3.3 V: is every pin used as Qorvo's circuit asks? Bias, enable, detector, bypassing, stability, ruggedness into an open jack, the largest input it may see.
- **A4. The receiver while sending:** what reaches the switches and U302, on, off and in between, and with the antenna off.
- **A5. The two limiters:** strapping, bandwidth settings, their registers at power-up, one bus address, the offset loop's capacitors, swing with 3.0 V.

**B. Does it do what it is for?**
- **B1. The idea.** A one-bit pattern at 5.0 Gb/s whose image is the carrier: level, spurs, what jitter and edge shape do, what the limiter adds. Is 5625 MHz a good LO, and does its residue leave the antenna in a receive slot?
- **B2. Gain and stability.** 56 dB from the first LNA to the jack in 30 mm, inside a metal box: loops through copper, supplies, ground, the shell and the switches. Out of band too: the LNAs have gain from below 1 GHz to beyond 6.
- **B3. The matches** at the LNAs' inputs, mixer RF and LO, balun, attenuator, PA, jack. Take the parts' own numbers.
- **B4. The IF chain:** lattice, filter, gain block, pads, limiter: values, supply feed, level with no signal, group delay and how it moves with temperature.
- **B5. Picoseconds.** Which delays are not in the loop the host can calibrate? Add up their temperature coefficients. Does heat that changes with the slots move the phase within a slot?
- **B6. The time each part needs** at a slot's start and end, against rule H9 and the 1.5 to 3 µs hold-off.

**C. The layout** (`hardware/RabbitEars.kicad_pcb`, `gen/copper.py`, `gen/stack.py`)
- **C1.** Ground under and beside every 5.8 GHz and 5 Gb/s line; vias at every ground land; coupling between the transmit and receive lanes.
- **C2.** The contacts' pairs, their AC coupling and impedance; the slow lines on In3 and the bottom near the radio.
- **C3.** Land patterns of the parts with few pads (filters, balun, LNAs, switches, PA, jack) against the makers' drawings.
- **C4.** Vias in pads and what the order must say about them; the bare patch under the power amplifier; the gold contacts and their bevel.

**D. The shell** (`mech/`)
- **D1.** Against INF-8074i's drawings: every dimension that decides whether it goes in, latches and comes out; what holds in worst tolerance.
- **D2.** Can it be milled as drawn? Thin walls, inner corners, undercuts, threads.
- **D3.** Assembly, the jack's nut and shims, the antenna's torque, vibration on a drone, whether the board can move; heat; does the slot over the jack or the open rear leak?

**E. The SFP side**
- **E1.** What an ordinary switch does with it: EEPROM contents still to be written, MOD_ABS, TX_FAULT, RX_LOS, rate select, both I2C addresses, a second limiter or sensor answering at an address that hosts probe.
- **E2.** Is anything in `docs/HOST_REQUIREMENTS.md` impossible, missing or wrong for an ECP5?

**F. The order**
- **F1.** Footprint, value, rating and part number of every line of `mfg/bom.csv`; values under bias and at 5.8 GHz.
- **F2.** Assembly on both sides, 0201 parts, parts near the edge, the panel of two (`gen/panel.py`: rails, tabs, mouse bites, the bevelled edge), fiducials, stencil, the jack by hand; what `mfg/make_release.py` tells the shop, and the turn of every part.

**G. The whole**
- **G1. Is it the right board?** What would you leave out, or add (test points, loops, options), to learn the most from the first four?
- **G2.** Does any number in the documents disagree with another or with its source?
- **G3. Blind checks:** plant a fault of each kind in your clone and see which check notices.

## 8. Rules of the group, as checks

From <https://github.com/gallicchio/ai-pcb-design>, on this disk in `~/pcbs/ai-pcb-design`. Say where this board breaks one.

1. Every equation's inputs come from the data sheet's row at the working point, guaranteed limits rather than typical ones.
2. Rate the part that JLCPCB stocks, from its own data sheet.
3. No input floats. 4. A printed limit holds in every state the board can enter by itself.
5. At the jack: a short, an open, static, a cable charged to some volts.
6. No pin is driven above a supply that is off. 7. A ceramic capacitor is counted at its value under bias.
8. A figure comes from a script or a page, never from memory. 9. A claim of "checked" names the script and its output.

## 9. The report, in this order

1. **The verdict, in at most ten lines:** order as it is, order after the listed fixes, or do not order. The three findings that matter most. The likeliest causes of a dead board, and what would catch each.
2. **The findings table,** worst first: id, severity, confidence, question number, title, fix.
3. **Each finding in full:**
   - severity: **blocker** (does not work, cannot be built, damages something), **major** (misses a claim of section 3 or stresses a part), **minor** (margin, quality), **note**;
   - the place: file and line, reference and pin, coordinates (millimetres; x from the contacts' edge toward the antenna, y from the middle, down; KiCad's page has that origin at (120, 80));
   - the evidence: the data sheet's page and table, or your number and how you got it;
   - the smallest fix, in the generator, a value or the order;
   - confidence: verified (you reproduced it), likely, suspected. **Do not raise a severity to be heard:** a false blocker costs more than a missed note.
4. **Section 7 answered by number,** A1 to G3. "Not checked", with the reason, is an answer.
5. **Section 4's five tables.**
6. **What you checked and found right.**
7. **What you could not check,** and with what tool or measurement it could be.
8. **Publishing concerns.**
9. **Commands, scripts and patches,** in order, so that a reader can repeat the review.

When it is complete, add the time you finished to `RUN.md`, and stop. Do not tidy up anything outside your directory.
