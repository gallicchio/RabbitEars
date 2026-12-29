# RabbitEars rev A: what it is and how it works

An open 5.8 GHz radio in an SFP module. Two of them, each in a host that runs our gateware, keep
the hosts' clocks together to a few picoseconds by two-way time transfer, with one drone FPV
antenna each.

**Status (2026-12-24): the schematic is drawn (135 parts, 95 nets) and the board is placed and routed: KiCad's rule check
finds no violation, no open connection and no difference from the schematic. The 5.8 GHz copper is solved as laid, a milled
shell is designed, and two outside reviewers have gone through all of it ([`design_reviews/`](design_reviews/README.md)). The boards
are ordered (2026-12-24, [`mfg/jlcpcb_order/`](mfg/jlcpcb_order/README.md): four modules and six bare boards); the shells are an order of their own. No module is built or measured; the hosts' links have run over
plain cables since 2026-12-25. The board file is rev A.1 since 2026-12-29: the same circuit, corrected copper, section 8, item 13.** Marks: [ds] a data
sheet, [INF] the SFP agreement INF-8074i, [sim] a script in `sim/`, [est] an estimate.

## 1. Decisions

| # | Question | Decision | Who |
|---|---|---|---|
| 1 | Where the intelligence sits | Radio head only (option B). The host's transceiver is the modem. A whole node in the module (option A) is a later board, for everyone's unmodified switches | Jason, Prompt 2 |
| 2 | Size | Its own cage only; the neighbouring cages stay usable | Jason, Prompt 2 |
| 3 | Antennas | One SMA jack. Jason has many SMA FPV antennas, right- and left-hand; both ends need the same hand | Jason, Prompt 2 |
| 4 | Power | +20 dBm at most, settable 30 dB down; an experimental licence may come later | Jason, Prompt 2 |
| 5 | Targets | 1 km omni to omni, 10 km with a dish; 30 m/s, 3 g; 5 ps rms, 20 ps over a flight (section 8, item 1: noise allows it, drift may not) | Jason, Prompt 2 |
| 6 | Data | Timing first, with a slow management channel. Ethernet frames "would be nice, to ssh into the drone and pull down live data": section 6 | Jason, Prompt 2 |
| 7 | First measurement | None for some weeks, so the module has a limiting amplifier at its input | Jason, Prompt 2 |
| 8 | Cost, count | Under $100 assembled; five | Jason, Prompt 2 |
| 9 | Name | RabbitEars (not yet checked against trademarks) | Jason, Prompt 2 |
| 10 | Shell | Two milled aluminium parts, light and easy to order (`mech/`) | Jason, Prompt 3 |
| 11 | First order | Four modules, two pairs; the jack with shims, soldered by hand; the arming timer waits for the next board, a host rule until then | Claude's picks, accepted in Prompt 3 |

## 2. Frequencies

| What | Value | Why |
|---|---|---|
| Host line rate | 5.0 Gb/s | The pattern's nearest copy is 1.6 GHz from the carrier, where the filters are strong. At 4.0 Gb/s it is 425 MHz away; at 3.75 it is inside the filters' passband [sim] |
| Carrier | 5812.5 MHz | inside 5725 to 5850, and with the oscillator below it both 5.0 and 2.5 Gb/s hosts can make it. Until 2026-12-24 it was 5787.5 |
| Local oscillator | 5625 MHz, below the carrier | 9/4 of 2.5 Gb/s, so its pattern has no line near it that would beat into the IF. At 5.0 Gb/s its copy is at 4375 MHz, 27 dB down in each filter [ds, typical; 20 at least] |
| Intermediate frequency | 187.5 MHz | the filter loses 0.5 dB more than at 212.5, its middle [sim]. 1 ps on its edge is 0.032 ps of carrier time, so the return path hardly matters |
| Chips | 31.25 Mchip/s, MSK | A constant envelope, so the amplifier may saturate. Worst out-of-band line against the FCC's -20 dB, with patterns searched bit by bit (`gateware/sw/patterns.py`) and ideal edges: -31.0 dB at 5.0 Gb/s, -24.4 at 2.5 [sim]. High bits 2 ps longer than low ones make it -17.7 and -18.6 |

