# RabbitEars rev A, two days after the order: the author's second review, 2026-12-26

By the model that designed the board (Jason, Prompt 41: "Do another big top to bottom design review yourself, from concept all the way down to PCB pads and mechanical issues"). Reviewed: the board, the panel and the
plots as ordered on 2026-12-24 (tag `RabbitEars-revA`), the shell, which is not ordered yet, and the bring-up plan. Read and computed; no module has arrived, so nothing of the radio is measured.

## What it found

| # | Severity | Finding | What was done |
|---|---|---|---|
| 1 | **High, and perhaps still to be changed in the order** | **Ground copper lies between the board's edge and the tips of the shorter contacts, on both outer faces, under solder mask only.** In front of contacts 15 and 16, the host's 3.3 V, it runs from 0.500 to 0.700 mm from the edge; in front of the signal contacts to 1.099 mm [measured on the ordered plots]. INF-8074i figure 2 shows bare laminate there. JLCPCB's help page says of gold contacts that the area "must have the solder mask fully opened" and "can not have copper". With the mask opened, or worn through, the host's springs would join 3.3 V to ground for a moment at every insertion into a live host. Seated, they rest 2.5 to 3 mm further in: no lasting fault | A request to JLCPCB for Jason to send, with a picture (`mfg/jlcpcb_order/2026-12-24/remove_strip_top.png`). `docs/BRINGUP.md` section 1: look at the edge first, scrape if bare. PLAN section 8 item 13: no copper there on the next board |
| 2 | **High, together with 1** | **Contact 6 ("module present") has no ground but the strip in front of it, on the bottom.** If JLCPCB takes all copper out of the contact area, the module becomes invisible to every host that looks at this line [computed on the board's polygons: cut at 1.11 mm, contact 6 stands on copper with no via] | The request asks for the strip in front of 15 and 16 on the **top only** and says that the bottom must stay. Every ground contact of the top stays joined without the strip [computed]. `docs/BRINGUP.md`: contact 6 to contact 1 with a meter |
| 3 | Medium | The bring-up plan would have misled on a good board in three places: it did not say that the jack's pin **is** a short to ground (L201); it expected I2C answers from a board without a host, whose pull-ups are the host's; it put the oscillator's probe at an IF coil | corrected |
| 4 | Medium | `tools/check_shell.py`, the check that no live copper comes near the shell, read the copper of an early board (24 December, 03:34), not the ordered one | it exports the board afresh now (`tools/copper_now.py`). Repeated on the ordered board: 12 places within 0.45 mm of the shell, none with a net that is not ground |
| 5 | Medium | The supply sum left out the vias, the ground's way back and the short pours. Now all layers are in (`sim/supply_path.py`): 21 mV at 70 C where 12 to 17 were used. The amplifier gets 3.163 V from 3.20 V at the contacts and needs 3.15 | H6 stands (3.20 V at least, aim at 3.35). A ZCU102 needs 3.24 V on its own rail and not 3.23; both read 3.30 and 3.31 |
| 6 | Low | R511 and C901 on the underside reach 0.1 to 0.2 mm into the mouth of the host's connector. Its chamfer, 0.71 mm deep and 0.94 high in TE's drawing 1888247, leaves about 0.7 mm there and they are 0.35 mm tall; with every tolerance against us they would touch | first insertion with the host's power off, to full depth; moved back on the next board |
| 7 | Low | Solder mask of 0.081 mm between pin 3 of U201 (3.0 V) and the ground via in pin 4; JLCPCB asks 0.09 (found earlier the same day) | two checks before first power |
| 8 | Low | The receive limiter's filtered supply runs 24 mm round the transmit limiter between its two pins. 6 mV of drop, and each pin has its own capacitor 2.6 mm away | next board |
| 9 | Low | `docs/images/copper.png` and `floorplan.png` showed older boards | drawn again |

**Findings 1 and 6 had been seen before.** GPT-6.3 Astra wrote both on 24 December, inside its tables and not among its numbered findings, and my table of answers took up only the numbered ones. I read its whole report again for others:
the two are now rows of [`GRADES_2026-12-24.md`](../GRADES_2026-12-24.md), the rest had an answer already.

## What was checked and is right

- **Concept and budget.** +17.2 dBm at the jack, -1.7 dBm of oscillator at the mixer, noise figure 5.0 dB (8.0 with the image), 0.26 ps of noise per slot of 100 us at 1 km [computed, `sim/chain_budget.py`]. The hosts' part is measured: the ring of
  four boards closes with a scatter of 1.6 to 2.7 ps. The two open questions are the old ones and need modules: drift with temperature, which two-way transfer does not remove, and the mixer at 5.8 GHz and 3.3 V.
- **Circuit.** Every chip's pins, straps, limits and power sequence once more against the makers' data sheets, their figures looked at as pictures: ONET8501P, TQP5525, PE43711, BGS12SN6, SKY65404-31, HHM1752A2, TRF37D73, LTC5510, ADS7128, 74LVC1G57,
  SN74LVC1G14, TPS22965, TPS7A2030, TMP117, AT24C02. No fault. KiCad's rule check with nothing ignored and the board compared with the schematic: only seven overlaps of courtyards, at the shunt capacitors that stand close on purpose.
- **Copper.** Every net is one piece, also with each edge taken back by 0.049 mm. Each radio chip's nearest capacitor is 0.3 to 2.6 mm away along the copper. The 3.0 V rail and the two filtered rails lose 6 mV at most. The amplifiers' input
  capacitors stand 0.41 mm from their pins: on CostasLink rev A the same amplifier lost 20 to 30 dB [measured there] by a branch of 4 mm. The copper solved for 5.8 GHz is the ordered one.
- **Pads.** All 135 footprints compared with JLCPCB's drawing of the part or the maker's terminals. 349 of the 474 vias stand in pads, all ordered filled and capped. No plated hole hides in a footprint.
- **Panel.** Contacts on the outer edge; three fiducials on both faces, clear of copper; tooling holes; tabs at least 1 mm from pads.
- **Mechanics.** All fit checks of `mech/shell.py` pass, tolerances included: latch 2.45 to 2.65 mm where the cage's hole begins at 2.45 at most. The board goes 5.45 to 5.65 mm into the host's connector, whose slot is 6.0 deep at least. About 32 K from the shell to the amplifier's junction, 16 K from the air to the shell in a cage [computed, good to a third].

## What this review cannot see

Whether JLCPCB opens the mask over the strip; how deep it bevels (no page of theirs says); the parts' behaviour at 5.8 GHz beyond their data sheets; the latch in a real cage; and any error that the author's models share with the design.

## To repeat it

```
~/.local/micromamba/envs/em/bin/python sim/supply_path.py [--rails]
~/.local/micromamba/envs/em/bin/python tools/check_shell.py
python3 tools/drc.py
python3 ~/pcbs/ai-pcb-design/tools/lands/check_lands.py hardware/RabbitEars.kicad_pcb gen/lands.json --report mfg/release/FOOTPRINT_CHECK.txt
freecadcmd mech/shell.py
```
