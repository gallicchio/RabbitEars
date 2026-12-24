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