## 3. The chain

```
host TD ─ limiter ─ filter ─ amp ─ filter ─ amp ─┬─ 75 ohm tap ─ attenuator ─ PA ──────┐
        (edges                                   │                                 T/R switch ─ filter ─ SMA
         remade)                                 └─ LO of the mixer                     │
host RD ─ limiter ─ pad ─ IF amp ─ IF filter ─ mixer ─ amp ─ filter ─ amp ─ switch ─────┘
```

The circuit itself is `gen/circuit.py`: every part, pin and net, with the reasons beside them.
`python3 gen/circuit.py` checks supplies, logic levels, back-powering and the transmit interlock in
five states of the board, and writes the netlist and `mfg/bom.csv`. The same circuit is drawn as six
KiCad sheets and a root (`hardware/`, by `gen/draw.py`; to look at: [`docs/schematic.pdf`](docs/schematic.pdf)), with a box for what each section does and why it is done that way;
KiCad's own netlist of the drawing equals the model.

One chain makes both the transmit signal and the local oscillator, because the host plays one at a
time. Levels from `sim/chain_budget.py`:

| Quantity | Value |
|---|---|
| Out of the first limiter, near 5.8 GHz | -20 dBm at its greatest swing, 900 mV [arithmetic]. Its sheet does not say at which it wakes, so software sets it |
| At the antenna jack | +17.2 dBm |
| LO at the mixer | -1.7 dBm (it wants -6 to +6 [ds, to 5 GHz]) |
| Receiver noise figure | 5.0 dB; 8.0 with the noise at the image frequency, 5437.5 MHz, which the filters pass |
| Signal to noise density at 1 km, two 2 dBi antennas | 79 dB-Hz: 0.12 ps in a 1 kHz loop, with half the time spent receiving |
| At 10 km, a dish adding 20 dB | the same |
| Supply | 550 mA transmitting, 298 receiving, 1.4 W average [est] |

## 4. The parts

Stock is JLCPCB's on 2026-12-23 and 24.

| Block | Part | Stock | What decides it |
|---|---|---|---|
| Limiters, 2 | ONET8501P | **8** | 11 GHz, 25 ps edges, 300, 600 or 900 mV out [ds]. Too few for five boards: buy elsewhere, or find a second source |
| Filters, 3 | TDK DEA165538BT-2236B1-H | 3051 | 1.2 dB; 27 dB at 4.4 to 4.6 GHz [ds]. TDK marks it not for new designs |
| Antenna filter | TDK DEA165538BT-2263A1-H | 2638 | 0.63 dB, takes 31 dBm [ds] |
| Amplifiers, 4 | SKY65404-31 | 1327 | 13 dB, 1.0 dB noise, 3 V [ds]. CostasLink lost 15 dB at 5.8 GHz to where its 0.5 pF input capacitor was laid; here it is 0.3 pF, by a model of the real copper (`sim/field/`) |
| Attenuator | PE43711 | 1038 | 31.75 dB; starts at full attenuation in serial and latched modes [ds] |
| Power amplifier | TQP5525 | 99 | 30.5 dB and +22 dBm linear at 3.3 V; on in 0.4 µs [ds] |
| Switches, 2 | BGS12SN6 | 31498 | 0.53 to 0.65 dB; 18 to 21 dB of isolation, typical; 0.4 µs; 30 dBm continuous [ds]. The first choice, BGS12WN6 (same pins and pads, 8 dB more isolation), went from 26 in stock to 1 in a day |
| Mixer | LTC5510 | 33 | 3.3 V, 0 dBm LO, on in 0.6 µs [ds]. Its sheet's page 26 shows it working to 6 GHz, with about 0.7 dB of gain near 5.8 GHz at 5 V |
| Mixer's balun | TDK HHM1752A2 | 3935 | 1.6 x 0.8 mm, 50 to 200 ohm [ds]. The copper as laid brings it to the mixer by itself: 0.2 dB lost, 5.5 with the 0.8 nH and 0.3 pF that fit on paper [sim, `sim/field/`]. TDK marks it not for new designs |
| IF amplifier | TRF37D73 | 1119 | 22 dB at 400 MHz and 3.3 V [ds] |
| Supplies | TPS22965, TPS7A2030 | 6218, 29377 | A slow-start switch, so that plugging in draws about 8 mA of charging current [arithmetic]; and a quiet 3.0 V for the timing chain, so that the amplifier's 0.4 A steps stay out of it |
| Control | ADS7128, an identity EEPROM, a temperature sensor | 2414 | the pins start as inputs [ds, ADS7128], so nothing is on until it is told |

