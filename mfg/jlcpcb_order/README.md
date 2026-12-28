# What was ordered at JLCPCB

| Date | What | Files |
|---|---|---|
| 2026-12-24, about 16:40 | rev A: 5 panels of two boards made, 2 panels assembled on both sides, so four modules and six bare boards | [`2026-12-24/`](2026-12-24/) |

The files are those of `mfg/release/` as they stood from 16:11 on; Jason uploaded them after 16:14 and set the form by `FABRICATION_NOTES.txt`. His screenshots of the form, the parts page,
the placement preview and the quote were checked against them ([`CLAUDE_CODE_CHAT.md`](../../CLAUDE_CODE_CHAT.md), Prompts 7 to 16). Product Description: Development Board.
This folder is not to be changed.

**These files are what is being made** (2026-12-27). JLCPCB took no corrected Gerbers for the placed order and could not reserve its 8 limiters ONET8501P for a new one, so Jason let the order go on.
One thing differs from the files: JLCPCB makes the 50 ohm lines 12 mil wide with a gap of 8.2 mil, instead of 12.6 and 7.9, on its stack-up JLC06101H-7628A. Jason has approved that.

**The newest files are in [`mfg/release/`](../release/)**, made anew by `mfg/make_release.py`. Since 2026-12-27 they differ from the ordered ones in two things, and in nothing else (every layer compared shape by shape):

- **Top copper:** the strip of ground in front of contacts 15 and 16, the host's 3.3 V, is gone, 0.38 mm2 on each board. **The ordered boards have it:** look at that edge before the first insertion, and plug and unplug only with the host's power off (`docs/BRINGUP.md`, section 1).
- **`IMPEDANCE_TABLE.txt`:** the gap beside the 50 ohm lines is given as 0.20 mm, as it is on the board. The ordered table said 0.25.

**They are not to be ordered as they stand:** JLCPCB has none of the limiter ONET8501P left (C2058621, 8 needed). `make_release.py` refuses for that reason, unless it is told `--short C2058621`; its notes then say TOO FEW.

**Still to come from JLCPCB:** the production file to confirm (the bevel on the contacts' edge only, the contacts whole), a charge for the Assembly remark "after review", and the final
placement under Order History, DFM Analysis, 4 to 6 hours after the order. There T301 and T1301 (C531385) get their real drawing: pin 1 at the upper right with the panel's text upright, the mark to the right.
