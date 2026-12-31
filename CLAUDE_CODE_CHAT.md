# Chat with Claude about RabbitEars (its folder was first called wireless-white-rabbit), a 5.8 GHz radio in an SFP module for picosecond time transfer

Every prompt is recorded here as it was typed, with minor typos fixed, followed by the response much as it appeared in the chat. Times are US Pacific.

The idea was planned as items 3 and 4 of `~/mudd/other/big-plans/PROJECTS.md`, in another session whose log is `~/mudd/other/big-plans/CLAUDE_CHAT.md`. This log starts with the first prompt typed in this repository. A sibling project, `~/pcbs/ECP5-white-rabbit`, was started the same evening by another agent and has its own log.

## Prompt 1 (2026-12-23, about 21:25)

> I want to design an open source wireless SFP or SFP+ module to plug into a white rabbit capable switch, which would do transfer of things like a 10 MHz clock, 1pps, or IRIG-B, along with coordinated time stamping and coordinated outputs. This was one of the items in ~/mudd/other/big-plans/ so look there for more information. Another agent is working on a totally open ECP5-white-rabbit platform. My vision would be that I'd plug one of these things into two different white rabbit capable switches, screw on a 5.8 GHz drone FPV antenna into each and I could move things around at drone speeds and everything would stay synchronized to some low number of picoseconds from the two-way time transfer protocol. Maybe I'd need two antennas on each side if TX and RX really cannot be multiplexed. Maybe I'd need fancier parabolic dish antennas to go farther. Maybe I'll need external LNAs or PAs. But at least at first, I should be able to go from drone to drone or drone to ground over distances that people do this with drones and it should just work with simple, light, relatively low cost components.
>
> Start by reading the relevant parts of ~/pcbs/ai-pcb-design, where my lessons on circuit, schematic, and PCB design live. Feel free to modify or add to this as you learn new things. Look at my other PCBs, especially the CostasLink ones, which talk about time transfer.
>
> Log all prompts and responses in a CLAUDE_CODE_CHAT.md file, like from the other repos. Try to make the response that I see in chat as similar as is reasonable to what's logged.
>
> Ask me any questions that need to be answered and then I'll switch you from Fable to Opus.

## Response 1 2026-12-23 21:25 - 21:50 Claude Fable 5.2

Nothing is designed yet. I read the background, checked a few facts, and ended with ten questions. Each has my pick, so "your picks" is a complete answer. Question 1 decides most of the rest.

### What I read

- big-plans: items 3 and 4 of `PROJECTS.md`, the time-transfer research note of 2026-12-12, and `drone-two-way-time-transfer/` (its `README.md` and `BOARD_PLAN.md`).
- ai-pcb-design: `AGENTS.md`, `MAINTAINING.md`, the boards list, and the working, planning, agent-ops and standards topics in full.
- CostasLink-FMC's `docs/TIME_TRANSFER.md` and `docs/SYNCHRONIZATION.md`.
- The other agent's first response and research note in `~/pcbs/ECP5-white-rabbit`. Through them, DroneChirp-ECP5's transceiver notes and your bench record of the Brain-1 and ZCU102 transceivers.
- Nine web searches. The sources are at the end.

### What I found