## 5. Rules the circuit must keep

- **It transmits only if software armed it over I2C AND the host holds TX_DISABLE low.** Both rest
  at off with resistors, so an unknown host and an unplugged pin mean silence. A host that resets while
  it holds the module armed does NOT silence it by itself: ARM_N is a bit in U503 and stays until it is written or the 3.3 V
  goes. Its TX_DISABLE does, if it rests high; the host rule H9 asks for both.
- **Transmitting turns off the receive amplifiers, the mixer and the IF amplifier,** and the second
  switch opens. The first receive amplifier may see +10 dBm when off [ds]; two switches leave it
  33 dB or more below the amplifier's output, -6 dBm at +27 [ds, least].
- **The contacts are staggered,** ground first, then power, then signals [INF figure 2].
- **No via stands in a contact** (`gen/copper.py`, `contacts()`): the host's springs slide over them. JLCPCB plates them with ENIG, not with the hard gold that the
  agreement calls typical, so they are for tens of insertions, not hundreds [est].
- **The board is 1.0 mm thick, and 9.2 mm wide at the contacts** [INF table 1: 9.2 ± 0.1].

## 6. Ethernet over the link

At 1 km the link has 79 dB-Hz. With 10 dB of energy a bit that is about 10 Mb/s of capacity in
theory [arithmetic]. At 31.25 Mchip/s, dropping the spreading in the data part of a slot, a few
Mb/s each way at 1 km is reasonable [est]: enough for ssh and live telemetry, not video. It is all
gateware, so the module does not change. The frame gets a timing part and a data part from the
start.

## 7. The floorplan

![Every part in its place on the SFP outline](docs/images/floorplan.png)

`gen/place.py` holds the places, `gen/board.py` makes `hardware/RabbitEars.kicad_pcb` and measures it.

- **The board is 53.3 mm long and 11.4 wide:** 44.3 in the cage and 9.0 outside, then the SMA jack. The shell is 15.3 mm wide
  outside the cage, where an SFP module may have 15.7 [INF table 1], so the cages beside stay free.
- **It is ordered as a panel of two** (`gen/panel.py`), 70.4 x 70 mm: JLCPCB's assembly on both sides takes nothing smaller than 70 x 70, and bevels gold
  contacts only on a piece of 50 mm or more. Both boards' contacts stand on the panel's open edge. Two assembled panels are the four modules of the first
  order. `python3 mfg/make_release.py` makes the whole order and stops if JLCPCB's drawing of a chip, laid down by the upload file, misses our pads.
- **Parts fill 43 % of the top and 36 % of the underside.**
- **The 5.8 GHz connections are about 1 mm each,** but for three: the LO's 6.7 mm, the antenna's
  5.2 and switch to switch 5.0 [straight lines].
- **Each amplifier's input capacitor stands 0.4 mm from its pin** (4 mm on the CostasLink board that
  lost 15 dB).
- **Nothing stands under the power amplifier,** so its heat can go through the board to the shell.

### What an independent review changed

A second agent read the netlist against the data sheets before any copper was laid. It found no wrong pin, supply or
exposed pad, and eight things to act on. What changed in the circuit:

- **The receiver now waits for the transmitter to fall silent.** The power amplifier takes up to 0.8 µs to turn off
  [ds] and the switches move in 0.5 [ds]. RX_ON falls at once and rises 1.5 to 3 µs late [arithmetic] (D501, R512, C505, U502).
- **A blocking capacitor stands at every amplifier pin that met a filter,** five in all: neither maker says
  whether those pins carry DC, and CostasLink's notes say the output does.
