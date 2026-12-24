# RabbitEars rev A: what it is and how it works

An open 5.8 GHz radio in an SFP module. Two of them, each in a host that runs our gateware, keep
the hosts' clocks together to a few picoseconds by two-way time transfer, with one drone FPV
antenna each.

**Status (2026-12-23): the architecture, the frequencies and the main parts are chosen from data
sheets and a budget. There is no schematic and no board. Nothing is measured.** Marks: [ds] a data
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

One chain makes both the transmit signal and the local oscillator, because the host plays one at a
time. Levels from `sim/chain_budget.py`:

| Quantity | Value |
|---|---|
| Out of the first limiter, near 5.8 GHz | -20 dBm [arithmetic] |
| At the antenna jack | +18 dBm |
| LO at the mixer | -1.9 dBm (it wants -6 to +6 [ds, to 5 GHz]) |
| Receiver noise figure | 3.8 dB; 6.8 with the noise at the image frequency, 5362.5 MHz, which the filters pass |
| Signal to noise density at 1 km, two 2 dBi antennas | 81 dB-Hz: 0.09 ps in a 1 kHz loop, with half the time spent receiving |
| At 10 km, a dish adding 20 dB | the same |
| Supply | 545 mA transmitting, 292 receiving, 1.4 W average [est] |

## 4. The parts

Stock is JLCPCB's on 2026-12-23.

| Block | Part | Stock | What decides it |
|---|---|---|---|
| Limiters, 2 | ONET8501P | **8** | 11 GHz, 25 ps edges, 600 mV out [ds]. Too few for five boards: buy elsewhere, or find a second source |
| Filters, 3 | TDK DEA165538BT-2236B1-H | 3051 | 1.2 dB; 27 dB at 4.4 to 4.6 GHz [ds]. TDK marks it not for new designs |
| Antenna filter | TDK DEA165538BT-2263A1-H | 2638 | 0.63 dB, takes 31 dBm [ds] |
| Amplifiers, 4 | SKY65404-31 | 1327 | 13 dB, 1.0 dB noise, 3 V [ds]. CostasLink lost 15 dB at 5.8 GHz to where its 0.5 pF input capacitor was laid: section 7 |
| Attenuator | PE43711 | 1038 | 31.75 dB; starts at full attenuation in serial and latched modes [ds] |
| Power amplifier | TQP5525 | 99 | 30.5 dB and +22 dBm linear at 3.3 V; on in 0.4 µs [ds] |
| Switches, 2 | BGS12WN6 | **26** | 0.46 dB; 26 to 28 dB of isolation; 160 ns; 26 dBm continuous [ds] |
| Mixer | LTC5510 | 33 | 3.3 V, 0 dBm LO, on in 0.6 µs [ds]. **Specified to 3 GHz at its input**; it reaches 6 GHz with a match to be found |
| IF amplifier | TRF37D73 | 1119 | 20 dB at 3.3 V [ds] |
| Control | TLA2528 (3563) or ADS7128 (2414), an identity EEPROM, a temperature sensor | | the pins start as inputs [ds, ADS7128], so nothing is on until it is told |

## 5. Rules the circuit must keep

- **It transmits only if software armed it over I2C AND the host holds TX_DISABLE low.** Both rest
  at off with resistors, so an unknown host, an unplugged pin and a reset all mean silence.
- **Transmitting turns off the receive amplifiers, the mixer and the IF amplifier,** and the second
  switch opens. The first receive amplifier may see +10 dBm when off [ds]; two switches leave it
  about -33 dBm.
- **The contacts are staggered,** ground first, then power, then signals [INF figure 2].
- **The board is 1.0 mm thick, and 9.2 mm wide at the contacts** [INF table 1: 9.2 ± 0.1].

## 6. Ethernet over the link

At 1 km the link has 81 dB-Hz. With 10 dB of energy a bit that is about 10 Mb/s of capacity in
theory [arithmetic]. At 31.25 Mchip/s, dropping the spreading in the data part of a slot, a few
Mb/s each way at 1 km is reasonable [est]: enough for ssh and live telemetry, not video. It is all
gateware, so the module does not change. The frame gets a timing part and a data part from the
start.

## 7. Open, in the order they matter

1. **The mixer at 5.8 GHz.** Its data sheet specifies the input to 3 GHz. Find the input match from
   its curves, or choose a mixer made for the band (HMC219B: 2.5 to 7 GHz, but 13 dBm of LO).
2. **The limiter's supply:** 8 in stock.
3. **Heat:** 1.4 W in a closed SFP shell, most of it in the PA.
4. **The LNA's input network,** laid with its capacitor on the pin's own pad, and checked by a model
   of the copper before ordering (CostasLink rev B, row 8).
5. **The FCC's -20 dB,** met by 0.9 dB in simulation with ideal edges.
6. **The transmit PLL's own noise** at 5 Gb/s: Lattice gives no figure (TBD), for the ECP5.
7. **The shell and its latch:** machined, printed, or taken from a stock module.