1. **Nobody sells or publishes a radio in an SFP module** (one search for the module, one for open SFP designs). Radios with an SFP *port* are common. An FPGA inside an SFP+ module does exist: Microchip sells one built on a PolarFire. So the object is possible, and it would be new.
2. **White Rabbit has crossed a radio link once that I can find.** Standard equipment went through fixed millimetre-wave Ethernet radios and held under 2 ps of precision over 500 m (Gilligan et al. 2020, read only as other papers' summaries). It worked because that radio is 1.6 GHz wide and carries the 1.25 Gb/s line signal untouched.
3. **That cannot be done at 5.8 GHz.** The band is 125 to 150 MHz wide. White Rabbit's line signal needs five to ten times that. So the module cannot be a "radio fibre". Something has to end the gigabit stream and run its own exchange over the air.
4. **Stock White Rabbit could not follow a drone anyway.** At 10 m/s the path changes by 33 ps every millisecond. White Rabbit re-measures its link about once a second (from memory; to check). The two-way exchange has to run at kilohertz rates in the radio layer, as your simulation of 2026-12-23 assumed.
5. **Your earlier work already chose the radio:** one antenna, one carrier, the two directions in turn in short slots. Then reflections, wind-up and the antenna's phase pattern cancel in the clock: 0.3 ps rms simulated on your flight, against 3.9 ps as the CostasLink boards are built. So one antenna jack, not two.
6. **Noise is not the limit.** With +20 dBm into 2 dBi antennas at both ends I get 86 dB-Hz at 1 km and 66 dB-Hz at 10 km (my arithmetic, 4 dB noise figure). That is about 0.1 ps and 0.8 ps of carrier jitter in a 1 kHz loop. The limit is each module's transmit delay drifting against its receive delay with temperature: 1 to 3 ps/°C a module, by CostasLink-FMC's estimate.
7. **A spread code suits the rules better than a bare carrier.** FCC 15.247 allows 1 W of digitally modulated signal, at least 500 kHz wide, in 5725 to 5850 MHz. A bare carrier falls under 15.249: about -1.2 dBm. The code also names the carrier cycle and carries the data. (Search summaries, not legal advice.)
8. **An SFP cage gives a module very little:** 3.3 V, about 1 W (1.5 or 2 W where the host allows), I2C, a few slow pins, and one fast pair each way. There is no clock pin. The host's clock reaches the module only inside the serial stream. (From memory; the search confirmed only that three power levels exist.)
9. **You own no White Rabbit switch** (the other agent's search of your records). The hosts on your shelf with SFP cages are two ZCU102s, whose transceivers ran error-free to 16.25 Gb/s on your bench, and two Brain-1s with dual-SFP pods, at 3.75 Gb/s. The ECP5 node is planned with an ECP5-5G (5 Gb/s) and two cages.

### The decision that shapes everything: where the intelligence sits

**A. A whole node in the module.** An ECP5 with a transceiver, a steered oscillator, a synthesizer and the radio, all inside. It speaks standard White Rabbit to its host: a slave to the switch at one end, a master to the switch at the other.

- For: it works in anyone's unmodified switch.
- Against:
  - The smallest such FPGA is a 10 mm, 0.5 mm-pitch BGA. The module is 13.4 mm wide (from memory). So either nothing fits beside it, or the module grows a head wider than its cage.
  - About 1.5 to 2.5 W and $150 to $250 a module (both est.; the FPGA alone was $39 to $86 in November).
  - Two more White Rabbit hops in the chain, each a few picoseconds at best.
  - It needs White Rabbit running on an ECP5 with open tools. Nobody has that yet, and it is the other project's main risk.

**B. A radio head.** Only the radio is in the module: filters, amplifiers, a transmit/receive switch and one mixer. The host's own transceiver is the modem. In effect the SFP cage becomes the mezzanine connector for a radio, which answers your note in item 3, "SFP module? Or Syzygy or FMC?"

- How it works:
  - The host plays the 5.8 GHz signal as a one-bit pattern, as DroneChirp does. At 5 Gb/s a repeating pattern puts a line anywhere on a fine grid. Near 5.8 GHz that line is about 17 dB below the pattern's main line (my arithmetic, before the driver's own roll-off). A ZCU102 can make 5.8 GHz directly.
  - The module filters and amplifies that line. In transmit slots it is the coded signal, and it goes to the antenna.
  - In receive slots the host plays a steady tone instead. The module uses it as the local oscillator, and the mixed-down signal returns to the host as one bit.
- For:
  - The carrier is the host's clock times a ratio of integers, by construction. There is no synthesizer, no second FPGA and nothing to lock.
  - No extra hops: the radio steers the node's own timebase.
  - A true SFP size with one SMA on its nose, under 1 W, and $30 to $60 (all est.).
  - First light on hosts you own now, before the ECP5 node exists.
  - Its filters, amplifiers and switch are what A would need anyway.
- Against:
  - It works only in a host that runs our gateware: the ECP5 node, a ZCU102, a Brain-1. Another maker's switch is reached by a fibre to the ECP5 node, which becomes the wireless bridge.
  - How much 5.8 GHz comes out of each host's transceiver is not known. One bench measurement settles it (question 8). A limiting amplifier in the module can remake the edges if it is weak.
  - Whether an ECP5's receiver can take a one-bit signal without its clock recovery wandering is not known. DroneChirp-ECP5 avoids the question with flip-flops outside the FPGA. I have two ways round it to check (`docs/RESEARCH_2026-12-23.md`, section 6).
  - The ECP5 node must give it a lane (question 7).

**My pick: B for rev A.** It is the smaller, cheaper and better-timed module, and it can be tested on boards you already have. A becomes a later board, once White Rabbit runs on an ECP5.

### What I plan unless you say otherwise

- One SMA antenna jack, one carrier near 5.79 GHz, the directions in turn in slots of about 100 µs, and a spread code 50 to 100 MHz wide. The carrier's phase gives the picoseconds. The code names the cycle and carries the data.
- The transmitter stays off until it is commanded on over I2C. A module plugged into a host that does not know it radiates nothing. This is your rule for boards near telescopes.
- A temperature sensor on the radio chain and an identity EEPROM on the I2C bus, as any SFP has.
- An unfitted bias tee on the antenna line, so that an amplifier at a dish can be powered up the coax later.
- KiCad from generators, JLCPCB assembly, open tools for the gateware that ships, and nothing bought or ordered without your word.

### Questions

1. **Whose switches?** Must the module work in another maker's unmodified White Rabbit switch (then it is A)? Or is it enough that it works in hosts running our open gateware, with other makers' switches reached by a fibre to the ECP5 node (then it is B)?
   *My pick:* B for rev A, and A as a later board.
2. **Size.** May the module cover the cages beside it?
   *My pick for B:* no. A true SFP outline that takes only its own cage, sticking out 20 to 30 mm as copper modules do, with the SMA on its nose.
   *If you choose A:* I would ask for a head outside the cage that is wider than the cage, and for 2 W.
3. **Antennas.** Which 5.8 GHz antennas do you have or mean to buy: SMA or RP-SMA, right-hand or left-hand circular?
   *My pick:* an SMA jack on the module and a right-hand pair. Both ends must have the same hand. Cloverleaf and pagoda types have a null along their axis: right for drone to drone at one height, wrong for a drone straight above.
4. **Power and the rules.** *My pick:* +20 dBm at the jack at most, settable 30 dB down, built to the limits of FCC 15.247, not certified, as home-built units (five at most). Do you hold an amateur licence? Would the college apply for an experimental licence if more power, or a flight, needs one?
5. **Targets.** *My pick:*
   - 1 km between two omnidirectional antennas, and 10 km with a dish at one end;
   - 30 m/s and 3 g;
   - the two hosts' timebases within 5 ps rms of each other, and within 20 ps over a flight, after a side-by-side calibration and with temperature logged;
   - on the bench, the referee is the two hosts' 10 MHz outputs on your 13-input comparator.

   Is that your "low number of picoseconds", and are the ranges right?
6. **Data and nodes.** *My pick:* timing first, plus a slow management channel (about 100 kb/s, enough to read the far node's status), and a pair of nodes. The frame format gets addresses and time slots, so one ground node can serve several drones later. Or must Ethernet frames cross the link, and at how many megabits a second?
7. **The ECP5 node.** B needs three things of it:
   - a transceiver lane that runs raw at 5 Gb/s while the fibre lane runs at 1.25 Gb/s. On the 25F both lanes may share one PLL (from memory), which would mean the 45F;
   - the cage's TX_DISABLE, rate-select and LOS on FPGA pins;
   - a cage and traces good to 6 GHz.

   May I write these as a page in this repository for you to pass to the other agent? Its repository is read-only to me.
   *My pick:* yes, before it fixes its FPGA.
8. **The first measurement.** Before layout I want the spectrum near 5.8 GHz out of a ZCU102's and a Brain-1's SFP cage while they play a pattern. What do you have that sees 5.8 GHz (an analyzer, the RFSoC 4x2, a HackRF)? Does your SZG-BRK-TXR, or anything else, bring a transceiver pair out to SMA? This waits for the lab, like your other bench checks.
   *My pick:* I design meanwhile with a limiting amplifier at the module's input, so the board does not depend on the answer.
9. **Cost and count.** *My pick:* aim under $100 a module, assembled, and five in rev A: two pairs and a spare. I will price it before promising.
10. **The name.** `wireless-white-rabbit` is a working name, since "White Rabbit" is the Collaboration's mark. *My suggestion:* RabbitEars, because rabbit ears are an antenna. I have not checked it against other products. Do you have one in mind?

Answer by number here or in `ANSWERS.md`. The same list is in `QUESTIONS.md`.

### Housekeeping

- **This folder is now a local git repository** with one commit and no remote. You create the GitHub one when you choose.
- **New files:** `CLAUDE_CODE_CHAT.md` (this log), `AGENTS.md` and `CLAUDE.md` (notes for the next agent), `docs/RESEARCH_2026-12-23.md` (every fact above with its evidence, the arithmetic, and the open points of B), `LICENSE`, `LICENSE-HARDWARE.txt`, `.gitignore`, and `QUESTIONS.md` (ignored by git).
- **big-plans and ECP5-white-rabbit are untouched.**
- **ai-pcb-design has one new lesson, in its `INBOX.md` and not committed:** when two boards that depend on each other start in parallel sessions, read the sibling's log before writing your own questions. The other agent's first response changed my recommendation twice. I left it in the inbox because the topic files there have other sessions' uncommitted edits.

Sources:
- [Merlo, Mghabghab and Nanzer 2023, which describes the White Rabbit radio result](https://arxiv.org/pdf/2206.08457)
- [Gilligan et al. 2020, White Rabbit over millimetre-wave radios (not opened)](https://doi.org/10.1109/TUFFC.2020.2989667)
- [Rico et al. 2015, time transfer over a microwave link](https://infoscience.epfl.ch/record/208971/files/IEEE%20copyrighted%20IFCS_EFTF_publication%20%202015%20M%20Rico%20JP%20Aubry%20C%20Botteron%20PA%20FArine%205091.pdf)
- [Riverside Research, ION 2024](https://riversideresearch.org/uploads/Academic-Paper/ION_2024_RRI.pdf)
- [US 11,864,140, time synchronization among unmanned aircraft](https://patents.google.com/patent/US11864140)
- [Microchip AN4364, an SFP+ module with a PolarFire FPGA](https://www.microchip.com/content/dam/mchp/documents/FPGA/ApplicationNotes/ApplicationNotes/PolarFire_FPGA_SFP_Plus_Module_AN4364_VA.pdf)
- [Microchip on its Smart SFP+](https://www.microchip.com/en-us/about/media-center/blog/2025/smart-enhanced-sfp-hw-intelligence-inside-enhanced-sfp-module)
- [Osmocom's SFP breakout](https://projects.osmocom.org/projects/misc-hardware/wiki/Sfp-breakout)
- [SFP Doctor](https://github.com/fizzyade/sfpdoctor)
- [An SFP extender](https://github.com/carrotIndustries/sfp-extender)
- [Maynooth: FPGA transceivers that synthesize binary RF signals](https://mural.maynoothuniversity.ie/id/eprint/1395/1/samp_mgt_final.pdf)
- [MERL TR2018-075, an FPGA all-digital transmitter](https://shadow.merl.com/publications/docs/TR2018-075.pdf)
- [White Rabbit calibration wiki](https://ohwr.org/project/white-rabbit/wikis/Calibration)
- [White Rabbit calibration procedure, 2015](https://white-rabbit.web.cern.ch/documents/WR_Calibration-v1.1-20151109.pdf)
- [47 CFR 15.247, Cornell](https://www.law.cornell.edu/cfr/text/47/15.247)
- [47 CFR 15.247, eCFR](https://www.ecfr.gov/current/title-47/chapter-I/subchapter-A/part-15/subpart-C/subject-group-ECFR2f2e5828339709e/section-15.247)
- [SFF-8432, the SFP+ module and cage (found, not opened)](https://www.prolabs.com/assets/uploads/docs/SFF-8432-SFP+-Module-and-Cage.pdf)
- [The SFP agreement, INF-8074i (found, not opened)](https://e2e.ti.com/cfs-file/__key/communityserver-discussions-components-files/791/SFP-MSA.pdf)

## Prompt 2 (2026-12-23, about 22:35)

> I too pick B for rev A (radio head only), to really test the radio part of this. Once the radio part works, maybe we'll do option A on a later board, and then it should work with everyone's unmodified White Rabbit switches. Since we are picking B, do not cover the cages beside. I have many regular SMA FPV antennas, a mix of right and left circular. Your power numbers seem fine. I could apply for an experimental license later. Your targets seem reasonable. Your data and modes sound fine. Ethernet frames would be nice, to ssh into the drone and pull down live data for example, but that's not all that fast. Yes, pass your ECP5 requirements to the other agent as a hard requirement from me. I won't have time to take that spectrum in the next few weeks, but would like you to work. Design with the limiting amplifier. Your cost estimate seems fine. RabbitEars is cuter. Go with that. Start on the design and push it as far as you can tonight.

## Response 2 2026-12-23 22:35 - 00:36 (2026-12-24) Claude Opus 5.6

**RabbitEars rev A has a finished schematic and a fully routed board, but it is not ready to order.** KiCad's check of the board finds no rule violation, no open connection and no difference from the schematic. Nothing is built or measured, and some of the 5.8 GHz copper is not simulated yet.

### What exists
- **Circuit:** 136 parts on six schematic sheets. A second agent checked it against the data sheets and found eight things to act on. The circuit faults are fixed; the bench software items are in the plan.
- **Board:** six layers, 1.0 mm, inside the SFP outline, so it does not cover the cages beside it. Every 5.8 GHz line is on top over unbroken ground.
- **Transmitter off by default:** it radiates only when TX_DISABLE is low and software has armed it over I2C.

### What to expect from it (computed or estimated)

| | |
|---|---|
| Power at the antenna jack | +17.7 dBm |
| Timing noise at 1 km | 0.1 ps in a 1 kHz bandwidth, from radio noise alone |
| Ethernet at 1 km | a few Mb/s each way: enough for ssh and live data, not video. It needs only gateware |
| Power drawn | about 1.4 W |
| Cost | $57 of parts a module for five, about $100 with board and assembly |

### What stands between this and an order
1. **5.8 GHz simulation:** I solved the lines and the antenna jack's pad. The amplifier inputs and the mixer's match still need a model of the real copper.
2. **Mixer:** its data sheet has no curves for 5.8 GHz at 3.3 V, so its noise there is my guess.
3. **Heat:** the power amplifier needs a thermal pad to a metal shell that presses on the cage. The shell is not designed.
4. **Power amplifier supply:** in the worst case it gets about 18 mV more than its 3.15 V minimum, and that needs 3.20 V from the host. A host at the usual 3.135 V limit falls short.

### The ECP5 board
Your requirements went to the other agent as hard ones, and they are in its plan. **I added one tonight that you have not seen, H9.** Arming survives a reset of the host, so the host must disarm the module before it resets or reloads its FPGA. H9 also sets quiet times around each switch between transmit and receive. It changes only gateware, provided that board puts no pull-down on TX_DISABLE.

### Questions
"Your picks" is a complete answer.
1. **Shell:** may I design a two-piece machined aluminium shell with a simple pull tab? *My pick:* yes.
2. **Limiting amplifier (ONET8501P):** five modules need ten, and JLCPCB had eight. Build four first? *My pick:* yes, two pairs, and look for more elsewhere when you say to order.
3. **Arming:** if the host's software dies while the module is armed, it can keep transmitting. Is the host rule (H9) enough for rev A, or do you want a timer in the module that disarms it? *My pick:* the rule now, a timer on the next board.
4. **SMA jack:** it is made for a 1.57 mm board and ours is 1.0 mm. Shim it by 0.57 mm, or change the jack? *My pick:* shims, soldered by hand.

Unless you say otherwise, I'll do the 5.8 GHz model next, then the shell. `PLAN.md` section 8 has the full list of open items. This repository's work is committed. I also added eight lessons to `ai-pcb-design/INBOX.md`, not committed, because the other agent has uncommitted entries in the same file.

Sources:
- [LTC5510 mixer data sheet](https://cdn.components.ru/media/PDF/476034.pdf)
- [The SFP agreement, INF-8074i](https://e2e.ti.com/cfs-file/__key/communityserver-discussions-components-files/791/SFP-MSA.pdf)
- [BGS12WN6 switch data sheet](https://www.infineon.com/dgdl/Infineon-BGS12WN6-DataSheet-v01_00-EN.pdf)
- [KCT8535C](https://www.lcsc.com/product-detail/RF-Front-End-Circuits_KCT-KCT8535C_C7426708.html)
- [ONET8501P used with a 10 GHz oscillator, TI forum](https://e2e.ti.com/support/amplifiers-group/amplifiers/f/amplifiers-forum/628139/onet8501p-using-with-a-10ghz-oscillator)
- [ONET8501P at another distributor](https://www.part-elec.com/product/texas-instruments-ti_ONET8501PBRGTR.html)
- [JLCPCB's impedance calculator](https://jlcpcb.com/impedance)
- [JLCPCB stack-ups collected for Altium](https://github.com/kornilovvp/jlcpcb-altium-stackup)

## Prompt 3 (2026-12-24, about 03:30)

> Do the simulation on bell. You will need to share cores. Do the design reviews with Astra through copilot and Kimi through open router. Design the cage to be light and so that I can just order it without fuss. Your picks for everything else.

## Response 3 2026-12-24 03:30 - 06:31 Claude Opus 5.6

RabbitEars rev A is ready to order. That rests on computed checks only: nothing has been ordered, built or measured.

### Drift may limit the 20 ps target

GPT-6.3 Astra found this, and I agree. Two-way transfer does not cancel drift inside one module or its host's transmitter: 6 ps there becomes 5.9 ps of clock error. Only what both ends drift alike cancels. Noise allows your 5 ps target, but 20 ps over a flight depends on temperature, and no data sheet gives those delays. Measuring it is the main job of the first pair, and `docs/BRINGUP.md` says how.

### Simulation on bell

- **Losses:** the 5.8 GHz copper is solved as laid. The antenna jack reflects -24 dB and loses 0.29 dB; the other lines reflect -15 dB or less.
- **Stability:** no feedback loop closes through copper or air. The worst has 21 dB to spare, with or without the shell, so a bare board can be tested on the bench. The chips' own reflections are not in the model, because no maker publishes them.

### Design reviews

Both reviewers said not to order the board as it was. Neither found a wrong pin.

| Reviewer | Findings | Result |
|---|---|---|
| GPT-6.3 Astra | 52 | nearly all true |
| Kimi K3.1 Pro | 11 | one wrong, nothing important that Astra missed |

- **Fixed on the board:** a coil that starved the mixer of voltage, nine unwanted plated holes under the attenuator, and the antenna filter's pads.
- **Read again:** a fresh Claude agent then checked my corrections. It found no fault in the circuit, but three in the new shell. I fixed those and added a check for each; nobody else has read that last version.
- Every finding is graded in `design_reviews/GRADES_2026-12-24.md`.

### The shell

It is two milled aluminium parts, 5.7 g together, with two M2 screws. `mech/ORDER.md` lists what to upload and choose at JLCCNC. The latch is the least certain part, so order one shell first and try it empty in a cage. JLCCNC's pages do not say that it cuts M2 threads; if it refuses, tap them by hand.

### Ordering

- **Quantity:** the files are for five panels of two boards, with two panels assembled. That makes four modules.
- **Limiter chip (ONET8501P):** you need 8 and JLCPCB has exactly 8. If one sells, the order has to wait.
- **Antenna switch:** the first choice fell from 26 in stock to 1 overnight. I swapped in a pin-compatible part with 31,000 in stock. It costs about 0.1 dB of transmit power and 0.3 dB of receiver noise.
- **Cost:** parts are about $51 a module at catalogue prices, plus about $27 a module in setup fees (estimate). Boards, assembly, jacks and shells come on top, so these four will cost more than $100 each.

### 10 MHz and 125 MHz

You asked through another session whether both can work. The module does not care which one the host uses, so nothing changes here. The ECP5 board should make its 125 MHz the way it makes its 10 MHz. I sent its session the updated host requirements (version 6), which now ask for 650 mA at the radio's cage instead of 600.

### Your decisions

1. **Order the boards now?** I would, as two assembled panels: the limiter stock is the risk, and only real modules can show the drift.
2. **Order one shell now, and three more after it passes the cage test?** I would.

Sources: [JLCCNC design guideline](https://jlccnc.com/help/article/CNC-Machining-Design-Guideline), [JLCCNC tolerances](https://jlccnc.com/help/article/ISO-2768-Tolerance-Standards-for-CNC-Machining), [JLCCNC ordering](https://jlccnc.com/help/article/cnc-machining-ordering-guidelines), [JLCCNC threads](https://jlccnc.com/help/article/Threaded-Hole-Guideline), [JLCPCB gold fingers](https://jlcpcb.com/help/article/jlcpcb-gold-fingers), [JLCPCB panels](https://jlcpcb.com/help/article/pcb-panelization), [Linux SFP driver](https://raw.githubusercontent.com/torvalds/linux/master/drivers/net/phy/sfp.c)

## Prompt 4 (2026-12-24, about 10:08)

Can the RabbitEars work in a ZCU102 and Opal Kelly Brain-1 with the Syzygy SFP connectors? Obviously there would need to be custom firmware, but are there any compatibility issues? If not, start writing the firmware for each, reusing anything that makes sense to reuse from the ECP5 or between each other. There are many versions of vivado in $HOME/Xilinx and all should have a license that works with the transceivers on each board. You have written code to test these in the past. I'm not sure if it ended up in one of the DroneChirp projects or somewhere else. You pick the appropriate vivado versions. Simulate what you can.

(Added while the work was under way:) The goal is not just to have the gateware and firmware ready, but to debug possible issues with the schematic and PCB.

(Added at about 10:38:) OpenRouter has more credits now, and Kimi can be run.

## Response 4 2026-12-24 10:08 - 13:05 Claude Opus 5.6

Yes, RabbitEars can work in both boards. The gateware and programs for both are written and pass in simulation; no hardware has been touched. The Brain-1's bitstream is built. The ZCU102's needs a Vivado licence that this computer doesn't have.

### Compatibility

| | ZCU102 | Brain-1 with the SFP pod |
|---|---|---|
| Line rate | 5.0 Gb/s | 2.5 Gb/s (its transceivers stop at 3.75) |
| Clock | can be steered | runs free, so its error is measured and corrected in the numbers |
| TX_DISABLE | inverted, with a slow edge: **I changed a gate on our board for this** | direct |
| 3.3 V at the cage | needs 3.23 V or more; never run steady slots of 25 to 40 µs | not known: measure it first |

On the ZCU102, jumpers J16, J17, J42 and J54 must be off. The two boards can also talk to each other. Details are in `docs/HOSTS_XILINX.md`.

### What this found on our board

- **Changed:** the ZCU102's slow TX_DISABLE edge could have switched our transmit gate several times. That gate (U501) is now one with a Schmitt input, and the order files include it.
- **Safe at power-up:** I simulated 109 faults, one at a time: each control pin open, each control line stuck. None makes the module transmit before a program arms it.
- **One blind spot:** no program can see a fault in the receiver's switch line. Each board needs one check with two scope probes, which is in `docs/BRINGUP.md`.
- **Kimi's second review:** no wiring fault and four small findings, none of which changes the board. It also showed that my checks would have missed 50 Ω lines of the wrong width, so there is now a check for that.

### Gateware

- **Shared:** one core serves the ZCU102, the Brain-1 and the ECP5. Only the top level, the pins and the build script differ.
- **Links:** all 11 simulated cases work, including motion and a link between the two kinds of board. Scatter is 0.004 to 0.03 ps rms, but that is receiver noise only. Transceiver jitter, temperature and reflections aren't in it, and they will decide the real figure.
- **Transceivers:** both designs receive every bit correctly with Vivado's own transceiver models.
  - **Shortcut on the Brain-1:** I had to cut short its receiver's calibration wait, because Xilinx's own example also sat there for as long as I ran it. At first power-up, check that `rabbitears.py look` says the transceiver is ready.
- **Bug fixed:** the register bus answered writes one cycle too early, which a real processor bus might not have tolerated.
- **Vivado 2024.1** for both. Timing is met on the Brain-1. For the ZCU102 I could only check it on a similar chip that the free edition supports, and it is met there too.

`gateware/README.md` has the build and bench commands. Every bench command also runs against the simulator, so you can rehearse.

### Questions for you

1. **Can you issue a Vivado Enterprise licence for `bell`?** None of the licence files I found here matches a network card in this computer. Otherwise, run `gateware/zcu102/build.tcl` on the computer that has one.
2. **Should we order the boards?** I would order two assembled panels, which make four modules. Four modules need 8 of the limiter chip, and JLCPCB had exactly 8 when I last looked.
3. **Should we order one shell first,** to try in a cage before buying three more? I would.
4. **When you're next at the bench, could you measure the 3.3 V at an empty cage on each board?** No module is needed.

## Prompt 5 (2026-12-24, 13:07)

The network card in bell must have been unplugged. I'll order 2 assembled boards and 1 or 2 shells.

## Response 5 2026-12-24 13:07 - 13:10 Claude Opus 5.6

Everything is ready to order. I remade the board files just now, and they are identical to the reviewed ones. All board checks are clean, and the shell still fits.

**Order the boards today if you can.** Four modules need 8 of the limiter chip (ONET8501P), and JLCPCB has exactly 8. If the form reports a shortage, stop and tell me. Every other part has plenty of stock.

### Boards (JLCPCB)

I take "2 assembled boards" to mean 2 assembled panels, which make **4 modules**.

1. Upload `RabbitEars_gerbers.zip` from `mfg/release/`. Order 5 panels, with 2 assembled on both sides.
2. Copy the settings and the remark from `FABRICATION_NOTES.txt`. The easy ones to miss are 1.0 mm thickness, bevelled gold fingers, and epoxy-filled and capped vias.
3. Upload `RabbitEars_bom.csv` and `RabbitEars_cpl_jlcpcb_upload.csv`.
4. Before paying, compare the placement preview with `PLACEMENT_CHECKS.txt`. Nobody has seen that preview yet, so check pin 1 on each chip and the stripe on D501 and D1501.

### Shells (jlccnc.com): I'd now get 2

I said one before, because the latch has never been tried in a cage. But a link needs two modules, and the power amplifier overheats without a shell. The risk is that if the latch is wrong, both are wrong.

One shell is a cover plus a tray, so order 2 of each. `mech/ORDER.md` has the settings and remarks. Only the tray has threads.

### Small parts to order separately

- **4 SMA jacks:** Amphenol 132289, LCSC C3172723, 226 in stock. You solder these by hand.
- **For each module:** two M2 x 5 screws, two shims 0.5 to 0.6 mm thick for the jack, and one soft 1.0 mm thermal pad.

### Vivado licence

You're probably right about the card. The licence this computer uses is tied to a network adapter made by ASIX, most likely a USB Ethernet one, and it isn't connected now. Plug it in and tell me, and I'll build the ZCU102 bitstream.

## Between the prompts (2026-12-24, 14:50 - 15:05), at a message from the ECP5 node's session

The full ECP5 design missed 125 MHz with one placement of two (114 MHz), on the multipliers of `re_arm.v`. They now use the ECP5 multiplier's own input registers (`gateware/rtl/re_mul.v`, commit d7fdfd4). Results come one clock later and are otherwise identical; every multiplier input pair, 11 links and 109 faults pass in simulation. The gain in speed is not shown yet: the full design's builds have to show it.

## Prompt 6 (2026-12-24, 15:06)

[Five screenshots of JLCPCB's order form, assembly options and parts page.] The FABRICATION_NOTES.txt file needs to be in the same order as the JLCPCB web site. Its current format is very error prone. If it goes line by line, saying what should be selected, I'm less likely to mess it up. Add this requirement to ai-pcb-design. The Remark can only be 200 characters. Make both of these pass criteria. Tell the other agents to enforce this. There is also a BOM shortfall on ONET8501P.

Added while it was being done: Why are we even paneling it ourselves? Why not upload one module and let them do it?

Added: Once this is settled, tell the other agents to fix their mfg files.

## Response 6 2026-12-24 15:06 - 15:16 Claude Opus 5.6

**There is no real shortage.** The parts page is set to "Single Piece", so JLCPCB repeats your files for each of the two boards in the panel and doubles every quantity. Our files already cover the whole panel. With the right setting you need 8 of the ONET8501P, and they had exactly 8 at 15:08.

### Change these on your order

1. **Gerbers:** use Re-Upload with the new `RabbitEars_gerbers.zip`. The copper is identical; I added the impedance table that the ±10% option calls for.
2. **Board Outline Tolerance:** ±0.1mm (Precision). The SFP contact tongue needs it. I don't know what it adds to the price.
3. **PCB Remark:** paste the new one, which is 189 characters.
4. **Edge Rails/Fiducials:** Added by Customer. Ours are already on the panel, so the size should go back to 70.4 x 70.
5. **Parts page:** change "Single Piece" to "Complete File". ONET8501P should then say 8, and LTC5510 should say 4.

Everything else in your screenshots is right, and all 47 parts match ours.

### Why we panel it ourselves

JLCPCB says it panels only rectangular and round boards, using V-cuts. Ours gets narrower at the contacts, and the contacts have to sit on the panel's outer edge to be bevelled. A single module is also too small: two-sided assembly needs at least 70 x 70 mm, and ours is 53 x 11 mm.

The catch is that the minimum of 2 assembled panels gives you 4 modules, not 2.

### The order notes

- **New format:** `FABRICATION_NOTES.txt` now follows the website line by line, with `>>` marking everything that isn't the default.
- **Pass criteria:** a release now fails if a line is missing or out of order, or if a remark is over 200 characters.
- **My mistake:** you had already asked for this order in October and on 1 December. It was in `ai-pcb-design`, and I didn't follow it. Nothing checked it, so now a script there does.

### The other agents

I've told the nine other board sessions about the rule and the check, with a list of faults for the seven that have order notes. None of those seven passes yet. EGGdyCurrents' remark would also be cut off, and the EGGdyCurrents and HertzToHeart panels don't mention "Complete File".

Once you've been through the form with the new notes, tell me if anything didn't match. If it all did, I'll tell them to fix their files.

Sources: [JLCPCB: BOM and CPL matching](https://jlcpcb.com/help/article/common-bom-and-cpl-matching-issues-and-explanations), [JLCPCB: Instructions for ordering](https://jlcpcb.com/help/article/instructions-for-ordering), [JLCPCB: assembly capabilities](https://jlcpcb.com/capabilities/pcb-assembly-capabilities)

## Between the prompts (2026-12-24, 15:16 - 15:50), at messages from other boards' sessions

The full ECP5 design confirms the multiplier fix: the placement that failed at 114 MHz reaches 142, the other one tested 154, where 125 are needed. Both Vivado designs were built again and meet their clocks. DroneSAR and BenchRF found that they had chosen impedance control of ±10% without a table in the Gerber zip; the shared check now fails on that too.

## Prompt 7 (2026-12-24, 16:01)

[Three screenshots of JLCPCB's order form, set by the new notes.] Now it looks like this.

## Response 7 2026-12-24 16:01 - 16:02 Claude Opus 5.6

**Every setting in the three screenshots matches the notes, so press NEXT.** The size is back to 70.4 x 70, and the remark fits at 189 of 200 characters.

One thing the screenshots can't show is which Gerber zip you uploaded. If you haven't used Re-Upload since about 15:15, do that first, because the new zip has the impedance table.

### Next: the parts page

1. Upload `RabbitEars_bom.csv` and `RabbitEars_cpl_jlcpcb_upload.csv`.
2. Set the menu beside "Upload BOM/CPL" to **Complete File**.
3. Check that all 47 parts are confirmed with no shortage. ONET8501P should say 8, and LTC5510, TQP5525 and PE43711 should each say 4. If they're double that, it's still on "Single Piece".

JLCPCB still had exactly 8 of the ONET8501P just now, so finish this today if you can.

### Then: the placement preview

Compare both sides with `PLACEMENT_CHECKS.txt` before paying: pin 1 on every chip, and the stripe on D501 and D1501. Nobody has seen this preview yet, so send me screenshots of the top and bottom and I'll check them too.

### The other agents

Since the form matched, I've told the other agents to fix their files. Six boards' order notes already pass; five of those still need the newer copy of the check. ECP5-2ADC-2DAC still has three small faults. Four boards have no session open, so nobody has fixed theirs: GPiBridge, GPSDO-PYNQ-Z2, OWLternatingCurrent and DroneChirp-TXR.

## Prompt 8 (2026-12-24, 16:03)

[Two screenshots of JLCPCB's parts page, set to "Complete File": 47 parts detected, 47 confirmed.]

## Response 8 2026-12-24 16:03 - 16:03 Claude Opus 5.6

**The parts page is right, so press NEXT.** The shortage is gone: ONET8501P now says 8. All 47 parts are ours, and every quantity covers the 4 modules.

Next is the placement preview, the last check before you pay. It should show 262 parts: 140 on top and 122 on the bottom. Send me a screenshot of each side, zoomed in enough to read the pin 1 dots, and I'll compare them with our files. One board of the panel is enough if the other looks the same.

If you check it yourself, look for these:

- **Every chip:** its pin 1 dot should be at the mark on the board. `PLACEMENT_CHECKS.txt` lists the chips on each side.
- **D501 and D1501 (bottom):** the stripe should be at pad 1.
- **U501 and U1501 (bottom):** look closely at these, because I changed that part this morning.
- **The SMA jacks, J2 and J1002:** these should be missing. You solder them by hand.

If anything is turned or sits off its pads, don't pay yet; send me the picture.

## Prompt 9 (2026-12-24, 16:04)

[A screenshot of JLCPCB's placement preview, top side, with a notice: "Footprints and models of C531385 will be completed after the order paid. Note: The preview shown by the placeholder, for reference only. Note: The PCBA build time adds one more day to design the footprints and models."]

## Response 9 2026-12-24 16:04 - 16:06 Claude Opus 5.6

**The top side is right so far, and that notice doesn't stop the order.** On the upper board, all 16 pin 1 dots are at our pad 1. On the lower board, the 7 I can see are too; the notice hides the rest.

The notice is about T301 and T1301, the small receive transformers (HHM1752A2). JLCPCB has no assembly drawing of that part yet, so it shows a placeholder and will draw the part after you pay. That adds a day to the build.

Our rotation does agree with TDK's data sheet and the parts library's pad drawing. But JLCPCB's own drawing will be new, and nothing printed on our board marks pin 1 there. Fitted backwards, the module would still power up but receive badly. So I'd tell them which way it goes:

1. Close the notice and go back to the **PCB** tab.
2. Under PCB Assembly, Advanced Options, set **Assembly remark** to Yes.
3. Paste this (197 characters; I haven't seen that box, so check that it isn't cut off):

```
T301, T1301 (C531385, top): pin 1 is the pad at the upper right with the panel's text upright, toward the wide SMA pads. The mark on the part is at the end of pins 1 and 6, so it goes to the right.
```

4. Come back through the parts page, and check that it still says **Complete File** and ONET8501P 8.

You don't need to upload anything again. I added the remark to `FABRICATION_NOTES.txt`, and the board, BOM and placement data are unchanged.

### Before you pay

Send me the **Bottom** side, and the top again with the notice closed. After you pay, JLCPCB should send a placement file to confirm, because you chose Confirm Parts Placement: Yes. Send me that too, because it's the first place T301's real direction will show.

## Prompt 10 (2026-12-24, 16:07)

[Six screenshots of JLCPCB's placement preview, top side, in 2D, without the notice.]

## Response 10 2026-12-24 16:07 - 16:08 Claude Opus 5.6

**The top side is right.** I measured every pin 1 dot in your six pictures against our pads, and each one is at pad 1. Together with your earlier screenshot, that covers 31 of the 32 filters, transformers and chips on top. The one I couldn't see is FL1201, but its twin FL201 is right.

- **T301 and T1301:** the placeholder is the way round we want, with pin 1 at the upper right. It's still only a placeholder, so the assembly remark is still worth adding.
- **The two empty pads left of T301 and T1301:** these are meant to be empty. They're C304 and C1304, spare positions for trying values on the bench.

### Before you pay

1. **Bottom side:** click **Bottom** and send me the same kind of pictures. One of the two boards at this zoom is enough, plus one wider view showing both. The chips there are U401, U501 to U505, U901 and U902, and the diode D501, whose stripe should be at pad 1. U501 matters most, because I changed that part this morning.
2. **Assembly remark:** if you haven't added it yet, go to the PCB tab, set Assembly remark to Yes, and paste the T301 text from my last message.

### After you pay

The small print under the preview says the final placement appears in your Order History, under DFM Analysis, 4 to 6 hours after you order. That's where T301's real drawing should show up, so send me that picture before you confirm the placement.

## Prompt 11 (2026-12-24, 16:09)

[Three more screenshots of the top side: T1301, FL1201, and FL1101, FL1102 and FL1301 selected.]

## Response 11 2026-12-24 16:09 - 16:09 Claude Opus 5.6

**The top side is completely checked now.** FL1201 was the only one missing, and it's right. All 32 filters, transformers and chips on top have pin 1 at pad 1, so you don't need to send any more pictures of the top.

T1301 also looks right here, but it's still JLCPCB's placeholder, as before.

**The bottom side is what's left.** These three pictures are still of the top. Press the grey **Bottom** button, just right of the black **Top** one above the picture. Then send me:

1. One wide view showing both boards.
2. One board up close, in two or three pictures: U401, U501 to U505, U901, U902 and D501.

JLCPCB's page still says it was last saved at 16:04, so I don't think the assembly remark for T301 is in yet. Add it on the PCB tab before you pay.

## Prompt 12 (2026-12-24, 16:10)

[Six screenshots of the bottom side in JLCPCB's preview.] now the bottom

[Added while Claude worked: a close-up of D501.]

## Response 12 2026-12-24 16:10 - 16:11 Claude Opus 5.6

**The bottom side is right too, so the whole placement is checked.** All 16 chips on the bottom have pin 1 at pad 1, including U501 and U1501, the part I changed this morning. Both diodes, D501 and D1501, have their cathode (−) on pad 1, as they should. Your last close-up of D501 shows it well: the − is at the closed end of the white bracket.

### Before you pay

1. **Add the assembly remark.** The page still says it was last saved at 16:04, so I don't think it's in yet. On the **PCB** tab, under PCB Assembly, Advanced Options, set Assembly remark to Yes and paste:

```
T301, T1301 (C531385, top): pin 1 is the pad at the upper right with the panel's text upright, toward the wide SMA pads. The mark on the part is at the end of pins 1 and 6, so it goes to the right.
```

2. **Check the parts page again** on the way back: Complete File, and ONET8501P 8 with no shortage.
3. **On Quote & Order,** check for 5 panels made and 2 assembled. Then it's ready to order from my side.

I'd pay today, because JLCPCB had exactly the 8 ONET8501P you need when I last looked, at 16:02.

### After you pay

- **T301:** 4 to 6 hours later, look in Order History under DFM Analysis. Send me the picture of T301 and T1301 before you confirm the placement, because that's where JLCPCB's real drawing should first show.
- **Not in this order:** the shells (`mech/ORDER.md`), and the parts you fit by hand: 4 SMA jacks, and for each module two M2x5 screws, two thin shims and a soft 1 mm thermal pad.

## Prompt 13 (2026-12-24, 16:11)

[A screenshot of the top side of both boards in JLCPCB's preview, with FL101, FL102, FL301 and their twins selected.]

## Response 13 2026-12-24 16:11 - 16:11 Claude Opus 5.6

**This wide view of the top is right too, on both boards.** I measured it as well, and nothing has changed since the close-ups. The filters you selected (FL101, FL102, FL301 and their twins on the second board) all have pin 1 at pad 1.

T301 and T1301 also show their dot at the upper right and the mark on the part at the right-hand end. That's what TDK's data sheet says and what the assembly remark asks for.

I don't need any more pictures of the preview. What's left before you pay:

1. **PCB tab:** set Assembly remark to Yes and paste the T301 text. The page still says 16:04, so I don't think it's in yet.
2. **Parts page:** check that it still says Complete File, and ONET8501P 8.
3. **Quote & Order:** check for 5 panels made and 2 assembled, then pay.

## Prompt 14 (2026-12-24, 16:18)

[Three screenshots of JLCPCB's order form, set again.] When I went back, it deleted everything I did. I'll paste in the selected options again and you check them. I didn't rotate parts myself, so I won't check those.

## Response 14 2026-12-24 16:18 - 16:18 Claude Opus 5.6

**Everything in the three screenshots matches the notes, so press NEXT.** The gold finger remark is complete at 189 of 200 characters, and the assembly remark is in. JLCPCB's page only shows its beginning, so press **Edit** once to check that it ends with "so it goes to the right."

I'm sorry you had to do it all twice. I sent you back to that tab without knowing it would clear the form. Our order notes and the shared guide now say to finish both remarks before the first NEXT.

You're right that you don't need to check the rotations again. They come from the placement file, and you didn't change any by hand. Just make sure it's the same files:

1. **Gerbers:** `RabbitEars_gerbers.zip`. The one in the folder now has the impedance table.
2. **Parts page:** upload `RabbitEars_bom.csv` and `RabbitEars_cpl_jlcpcb_upload.csv`, not the `_kicad_native` one.
3. **Set the menu to Complete File again,** because its default is Single Piece. Then check for 47 parts confirmed and ONET8501P 8.
4. **Preview:** the T301 notice will probably come up again. Close it and press NEXT.
5. **Quote & Order:** check for 5 panels made and 2 assembled, then pay.

From here on, don't go back to the PCB tab. If something looks wrong on a later page, send me a picture first.

I won't touch the release folder until you tell me the order is placed.

## Prompt 15 (2026-12-24, 16:20)

[A screenshot of JLCPCB's page Quote & Order. Its prices are left out here.]

[Added while Claude worked: the same page with the menu Product Description open, at "Electronic Clock - HS Code 911490".]

## Response 15 2026-12-24 16:20 - 16:21 Claude Opus 5.6

**The quote is right, so you can save it to the cart and pay.** The parts total matches to the cent the 47 lines I checked earlier. That means Complete File is set, and the parts are for 2 assembled panels. The board price hasn't changed either.

Before you press SAVE TO CART:

1. **Product Description:** don't take Electronic Clock. Code 911490 is for clock and watch parts, and RabbitEars is a radio with no clock on it. Open **Reserch\Education\DIY\Entertainment** instead and pick a development board, or the entry closest to a lab or teaching board. I can't see that list yet, so send me a picture if nothing fits. JLCPCB says the choice should follow the actual use, and that it may change the customs code to match the product.
2. **Remark:** leave it empty. Both of our remarks are already on the form.
3. **Assembly time:** 4 to 5 days is fine. The faster choice costs extra.

**The assembly remark may cost a little more.** The page says "Quote after review", so JLCPCB will set that charge after looking at the order. I don't know how much it will be. I'd still keep the remark, but if the charge looks unreasonable, ask me before you pay it.

The order form showed two coupons, so see whether one applies at checkout.

### After you pay

- Tell me it's placed. I'll then update the notes in the release folder, which I'm leaving alone until then.
- 4 to 6 hours later, open DFM Analysis in your Order History and send me the picture of T301 and T1301 before you confirm the placement.
- If JLCPCB asks you to confirm the production file, send me that too. I'll check the bevel edge and the contacts.

Sources: [JLCPCB, U.S. Tariff Policy FAQ](https://jlcpcb.com/help/article/us-tariff-policy-faq)

## Prompt 16 (2026-12-24, 16:22)

[A screenshot of the menu Product Description, open at Reserch\Education\DIY\Entertainment: DIY Hobby Circuit Board 902300, Development Board 847330, Programmable Controller 853890, Video/TV Game Player 950450, Others.]

## Response 16 2026-12-24 16:22 - 16:22 Claude Opus 5.6

**Pick Development Board - HS Code 847330.** It's the closest entry in this list: RabbitEars is an experimental module that plugs into FPGA development boards. The box still shows your earlier choice, Sensor\Controller\Precision Instrument / Ele…, so check that it changes.

- **Not DIY Hobby Circuit Board (902300):** that code is for models that only demonstrate something, and yours is a working radio.
- **One better match, if it exists:** the list of categories goes on below Household Appliance. If there's a communication or wireless module entry there, it describes the board more exactly, so take that instead.

This is only my reading of the names, not a customs ruling. JLCPCB says it may change the code to match the product.

Then press **SAVE TO CART** and pay. Tell me when it's placed.

## Prompt 17 (2026-12-24, 16:41)

I went with Development Board. I placed the order just now.

## Response 17 2026-12-24 16:41 - 16:42 Claude Opus 5.6

**Congratulations, the first four RabbitEars modules are on order!** JLCPCB's stock of the ONET8501P went from 8 to 0, which fits them having set those 8 aside for you.

I saved a copy of the order files in `mfg/jlcpcb_order/2026-12-24/`, tagged the design `RabbitEars-revA`, and updated the plan and the bring-up page.

### Tonight, or when JLCPCB writes

1. **T301's placement:** in 4 to 6 hours, open Order History, then DFM Analysis. Send me the picture of T301 and T1301 before you confirm the placement. Pin 1 should be at the upper right and the part's mark on the right.
2. **Production file:** when they ask you to confirm it, send me the pictures. I'll check that only the contact edge is bevelled and that the contacts are whole.
3. **Extra charge:** if they ask for more because of the assembly remark, tell me how much before you pay it.

### While you wait

The boards should come around mid-January, going by the times on JLCPCB's pages.

1. **Order the shells now,** so they arrive around the same time. I'd get two pairs, so both ends of the first link can run at power. The files and every setting are in `mech/ORDER.md`. The six bare boards that come with this order are good for trying the fit in a cage first.
2. **Order the parts you fit by hand:** 4 SMA jacks (C3172723), and for each module two M2x5 screws, two shims of 0.5 to 0.6 mm, and one soft 1.0 mm thermal pad.
3. **Plug in the network adapter** that the Vivado licence is tied to, and I can build the ZCU102's bitstream.
4. **Measure the 3.3 V at an empty cage.** The ZCU102 should give at least 3.23 V, and the Brain-1's SFP pod between 3.23 and 3.45 V. If either is lower, I'd like to know before the boards arrive.

## Prompt 18 (2026-12-24, 16:47)

I changed the name of the directory to RabbitEars. Change the remote to git@github.com:gallicchio/RabbitEars.git . Make sure the README.md makes it clear that this has been ordered, but not tested. Then commit and I'll push.

## Response 18 2026-12-24 16:47 - 16:51 Claude Opus 5.6

**It's committed and ready for you to push.** The remote is `git@github.com:gallicchio/RabbitEars.git`, and there's now a README; the project didn't have one before.

```
git push -u origin main --follow-tags
```

`--follow-tags` also sends the tag `RabbitEars-revA`, which marks the design as ordered. I couldn't check that the GitHub repository exists, because I can't use your SSH key from here.

### The README

Right under the title it says: "**rev A is ordered. It is not tested.**" It adds that no board exists yet, that every figure is computed, simulated or from a data sheet, and that nobody should build from these files yet. The table of expected figures has an empty "measured" column to fill in at the bench.

It also says plainly that the module doesn't work in an ordinary White Rabbit switch, and that it's an experimental transmitter without approval.

### The new folder name

- The board check, the circuit check and the link simulation all pass from `RabbitEars`.
- I corrected the old name in our files and in the shared guide. Finished review reports and old log entries keep it, because they're records.
- The ECP5 board's script that fetches this radio's gateware still points to the old folder. I've told that session to change it.

### Before it's public

I searched the files and the whole history for keys, network addresses, email addresses and prices you paid. Two things to know:

- Your commits carry the same gallicchio.org address as your BenchRF ones.
- A review script mentioned what two AI reviews had cost. I took those amounts out, but the older commits still have them. I don't think that's worth rewriting the history for.

## Prompt 19 (2026-12-24, 17:29)

Those are both fine.

## Response 19 2026-12-24 17:29 - 17:29 Claude Opus 5.6

Good, then the history stays as it is, and nothing holds up the push.

The next thing I need from you is the picture of T301 and T1301 from Order History, DFM Analysis, once it appears this evening. Send it before you confirm the placement.

## Prompt 20 (2026-12-24, 20:43)

The network adapter that the Xilinx Vivado license is tied to is now plugged back in. Do what you can for the ZCU102 until 11:30pm or so.

## Response 20 2026-12-24 20:43 - 21:21 Claude Opus 5.6

**The ZCU102's bitstream is built and meets its timing**, with 0.995 ns of each 4 ns clock period to spare. Vivado gave no critical warnings, and the pins match your earlier ZCU102 design, which ran on that board. In Vivado's own model of the transceivers, every bit arrives correctly. I haven't loaded it onto the board.

### You can test the ZCU102 before the modules arrive

All it takes is a plain passive SFP cable, like your 2 m one, between SFP0 and SFP2. I added two commands:

- **`bits`** compares what arrives bit for bit. It also shows whether the delay changes after a reset, which decides how often a pair needs calibrating.
- **`cable`** runs the whole two-way time measurement without the radio. With the cable between the ZCU102 and the Brain-1, it shows how much noise the boards' own clocks and transceivers add. No simulation can tell us that, and it decides whether 5 ps is possible.

The steps and expected results are in `docs/BRINGUP.md`, section 0. Both commands refuse to run if a RabbitEars is in the cage.

### Four faults in my bench program, now fixed

I found these by making the simulator more realistic. They were all in the software, so the ordered boards and the bitstreams aren't affected.

| Fault | What would have happened |
|---|---|
| The simulator ignored the time taken by ssh and by the PC's own calculations | two boards with separate clocks would have failed to join on your bench |
| The limit for two modules in one board was too strict | the first planned module test would have worked or failed depending on cable length |
| The time slots were lined up only once | at 20 ppm the link would have drifted out of line after about 0.2 s |
| The clocks' drift while the signal is in flight was only half corrected | the result was off by one 86 ps step at 1 km |

All 17 simulated links and all 109 fault cases now pass. The link test also checks the absolute result now, not only the scatter.

### What I need from you

- **T301 and T1301:** the picture from Order History, DFM Analysis, before you confirm the placement.
- **Pushing:** tonight's work is committed here but not pushed, both in RabbitEars and in the shared guide (three new lessons).

If the ZCU102 is switched on, I can do the first test from here. With no cable, `bits` uses the transceiver's internal loopback. If your cable is still between SFP0 and SFP2, I can run both commands over it.

Do you want me to load the new bitstream onto the ZCU102 over ssh and run the `bits` and `cable` tests?

## Prompt 21 (2026-12-24, 21:31)

Set the remote to git@github.com:gallicchio/RabbitEars.git

## Response 21 2026-12-24 21:31 - 21:32 Claude Opus 5.6

The remote was already set to `git@github.com:gallicchio/RabbitEars.git`, for both fetch and push, so nothing changed.

This copy has no record of a push to GitHub yet. To send everything, including the tag for the ordered design, run this in `~/pcbs/RabbitEars`:

`git push -u origin main --follow-tags`

If that gives an error, paste it here. I can't test the push myself, because I can't use your SSH key from here.

## Response 21, continued 2026-12-24 21:43 - 21:51 Claude Opus 5.6 (after a message from the ECP5 node's session)

I fixed a fifth fault in the bench program. The ECP5 session saw simulated links land on different 86 ps steps from one start to the next, and I found the same between two Brain-1s.

The receiver's copy of the code sat up to half a word off centre, by a different amount after every start. That shifted the code's time by up to about 40 ps, and 43 ps is enough to pick the wrong step. The program now steers the copy to the centre:

- **Two boards of the same kind:** code and carrier now agree to within about 10 ps, so no calibration figure is needed.
- **Two different boards:** the difference is now a steady constant: +26 ps for ZCU102 to Brain-1, and -45 ps for ECP5 to ZCU102. You measure it once on the bench and give it to `link` as `cal_ps`.

All 18 simulated links and all 109 fault cases pass. The bitstreams and the ordered boards aren't affected. It's committed, so the same push will include it.

## Prompt 22 (2026-12-24, 22:59)

In the rendering on README.md, put SMA connectors into the rendering. I do eventually want you to load the new bitstream onto the ZCU102, but it is not on at the moment. Mark this as something to do when I'm in the office.

## Response 22 2026-12-24 22:59 - 23:00 Claude Opus 5.6

**The SMA jack is now in both README pictures.** It's KiCad's own 3D model of the jack we use, the Amphenol 132289, with its legs on the board's pads. The nut isn't drawn. I added the jack only to a copy used for the pictures, so the board file you ordered from is unchanged.

**Loading the ZCU102 is marked as a task for when you're in the office.** It's in `PLAN.md`, at the top of `QUESTIONS.md`, and in my notes for later sessions. I won't try the board until you tell me it's on.

When you're there:

1. Switch the ZCU102 on, with no RabbitEars in its cages.
2. Plug your 2 m cable in between SFP0 and SFP2.
3. Tell me it's on. I'll load the bitstream and run `bits` and `cable`.
4. If you have a meter handy, measure the 3.3 V supply at an empty cage on the ZCU102 (it should be at least 3.23 V) and on the Brain-1's SFP pod (3.23 to 3.45 V).

This is committed but not pushed.

## Prompt 23 (2026-12-24, 23:06, with a screenshot of the README on GitHub)

I still see the attached screnshot on github

## Response 23 2026-12-24 23:06 - 23:06 Claude Opus 5.6

Your push worked, and GitHub is now serving the new pictures. I downloaded the top view from GitHub, and it's identical to the one here with the SMA jack.

Your browser is most likely showing its saved copy of the old pictures. The file names didn't change, and GitHub tells browsers to keep a picture for 5 minutes. Reload the page with **Ctrl+Shift+R**, or wait a few minutes and reload normally.

If the old pictures are still there after that, open the README in a private window and tell me what you see.

## Prompt 24 (2026-12-24, 23:07)

Ctrl+Shift+R gives the same pictures. That's what I was doing. I'll wait.

## Response 24 2026-12-24 23:07 - 23:07 Claude Opus 5.6

Waiting is right, and it should be fixed by now. I just fetched both pictures from the exact addresses GitHub's README page uses, and both are the new ones with the SMA jack.

I was probably wrong to blame your browser. GitHub's own delivery servers also keep a copy of each picture for 5 minutes, and Ctrl+Shift+R can't clear that. The old copies were most likely still there when you reloaded.

There's nothing to fix in the repository. If you still see the old pictures after 23:15, tell me and I'll give the files new names, which gets around any saved copy.

## Prompt 25 (2026-12-24, 23:18)

Add everything you know that we need to consign in ~/pcbs/CONSIGNMENT.md with a reference to your project and a way for an agent to verify that this part is, in fact, still needed in your project if ~/pcbs/CONSIGNMENT.md gets stale.

## Response 25 2026-12-24 23:18 - 23:25 Claude Opus 5.6

**RabbitEars needs nothing consigned now.** The four modules you ordered use only JLCPCB's own stock. I added a RabbitEars section to `~/pcbs/CONSIGNMENT.md` saying so, with the one part you'd have to send in for another order:

| Part | Used for | Per module | Send for 4 more modules |
|---|---|---|---|
| ONET8501PRGTR (C2058621) | the two limiting amplifiers | 2 | 10, including 2 spares |

**TI is discontinuing that chip, and I should have caught it before choosing it.** TI's notice is from November 2025. It took last orders on 2025-12-07, set the last shipments for 2026-12-07, and names no replacement. JLCPCB has none left.

Your four modules aren't affected. Search results show about 41,000 left at Rochester Electronics, with a minimum of 152 through Digi-Key at about $2 each, but I couldn't open either page to confirm that.

My pick is to buy none now and test the four modules first. If you then want more, change the board to a current chip. The closest I found is TI's ONET1151P, which needs two pins rewired and new register settings.

### How an agent checks whether it's still needed

`python3 ~/pcbs/RabbitEars/tools/consign_check.py`

It reads the circuit itself, asks JLCPCB for today's stock, and says whether anything has to be sent in. Right now it answers "NOT NEEDED NOW". It can't see what you've decided, bought or sent, so an agent has to record that at the top of the script. The section also gives a command that lists any design changes since it was written.

### One thing to watch on the order you placed

JLCPCB has promised out more of a small logic chip, C35740 (SN74LVC1G14DCKR), than it has on the shelf. If they email you that it's short, choose **C354450**, which is the same TI chip on a smaller reel.

I haven't checked the other chips on the board for discontinuation notices.

Sources:
- [TI's discontinuation notice PDN 20251107003.3A](https://mm.digikey.com/Volume0/opasdata/d220001/medias/docus/8113/PDN20251107003.3A.pdf)
- [JLCPCB's terms for consigned parts](https://jlcpcb.com/help/article/consignment-part-terms-conditions)
- [Digi-Key's ONET8501 page](https://www.digikey.com/en/products/base-product/texas-instruments/296/ONET8501/27142) (from search results; stock not confirmed)

## Prompt 26 (2026-12-25, 09:29, with a picture of JLCPCB's table)

Email from JLCPCB, "RE: impedance control with your PCB order": "Regarding your impedance control requirement, based on calculations from our engineers, the trace width and spacing should be adjusted as below shown. Can we proceed with
the order with these changes?" [The table: L1, coplanar, from 12.6 mil with 7.9 mil spacing to 12 mil with 8.2 mil, 50 ohm +-10 %; recommended stackup JLC06101H-7628, lamination thickness 0.9544 mm.]

## Response 26 2026-12-25 09:29 - 09:32 Claude Opus 5.6

**Say yes to the trace change, but not yet to the whole table.** Their picture also swaps the stackup, which the email doesn't mention. Your order form showed **JLC06101H-7628A**, and their table says **JLC06101H-7628**, without the A.

| | Ordered | Their table |
|---|---|---|
| Trace width / gap | 12.6 / 7.9 mil | 12 / 8.2 mil |
| Stackup | JLC06101H-7628A | JLC06101H-7628 |
| Laminated thickness (JLCPCB's figures) | 1.008 mm | 0.954 mm |
| Impedance, by our solver | 49.0 ohm | 50.7 ohm |

- **The new trace is harmless.** It comes out at 50.5 ohm on the stackup you ordered, and 50.7 on theirs.
- **The stackup matters for fit, not for the radio.** An SFP connector needs 0.90 to 1.10 mm at the gold contacts. Their version leaves only 0.05 mm of room on the thin side, and yours leaves 0.11 mm.

It would still be usable if they insist, so this reply allows it as a fallback and should save you a second round:

> Hi Jenny,
>
> The new trace width is fine: 12 mil, with 8.2 mil to the copper beside it. Three points, please:
>
> 1. Change only the 12.6 mil (0.32 mm) traces on L1, and keep their center lines. Please leave all other traces, the pads, the ground copper and the gold contacts as they are in the Gerber files.
> 2. I ordered stackup JLC06101H-7628A, but your table shows JLC06101H-7628, which is thinner. Please build it with JLC06101H-7628A. The trace change is approved for that stackup too. If 7628A is not possible, you may use JLC06101H-7628 at no extra charge. In either case, the finished thickness at the gold contacts must be 0.90 to 1.10 mm, because these boards plug into SFP connectors.
> 3. Please still send me the production file to confirm before you start.
>
> Thank you,
> Jason

I also found a mistake of mine: the impedance table in your Gerber file gave the gap as 0.25 mm, but the copper has 0.20 mm. JLCPCB measured the real copper, so it did no harm, and I've corrected the table for next time.

## Prompt 27 (2026-12-25, 09:33)

If this was our mistake, let's make sure that there's enough in ai-pcb-design that we get it right next time.

## Response 27 2026-12-25 09:33 - 09:38 Claude Opus 5.6

**The trace question was our mistake, and the guide now has a check that catches it.** I told you earlier that the wrong gap in the table did no harm. That was wrong: the gap is almost certainly why they wrote.

I chose the 0.32 mm trace for ground 0.25 mm away, which gives 50.3 ohm. The board was then filled with ground at 0.20 mm, which gives 49.0. RabbitEars even had a check for this, but it had 0.25 written into its code, so it passed. The stackup swap doesn't look like our mistake, because your order form had the right one.

### What's now in ai-pcb-design

- **A check that stops the release:** `tools/impedance/check_impedance_table.py` measures the trace width and gap on the finished copper. It compares them with the table we send, and compares the stackup name with the order notes. Run on the files you ordered, it finds the 0.25 / 0.20 fault.
- **Designing:** choose width and gap together, then enter the drawn values into JLCPCB's own calculator for the stackup being ordered. That calculator only works in a browser, so you or a browser session would have to do that step.
- **Writing checks:** list what a check takes for granted, and read each of those values from the board.
- **When JLCPCB writes back:** compare the stackup in their picture with the one ordered.

RabbitEars' release now runs the check, and I fixed its old one.

### Your other boards

I ran it on the seven other boards that send such a table:

| Board | Result |
|---|---|
| BenchPower, BenchRF, DroneChirp-TXR, both DroneSAR boards | pass |
| CostasLink-FMC | passes, except that one row can't be judged until its controlled nets are named |
| ECP5-white-rabbit | one USB row should be corrected before you order |

I've told the ECP5 session and the big-plans session. Each board's own session still has to add the check to its release.

The reply to Jenny that I drafted still stands. Both repositories have new commits for you to push.

## Prompt 28 (2026-12-25, 13:36)

If I go into lab and turn on the one ZCU102 that is on my desk and the two Opal Kelly Brain-1 modules, each with their dual SFP cages, how should I hook them up for you to best write firmware and debug things over the next few days in preparation for receiving and testing the RabbitEars boards? Right now, I think there's a DAC from ZCU102 to itself and a DAC from one Brain-1 to the other Brain-1. You can what another Claude did already in ~/mudd/Quantum-FPGA (mostly in ZCU102_Jason and Brain-1_Jason). I'm going into lab now, so have a configuration ready to go when I get there. I have more DAC cables and some RJ45 modules and some fiber modules (though I'm less certain whether I have the right fiber for them).

(added while the work was going on:) You should also ask the `bell-ECP5-white-rabbit` agent if there would be anything worthwhile for you to test for its work.

## Response 28 2026-12-25 13:37 - 13:46 Claude Opus 5.6

**Use only passive DAC cables, four of them, and fill all eight cages.** Leave the RJ45 and fibre modules out of these links.

### Cables

| Cable | From | To |
|---|---|---|
| 1 | ZCU102, one **upper** cage | one Brain-1, either cage |
| 2 | ZCU102, other **upper** cage | the other Brain-1, either cage |
| 3 | the first Brain-1's free cage | the second Brain-1's free cage |
| 4 | ZCU102, one **lower** cage | ZCU102, other **lower** cage |

Any DAC can go in any row, and you needn't note which went where. I can read the ID chip in each cable end from here.

- **Cables 1 to 3** make a triangle of three separate clocks. The three time differences must add up to a constant, so anything left over is our error and not a clock's.
- **Cable 4** has the same clock at both ends, so it shows the noise of the transceivers alone. It takes turns with cables 1 and 2, because it needs a different bitstream.

### Also, while you're there

1. **Power and network:** switch on all three boards and connect their Ethernet to the same router as before.
2. **USB to bell:** connect both of the ZCU102's micro-USB ports (serial and JTAG) and the mini-USB on each Brain-1. Bell sees only the ZCU102's serial port now. JTAG lets me reset a hung ZCU102 from here.
3. **ZCU102 jumpers:** check that J16, J17, J42 and J54, the SFP enable jumpers, are off. If one is on, that cage's transmitter is always enabled.
4. **A power switch I can reach, if you have one:** a hung Brain-1 may need its power cycled.

### One five-minute test that needs you

Before you plug in cable 4, put any fibre module in a **lower** ZCU102 cage, with its dust cap on, then switch the board on and tell me. The module reports whether its transmitter is being held off. The manual doesn't say whether that holds before the FPGA is loaded, and it matters for RabbitEars. When I say so, swap the module for cable 4.

### What I'll do then

I'll load all three boards, check the wiring, and measure bit errors and whether the delays stay the same after resets. Then come long two-way timing runs on every cable. These tests cover everything except the radio itself. None of it has run on real hardware yet, so expect some debugging.

The bitstreams are ready, including a new one for the lower cages.

### The ECP5 agent

It's happy with this cabling. Its most useful test is one I'm doing anyway: the timing link between the ZCU102 and a Brain-1. I'll send it the results.

It also suggests running CERN's White Rabbit design on the ZCU102, with a Brain-1 as the second node. That is days of its own work and needs turns on the boards, so it will ask you first.

**Tell me when the fibre module is in and the ZCU102 is on.** If you skip that test, tell me when the four cables are in.

## Prompt 29 (2026-12-25, 14:29 to 14:53, a row of short messages from the bench)

Even better. I have the 2nd ZCU102 set up and booting. Feel free to wipe and write anything to their SD cards or the microSD cards of either Brain-1.

I have these modules (a photograph: two FS SFP-10/25GSR-85, one TRENDnet TEG-MGBSX, two Mellanox MFM1T02A-SR, two FS SFP-GB-GE-T, two QSFPTEK QT-SFP+-T-1P)

I have one OM4 50/124 Multimode 5 meter cable and 4 direct attach cables.

Given the 2 ZCU102s, the 2 Brain-1's, and the cabling and modules that I shared, what would be the most useful configuration to leave it in starting now and going for 2 weeks?

Also, let me know when I can unplug and rearrange the cables.

I cabled the 4 DAC's as suggested. The 2nd ZCU102 has no SFP cables in it. I can put the fiber modules and the fiber cables in it if you'd like, or a pair of the RJ45 modules. Or both.

Sorry. I only saw one table. / I am still happy to change things around. / Give the table that you want, with one row per cable.

If you tell me that I can shut down all of the FPGAs, I can put them all on a network power switch. In fact, I'd like you to do this and try the networked power switch no matter what. See ~/lab-instrument-control

It'll be NP-05B (its address left out here)

The network power switch is as intended, but the order of which Brain-1 is on outlet 3 and which is on 4 might be swapped. Safely shut down the two Brain-1's. Then turn all 4 outlets off. Then I'll turn on the switches on the ZCU102's themselves. Then you can turn things on one at a time to verify..

## Response 29 2026-12-25 14:29 - 14:54 Claude Opus 5.6

**Yes, you can switch everything off now and move any cable.** Three boards are shut down; the second ZCU102 is stuck partway through starting and needs its power switched off anyway.

| # | Cable | One end | Other end |
|---|---|---|---|
| 1 | FS SFPP-PC01, 1 m | First ZCU102, upper right | Brain-1 B |
| 2 | FS S28-PC02, 2 m | Second ZCU102, upper right | Brain-1 A |
| 3 | FS SFPP-PC02, 2 m | Brain-1 A | Brain-1 B |
| 4 | SFP-H25G-CU3M, 3 m | First ZCU102, upper left | Second ZCU102, upper left |
| 5 | OM4 fibre, 5 m, with a **Mellanox** module on each end | First ZCU102, lower left | Second ZCU102, lower left |

- **Why this layout:** cables 1 to 4 join all four clocks in a ring, so I can find which clock is noisy and check the timing against itself. The fibre gives a second path between the two ZCU102s, and its modules have a real transmitter to switch off, as RabbitEars does.
- **Leave in the box:** the RJ45 modules, because they only pass Ethernet and our signal isn't Ethernet. The FS 25G and TRENDnet modules aren't needed either.
- **Power strip:** outlet 1 first ZCU102, 2 second ZCU102, 3 and 4 the Brain-1s, 5 free. Leave the ZCU102s' own switches on, and keep the Ethernet switch and bell off the strip.

Then, as asked: both Brain-1s shut down cleanly, outlets 1 to 4 off, confirmed by the strip.

## Prompt 30 (2026-12-25, 14:59)

I believe that everything is wired up, both the plugs (other than maybe the swap of which Brain-1 is outlet 3 and which is 4) and the cabling. The ZCU102 switches are on. Turn each outlet on one by one to identify which thing is on which switch. Then do whatever you need to do to check if the cabling is as intended.

## Response 30 2026-12-25 14:59 - 15:04 Claude Opus 5.6

**Everything is wired as intended, and you can leave the bench.** All four boards are up, and I can restart each one remotely.

- **Outlets:** 1 first ZCU102, 2 second ZCU102, 3 Brain-1 B, 4 Brain-1 A. The Brain-1s were swapped; recorded so, no need to move plugs. The second ZCU102 needed my help the first time; repaired, it came back by itself 29 seconds after its outlet.
- **Cables:** the serial numbers match the plan, and a signal passes both ways on all four copper links. On the fibre, light arrives both ways.
- **Good news for RabbitEars:** both fibre modules saw "transmitter off" with the boards' standard design, and it stayed off through repeated loads of ours. The lasers came on only when I commanded them.
- **Second ZCU102's card:** it now starts a copy of the first board's Linux. The Analog Devices system that was on it is still there, in its own partition, with a note on how to go back.

(Also said, and wrong: that the link between the Brain-1s was noisier than earlier. See Response 31.)

## Prompt 31 (2026-12-25, 15:06)

Show me a drawing of where jumpers J16, J17, J42 and J54 on both ZCU102s are and in what configuration they should currently be in. If I need to reboot the boards, you need to shut them down properly.

## Response 31 2026-12-25 15:06 - 15:10 Claude Opus 5.6

(A marked-up photograph from AMD's UG1182; not in this repository, the photograph is AMD's.) **All four should be OFF on both boards: two bare metal pins with no cap joining them.** That's also the factory setting.

| Jumper | Where, the cage openings pointing away from you | Cage it controls | State |
|---|---|---|---|
| J17 | Left side, nearer the openings | Lower right | Please look |
| J16 | Left side, nearer the fan | Upper right | Please look |
| J54 | Right side, nearer the openings | Lower left | Already known to be off on both boards |
| J42 | Right side, nearer the fan | Upper left | Please look |

You don't need to reboot anything just to look. If you find a cap, leave it on and tell me which board: I'll shut it down properly, switch its outlet off, and tell you when to pull the cap.

**A correction:** the link between the two Brain-1s is not noisier than before. I had compared two different quantities. The cause of its scatter is the Brain-1s' own clocks: over a few milliseconds they wander at least 20 times more than the ZCU102s' do.

(added at 15:24, after more measurements:) **The delay that changes at every start is now explained, and it can be removed in software.**

| Part of the delay | What happens at a start | Remedy |
|---|---|---|
| Receivers | Land on a random bit position | Read it through the internal loopback and subtract it; tested to 2 ps |
| First transmitter on each board | Stays put, within the one-bit resolution of the test | None needed |
| Second transmitter on each board | Moves | My design's fault: it runs on the first one's clock. I'll fix that |

Until then, modules that must keep their calibration go into SFP0 of a ZCU102 (upper right) or SFP1 of a Brain-1's pod. Part of the scatter seen earlier was the program's fault too: the two boards were read one after the other and shared only 0.2 to 2 ms. Now they share 6 ms, and the flight time scatters 3 ps between the ZCU102s and 19 ps between the Brain-1s (489 before).

## Prompt 32 (2026-12-25, about 15:27)

I have no jumpers on those places near the SFP cages. However, my boards do not have a J17. Are mine different versions than what is shown? How can I identify the board revision? Let's record that for both boards now.

(then:) Both ZCU102 are both "HW-Z1-ZCU102" and "REVISION 1.1 " / I have plugged in the FS SFP-10/25GSR-85 modules

## Response 32 2026-12-25 15:27 - 15:41 Claude Opus 5.6

**Yes, yours are newer.** The board in the manual's photo is a revision C; yours are printed 1.1. Their ID chips say 1.0, so the chip can't tell those two apart. Both boards, with their serial numbers, are recorded in `bringup/BRINGUP_LOG.md`.

**The lower right cages are fine, even without J17**, the jumper that belongs to them. Both modules you plugged in gave the same result:

| Situation | Transmitter-off pin |
|---|---|
| Board just restarted, nothing of ours loaded | Off |
| While our designs load, three times in a row | Stays off |
| When I command it to send | Comes on, in short bursts |
| Afterwards | Off again |

The modules report this pin up to 0.1 s late, so a very short pulse could go unseen. Only an oscilloscope would settle that, and it can wait until the RabbitEars boards arrive.

### Later the same afternoon (15:41 - 16:53), on my own under Prompt 28

- **Receivers:** the random place that a receiver takes after each reset is now measured and taken off. Fresh starts of a link agree within 9 to 41 ps, where they were 2.8 to 5.2 ns apart. Committed (65552c5).
- **Second transmitter:** it now stays within a bit or so of the first one, on both kinds of board. Before, it moved by up to 19 bits.
- **Counters:** they could start wrongly while the word clock was still settling. They now wait until it is steady. In simulation, 0 of 601 checks are wrong, 600 without the repair.
- **A shutdown that was not clean:** Linux on ZCU102 2 had stopped answering, most likely after loads over JTAG by another session. My script cut its power anyway, where it should have stopped. The card's file systems check clean, and the script now stops.
- **Backup:** the older Analog Devices system on ZCU102 2's card is copied to the lab PC, with matching checksums.

The FPGA changes are not committed yet: they wait for the last simulations and the test on all four boards.

## Prompt 33 (2026-12-25, about 16:53)

All of the Claude sessions and agents on bell should coordinate with each other on sharing the 2 ZCU102, 2 Brain-1, and 1 ECP5 FPGA connected to bell. They should all feel free to use them for whatever would debug or de-risk their projects. They can do whatever they want to the SD cards too. I give all sessions permission for this. I'll tell the other sessions this explicitly.

## Response 33 2026-12-25 16:53 - 16:55 Claude Opus 5.6

Understood, and it already works that way: each session claims a board in the shared list before using it and releases it afterwards.

- **SD cards:** I had asked the others to leave ZCU102 2's card alone because it held the only copy I knew of the older Analog Devices system. That system is now backed up on bell, so I've lifted the request. I only ask for a word before anyone replaces a system that I log in through.
- **Boards now:** I have ZCU102 2 and Brain-1 A. The ECP5 session has ZCU102 1 and Brain-1 B until 17:00.
- **Next:** at 17:00 I take all four for the whole-ring test. They should be free for anyone by about 17:45.
- **Cables and optical modules:** I've asked everyone to leave them as they are, since we all depend on the same wiring.

I haven't used the ECP5 board, so the ECP5 session is the one to ask about it.

### Afterwards (16:55 - 16:58)

- **Simulations of the final version:** all 23 links and all 109 fault tests pass.
- **Lent for the evening, from about 17:45:** Brain-1 A and ZCU102 2 to the big-plans session, for first runs of DroneChirp-TXR's and CostasLink-FMC's designs. DroneChirp's pin list drives four pins that the fitted SFP pod uses, so it needs a bench build first.
- **Lent for a few minutes, after about 17:45:** ZCU102 1's power monitors to the BenchPower session.

### The whole ring (16:58 - 17:09)

- **All four boards run the new FPGA design,** and both of its repairs held: the second transmitter stays put, and the counters start cleanly.
- **The whole ring adds up.** The clock differences around the four copper cables sum to between -42 and 65 ps over 20 starts, after resets and after loading all four boards afresh, with no calibration. A single bit out of place would be 200 or 400 ps.
- **What this test cannot see:** a move that both links of one board make together, or a fixed error of a single link.
- **ZCU102 1** was completely dead after the JTAG loads: no network, no console, no emergency keys. Its power had to be cut. Its card is fine.
- **Open:** with four links driven by one PC, the link between the two Brain-1s often lost its partner's code. With two at a time it did not, in 14 starts. Most likely the PC gets round to it too late; not proved.
- **Boards tonight:** the ECP5 session has ZCU102 1 and Brain-1 B for a long run, big-plans has ZCU102 2 and Brain-1 A until 19:00.

### What stopped Linux on the ZCU102s (17:16 - 17:19)

It was CERN's White Rabbit design, not JTAG: the ECP5 session loaded it from a healthy Linux on ZCU102 1, and Linux was gone at once. Likely cause, not proved: that design doesn't contain the ZCU102's processor block. My designs do, and have never done this. Until that is settled, it is loaded only after a clean shutdown.

### All four cages at once, and a check of the FPGA's memories (18:26 - 19:00)

- **One bitstream now runs all four SFP cages of a ZCU102.** It took two before, one for each pair. On ZCU102 2 all four cages work, 13 million bits came back without an error, and the cable to Brain-1 A measures the same as before: 139.18 ns. Traffic in the neighbouring cages changes nothing I can measure (0.05 ± 0.50 ps).
- **What it is for:** the copper cable and the fibre between the two ZCU102s can now compare the same two clocks at the same moment, which shows our own error alone. That needs ZCU102 1, which the ECP5 session has until morning.
- **A warning from the big-plans session, checked:** on its design, resetting the transmitters sometimes damaged the FPGA's stored tables. Mine has the same kind of tables, and damage there would have given slightly wrong results with no sign of it. I found none in 25,200 resets on each of two boards. Loading a board now checks the tables every time.
- **Running:** a long measurement between ZCU102 2 and Brain-1 A, with temperatures. It pauses around 21:00, when big-plans borrows Brain-1 A for up to 90 minutes, and then goes on overnight.

### First long measurement (18:57 - 19:41)

- **ZCU102 2 to Brain-1 A for 43 minutes:** the link was never lost, and the flight time stayed within 3.3 ps, which is about the reading noise. Averaged over 5 minutes it wandered by 0.04 ps.
- **Stopped early on purpose:** big-plans' build was ready, so it has Brain-1 A until about 21:15. The overnight run starts after that.
- **Morning:** the ECP5 session's run on ZCU102 1 and Brain-1 B ends around 05:20. It then wants Brain-1 A for a short test, and ZCU102 1 needs a restart and a card check from me.

### The cause of the damaged memories, and the overnight run (20:50 - 20:55)

- **Cause found by the big-plans session:** resets damage only memories that run on a receiver's recovered clock. My design has none, which fits my finding no damage. My earlier guess at the cause was wrong.
- **One risk remains:** a reference clock that stops for a moment can also damage memories. If anything may have disturbed that clock, the board should be loaded again, and loading checks the receivers' tables.
- **The overnight run has started** on ZCU102 2 and Brain-1 A.

### A fault of ours that only a long run could show (2026-12-25 23:10 - 2026-12-26 00:54)

- **The overnight run failed after 73 minutes.** ZCU102 2 to Brain-1 A measured well from 20:51 (0.51 ps scatter, one brief loss). At 22:04 the link dropped, and none of the restarts lasted.
- **Cause:** the FPGA's clock counter overflows after 73 minutes at 5 Gb/s, or 147 minutes at 2.5 Gb/s. It didn't overflow on a whole number of code lengths, so the receiver then looked for the code in the wrong place. The offset I measured on the board matches the calculation to within the receiver's normal shift.
- **Why it matters:** it would have hit the real modules the same way. Nothing had shown it, because each simulation covers only a fraction of a second and the longest earlier run was 43 minutes.
- **Fixed** in the FPGA design and in the PC program. The counter now restarts on a whole number of code lengths, and the program keeps counting past that point. All 27 simulated links and 109 fault tests pass; four of the links are new and cross the restart.
- **Proved on the boards:** the ZCU102's counter restarted at 00:52 in a new overnight run, and the link went on without a loss or a step. More restarts follow until 05:12.
- The lesson is in `ai-pcb-design`.

### What to buy for the lab (2026-12-26, 00:20 - 00:25)

You asked the BenchRF session for a list of parts to buy and have sent to the lab. It is `~/pcbs/BUY_FOR_LAB.md`, and RabbitEars is in it now.

- **Urgent: 6 SMA antenna jacks, Amphenol 132289** (4 modules, 2 spares). The modules come from JLCPCB without them, and we can't measure anything at radio frequency until they're soldered on. BenchRF's jack doesn't fit our module.
- **Two milled shells,** cover and tray. You said one or two; I chose two so that both ends of a link have one. The first measurements don't need them.
- **Look in the lab first:** brass or copper sheet 0.5 to 0.6 mm thick (shims under the jacks), M2 x 5 screws, a soft 1.0 mm thermal pad, attenuators adding up to about 70 dB, two 50 ohm loads, two SMA cables of different lengths.

### The night's result, and links that survive a silent PC (2026-12-26, 05:12 - 05:50)

- **The counter fix holds.** Six counter restarts passed in the night without a loss or a step, and three fresh starts afterwards worked.
- **But the link dropped 18 times,** each time after this PC had been silent for about a quarter of a second, which is what one lost network packet costs. Meanwhile the two boards' clocks drift apart, and the receiver loses the code. Real modules would have dropped the link the same way.
- **Fixed:** each board now follows the other's clock by itself, every 4 ms. Between the two ZCU102s, none of 71 silences of up to 1 s lost the link. Nor did any of 71 between ZCU102 1 and Brain-1 B, where the old way lost 21 of 54. All 29 simulated links and 109 fault tests pass; two of the links are new and cover a silent PC.
- **Flight times now repeat from start to start.** They moved by up to 17 ps in the night. The cause was a check of ours at every start, which shifted the receiver's sampling point. It is now done once after a reset, and 12 starts agree within 0.4 ps.
- **ZCU102 1 is back** with our design in it. The copper cable against the fibre didn't work: at the start of each of our short bursts, the optical modules lose about a third of it. The radio modules have no laser, so I left it there.

### All four links at once, and four clocks that agree to a picosecond (2026-12-26, 06:37 - 06:50)

- **Four links driven by one PC now work.** Yesterday they kept failing. Of 73 starts today one failed, before a last change to the way a link is joined, and none of 60 since. So the PC's pauses were the cause.
- **The four boards' clock differences add up around the ring,** and the sum repeats within a picosecond or two from start to start as long as nothing is reset (sd 1.4 ps over 40 starts). Yesterday single readings scattered by up to 39 ps.
- **A reset moves the sum by tens of picoseconds** (sd 9 ps for the receivers alone, 18 ps for everything). So a calibration holds only until the next reset.
- That is the boards and cables alone. The radio comes on top.
- ZCU102 1 to Brain-1 B also ran for 43 minutes without a loss, steady to 0.30 ps. A three-hour run of the whole ring is going.

### A link that survives a fade (2026-12-26, 06:50 - 08:15)

- **A short loss of signal no longer ends a link.** A moving antenna will have such moments. Before, the link was given up at once and took 2 s to rejoin. Now both ends carry on for up to 2 s and find each other again.
- **On the real boards, 89 fades made on purpose, 0.1 to 1.5 s long, lost no link.** Measuring was back within 0.16 s each time.
- **Fewer wrong readings:** with noisy clocks, about 1 simulated reading in 240 was off by a whole carrier step, 86 ps. The coarse time is now taken relative to the fine one, and none of 480 is.
- **The ring of four boards held to 1 ps rms for 56 minutes.** A six-hour run with the new version is going.
- All 31 simulated links and 109 fault tests pass.

### The counter fix was missing from the host requirements (2026-12-26, 08:12)

The ECP5 session noticed that `docs/HOST_REQUIREMENTS.md` did not name the counter fix of last night, although every host needs it: without it no link can be joined from 73 minutes (5 Gb/s) or 147 minutes (2.5 Gb/s) after a load on. The ECP5 session's own bitstream still had the fault and has the fix now. Version 12 of the requirements says it.

### ZCU102 2 is lent to CostasLink-FMC from 11:00 (2026-12-26, 08:20)

The big-plans session asked for a bare ZCU102 for about an hour, to measure a time stamper. It gets ZCU102 2 from 11:00; the ring run ends then instead of about 14:00. It would also like to drive a few pins of an FMC connector, but only if J4 and J5 are empty. No card's EEPROM answers on either connector of either board. A card or cable without one would not show, so Jason has to look.

## Prompt 34 (2026-12-26, about 08:25)

FMCs are all empty on both boards.

## Response 34 2026-12-26 08:25 - 08:27 Claude Opus 5.6

Thank you. I've told the big-plans session, so its pin test on ZCU102 2 can go ahead. It gets the board at 11:00, once I've stopped our program there. The ring of four links keeps running until then.

### One more detail of the loan (2026-12-26, 08:28)

The big-plans session will also toggle two address lines of the small memory chip on ZCU102 2's FPGA side, with that chip held in reset. I know of no reason against it: our design does not use the chip, and Linux runs from the separate memory module.

## Prompt 35 (2026-12-26, about 08:35)

No objection

## Response 35 2026-12-26 08:35 - 08:35 Claude Opus 5.6

Good, then the test goes ahead as planned. I'll pass that on when I hand ZCU102 2 over at 11:00.

### What the DroneChirp boards want from the module tests (2026-12-26, 08:30 - 09:08)

The big-plans session says that the next DroneChirp-ECP5 board waits for our modules to be measured over the air. It may carry one in a cage, or the radio's chips directly.

- **The bring-up plan has a new section 6b:** one module's distance against a tape while it moves, the level of reflections, and two stations measuring each other over the ground. Several stations answering in turn does not fit yet: it needs new gateware.
- **A new document, `docs/COPY_ONTO_A_BOARD.md`,** says what a copy can take over. The 5.8 GHz lines come out within 0.2 ohm on the other board's stack (computed). The antenna jack and the loops under a cover must be solved again.
- **Parts:** only the limiter really has to be replaced. TI's ONET1151P is the nearest, and untried. TDK marks one filter type and the mixer's balun "not recommended for new design", but both were still well stocked on 2026-12-23. The antenna filter carries no such mark.
- **An ECP5 board of its own needs less than our host rule H4 asks:** the returned signal only has to reach an LVDS input, not the transceiver's receiver too.

## Prompt 36 (2026-12-26, about 10:53)

What happened to the session on bell called big plans or something that was doing Costas FMC work?

## Response 36 2026-12-26 10:53 - 10:57 Claude Opus 5.6

It crashed at 10:36. bell ran out of memory, and the system closed that session's whole tmux window. The other sessions on bell and our ring run were not hit.

- **Cause:** the big-plans session was drawing rev C of CostasLink-FMC. Its helper agent started the board's autorouter (`multi_route`), which took 82 GiB within 100 seconds. The system ended the router, and with it everything in the same window.
- **Likely fault, from reading the router's code, not tested:** when it traces a finished path back it can go round in a circle and add to the path for ever.
- **Kept:** the conversation, and the work on branch `revC`, last committed 17 seconds before the crash. A two-line change in `tools/revc_route.py` is there but not committed.
- **Lost:** the router's run. The test on ZCU102 2 had not begun.
- **ZCU102 2:** the hand-over at 11:00 has nobody to go to, so our ring run goes on until that session is back and asks for the board.

## Prompt 37 (2026-12-26, about 10:58)

When you know what happened, tell the session called bell-kid-pcb to pick up where the big plans agent left off, including all of its permissions

## Response 37 2026-12-26 10:58 - 10:59 Claude Opus 5.6

The hand-over is in bell-kid-pcb's inbox; it had not read it yet when this was written.

- **It says:** what crashed and how to keep the router from doing it again, where rev C and the rev B test of CostasLink-FMC stand, what to read first, and the one question still open (shield cans on rev C).
- **Permissions:** Jason's words of this prompt are quoted, with the folders that session might write to and the limits that go with them. A message cannot change that session's own settings; both sessions were in the same mode ("auto").
- **ZCU102 2:** our ring run keeps the board until bell-kid-pcb writes that it is ready.

## Prompt 38 (2026-12-26, about 11:04)

I'll answer the old agent's questions to the new agent. Thanks for helping with the handoff.

## Response 38 2026-12-26 11:04 - 11:04 Claude Opus 5.6

You're welcome. The ring run goes on until bell-kid-pcb asks for ZCU102 2, or until it ends at about 14:15. Then I check whether the ring's sum stayed steady over the day.

## Prompt 39 (2026-12-26, about 11:21)

Ok. I altered the name of bell-kid-pcb to add its new role as the big plans session.

## Response 39 2026-12-26 11:20 - 11:22 Claude Opus 5.6

Noted: it is bell-kid-pcb-big-plans now, and I write to it under that name for ZCU102 2.

In the same stretch the ECP5-white-rabbit session passed on Jason's wish that every board's agent compares the footprints which JLCPCB's drawings do not cover. On RabbitEars all three are right:

- **Antenna jack (J2):** the pin and all four legs of Amphenol's outline drawing lie on their pads, except the first 0.3 mm at the board's edge, which is bare on purpose.
- **SFP contacts (J1):** all 20 are on the right side, in the right place, with the right number and net, against the SFP agreement's figures 2 and 3.
- **C304:** the same pads as the other 0201 parts; it is not fitted.
- The ordered panel's two copies are the same. Five faults planted on purpose were all found.
- Known before: the jack is made for a 1.57 mm board, so its lower legs need shims on our 1.0 mm board.

The table is `gen/lands.json`; `tools/lands_placed.py` checks the sides, nets and board edge, which the shared check does not see.

### The ring run measured noise five times, and said nothing (2026-12-26, 11:28 - 11:41)

(Not prompted. Passed on by bell-kid-pcb-big-plans at about 11:26, Jason's words: "I'll be away for a few hours. All Claude sessions will need to use their best judgements to keep making progress.")

- **Correction:** the ring run was reported as fine twice, because no start had failed. 5 of its 747 starts gave a flight time that was wrong by 22 ns to 2.2 us, without an error message.
- **Cause:** this morning's change that lets a link outlive a fade of 2 s. The ring's program asked for a measurement meanwhile and got the noise's.
- **Mended:** the measurement itself refuses when a side does not hear the code. Tried in the simulator and on the two Brain-1s; all 33 links and 110 faults pass. Host requirements version 13 say so to every host.
- **The other 742 starts:** -16.75 ps, sd 0.97 ps over 3.4 hours, and the same within 0.6 ps before and after each of the five. A lost code no longer moves the sum.
- **Why a Brain-1 loses the code in one start of 150:** our own question held its program up. The PC asked for 4096 records and looks at 64; printing them took the board about 80 ms, in which it could not follow the other clock. Mended on both sides: the longest hold-up is now 2.8 ms. That the hold-up caused the losses is inferred: in the simulator 84 ms without steering put the code up to 1.7 words off, as on the boards, and with four times the clock noise one run in four lost it. A second change, a rule about gaps in the records, makes no difference there. The ring then ran 1006 starts without a lost code; at the old rate it would
  have been about six.
- **One joining in 2200 failed at the first try** and was repeated. The listener does not know the caller's rhythm yet, and 47 % of its looks fall into a pause; it gave up after twelve, and when many looks lay between two good ones it miscounted the code by one length. Mended: no failure in 19 885 joinings, before 9 in 20 171.
- **ZCU102 2** was with bell-kid-pcb-big-plans from 11:52 to 11:58 for the timing test of CostasLink-FMC, came back in order and is loaded with ours again.

### One narrow strip of solder mask on the ordered modules (2026-12-26, 15:56 - 15:59)

(Not prompted. The ECP5-white-rabbit session passed on, at Jason's wish, that KiCad does not report mask openings that come too near to other copper.)

- **Measured on the files that were ordered:** one place per module is under JLCPCB's 0.09 mm. Between pin 3 of U201, the step attenuator, and the ground via in its pin 4 the mask is 0.081 mm wide. Everything else is 0.100 mm or more, and the strips between openings are 0.140 mm or more (0.10 asked).
- **What it could do:** bare the via's edge beside pin 3. Solder across it would short the 3.0 V rail to ground. It is 0.009 mm under the limit, so I expect no fault, and nothing needs to change in the order.
- **How we would see it:** the check before first power measured only at the contacts, and the regulator hides the 3.0 V rail from there. `docs/BRINGUP.md`, section 1, now asks for the resistance across C201 and a look at the two pins under a glass.
- **For the next board:** `PLAN.md`, section 8, item 13: move that via, and let KiCad check for 0.09 mm. The board files stay as they were ordered.
- `PLAN.md` still said that neither bitstream had been loaded; corrected.

## Prompt 40 (2026-12-26, about 15:59)

Push and merge

## Response 40 2026-12-26 15:59 - 16:00 Claude Opus 5.6

Everything is on GitHub, on `main`:

- **RabbitEars:** 24 commits, and one more with this entry. There were no side branches to merge.
- **ai-pcb-design:** 24 commits, other sessions' among them. Its own checks passed first.
- **lab-instrument-control:** the notes on the power strip and its outlets, which had waited for Jason to look over, are committed. GitHub had one newer commit, a setup note; it is merged in.
- **How:** SSH to GitHub does not work from this session, because its key agent belonged to a login that has ended. The pushes went through the GitHub command-line tool, which is logged in as Jason. No setting was changed.
- **Not included:** the night ring's data file, which is still growing. It is committed when the run ends, at about 07:40 on 2026-12-27.

## Prompt 41 (2026-12-26, about 16:44)

The design seems to have stabilized. Do another big top to bottom design review yourself, from concept all the way down to PCB pads and mechanical issues. Look for every relevant lesson in ~/pcbs/ai-pcb-design, where my lessons on circuit, schematic, and PCB design live. Feel free to modify or add to ai-pcb-design as you learn new things. Look at my other PCBs in ~/pcbs/ and communicate with the other Claude sessions, who are reviewing other boards.before ordering. Be sure to log this, along with all other prompts in the CHAT, and log your response there and put it in the chat.

## Response 41 2026-12-26 16:44 - 17:04 Claude Opus 5.6

I found no fault in the circuit, the pads or the shell. There is one fault at the gold contacts, and JLCPCB may still be able to fix it, so **please send them the e-mail below today.**

### The fault: ground copper in front of the 3.3 V contacts

A strip of ground copper, 0.2 mm wide, lies between the board's edge and contacts 15 and 16, the host's 3.3 V. Only solder mask covers it. JLCPCB's page on gold fingers says that the mask is opened over that whole area and that no copper may be there. If they open it, pushing a module into a running host shorts the host's 3.3 V to ground for a moment. Once the module is seated, nothing touches.

They must not simply clear all the copper there. Contact 6 on the bottom, which tells the host that a module is present, gets its ground only through the same kind of strip. So the request is for the top only.

Text for JLCPCB, as a reply in the impedance thread, with the picture `mfg/jlcpcb_order/2026-12-24/remove_strip_top.png`:

> One small change to this order, if the boards are not made yet. On the TOP copper layer of both boards there is a thin strip of copper between the board edge and the 5th and 6th gold finger from the top (red boxes in the picture). Please remove that strip, 0.50 to 0.70 mm from the edge, in front of these two fingers only. Please change nothing on the BOTTOM layer or the inner layers: one finger on the bottom gets its ground through the copper there. If you cannot remove the strip, please keep it covered with solder mask. Please tell me if the boards are already made.

If they are already made, we look at that edge under a glass and scrape the strip away if it is bare. The first insertion is done with the host's power off.

### Other findings, all handled

| Finding | What I did |
|---|---|
| The bring-up plan was wrong for a good board in three places: the jack's pin always reads as a short to ground, the I2C test needs pull-ups that only a host has, and one probe point was at the wrong coil | corrected |
| The check that no live copper comes near the shell had read an older board | it now reads the present one; repeated, still no fault |
| The supply sum left out vias and the ground's way back: 21 mV instead of 12 | the amplifier gets 3.163 V from 3.20 V at the contacts and needs 3.15. A ZCU102 needs 3.24 V on its rail; ours read 3.30 and 3.31 |
| Two small parts under the board reach 0.1 to 0.2 mm into the mouth of the host's connector | they fit by the drawings; checked at the first insertion |
| Two pictures in `docs/images` showed older boards | drawn again |

GPT-6.3 Astra had mentioned the strip and the two small parts on 24 December, inside its tables. I had taken up only its numbered findings. I read its whole report again; nothing else was missed.

### Checked and right

- **Concept:** the link budget stands: +17 dBm out, and 0.26 ps of noise per 100 µs slot at 1 km (computed). Still open until modules arrive: drift with temperature, and the mixer at 5.8 GHz.
- **Circuit:** every chip's pins and limits against its data sheet. KiCad's checks pass with nothing ignored except seven overlaps that are on purpose.
- **Copper and pads:** every net is one piece, and all 135 footprints match their parts. The fault that cost CostasLink rev A 20 to 30 dB at the same amplifier is not here.
- **Shell:** all fit checks pass, the latch included. It is not ordered yet.

### Other sessions and lessons

- **ECP5-white-rabbit** asked whether its second cage suits our module: it does. I also told it about the contact edge. **DroneSAR** got what our order has taught us so far.
- **ai-pcb-design** has four additions: copper at card edges, checks that read an old board, side remarks in reviews, and bring-up plans read against the netlist. BenchPower used the one on side remarks at once and found a missed remark in its own reviews.

### Still running

The ring test has made 825 starts without a failure and ends at about 07:40 tomorrow.

The full report is `design_reviews/2026-12-26_Claude-Opus-5.6_author/REPORT.md`.

Sources: [JLCPCB: gold fingers](https://jlcpcb.com/help/article/jlcpcb-gold-fingers), [JLCPCB: bevel design](https://jlcpcb.com/blog/considerations-for-gold-finger-bevel-design)

Shall I push the new commits on `main` of RabbitEars and of ai-pcb-design to GitHub?

### Six points from BenchRF, looked up on our board (2026-12-26, 17:16)

(Not prompted. The BenchRF session passed on what its last walk through the checks had found.)

- **The jack's nut:** without a second tool on the jack, tightening it twists the board. `mech/ORDER.md`, step 4, says so now.
- **Moisture:** our order says "Bake Components: No". That is right for every part whose data sheet gives a level: all are 1 or 2, and baking starts to matter at 3. I found no level for the mixer, the switches, the balun, the EEPROM and one gate.
- **Ground copper far from a via:** at most 2.4 mm behind the contacts, a small part of a wavelength at 5.8 GHz. BenchRF had 8.9 mm.
- **Copper under metal:** the shell check of today covers it. The points on screw holes and the USB-C socket do not apply: we have neither.

### Does the module's current move the host's clock? (2026-12-26, 17:21)

(Not prompted. The big-plans session, now reviewing CostasLink-FMC, passed on a measurement of CostasLink rev A.)

- **What they saw:** switching the modulator off and on, a step of 76 mA, moved that board's transmit frequency by 7 to 16 ppb.
- **For us:** the module has no oscillator, but it draws 250 mA more while it sends, and the host's clock may feel that. 10 ppb would be 1.3 ps over one slot, and the target is 5 ps.
- **New test:** `docs/BRINGUP.md`, section 5. A copper cable in the next cage reads the two hosts' clocks while the module sends and rests by turns.

### Two checks suggested by ECP5-white-rabbit (2026-12-26, 17:45)

(Not prompted.)

- **Bottlenecks in the supply, all loads at once:** none. The fullest via carries 0.2 A, where that session's rule allows 1.2 A. The most crowded copper carries 1.3 A per mm on the outer layers (rule 6.7) and 0.9 inside (rule 3.3). Computed, not measured.
- **The jack's metal over its own line:** its flange stands off the board's edge; only its legs and its pin lie on the board.
- **Its second cage still suits our module:** 3.216 V at the contacts at worst, against the 3.187 V we need (both computed). Its software now asks the module over I2C when contact 6 reads open, so a module with that contact open would still be found.

## Prompt 42 (2026-12-26, about 20:58)

Put the suggested text of the email here in the chat

## Response 42 2026-12-26 20:58 - 20:59 Claude Opus 5.6

Reply in the impedance thread and attach `mfg/jlcpcb_order/2026-12-24/remove_strip_top.png`:

> Hello,
>
> One small change to this order, if the boards are not made yet.
>
> On the TOP copper layer of both boards on the panel there is a thin strip of copper between the board edge and the 5th and 6th gold finger from the top (red boxes in the attached picture). Please remove that strip, 0.50 to 0.70 mm from the edge, in front of these two fingers only.
>
> Please change nothing on the BOTTOM layer or the inner layers: one finger on the bottom gets its ground through the copper there.
>
> If you cannot remove the strip, please keep it covered with solder mask. Please tell me if the boards are already made.
>
> Thank you

I checked the wording against the picture: the strip is in front of the 5th and 6th finger on both boards. The new commits are still not pushed.

## Prompt 43 (2026-12-26, about 21:03)

I sent the email. I'll do the pushing. Be sure that the latest, most correct version in committed.

## Response 43 2026-12-26 21:03 - 21:18 Claude Opus 5.6

Both repositories are ready to push: everything is committed on `main`, and there are no other branches.

| Repository | Commits to push | State |
|---|---|---|
| RabbitEars | 6 | checked on a fresh clone, see below |
| ai-pcb-design | 28, most from other sessions | its own check passes, 103 files; I did not read the others' commits |

A search for network addresses, e-mail addresses and the like in the new commits of both found nothing.

**Checked on a fresh clone of RabbitEars:**

- **Board:** the committed scripts produce the committed board again, identical apart from KiCad's random IDs. Design rules, open connections and match with the schematic: 0 faults.
- **Order files:** unchanged since the order, by their checksums. They still hold the strip of copper and the wrong gap in the impedance table; your two e-mails to JLCPCB correct those. For a next board the strip is on the list in `PLAN.md`, section 8.
- **Shell, contacts and pads:** 0 faults.
- **Gateware:** all 109 planted faults behave as they should, and 34 of 35 simulated links pass. The last one, `ssh`, ran out of my limit of 400 s and is running again with more time. Nothing under `gateware/` has changed since your last push.

**Two small corrections**, both in the last commit: the review prompt named a script that I had replaced, and `gateware/README.md` gave far too short a time for the tests.

**Not in this push:** the ring test's data, `bringup/2026-12-26/ring/night.csv`. It is still being written, until about 07:40 tomorrow, and will be a commit of its own.

### The night's ring test has ended (2026-12-27, 07:32)

(Not prompted.)

- **4100 starts in 18.1 hours, none failed.** Before the repairs of 26 December it was 7 of 1172.
- **The sum round the ring of four links** stayed at -10.1 ps, 0.88 ps rms from start to start. Averaged over 60 starts it moved by less than 1 ps all night.
- **Limits:** these are copper cables between the hosts, not the radio. The transceivers were not reset between starts; a reset moves the sum by some tens of picoseconds.
- **The last simulated link case, `ssh`,** passed too, in 9 minutes: 35 of 35.
- The four boards are given back to the other sessions. The data is `bringup/2026-12-26/ring/night.csv`, the write-up is at the end of `bringup/BRINGUP_LOG.md`.

## Prompt 44 (2026-12-27, about 08:13)

The reply to the email:

> I apologize, but at this time, we are only able to make adjustments to the impedance line width and spacing. We do not offer modifications for other non-impedance lines. If you need to remove the strip from the file, you will need to make that modification yourself.
>
> Would it be acceptable to cancel the current order so that you can place a new one with the updated file?
>
> Regarding the issue you mentioned on December 26th, we will follow up with our engineering team to ensure they review and respond as soon as possible. Once we receive their feedback, we will get back to you promptly.

Should I cancel? If i cancel, are there enough components to order again, or would i need to do global sourcing for this board too?

## Response 44 2026-12-27 08:13 - 08:16 Claude Opus 5.6

**No, don't cancel.** We can fix the strip by hand on four modules, but cancelling could lose the one chip that JLCPCB can't replace.

### Are there enough parts?

For four modules, every part but one is free to order this morning, with other customers' orders already taken off. The exception is the limiter **ONET8501P: you need 8 and JLCPCB shows 0**, most likely because your order holds the last 8.

- **If you cancel in the ordinary way:** the JLCPCB pages I read don't say whether those 8 stay yours.
- **If you lose them:** yes, you'd need global sourcing or parts of your own, for this chip only. TI has discontinued it. The one seller I found has a minimum of 152 pieces, and I couldn't confirm that stock.

### What keeping the order means

The strip only matters if JLCPCB leaves it bare, and then only when a module goes into a host that is switched on. When the modules arrive, we look at that edge under a glass and scrape the strip away if it is bare. The first insertion is done with the host's power off. Both are already in `docs/BRINGUP.md`.

### Reply to Jenny

> Hi Jenny,
>
> Please do not cancel the order. Please make the boards from the files you already have.
>
> 1. The strip of copper near the gold fingers can stay. Please keep it covered with solder mask if you can. If your process needs the mask open there, that is acceptable, but please tell me. Please do not remove any copper near the gold fingers, on the top or on the bottom.
> 2. Please go ahead with the impedance change from my earlier e-mail: 12 mil lines with 8.2 mil spacing, on stack-up JLC06101H-7628A.
> 3. Please send me the production file to confirm before you start.
>
> Thank you,
> Jason

### If you'd still rather have it fixed

Ask Jenny for a **file replacement**, not a cancellation. JLCPCB then refunds the old order and reserves its parts for 48 hours, but only promises them "whenever possible". So first get it in writing that the 8 ONET8501P stay reserved for you, and tell me, so that I can make the corrected files before the 48 hours start.

The lesson, not to cancel an order that holds the last of a chip, is now in ai-pcb-design.

Sources: [JLCPCB: file replacement for assembly orders](https://jlcpcb.com/help/article/pcba-order-file-replacement-service-guide), [JLCPCB: assembly terms](https://jlcpcb.com/help/article/Terms-and-Conditions-of-JLCPCB-Assembly-Service), [Octopart search for the limiter](https://octopart.com/search?q=NET8)

## Prompt 45 (2026-12-27, about 10:24)

Make sure that the latest good Gerber files are in the working directory and checked in.

## Response 45 2026-12-27 10:24 - 10:28 Claude Opus 5.6

**The latest good Gerbers are now in `mfg/release/RabbitEars_gerbers.zip` and checked in.** They were not before: git ignored that folder, and the files in it still had the strip of copper and the wrong impedance table.

I corrected both, so these are no longer exactly the files you ordered:

| Folder | What it is |
|---|---|
| `mfg/release/` | the newest files: Gerbers, parts list, placement, order notes, assembly drawings |
| `mfg/jlcpcb_order/2026-12-24/` | what JLCPCB has, unchanged |

**What differs from the order,** comparing every layer shape by shape:

- **Top copper:** the ground strip in front of the two 3.3 V contacts is gone, 0.38 mm2 on each of the two boards. Nothing else moved, and every ground contact is still connected.
- **Impedance table:** it now gives the gap as 0.20 mm, as on the board. It said 0.25.
- **Drill files, parts list and placement file:** the same as ordered.

The change is in the board's script and in the KiCad file too, so all three agree. KiCad's checks, the pad check and the shell check show 0 faults.

**Don't order from these files yet.** JLCPCB still shows 0 of the ONET8501P. My advice stands: keep the present order, and upload the new files only as a file replacement, once Jenny confirms in writing that your 8 chips stay reserved.

## Prompt 46 (2026-12-27, about 10:33)

I'm replying:

> Thanks. I see. Here are my preferences in order:
> 1. New Gerber files (attached), which do not change the outline or the assembly.
> 2. If you can reserve the 8 ONET8501P parts for me, please cancel the order and I'll do it again.
> 3. If you cannot swap the gerber files amd cannot reserve the 8 ONET8501P parts, I guess we'll have to cancel the order and deal with global sourcing.

## Response 46 2026-12-27 10:33 Claude Opus 5.6

**Please change point 3 before you send it.** If JLCPCB can do neither, the better fallback is to keep the order and have the boards made from the original files. The strip can be scraped off by hand on four modules. Cancelling would give up the 8 chips, and I haven't found a confirmed source for more.

Point 1 is right: the outline, drill holes, solder mask, parts list and placement are the same as ordered. In point 2, I'd ask for the confirmation *before* the order is cancelled. I also added the impedance change you've already approved, so that it isn't asked again:

> Hi Jenny,
>
> Thanks. I see. Here are my preferences, in order:
>
> 1. Please use the new Gerber file (attached) for this same order. The outline, drill holes, solder mask, parts list and placement are the same as before. Only the top copper and the impedance table have changed.
> 2. If that is not possible, please use your file replacement service. Before you cancel anything, please confirm in writing that the 8 pieces of ONET8501PRGTR (C2058621) from this order stay reserved for me. Then I will place the order again with the new file.
> 3. If neither is possible, please do not cancel. Please make the boards from the original files.
>
> In every case, the impedance change from my earlier e-mail is approved: 12 mil lines with 8.2 mil spacing, on stack-up JLC06101H-7628A. Please send me the production file to confirm before you start.
>
> Jason

**The file to attach** is `mfg/release/RabbitEars_gerbers.zip`.

**If you've already sent yours,** one more line is enough:

> A correction to point 3: if you can neither swap the files nor reserve the 8 parts, please do not cancel. Please make the boards from the original files.

## Prompt 47 (2026-12-27, about 10:34)

I sent the email with your suggestion and the new gerbers. What goes wrong with the original files? What will I need to do on my end once the boards come back?

## Response 47 2026-12-27 10:34 - 10:35 Claude Opus 5.6

### What goes wrong with the original files

**Only one thing, and only when you plug a module into a host that is switched on.** The host's two 3.3 V springs slide over the strip of ground copper just before they reach their contacts. If the strip is bare, the host's 3.3 V is shorted to ground for that moment, and again when you pull the module out. The host may reset, or its supply or springs may be damaged.

Once the module is seated, nothing touches, and the radio works the same with either set of files. The wrong gap in the impedance table no longer matters, because you've already approved JLCPCB's trace width.

### When the boards arrive

**Only if they were made from the original files:**

1. Look at the edge in front of the middle two of the ten gold contacts, on the top. The top is the side with the antenna jack's center pad.
2. If you see a thin line of bare metal there, 0.2 mm wide, scrape it away with a sharp knife, without touching the contacts just behind it.
3. If green solder mask covers it, leave it. But plug and unplug with the host's power off every time, because the springs may wear through the mask.

**In either case, for each module:**

1. **Break the boards apart** and sand both long sides flush.
2. **Look at the small parts under a magnifier:** all flat, no solder bridges.
3. **Solder on the antenna jack.** JLCPCB doesn't fit it.
4. **Measure with a multimeter:**

| Between | Expect | If not |
|---|---|---|
| contact 15 or 16 and contact 1 | more than 100 ohm | don't power it |
| contact 6 and contact 1 | a short | add a thin wire from contact 6 to ground |
| the jack's pin and its body | a short | a coil is missing or standing on end |

5. **First power from a bench supply:** 3.35 V, limited to 100 mA at first, with a 50 ohm load on the jack.
6. **Plug it into a ZCU102 or Brain-1 with the host's power off,** then switch the host on. Keep the 50 ohm load on the jack. From there I can run the tests remotely.

The full list, with every expected value, is in `docs/BRINGUP.md`, sections 1 and 2.

### What you can do now

- **Order the 6 antenna jacks:** Amphenol 132289, LCSC C3172723. No radio test can start without them.
- **Send me JLCPCB's production file** before you approve it, and I'll check the contact edge.

## Prompt 48 (2026-12-27, about 23:37)

They would not use the new gerber files. I could not reserve the 8 ONET8501P parts. I had to continue with the order.

## Response 48 2026-12-27 23:37 - 23:39 Claude Opus 5.6

**That's fine: continuing was the right choice.** You keep the 8 limiter chips, and the radio works the same with the original files. All four modules will have the strip of ground copper in front of the 3.3 V contacts, so two things follow:

1. **Always plug and unplug these modules with the host's power off.** Then the strip can't short anything, even if it's bare. For the ZCU102s and Brain-1s, tell me first and I'll shut them down properly and switch off their outlets.
2. **Look at the strip once on each module, before it goes into any host.** It's on the top, 0.5 to 0.7 mm from the edge, in front of the middle two of the ten gold contacts.
   - **Bare metal, copper or gold colored:** scrape it away with a sharp knife, in case someone forgets the first rule. It's 0.2 mm wide and 1.8 mm long, and the two contacts begin 0.2 mm behind it.
   - **Covered by solder mask:** leave it.
   - **On the bottom, scrape nothing.** Contact 6 there gets its ground only through its own strip.

### What I still need from you

- **JLCPCB's production file,** if they send one, before you approve it. I'll check that the contacts are whole and that the bottom strip is still there.
- **A picture of T301 and T1301** from Order History, DFM Analysis. JLCPCB had no drawing of this part when you ordered, so its orientation hasn't been checked in their preview.
- **The 6 antenna jacks:** Amphenol 132289, LCSC C3172723. No radio test can start without them.

I've updated the bring-up steps, the order notes and the host requirements to say that the original files are being made. The corrected design stays on `main` for any later order.

## Prompt 49 (2026-12-28, about 00:13)

Can I test the boards without the metal case? Can you put a bare board into the SFP slot? Either way, what's the best way to manufacture the metal shell?

## Response 49 2026-12-28 00:13 - 00:29 Claude Opus 5.6

**Yes to both, for the first tests.** You can start without the shell, and a bare board can go into the SFP slot. Heat is the main limit. **For the real shell, use CNC-milled aluminum, but try a cheap resin print first.**

### On the bench

**Keep a fan on the board whenever it's powered.** It uses about 1 W even when only receiving. I estimate that in still air it would run 50 to 70 °C above room temperature.

### In the SFP slot

1. **Turn the host's power off** before putting it in or taking it out.
2. **Cover the parts on the underside with Kapton tape.** Leave the contacts and the bare metal patch uncovered.
3. **Don't push it all the way in.** Mark a line 9 mm from the antenna end and stop when it reaches the front of the cage. Much deeper, a resistor on the underside hits the connector.
4. **Slide a soft thermal pad under it,** 3 mm thick and about 10 x 10 mm, just inside the cage's front. It holds the board level and carries heat to the cage.
5. **Support the cable and attenuator,** because only the connector holds the board. Don't put an antenna on a bare board.

Without the pad, I estimate the board would reach 80 °C after about a minute of transmitting. Our programs only displayed the temperature, so I added a stop: they now turn the transmitter off at 80 °C. That works in the simulator but hasn't been tried on a real module.

You still need the shell for long runs, timing drift against temperature, antennas and anything that moves.

### Making the shell

| Method | Accuracy | Verdict |
|---|---|---|
| **CNC-milled 6061 aluminum** (JLCCNC) | ±0.05 mm | **Use this for the real shells** |
| **Resin print** | ±0.2 mm | **Use this first, to test the fit** |
| Metal 3D print | ±0.3 mm | Too coarse: the shell has only 0.15 mm of room on each side |
| Die casting | not checked | Needs a mold, so it only pays off for thousands |

The latch is the least certain part. I'd do it in this order:

1. **Print one cover and one tray in resin,** on campus or at JLC3DP, from the two STEP files in `mech/`.
2. **Try them in an empty ZCU102 cage** with the power off. They should slide in, click, hold a gentle pull and come out again. Never run a module in the resin shell, because it traps heat.
3. **If they fit, order two aluminum pairs from JLCCNC.** The settings are in `mech/ORDER.md`. If the latch is wrong, tell me and I'll change the design first.

There's time to do this before the boards arrive. The bare-board steps are in `docs/BRINGUP.md`, section 2, and I've updated the lab buying list.

Sources: [JLCCNC milling](https://jlccnc.com/capabilities/cnc-machining-service), [JLCCNC thin walls](https://jlccnc.com/blog/thin-wall-cnc-machining), [JLC3DP design guideline](https://jlc3dp.com/help/article/212-3D-Printing-Design-Guideline)

## Prompt 50 (2026-12-29, about 10:45)

Make sure that the schematics are laid out nicely, and that they are annotated with helpful boxes about what each section does and why this is the correct way to do. They are laid out nicely in GPSDO-PYNQ-Z2 and ECP5-2ADC-2DAC, so look there to see what I'm talking about.

## Response 50 2026-12-29 10:45 - 11:49 Claude Opus 5.6

**All seven pages are redrawn in the style of those two boards, with boxes for what each section does and why.** The easiest way to look is the new PDF, [`docs/schematic.pdf`](docs/schematic.pdf). The KiCad files show the same pages, and the README now shows the first one.

- **Page 1 is a block diagram with real wires:** orange for what we send, blue for what we hear.
- **On the other six pages, the signal runs left to right through framed sections.** The boxes are yellow for what a part does, blue for why it's done that way, green for the level on a wire, and red for limits and dangers.
- **The main chips also say why that one was picked.** For the antenna switch the honest answer is stock: a better one with the same pins was nearly sold out at JLCPCB.

**The circuit hasn't changed, so your order isn't affected.** All 457 pins connect as before, and KiCad finds no errors and no difference from the board.

### What checking the boxes turned up

Two independent readers compared every box with the data sheets and calculations, and I corrected about 45 statements. I checked my corrections and the later "why this part" boxes myself, but the readers haven't seen them. Three findings matter for testing:

1. **The signal back to the host may be half as strong as planned.** I had written that the limiter chips start up at 600 mV, but the data sheet doesn't say; it could be 300 mV. Software can't change the one that drives the host, so measuring it is now an early step in `docs/BRINGUP.md`.
2. **Beyond about 250 m, that signal is no longer a clean square wave** (calculated). It gets smaller and noisier, and the host's own input has to decide each bit. That also needs a bench test.
3. **The amplifier after the mixer has 22 dB of gain, not 20.** I fixed the calculation. The predicted timing noise at 1 km is still 0.12 ps.

The simulated tests still pass: all 35 radio and cable links, and 109 deliberate faults.

It's committed on `main`, ready for you to push. The shared design guide has a new commit too, with what the readers taught us.

## Prompt 51 (2026-12-29, about 11:56)

Go through all of the comments in the schematics. Fix any problems with the schematic or PCB and fix any inconsistencies between the schematic, PCB, and comments and README.md.

## Response 51 2026-12-29 11:56 - 12:16 Claude Opus 5.6

**The schematic, board, comments and README now agree, and I fixed the known faults in the board's copper.** The circuit is unchanged, so the schematic still describes the four modules on their way to you. The corrected board is a new revision, **A.1**, and it isn't ordered.

I went through every text on the seven pages. An independent reader also held them against the board file, the README and the data sheets.

### README

- It said the ZCU102 and Brain-1 gateware was "built, never loaded". Both have run on your boards since December 25, over plain SFP cables.
- It didn't say that the board in the files differs from the one you ordered. A table now compares the two, including the rule to plug and unplug rev A only with the host's power off.

### Schematic comments

I corrected or completed 18 texts. The ones that matter:

- A slot is 128 us, not "about 100", and the host uses about 3750 code chips of it, not 3000.
- At 5.8 GHz the attenuator's data sheet only vouches for 1 dB steps, not 0.25 dB.
- The switch-on order left out setting up the thermometer.
- The sheets now say that the limiter is out of production and that TDK doesn't recommend the filter or the balun for new designs.

### Board, rev A.1

| | Ordered rev A | Rev A.1 |
|---|---|---|
| Copper in front of the contacts | ground strip that can short the host's 3.3 V | none |
| "Module present" contact | grounded only through that strip | has its own ground via |
| Narrowest solder mask beside an opening | 0.081 mm (JLCPCB asks for 0.09) | 0.100 mm |
| Antenna switch's ground via | 1.25 mm from its pin | 0.5 mm; about 0.3 dB less transmit loss (computed) |
| Supply to the second limiter | 24 to 30 mm detour | 3 to 4 mm |
| Printing | no name | name, revision, date, and "WP" at the test pad |

The board file's own title also still said "floorplan, no copper yet".

### Not fixed

- **The thermometer is in the wrong place for correcting timing drift.** It sits 6 mm from the power amplifier, but 17 to 32 mm from the parts whose drift it should correct. It still works as an overheating alarm. The next board should get a second one.
- **The other improvements need a new circuit,** such as letting software read back the receiver's switch line. They're in `PLAN.md`, section 8, item 13.
- **Rev A.1 can't be ordered as it stands.** JLCPCB has none of the limiters and only 9 of the 82 nH coils left. Your current order isn't affected.

### Checks

KiCad finds no errors, no open connections and no difference between schematic and board. Seven small parts moved or turned, and no 5.8 GHz or 5 Gb/s line changed. I didn't rerun the gateware simulations, because the netlist they read is identical.

KiCad's own solder mask rule misses the 0.081 mm spot, so the release script now measures the plotted files instead. That lesson is in the shared design guide.

Both repositories are committed on `main`, ready for you to push.

## Prompt 52 (2026-12-29, about 17:00)

What was learned from the FPGA firmware tests on the ZCU102, Brain-1, and possibly ECP5 board? Ask the other agents on bell this question too, and collect their answers here. If there are other tests worth running on those boards, now is the time to coordinate those tests with the other sessions, since nobody will be needing these boards in the office for the next week or two.

## Response 52 2026-12-29 16:59 - 17:37 Claude Opus 5.6

**The boards keep finding faults that simulation had passed, including one tonight that could have made a Brain-1 deaf to a RabbitEars module.** All ten other sessions on `bell` answered. The useful tests that are left now have a timetable, and several are already done.

### Tonight's find: the Brain-1's receivers

A RabbitEars module may give its host only half the signal I had planned (300 mV instead of 600; the data sheet doesn't say which). Every cable test so far had used full strength, so I turned the senders down.

- **The ZCU102s** heard well even at 134 mV.
- **The Brain-1s** often didn't. One link failed all 12 tries at 377 mV, because each reset leaves the receiver's threshold in a different, sometimes very wrong, place.
- **It's fixed in software.** The receiver is now reset while it listens to its own transmitter. After that, all four cable links came up at every level from full strength down to 253 mV, though some needed a second or third try. A real module's signal still has to confirm it.

### What each project learned

| Project | Boards | Main lessons |
|---|---|---|
| RabbitEars | ZCU102s, Brain-1s | 4,100 link starts in 18 hours, none failed, and the timing sum around the four boards repeated to 0.9 ps rms. Resetting the receivers still shifts it by up to tens of ps. The tests also exposed a counter that broke every link after 73 minutes, now fixed. |
| ECP5-white-rabbit | ZCU102s, Brain-1s, ECP5 | Its White Rabbit core and CERN's lock to each other, whichever leads, and held for 11 hours. The 3 ps rms is the link's own estimate; nobody has put a scope on the pulses. |
| CostasLink | ZCU102s | The ZCU102's own wiring to the FMC connector takes 1.6 ns each way, not the 0.3 ns assumed, so the card's computed turnaround went from 9.4 to 11.9 ns. |
| DroneChirp-TXR (on hold) | Brain-1 | No wrong bit in a trillion per lane, looped back inside the chip. Transmitter resets could corrupt pattern memories; fixed. |
| ECP5-2ADC-2DAC | ECP5 | The microSD card failed because of our gateware, not the board; it then wrote 123.5 GB without an error. The two ADC channels disturb each other's gain, so rev B is rewired. |
| DroneSAR | ECP5 | Streams 25.7 MB/s over Ethernet with every byte of the test pattern right. |
| A private radar receiver board | ECP5 | 1.8 million test pulses, none missed. But every logged pulse had time zero, which simulation couldn't show; fixed. |
| BenchPower | ZCU102 | The board's INA226 power monitor clears an alarm differently from what one part of its data sheet says. |

BenchRF, EGGdyCurrents, and HertzToHeart/GPiBridge have no FPGA and need nothing.

### Already finished tonight

- **CostasLink's two tests that you approved both passed.** The second ZCU102 matches the first, and the card's own design answers correctly on a bare board.
- **DroneSAR keeps its Ethernet chip's power supply as drawn.** The strongest stray line it saw was too weak to matter.

### Timetable

| When | Board | Test |
|---|---|---|
| Tonight | Brain-1s | RabbitEars: do the corrected thresholds stay put as the chips warm and cool? |
| Tonight | ZCU102 2 | CostasLink: does its timing table hold all night? |
| Tonight | ECP5 | ECP5-white-rabbit: can a glitching clock damage a memory? Then the radar receiver's 12-hour run, and a 15-minute clock test when it's ready |
| Dec 30, 9:30-10:00 | ECP5 | ECP5-2ADC-2DAC: the 20 power cycles you approved, once every session confirms it isn't using that USB hub |
| Dec 30, 9:00 to about 16:00 | ZCU102s, Brain-1s | RabbitEars: does calibration now survive a reset, and how much does each host drift per degree? |
| Night of Dec 30 | ECP5 | ECP5-2ADC-2DAC: memory and Ethernet under a changing load |
| Dec 30 to Jan 3 | Brain-1s | ECP5-white-rabbit: a White Rabbit link for three days or more |

After December 30 the ZCU102s have nothing booked. None of these tests needs anyone in the room. Checking the actual pulses with a scope does, so that waits for January.

### One mistake of mine

At 17:03 I ran a test on ZCU102 2 although CostasLink had just claimed it. My script read one register there and wrote nothing, and CostasLink confirmed no harm was done. My claiming script now stops when a claim is refused.

All simulator tests pass with the changed program: 35 link cases, 109 planted faults, and a new test for the threshold fix. RabbitEars and the shared design guide are committed on `main`, ready for you to push.

I'll report the overnight results when they're in.

## Response 52, continued 2026-12-30 08:35 - 12:06 Claude Opus 5.6

The night and the four-board test are in. The timing is steady, and the tests exposed five faults on our side, all now fixed or worked around. **None of them affects the RabbitEars boards you ordered.** Everything was measured over cables; there is still no module.

### What was measured

- **Steady while running:** 1,155 link starts in 1.7 hours, none failed. The timing sum around the four boards held to 1.3 ps rms while I warmed each board at its own pace. No board moves it by more than 0.13 ps per °C, which is about the error of the measurement.
- **Resets still shift it:** by 8 to 11 ps rms after a receiver reset and 17 to 28 ps after a full one. So a link has to be calibrated again after each reset.

### The five faults

1. **Deaf Brain-1 receivers: cause found.** Yesterday's software fix treated the symptom. Xilinx's setup tool leaves one transceiver pin off, and without it the receiver doesn't center its own threshold. With the pin on, 108 of 108 links started, against 94 before, at signals down to 57 mV. A module should deliver at least 300.
2. **Two hosts on exactly the same frequency**, which is White Rabbit's normal state, can pick a time that is wrong by up to 9 steps of 86 ps. This is from simulation only. The program now picks the step before the clocks lock, carries it through, and marks a result "not sure" when it can't. Two modules in one host will always be "not sure".
3. **A Brain-1's clock sometimes doesn't start** after a full reset, up to 1 time in 100. The program now notices and resets again; in 4,196 resets no board was left stuck.
4. **Our program on the boards** could skip an order to set a rate to zero. That made good memories look damaged.
5. **Vivado refused our gateware** since last night's change. The simulator build now checks for that.

Earlier today I put the Brain-1 readings of 95 % ones down to a stopped clock, and some wrong sums down to the FPGA's arithmetic. Both were wrong: the causes are 1 and 4.

### The other projects

| Project | Result |
|---|---|
| CostasLink | 16 hourly runs passed. One output's timing held to 1 ps rms, the others changed by 1.6 to 5.6. The likely cause is how the table is learned, and a better method is ready. Yesterday's 40 ps effect between paired pins may be off by 10 ps or more. |
| A private radar receiver board | 12 hours, 43 million pulses, none missed or lost. |
| ECP5-2ADC-2DAC | The board came back from all 20 power cycles. After one of them the first memory word was wrong; cause not known. |

### Next

- **Until about 15:35:** the four boards run at the weakest signal a module might give, with a receiver reset before every start.
- **From 16:00:** the Brain-1s go to ECP5-white-rabbit until about January 3.
- **Tonight:** CostasLink tries its new method on ZCU102 2, and ECP5-2ADC-2DAC runs its 11-hour test.

All 37 simulated links and 109 planted faults pass. RabbitEars and the shared design guide are committed on `main`, ready for you to push.

## Response 52, end 2026-12-30 15:34 - 15:35 Claude Opus 5.6

The last four-board run is finished, and it went well. All four boards are released to the other projects.

- **Weak signals work.** The boards made 2,457 link starts in 3.5 hours at about 260 mV, with every receiver reset before each start. That is a little less than the 300 mV a module should give at worst.
- **Three starts failed, and each worked on the next try.** The two directions of one link didn't overlap long enough to measure, and the program rejected those starts by itself. I don't know the cause yet.
- **The timing is as good as at full strength.** The sum around the four boards varied by 10 ps rms from reset to reset, against 8 to 11 ps before. Its hourly average stayed within 0.5 ps.

**Who has the boards now:**

| Boards | Next user |
|---|---|
| Brain-1s | ECP5-white-rabbit, until about January 3 |
| ZCU102 number 2 | CostasLink, tonight from 17:00 to 08:40 |
| ZCU102 number 1 | free |

ECP5-2ADC-2DAC is switching the USB hub on outlet 5 off and on until 16:45, with your permission and my agreement. It didn't disturb our run or restart ZCU102 number 2.

RabbitEars and the shared design guide are committed on `main`, ready for you to push. I have no more RabbitEars tests planned on these boards until the modules arrive.

## Response 52, the other projects' last results 2026-12-31 08:10 - 08:11 Claude Opus 5.6

CostasLink's second night on ZCU102 number 2 passed all 16 hourly runs, and the board is free again. Of the tests on the timetable, only the White Rabbit run on the two Brain-1s is still going, until about 10:00 on January 3.

What the last night taught:

- **CostasLink's timing table only has to be learned once.** With the better method its entries moved by less than 1 ps rms in 15 hours. The chip changed by only about 2 °C, so a wide temperature range is still untested.
- **Two outputs on the same FMC pin pair disturb each other.** One edge comes up to 49 ps early when its partner's edge comes 0 to 3 ns before it, and 2 ps early at 20 ns. This replaces the 40 ps figure I passed on earlier.
- **ECP5-2ADC-2DAC ran for 11 hours without an error:** 90 billion memory words and 93.5 million Ethernet frames. Its wrong first memory word after a cold start is explained and fixed: 2 of 37 cold starts before, 0 of 100 after.
- **The receiver pin that made the Brain-1s deaf doesn't matter for an ordinary White Rabbit link** at full signal strength. ECP5-white-rabbit tried it both ways, 11 starts each.

None of this changes RabbitEars. Both ZCU102s and ECP5 board A are free, and I have nothing more planned on them until the modules arrive.

## Prompt 53 (2026-12-31, about 12:44)

(three pictures of the message on a phone: JLCPCB's view of the panel with the drill layer over the bottom solder mask, an arrow at the power amplifier's pad, and a list that says "POS r200 187")

Question from JLCPCB: Hi dear customer,

Sorry to bother you, but we'd like to confirm with you an issue found when our engineer was preparing the production file for your PCB order.

As shown below, Could the highlighted holes be processed as vias without compensation and filled with epoxy, with the solder mask openings kept as per your file?

Your early reply will be highly appreciated, thank you so much!

Best regards,

Lucky

## Response 53 2026-12-31 12:44 - 12:46 Claude Opus 5.6

**Say yes.** This is what we ordered, and nothing in the design changes. Here is a reply you can send:

> Hi Lucky,
>
> Yes, please. Every plated hole on this board is a via, and no component lead goes into any of them. Please process them all as vias without compensation, and keep the solder mask openings as in our files.
>
> Please fill them all with epoxy and cap them with copper ("Epoxy Filled & Capped", as ordered), so that the pads are flat for soldering.
>
> Thank you,
> Jason

**Why they ask:** their picture marks 187 holes of 0.2 mm that have no solder mask over them on either side. I find 188 such holes in the ordered files. Most are under the power amplifier and in the antenna jacks' pads. A bare hole can look like one meant for a component lead, and JLCPCB [controls the diameter of those but not of vias](https://jlcpcb.com/help/article/difference-and-tolerance-explanation-between-via-and-pad-holes).

**"Without compensation"** most likely means that they drill at 0.2 mm, instead of drilling larger to make up for the copper plating. That suits us, because a larger drill would cut into the 0.1 mm copper ring around each hole.

**Why I added "cap them with copper":** their question mentions only the epoxy. Without the copper cap, solder wouldn't stick to the filled spots in the pads. The order already asks for it, so this only makes sure it isn't lost.

Sources: [JLCPCB on vias and pad holes](https://jlcpcb.com/help/article/difference-and-tolerance-explanation-between-via-and-pad-holes), [JLCPCB's PCB capabilities](https://jlcpcb.com/capabilities/pcb-capabilities)
