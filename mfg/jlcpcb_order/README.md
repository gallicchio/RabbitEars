# What was ordered at JLCPCB

| Date | What | Files |
|---|---|---|
| 2026-12-24, about 16:40 | rev A: 5 panels of two boards made, 2 panels assembled on both sides, so four modules and six bare boards | [`2026-12-24/`](2026-12-24/) |

The files are those of `mfg/release/` as they stood from 16:11 on; Jason uploaded them after 16:14 and set the form by `FABRICATION_NOTES.txt`. His screenshots of the form, the parts page,
the placement preview and the quote were checked against them ([`CLAUDE_CODE_CHAT.md`](../../CLAUDE_CODE_CHAT.md), Prompts 7 to 16). Product Description: Development Board.
This folder is not to be changed.

**These files are what is being made** (2026-12-27). JLCPCB took no corrected Gerbers for the placed order and could not reserve its 8 limiters ONET8501P for a new one, so Jason let the order go on.
One thing differs from the files: JLCPCB makes the 50 ohm lines 12 mil wide with a gap of 8.2 mil, instead of 12.6 and 7.9, on its stack-up JLC06101H-7628A. Jason has approved that.

**The newest files are in [`mfg/release/`](../release/)**, made anew by `mfg/make_release.py`. They are **rev A.1** (2026-12-29): the circuit, the parts and the stack-up of rev A, and a corrected board. What differs:

| | Rev A, ordered | Rev A.1 |
|---|---|---|
| Copper in front of the contacts | a strip of ground on both faces, 0.38 mm2 of it in front of contacts 15 and 16, the host's 3.3 V. **Look at that edge before the first insertion, and plug and unplug only with the host's power off** (`docs/BRINGUP.md`, section 1) | none on any layer |
| Contact 6, "module present" | grounded only by that strip | a ground via of its own |
| Solder mask between U201's pin 3 and the via in pin 4 | 0.081 mm; JLCPCB asks 0.09 | 0.12 mm there, 0.100 at the narrowest place of the board |
| Ground of the first switch, U203 | its via 1.25 mm from the pin | 0.5 mm. Computed ([`sim/field/`](../../sim/field/README.md)): 0.3 dB less lost between power amplifier and antenna filter |
| `3V3_LIM`, the second limiter's own supply | 24 and 30 mm from the ferrite to the limiter's two supply pins, round the first limiter | 4 and 3 mm. FB902, C422 and C423 are turned round for it |
| R511, C901 | 1.1 and 1.25 mm behind the contacts | 1.6 and 1.55 mm |
| C209, R209 | | turned round, to make room for the switch's via |
| Print | outlines and marks only | "RabbitEars A.1 2026-12" on the underside, "WP" at TP501 |
| `IMPEDANCE_TABLE.txt`, the gap beside the 50 ohm lines | said 0.25 mm | says 0.20 mm, as it is on both boards |

**They are not to be ordered as they stand:** JLCPCB has none of the limiter ONET8501P left (C2058621, 8 needed), and on 2026-12-29 only 9 of the 82 nH coil C1012787 (four modules take 8 and spares). `make_release.py` refuses for that reason, unless it is told `--short C2058621 C1012787`; its notes then say TOO FEW.

**Still to come from JLCPCB:** the production file to confirm (the bevel on the contacts' edge only, the contacts whole), a charge for the Assembly remark "after review", and the final
placement under Order History, DFM Analysis, 4 to 6 hours after the order. There T301 and T1301 (C531385) get their real drawing: pin 1 at the upper right with the panel's text upright, the mark to the right.