- **The mixer's bias resistor is 1 k,** the data sheet's value for an output below 1.2 GHz, not 1.8 k.
- **TX_DISABLE's pull-up is 4.7 k,** to win against the pull-down of an ECP5 that is not yet configured.
- The host's RATE_SEL first reached the ADC through 10 k; the outside reviews had it taken off, since a host at 3.45 V would lift that pin above its limit.
- Later, while routing: the attenuator and the I2C parts moved from a filtered 3.3 V to the quiet 3.0 V.

### What the two outside reviews changed

GPT-6.3 Astra and Kimi K3.1 Pro each reviewed a copy of the repository without a network
([`design_reviews/`](design_reviews/README.md), with a grade for every finding). Neither found a wrong pin. On the board:

- **The mixer's supply coil** had 2.24 ohm and took the mixer's outputs below their least voltage. The new one has 0.87.
- **Nine plated holes hid in the attenuator's footprint,** copied from a library, outside our via rules. They are ordinary filled vias now.
- **RATE_SEL no longer goes to the ADC.** **The antenna filter has its own land pattern,** not its cousin's. **Parts that are not fitted get no solder paste.**
- **The corrections were read again** by a fresh reader, who found no fault in the circuit and three in the new shell: the cover met the jack's washer before its stop, the stop itself could not be
  milled square, and the screw holes did not fit at the ordered tolerance. The shell was changed again, and each point has its check in `mech/shell.py`.
- **The scripts check more:** unconnected items, voltages behind coils, holes inside footprints, the parts list against the panel itself.

### The copper

`gen/stack.py` holds the layers, `gen/copper.py` the copper planned by hand, `gen/routes.json` what the open router
(KiCadRoutingTools, `tools/route.py`) added for the slow lines.

| Layer | Use |
|---|---|
| Top | parts, every 5.8 GHz line, the 5 Gb/s pairs |
| In1 | ground, unbroken: what every line on the top is measured against |
| In2 | both supplies and no signal: 3.3 V at the host's end and along the upper edge to the power amplifier, 3.0 V in the middle and at the jack's end |
| In3 | slow signals, ground between them |
| In4 | ground, unbroken |
| Bottom | parts, slow signals |

- **The stack is JLCPCB's JLC06101H-7628A,** six layers, 1.016 mm [JLCPCB's own calculator, 2026-12-23]. A 0.32 mm line with
  the board's 0.20 mm gaps is 49.0 ohm (50.3 with 0.25) and loses 0.026 dB a millimetre at 5.8 GHz [sim, `sim/line_study.py`].
