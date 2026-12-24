# RabbitEars rev A: what it is and how it works

An open 5.8 GHz radio in an SFP module. Two of them, each in a host that runs our gateware, keep
the hosts' clocks together to a few picoseconds by two-way time transfer, with one drone FPV
antenna each.

**Status (2026-12-24): the schematic is drawn (136 parts, 96 nets) and the board is placed and routed: KiCad's rule check
finds no violation, no open connection and no difference from the schematic. The 5.8 GHz copper is only partly simulated,
the shell is not designed, and nothing is built or measured.** Marks: [ds] a data
sheet, [INF] the SFP agreement INF-8074i, [sim] a script in `sim/`, [est] an estimate.

## 1. Decisions

| # | Question | Decision | Who |
|---|---|---|---|
| 1 | Where the intelligence sits | Radio head only (option B). The host's transceiver is the modem. A whole node in the module (option A) is a later board, for everyone's unmodified switches | Jason, Prompt 2 |
| 2 | Size | Its own cage only; the neighbouring cages stay usable | Jason, Prompt 2 |
| 3 | Antennas | One SMA jack. Jason has many SMA FPV antennas, right- and left-hand; both ends need the same hand | Jason, Prompt 2 |
| 4 | Power | +20 dBm at most, settable 30 dB down; an experimental licence may come later | Jason, Prompt 2 |
| 5 | Targets | 1 km omni to omni, 10 km with a dish; 30 m/s, 3 g; 5 ps rms, 20 ps over a flight | Jason, Prompt 2 |
| 6 | Data | Timing first, with a slow management channel. Ethernet frames "would be nice, to ssh into the drone and pull down live data": section 6 | Jason, Prompt 2 |
| 7 | First measurement | None for some weeks, so the module has a limiting amplifier at its input | Jason, Prompt 2 |
| 8 | Cost, count | Under $100 assembled; five | Jason, Prompt 2 |
| 9 | Name | RabbitEars (not yet checked against trademarks) | Jason, Prompt 2 |

## 2. Frequencies

| What | Value | Why |
|---|---|---|
| Host line rate | 5.0 Gb/s | The pattern's nearest copy is 1.6 GHz from the carrier, where the filters are strong. At 4.0 Gb/s it is 425 MHz away; at 3.75 it is inside the filters' passband [sim] |
| Carrier | 5787.5 MHz | the middle of 5725 to 5850 |
| Local oscillator | 5575 MHz, below the carrier | its copy is at 4425 MHz, 27 dB down in each filter [ds] |
| Intermediate frequency | 212.5 MHz | 1 ps on its edge is 0.037 ps of carrier time, so the return path hardly matters |
| Chips | 31.25 Mchip/s, MSK | A constant envelope, so the amplifier may saturate. Worst out-of-band line -20.9 dB against the FCC's -20; square BPSK chips at the same rate give -16.2 and fail [sim]. **The margin is thin**: better patterns and the real filters come next |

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
KiCad sheets and a root (`hardware/`, by `gen/draw.py`); KiCad's own netlist of the drawing equals the model.

One chain makes both the transmit signal and the local oscillator, because the host plays one at a
time. Levels from `sim/chain_budget.py`:

| Quantity | Value |
|---|---|
| Out of the first limiter, near 5.8 GHz | -20 dBm [arithmetic] |
| At the antenna jack | +17.2 dBm |
| LO at the mixer | -2.2 dBm (it wants -6 to +6 [ds, to 5 GHz]) |
| Receiver noise figure | 4.6 dB; 7.6 with the noise at the image frequency, 5362.5 MHz, which the filters pass |
| Signal to noise density at 1 km, two 2 dBi antennas | 80 dB-Hz: 0.11 ps in a 1 kHz loop, with half the time spent receiving |
| At 10 km, a dish adding 20 dB | the same |
| Supply | 545 mA transmitting, 288 receiving, 1.4 W average [est] |

## 4. The parts

Stock is JLCPCB's on 2026-12-23.

