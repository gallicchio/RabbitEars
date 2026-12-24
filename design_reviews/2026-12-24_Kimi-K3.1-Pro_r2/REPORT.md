# RabbitEars rev A independent design review

Reviewed commit: `aaccba2`. Coordinates below are board-local millimetres unless stated otherwise; KiCad page coordinates subtract (120, 80).

## 1. Verdict

**Provisional: do not order until the independent checks are complete.** Three most important findings, likely dead-board causes, and tests that catch them will be entered as findings are verified.

## 2. Findings table

| ID | Severity | Confidence | Question | Title | Smallest fix |
|---|---|---|---|---|---|

## 3. Findings in full

No verified findings yet.

## 4. Section 7 answered by number

### A. Would it be dead, or do harm?

- **A1 — Silence:** in progress.
- **A2 — Supplies:** in progress.
- **A3 — Power amplifier:** in progress.
- **A4 — Receiver while sending:** in progress.
- **A5 — Limiters:** in progress.

### B. Does it do what it is for?

- **B1 — Idea:** in progress.
- **B2 — Gain and stability:** in progress.
- **B3 — Matches:** in progress.
- **B4 — IF chain:** in progress.
- **B5 — Picoseconds:** in progress.
- **B6 — Slot timing:** in progress.

### C. Layout

- **C1 — RF/high-speed return and coupling:** in progress.
- **C2 — Contacts, differential pairs, slow lines:** in progress.
- **C3 — Land patterns:** in progress.
- **C4 — Vias, exposed copper, contacts:** in progress.

### D. Shell

- **D1 — SFP dimensions:** in progress.
- **D2 — Machining:** in progress.
- **D3 — Assembly, mechanics, heat, leakage:** in progress.

### E. SFP side

- **E1 — Ordinary host behavior:** in progress.
- **E2 — Host requirements / ECP5:** in progress.

### F. Order

- **F1 — BOM and component ratings:** in progress.
- **F2 — Assembly, panel, release:** in progress.

### G. Whole

- **G1 — Right board / testability:** in progress.
- **G2 — Document consistency:** in progress.
- **G3 — Blind checks:** in progress.

## 5. Section 4 tables

### 5.1 Every IC, filter, balun and switch pin

In progress. Sources will cite local data-sheet page/table, netlist node, and verdict.

### 5.2 Pad 1 and orientation from placed pads

In progress, including two underside parts checked by hand.

### 5.3 Twenty SFP contacts

In progress against local INF-8074i material.

### 5.4 Self-entered states and antenna exposure

In progress.

### 5.5 Stage levels and stress

In progress for TX, RX, off-state and external stress.

## 6. Checked and found right

In progress.

## 7. Could not check

In progress; tools and measurements needed will be named.

## 8. Publishing concerns

No data-sheet prose, page images, crops, personal details, or non-public paths will be reproduced. Local sources are cited by document, page and table. No concerns verified yet.

## 9. Commands, scripts and patches

Commands and generated review artifacts will be listed here in execution order.
