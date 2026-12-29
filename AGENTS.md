# AGENTS.md: notes for coding agents working on RabbitEars

The board is **RabbitEars** (Jason, Prompt 2). Its folder was called `wireless-white-rabbit` until 2026-12-24, and older logs and
reviews say so. The name is not yet checked against trademarks.

The aim: an open 5.8 GHz radio in an SFP module. Two of them, each in a White Rabbit capable host
with a drone FPV antenna screwed on, keep the two hosts' clocks together to a few picoseconds by
two-way time transfer while one of them moves at drone speeds. The hosts then give out 10 MHz,
1 pps and IRIG-B, time-stamp inputs and make outputs at agreed times.

**Status (2026-12-24): schematic drawn (`gen/circuit.py`, `gen/draw.py`), board placed and routed (`gen/place.py`,
`gen/copper.py`, `gen/routes.json`, `gen/board.py`) with KiCad's check clean (`tools/drc.py`); the 5.8 GHz copper solved as laid
(`sim/field/`); a milled shell designed (`mech/`); the order made by `mfg/make_release.py`; three outside reviews done and acted on (`design_reviews/`); gateware and programs for the hosts written and simulated (`gateware/`), the Brain-1's and ZCU102's builds in it. **The boards are ordered** (2026-12-24, by Jason: two assembled panels, four modules; the files are frozen in `mfg/jlcpcb_order/`, the design is the tag `RabbitEars-revA`; `hardware/` and `mfg/release/` are rev A.1 since 2026-12-29: the same circuit, corrected copper, not ordered, see `mfg/jlcpcb_order/README.md`); the shells are an order of their own (`mech/ORDER.md`). No module built or measured; the hosts' links have run over plain cables since 2026-12-25 (`bringup/BRINGUP_LOG.md`).
When boards exist: [`docs/BRINGUP.md`](docs/BRINGUP.md).**
**Two revisions, one circuit:** `BI.REV` (A) is the circuit's and stands on the sheets; `BI.BOARD_REV` (A.1) is the board's and is printed on it. Raise it with every change of the copper after an order. The bring-up documents and the simulator speak of the ordered rev A.
After any change of the circuit or of the sheets: `gen/circuit.py`, `gen/draw.py` (compares KiCad's netlist with the model, runs its ERC, writes `docs/schematic.pdf` and the README's block diagram), `tools/drc.py`.
**On the sheets** (`gen/sheets.py`; Jason, Prompt 50): every section has a dashed frame and boxes of one meaning each, yellow for what it is, blue for why it is done this way, green for what is on the wire, red for a limit. When a decision
changes, change its box in the same commit. Levels and currents in the boxes come from `gen/levels.py`, that is from `sim/`; do not type them.
After any change in `gateware/`: `gateware/sim/build.sh`, `gateware/tb/test_link.py`, `gateware/tb/test_faults.py` (its netlist is the board's, so also after a change of the circuit).
After any change of placement or copper: `gen/board.py`, `tools/drc.py`, `tools/board_pictures.sh` (the README's pictures), `mech/shell.py` (FreeCAD, `~/.local/bin/freecadcmd`),
`tools/check_shell.py`, `mfg/make_release.py` (which refuses an impedance table that is not what the copper is, `tools/check_impedance_table.py`, order notes that do not follow JLCPCB's form line by line, `mfg/order_form.py`, a remark over 200 characters, or plots with too little solder mask between an opening and other copper, `tools/mask_dams.py`: KiCad's rule measures from the pad and misses that); and solve again the windows of `sim/field/` that the change touches. Rev A is a radio head: no FPGA and no oscillator, the host's transceiver is the
modem. Start with [`PLAN.md`](PLAN.md), whose section 8 lists what is open, then
[`docs/HOST_REQUIREMENTS.md`](docs/HOST_REQUIREMENTS.md), which the ECP5 node's agent works from:
if it changes, raise its version and tell that session.

This file was written on the computer `bell`. No lab instrument was tried from it.

## Ground rules

- **The lessons shared by Jason's boards** are in
  [ai-pcb-design](https://github.com/gallicchio/ai-pcb-design) (`~/pcbs/ai-pcb-design`). Start
  at its `AGENTS.md`, read what its table lists for the stage you are at, and add new lessons
  there as its `MAINTAINING.md` says, in the session that teaches them.
- **Log every prompt** in [`CLAUDE_CODE_CHAT.md`](CLAUDE_CODE_CHAT.md): `## Prompt N (date, time)`
  with the prompt as typed, minor typos fixed; then `## Response N YYYY-MM-DD HH:MM - HH:MM
  <model>` with the response much as Jason saw it in the chat. Inside a response, `##` headings
  become `###`. Times come from `date`, never from an estimate.
- **Questions** go in the chat and in `QUESTIONS.md`; Jason may answer in `ANSWERS.md`. Git
  ignores both.
- **Open tools only** for any FPGA work: no vendor synthesis, placement or IP in what ships.
  Jason's Xilinx boards may serve as test hosts.
- **Every number has its source** or is marked as an estimate. Computed is not measured.
- **Read the data sheet of every part before designing its block.** Data sheets go in
  `datasheets/`, which git ignores.
- **One antenna, one carrier, the two directions in turn.** That is what makes reflections,
  wind-up and the antenna's phase pattern cancel in the clock (`docs/RESEARCH_2026-12-23.md`
  section 2). Do not split transmit and receive onto two antennas or two carriers without new
  evidence.
- **The transmitter is off until it is commanded on.** A module plugged into a host that does not
  know it must radiate nothing.
- **Nothing is ordered or bought without Jason's word.**
- **This repository is public:** `github.com/gallicchio/RabbitEars`. Jason pushes. `README.md` says what is ordered, tested and measured: keep it true. No e-mail addresses, network addresses, prices paid, or
  who paid, in anything committed.

## Other places

- **Every other board in `~/pcbs` is read-only.** Copy from them; never edit them.
  - `~/pcbs/ECP5-white-rabbit`: the sibling project, an open White Rabbit node on an ECP5 with SFP
    cages, started the same evening by another agent. It is the host this module will most likely
    plug into. Read its log before each session here; what this module needs of it goes in a
    page in *this* repository for Jason to pass on.
  - `~/pcbs/CostasLink-FMC/docs/TIME_TRANSFER.md`: a two-way scheme on a 5.8 GHz link, its error
    budget, and the published results to beat. `~/pcbs/CostasLink-PYNQ-Z2` is the rev A that was
    built and measured; its `bringup/BRINGUP_LOG.md` has what 5 GHz parts did on a real board.
  - `~/pcbs/DroneChirp-TXR` and `~/pcbs/DroneChirp-ECP5`: one-bit patterns played from FPGA
    transceivers as RF sources (`sim/pattern_gen.py`), one-bit receivers, the ECP5 transceiver on
    open tools, and Jason's bench record of the Brain-1 and ZCU102 transceivers
    (`DroneChirp-TXR/docs/PRIOR_WORK.md`).
  - `~/pcbs/GPSDO-PYNQ-Z2`: the 13-input comparator that will referee any timing claim.
- **`~/mudd/other/big-plans`** is where the idea was planned: `PROJECTS.md` items 3 and 4,
  `research/round3_time_transfer_white_rabbit_2026-12-12.md`, and
  `drone-two-way-time-transfer/` (a simulation on a real flight, and a board plan). It belongs to
  another session: read it, do not edit it.