| Block | Part | Stock | What decides it |
|---|---|---|---|
| Limiters, 2 | ONET8501P | **8** | 11 GHz, 25 ps edges, 600 mV out [ds]. Too few for five boards: buy elsewhere, or find a second source |
| Filters, 3 | TDK DEA165538BT-2236B1-H | 3051 | 1.2 dB; 27 dB at 4.4 to 4.6 GHz [ds]. TDK marks it not for new designs |
| Antenna filter | TDK DEA165538BT-2263A1-H | 2638 | 0.63 dB, takes 31 dBm [ds] |
| Amplifiers, 4 | SKY65404-31 | 1327 | 13 dB, 1.0 dB noise, 3 V [ds]. CostasLink lost 15 dB at 5.8 GHz to where its 0.5 pF input capacitor was laid; here it is 0.3 pF, by a model of the real copper (`sim/field/`) |
| Attenuator | PE43711 | 1038 | 31.75 dB; starts at full attenuation in serial and latched modes [ds] |
| Power amplifier | TQP5525 | 99 | 30.5 dB and +22 dBm linear at 3.3 V; on in 0.4 µs [ds] |
| Switches, 2 | BGS12WN6 | **26** | 0.46 dB; 26 to 28 dB of isolation; 160 ns; 26 dBm continuous [ds] |
| Mixer | LTC5510 | 33 | 3.3 V, 0 dBm LO, on in 0.6 µs [ds]. Its sheet's page 26 shows it working to 6 GHz, with about 0.7 dB of gain near 5.8 GHz at 5 V |
| Mixer's balun | TDK HHM1752A2 | 3935 | 1.6 x 0.8 mm, 50 to 200 ohm [ds]. The copper as laid brings it to the mixer by itself: 0.2 dB lost, 5.5 with the 0.8 nH and 0.3 pF that fit on paper [sim, `sim/field/`]. TDK marks it not for new designs |
| IF amplifier | TRF37D73 | 1119 | 20 dB at 3.3 V [ds] |
| Supplies | TPS22965, TPS7A2030 | 6218, 29377 | A slow-start switch, so that plugging in draws about 6 mA of charging current [arithmetic]; and a quiet 3.0 V for the timing chain, so that the amplifier's 0.4 A steps stay out of it |
| Control | ADS7128, an identity EEPROM, a temperature sensor | 2414 | the pins start as inputs [ds, ADS7128], so nothing is on until it is told |

## 5. Rules the circuit must keep

- **It transmits only if software armed it over I2C AND the host holds TX_DISABLE low.** Both rest
  at off with resistors, so an unknown host and an unplugged pin mean silence. A host that resets while
  it holds the module armed does NOT silence it by itself: ARM_N is a bit in U503 and stays until it is written or the 3.3 V
  goes. Its TX_DISABLE does, if it rests high; the host rule H9 asks for both.
- **Transmitting turns off the receive amplifiers, the mixer and the IF amplifier,** and the second
  switch opens. The first receive amplifier may see +10 dBm when off [ds]; two switches leave it
  about -33 dBm.
- **The contacts are staggered,** ground first, then power, then signals [INF figure 2].
- **No via stands in a contact** (`gen/copper.py`, `contacts()`): the host's springs slide over them. JLCPCB plates them with ENIG, not with the hard gold that the
  agreement calls typical, so they are for tens of insertions, not hundreds [est].
- **The board is 1.0 mm thick, and 9.2 mm wide at the contacts** [INF table 1: 9.2 ± 0.1].

## 6. Ethernet over the link

At 1 km the link has 80 dB-Hz. With 10 dB of energy a bit that is about 10 Mb/s of capacity in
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
  [ds] and the switches move in 0.2 [ds]. RX_ON falls at once and rises 1.5 to 3 µs late [arithmetic] (D501, R512, C505, U502).
- **A blocking capacitor stands at every amplifier pin that met a filter,** five in all: neither maker says
  whether those pins carry DC, and CostasLink's notes say the output does.
- **The mixer's bias resistor is 1 k,** the data sheet's value for an output below 1.2 GHz, not 1.8 k.
- **TX_DISABLE's pull-up is 4.7 k,** to win against the pull-down of an ECP5 that is not yet configured.
- **The host's RATE_SEL reaches the ADC through 10 k,** because at each plug-in the host's 3.3 V is there about 13 ms before
  the module's own.
- Later, while routing: the attenuator and the I2C parts moved from a filtered 3.3 V to the quiet 3.0 V.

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
  0.25 mm gaps is 50.3 ohm and loses 0.026 dB a millimetre at 5.8 GHz [sim, `sim/line_study.py`].
- **The jack's pad is 49.4 ohm** with all four inner layers cut away under it, and 44 if the cut stops one layer short
  [sim, `sim/launch_study.py`]. The jack's pin and the step at the end are not in that figure.
- **Every amplifier's small ground land has three ground vias in it,** the power amplifier's 25. The order must ask for vias
  filled and capped, since many stand in pads.
- **The router needed several runs.** It does not give the same answer twice, and no single run closed everything. `gen/routes.json`
  is one run of `tools/route.py` followed by several of its `mend`s, each judged by KiCad's check. Keep that file; a new run will differ.

## 8. Open, in the order they matter

