# The 5.8 GHz copper as laid, solved in three dimensions

Everything here is computed with openEMS. Nothing is measured.

| File | What |
|---|---|
| `export.py` | the board's copper, vias and pads, out of KiCad |
| `model.py` | builds and solves it: a 50 ohm port at every pin that carries 5.8 GHz and at every part whose value may change |
| `chain.py` | joins the solved copper with the parts: matches, losses, the values that suit, leaks and loops |
| `results/` | what `chain.py` needs, kept from the run of 2026-12-24 |

```
~/.local/micromamba/envs/em/bin/python sim/field/chain.py          # the results, 2 s
```

To solve a changed board: copy `hardware/RabbitEars.kicad_pcb` to `<folder>/board.kicad_pcb`, set `FIELD_BASE=<folder>`, then `model.py export`, `model.py run w1 2` and
so on (`model.py`'s head), and `chain.py save`.

- **Windows, not the whole board.** `w1` to `w6` hold every match, 0.3 to 0.5 million cells each: 40 s to 3 minutes a port on two threads. On a busy machine two threads in each of six
  windows did three times the work of ten threads on the whole. The whole top is driven only at the seven ports that say what leaks: `top` with the shell closed, `topopen` without it.
- **The checks:** the matrices are reciprocal to 0.01 and pass no more power than they get to 1 % (`chain.py` prints both). A plain 0.32 mm line on the same mesh comes out at 50.0 ohm; the
  2D solver says 50.3.
- **What is not in it:** the chips' own reflections (none has an S-parameter file), the parts' bodies beyond a metal cap at each end, copper's loss, the supplies, everything below In1 except in `jack`.

## What came of it (2026-12-24)

- **The mixer's match was wrong by 5 dB.** 0.8 nH and 0.3 pF are right on paper. The 4.4 mm of copper between balun and mixer does the same work, so with both the mixer would have
  got -5.5 dB. With links and no capacitor it gets -0.2 dB, and -0.2 to -0.6 with the mixer's impedance 20 % or 22 ohm off.
- **The amplifiers' input capacitors are 0.3 pF, not the data sheet's 0.5:** our pads and the line to the pin are part of it. 0.1 to 0.3 dB is lost instead of 0.4 to 1.1.
- **Nothing in the copper or through the shell's air closes a loop:** the worst, round U103 alone, has 21 dB to spare with every amplifier at its greatest gain; the long loops have 38 or more.
- **The bare board on a bench is as quiet, as far as copper and air go.** Without the shell the worst loop, round U103, has 21 dB to spare at greatest gain, as with it. The loop round the whole
  transmitter has 35 dB where the shell gives 60. So the electronics can be tested before a shell exists.
- **After the outside reviews** the antenna filter got its own lands and the attenuator's ground vias were laid anew. `w4` and `jack` were solved again on that board; the other
  windows hold no changed 5.8 GHz copper and are the first run's. The jack comes out at -24.0 dB and 0.29 dB of loss, where it was -23.4 and 0.30.
- **Rev A.1 (2026-12-29)** moves no 5.8 GHz line, but the first switch's ground via stands 0.5 mm from its pin instead of 1.25, and the via in the attenuator's pin 4 a little aside. `w4`, `w5` and `w6` solved again on that
  board, at 5.8125 GHz: power amplifier to switch -0.13 dB (rev A -0.24), switch to antenna filter -0.20 (-0.38), switch to switch -0.21 (-0.29); everything else within 0.02 dB of the first run.
  `results/` stays rev A's, the board that was ordered.