- **JLCPCB's engineers asked on 2026-12-25 to make those lines 0.305 mm (12 mil) with 0.208 mm beside them:** 50.5 ohm by our solver, so it does no harm. Their picture showed
  another stack, JLC06101H-7628 (0.954 mm; 50.7 ohm). Jason was given a reply that takes the lines and asks for the stack as ordered (1.008 mm by JLCPCB's list that day).
- **The jack's pad is 49.4 ohm** with all four inner layers cut away under it, and 44 if the cut stops one layer short
  [sim, `sim/launch_study.py`]. The jack's pin and the step at the end are not in that figure.
- **Every amplifier's small ground land has three ground vias in it,** the power amplifier's 25. The order must ask for vias
  filled and capped, since many stand in pads.
- **The router needed several runs.** It does not give the same answer twice, and no single run closed everything. `gen/routes.json`
  is one run of `tools/route.py` followed by several of its `mend`s, each judged by KiCad's check. Keep that file; a new run will differ.

## 8. Open, in the order they matter

1. **Drift inside one module counts nearly in full.** The host's serializer, the first limiter, two filters and two amplifiers carry both the transmitted signal
   and the local oscillator: a delay there makes that module's whole clock late. 6 ps of drift there in *one* module is 5.9 ps of clock error [arithmetic, checked twice]; only what both
   modules drift alike cancels. Noise allows the 5 ps target; whether 20 ps over a flight holds depends on temperature, and no data sheet gives the parts' delay
   against temperature. Measure it first ([`docs/BRINGUP.md`](docs/BRINGUP.md)), then correct with the module's thermometer.
   **The copper at 5.8 GHz is solved as laid** ([`sim/field/`](sim/field/README.md)), with the shell on and off. The antenna jack comes out at -24 dB and 0.29 dB of loss, the other lines at -15 dB or better. No loop closes
   through copper or air: the worst, round U103 alone, has 21 dB to spare with every amplifier at its greatest gain, and the bare board on the bench has the same.
   **Not in it:** the chips' own reflections, for which no maker gives a file, and coupling through the supplies.
2. **The mixer at 3.3 V and 5.8 GHz.** Its curves to 6 GHz are at 5 V. Its noise there is a guess (13 dB);
   with 19 dB of gain from the jack to it, 3 dB more would cost the receiver 0.3 dB [`sim/chain_budget.py`].
3. **Heat** (`sim/heat.py`, an estimate good to perhaps a third): 1.35 W average, half of it in the power
   amplifier. Its junction stands about 32 K above the shell through a 1.0 mm pad pressed to 0.6, of 3 W/mK, on the tray's block; with air there
   instead it would be hundreds, so **the pad is not optional**. The shell stands about 16 K above the air in a cage on a
   board of 100 x 80 mm, 29 K in a switch with fans, and 53 K alone on a bench in still air (34 K with black tape on it): bare
   aluminium hardly radiates, and it is bare because an anodised face would not touch the cage. The host's own heat comes on top.
   **Without a shell** (`sim/heat_bare.py`) the board alone stands 50 to 70 K above still air while it only listens: a fan on the bench, a soft pad to the cage in a host ([`docs/BRINGUP.md`](docs/BRINGUP.md), section 2). The programs disarm a module at 80 C.
4. **The power amplifier's supply has almost no room.** It is specified from 3.15 V [ds]. From the 3.20 V that H6 asks of the host,
   the load switch takes up to 15 mV (0.55 A [est] in 28 mohm at worst [ds]) and all the copper 21 mV at 70 C [sim, `sim/supply_path.py`: every layer and via from the contacts to the
   amplifier, 20 mV, and back through ground, 1 mV]. That leaves 13 mV, of which the host connector's springs may take about 11 [est, 30 mohm each].
   An SFP host that gives 3.135 V, the usual 5 % limit, is already below it.
5. **The shell** is designed and checked on the computer, not made: two milled aluminium parts, 6 g, two screws
   ([`mech/ORDER.md`](mech/ORDER.md)). Fifteen sizes are held closer than the shop's ordinary class. The cover's place, on which the latch depends, is set by the jack's washer. Try the first pair in a real cage, above all the latch, before ordering more. The shop's pages do not say that it
   cuts M2 threads.
6. **The jack:** Amphenol's 132289 is drawn for a 1.57 mm board and an SFP board is 1.0 mm. Its lower
   legs need 0.57 mm shims, or another jack.
7. **The limiter is being discontinued.** TI's notice PDN 20251107003.3A (10 November 2025) names the ONET8501PRGTR: last orders at TI on 7 December 2025, last shipments on 7 December 2026, no
   replacement named. The first four modules took the 8 that JLCPCB had; it has none now, and on 2026-12-29 only 9 of the 82 nH coil L402, L403 (C1012787), where four modules take 8 and spares. Leftovers for a second order must be bought and sent in (`tools/consign_check.py` says how many). A later
   revision wants another chip. The nearest found is TI's ONET1151P: the same package and pins, except that 13 and 14 must stay open, which are RATE1 and RATE0 here and wired; 30 ps edges instead
   of 25; other registers; JLCPCB has none of it either. A search result shows it as active at TI; not confirmed.
8. **Cost:** the parts are $51 a module for four, without the jack, at JLCPCB's catalogue prices. 36 of the 48 order lines
   carry a setup fee of about $3 each, so another $27 a module; the board (gold contacts), the
   assembly, the jack and the shell come on top. **So the first four will cost more than $100 each** [est]; the $100 is for a larger number.
9. **The review's software items:** step the attenuator down from 31.75 dB while reading the power detector
   (the antenna gets +20 dBm at most, decision 4); set the thermometer's polarity
   bit; keep the 3.0 V rail's drop to a few mV (the first limiter needs 2.95 V and gets 2.955 at worst).
10. **The FCC's rules** (47 CFR 15.247; the rule text read by the drone link's planning session on 2026-12-24, not legal advice). The link can probably run
    without a filing, on five conditions: (a) out of band 20 dB down, which the patterns meet by 11 dB (5.0 Gb/s) or 4 dB (2.5) in simulation with ideal edges, and miss if high and low bits differ by 2 ps, and only if compliance
    is shown by peak power (by average power it is 30 dB, which it does not meet); (b) above 6 dBi of antenna the power comes down dB for dB, so +12 dBm into a
    24 dBi dish on a link to a drone; (c) at most 8 dBm in any 3 kHz: never a bare carrier or a very short code at full power on the antenna; (d) the second harmonic,
    11.625 GHz, falls in a restricted band, about -41 dBm/MHz: the amplifier's -45 dBm/MHz [ds, typical at +27.5 dBm] less the antenna filter's 25 dB [ds, least,
    10.3 to 11.85 GHz] leaves about 29 dB of room [arithmetic], to be measured at bring-up; (e) Canada is stricter out of band.