1. **The copper at 5.8 GHz is solved as laid** ([`sim/field/`](sim/field/README.md)), and that changed six parts: links and no capacitor before the
   mixer (5.3 dB won), 0.3 pF at the four amplifiers (0.3 to 0.7 dB each). The antenna jack comes out at -23 dB and 0.25 dB of loss, the other lines at -16 dB or better.
   No loop closes through copper or air: the worst, round U103 alone, has 21 dB to spare with every amplifier at its greatest gain, and the long loops 38 or more. **Not in it:** the chips' own reflections, for which no maker gives a file, and coupling through the supplies.
   Nothing is measured. C304's pads and the two links stay as places to tune.
2. **The mixer at 3.3 V and 5.8 GHz.** Its curves to 6 GHz are at 5 V. Its noise there is a guess (13 dB);
   with 26 dB of gain before it, 3 dB more would cost the receiver little.
3. **Heat** (`sim/heat.py`, an estimate good to perhaps a third): 1.35 W average, half of it in the power
   amplifier. Its junction stands about 27 K above the shell through a 0.4 mm pad of 3 W/mK on the tray's block; with air there
   instead it would be hundreds, so **the pad is not optional**. The shell stands about 16 K above the air in a cage on a
   board of 100 x 80 mm, 29 K in a switch with fans, and 53 K alone on a bench in still air (34 K with black tape on it): bare
   aluminium hardly radiates, and it is bare because an anodised face would not touch the cage. The host's own heat comes on top.
4. **The power amplifier's supply has almost no room.** It is specified from 3.15 V [ds]. From the 3.20 V that H6 asks of the host,
   the load switch takes up to 15 mV (0.545 A [est] in 28 mohm at worst [ds]) and the copper on In2 17 mV at 70 C [sim,
   `sim/supply_drop.py`]. That leaves 18 mV for the vias, the ground's way back and the short pours, which are not in the sum.
   An SFP host that gives 3.135 V, the usual 5 % limit, is already below it.
5. **The shell** is designed and checked on the computer, not made: two milled aluminium parts, 6 g, two screws
   ([`mech/ORDER.md`](mech/ORDER.md)). Try the first pair in a real cage, above all the latch, before ordering more. The shop's pages do not say that it
   cuts M2 threads.
6. **The jack:** Amphenol's 132289 is drawn for a 1.57 mm board and an SFP board is 1.0 mm. Its lower
   legs need 0.57 mm shims, or another jack.
7. **The limiter's supply:** four modules need 8 ONET8501P and JLCPCB has 8. If one goes before the order, the order waits. A second source is wanted before a second order.
8. **Cost:** the parts are $51 a module for four, without the jack, at JLCPCB's catalogue prices. 36 of the 48 order lines
   carry a setup fee of about $3 each, so another $27 a module; the board (gold contacts), the
   assembly, the jack and the shell come on top. **So the first four will cost more than $100 each** [est]; the $100 is for a larger number.
9. **The review's software items:** step the attenuator down from 31.75 dB while reading the power detector
   (with every part at its best, 0 dB could put more than the switch's 26 dBm on it); set the thermometer's polarity
   bit; keep the 3.0 V rail's drop to a few mV (the first limiter needs 2.95 V and gets 2.955 at worst).
10. **The FCC's rules** (47 CFR 15.247; the rule text read by the drone link's planning session on 2026-12-24, not legal advice). The link can probably run
    without a filing, on five conditions: (a) out of band 20 dB down, which the pattern meets by 0.9 dB in simulation with ideal edges, and only if compliance
    is shown by peak power (by average power it is 30 dB, which it does not meet); (b) above 6 dBi of antenna the power comes down dB for dB, so +12 dBm into a
    24 dBi dish on a link to a drone; (c) at most 8 dBm in any 3 kHz: never a bare carrier or a very short code at full power on the antenna; (d) the second harmonic,
    11.575 GHz, falls in a restricted band, about -41 dBm/MHz: the amplifier's -45 dBm/MHz [ds, typical at +27.5 dBm] less the antenna filter's 25 dB [ds, least,
    10.3 to 11.85 GHz] leaves about 29 dB of room [arithmetic], to be measured at bring-up; (e) Canada is stricter out of band.
11. **The transmit PLL's own noise** at 5 Gb/s: Lattice gives no figure (TBD), for the ECP5.
12. **Weak signals at the second limiter:** the receiver's own noise reaches it at 0.7 mV rms, and it wants
    a few mV. Below that it amplifies less but still works as an amplifier; test on the bench.
13. **The identity** is written at bring-up by the host's I2C with TP501 grounded; `tools/identity.py` makes the 128 bytes, a vendor name "RabbitEars radio" among them.
