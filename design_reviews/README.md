# Outside design reviews of RabbitEars

**To review the board, start with [`DESIGN_REVIEW_PROMPT.md`](DESIGN_REVIEW_PROMPT.md) and read nothing else here until your report is written.**

| path | what |
|---|---|
| [`DESIGN_REVIEW_PROMPT.md`](DESIGN_REVIEW_PROMPT.md) | the brief, the same for every reviewer |
| `<YYYY-MM-DD>_<Model-Version>/` | one reviewer's `RUN.md`, `REPORT.md`, `work/`, `patches/`. Its clone and big files stay out of git |
| [`start_reviewer.sh`](start_reviewer.sh) | starts one reviewer in a sandbox that can write only its own directory and has no network; its head says what it needs |
| [`watch_openrouter.sh`](watch_openrouter.sh) | stops an OpenRouter reviewer at a spending limit |

No person has reviewed the board yet.

## Rounds

| date | reviewer | what was reviewed | verdict |
|---|---|---|---|
| 2026-12-24 | [Claude Opus 5.6, the author](2026-12-24_Claude-Opus-5.6_author/REPORT.md) | the routed board, the shell and the order | eight findings, all repaired |
| 2026-12-24 | [GPT-6.3 Astra](2026-12-24_GPT-6.3-Astra/REPORT.md) | the same, in a sandbox without a network | do not order yet: 29 major, 23 minor. Repaired or written down |
| 2026-12-24 | [Kimi K3.1 Pro](2026-12-24_Kimi-K3.1-Pro/REPORT.md) | the same | do not order yet: 11 findings, 1 wrong |
| 2026-12-24 | [Kimi K3.1 Pro, again](2026-12-24_Kimi-K3.1-Pro_r2/REPORT.md) | commit `aaccba2`: a new gate, new frequencies | only as an experiment: 4 small findings, all true; a check of ours was missing |
| 2026-12-26 | [Claude Opus 5.6, the author, again](2026-12-26_Claude-Opus-5.6_author/REPORT.md) | the board, panel and plots as ordered; the shell; the bring-up plan | circuit and pads right; ground copper in front of the 3.3 V contacts, to be taken out if JLCPCB still can |

[`GRADES_2026-12-24.md`](GRADES_2026-12-24.md) has every finding, whether it was true, and what was done. The board has changed since: what the reviewers saw is commit `fac848a`.