11. **The gateware** ([`gateware/`](gateware/README.md)) for the Brain-1 and the ZCU102 is written and simulated, against a model of this board made from its netlist. Both boards'
    bitstreams have run since 2026-12-25 on two boards each, over plain SFP cables between their cages ([`bringup/BRINGUP_LOG.md`](bringup/BRINGUP_LOG.md)); not with a RabbitEars module, since none has arrived. What the cables cannot show is the radio. **The transmit PLL's own noise** at 5 Gb/s: Lattice gives no figure (TBD), for the ECP5.
12. **Weak signals at the second limiter:** the receiver's own noise reaches it at 0.9 mV rms, and its swing is full only from
    8 mV peak to peak (typical; 20 at most) [ds]. That is a sender about 250 m away. Below that it amplifies by 35 to 40 dB and no longer limits, so RD is smaller, and the host's own
    input makes the bit. Its sheet does not say at which swing it wakes, and nothing can write to this one: RD may be 300 mV peak to peak and not 600. Measure RD first ([`docs/BRINGUP.md`](docs/BRINGUP.md), section 4).
13. **For the next board.** *Done in the board file on 2026-12-29 as rev A.1, not ordered; the circuit is unchanged* ([what differs](mfg/jlcpcb_order/README.md)): no copper on any layer in front of the contacts and
    a ground via of its own behind contact 6, both checked by `gen/board.py`; the via in pin 4 of U201 farther from pin 3, so that every opening in the solder mask has 0.100 mm to other copper in the plots (rev A: 0.081; JLCPCB asks 0.09),
    checked by `tools/mask_dams.py` in every release; a ground via 0.5 mm from the first switch's pin; `3V3_LIM` 3 and 4 mm from its ferrite to the second limiter's two supply pins instead of 30 and 24; R511 and C901 0.5 and 0.3 mm farther from the contacts (U901 stands in C901's way); name, revision
    and "WP" at TP501 in print. (C132's ground via stood in its pad already.)
    **Still to do, each a change of the circuit or the placement:** RX_ON read back through 10 k by U503's unused pin 5 (GPIO6), because no program can see a fault in the receiver's switch line
    (`gateware/tb/test_faults.py`; the nearest RX_ON copper is 4.4 mm away); a gate that cuts the signal before the power amplifier; a way to loop the transmitter to the receiver; a timer in the module that disarms it when the host
    goes quiet; a trim for the oscillator's and the transmitter's share; another limiter (item 7); replacements for TDK's two parts that are not for new designs; **a second thermometer beside U102 and U103:** U505 stands 6 mm from the power amplifier
    and 17 to 32 mm from the common chain whose drift it is to correct; C206 nearer to U202's pin 18 (3.4 mm now) and C904, C905 nearer to U902 (3.3 mm).
14. **The identity** is written at bring-up by the host's I2C with TP501 grounded; `tools/identity.py` makes the 128 bytes, a vendor name "RabbitEars radio" among them.
