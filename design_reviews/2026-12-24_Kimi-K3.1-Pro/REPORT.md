# RabbitEars rev A — independent design review

## 1. Verdict

**DO NOT ORDER as it is.** The baseline generators and DRC pass, but required system behaviour is unproven or contradicted.
The three most important findings are **F09** (the claimed internal calibration loop cannot operate), **F02** (1.80 W typical TX exceeds declared Level II), and **F01** (7.6 dB receive NF with image noise exceeds 6 dB).
F10 also permits out-of-specification shells; F03/F08 leave PA survival, unintended LO leakage and oscillation unresolved.
Most likely dead-board cause 1: PA supply below 3.15 V (already guaranteed at 3.135 V host input, and only about 18 mV budget at 3.20 V before omitted drops). Catch with a scope at U202 during hot-plug and TX steps.
Cause 2: RF oscillation or a dead/weak receiver from unmodelled chip impedances, supplies, shell and image noise. Catch with wideband open/closed-shell spectrum tests and conducted gain/NF measurements.
Cause 3: assembly/thermal or latch failure. Catch with the JLC preview plus X-ray of U202, and cage/pull tests of a measured first shell.

## 2. Findings table

| ID | Severity | Confidence | Question | Title | Smallest fix |
|---|---|---|---|---|---|
| F01 | major | verified | B1/B3/B4 | Image noise makes receive NF 7.6 dB, not the required ≤6 dB | Evaluate high-side 6000 MHz LO so existing filters reject the 6212.5 MHz image; otherwise add image rejection |
| F02 | major | verified | A2/E1 | Transmit budget exceeds declared SFP+ Power Level II | Reduce/limit transmit power and duty with a guaranteed budget, or declare Level III and require a suitable host |
| F03 | major | likely | A3/A4 | Open/short antenna ruggedness and disabled-PA feedthrough are unqualified | Test all-phase open/short and RX/unarmed leakage; add protection or a hardware RX attenuation interlock if needed |
| F08 | major | verified | B2 | Oscillation-free operation is not demonstrated with real chip impedances or out of band | Require wideband stability/leakage measurements open/closed and all states; obtain S-parameters or test coupons |
| F09 | major | verified | B5/G2 | Claimed internal TX→RX calibration loop cannot operate in the implemented states | Correct H8; add an attenuated independently controlled loop/test points and measure thermal delays |
| F10 | major | verified | D1/D2 | ISO 2768-m order allows out-of-spec latch and body dimensions | Tighten INF-critical dimensions on the drawings (Z/AF to ±0.05 mm, plus B/C/U/S) and add required latch radius |
| F11 | note | suspected | D1/D3 | Latch strength is unqualified; the floor attachment, not just the narrow rear, carries load | Add the AG radius and proof-test retention beyond 170 N |
| F04 | minor | verified | F1/A2 | Ceramic capacitors are used at nominal value, not effective value under bias | Replace stability-critical 0201 1 µF parts with a verified effective ≥0.47 µF solution and rerun drops |
| F05 | minor | verified | C3/F2 | PA thermal-pad stencil is generic 2×2, not Qorvo's 3×3 pattern | Use Qorvo p.10 stencil and mounting pattern in `gen/footprints.py` |
| F06 | minor | verified | D3/F2 | Required SMA shims have no drawing, material or purchasable specification | Add a dimensioned shim drawing/material and controlled nut torque to `mech/ORDER.md` |
| F07 | minor | verified | A1 | RX_ON floats when 3V0 is absent | Add a 100 kΩ RX_ON-to-GND resistor in `control()` |

## 3. Findings in full

### F01 — Image noise makes receive NF 7.6 dB

- **Severity / confidence / question:** major; verified; B1, B3, B4.
- **Place:** `sim/chain_budget.py:11-14,89-91`; FL101, FL102, FL201, FL301 and U304.
- **Evidence:** With low-side LO 5575 MHz and desired RF 5787.5 MHz, the image is `2×5575−5787.5 = 5362.5 MHz`. Every TDK filter's specified passband is 5150–5925 MHz (`DEA165538BT-2236B1-H` electrical table; `DEA165538BT-2263A1-H` electrical table), so neither antenna nor interstage filtering rejects that image. A non-image-rejecting mixer converts image thermal noise to the same 212.5 MHz IF. The project's regenerated `sim/chain_budget.py` independently computes 4.6 dB before image noise and **7.6 dB including it**; the +3 dB term is `img = 3.0`. This directly misses the review brief's ≤6 dB receive-NF claim and raises receiver noise by 3 dB.
- **Smallest fix:** First evaluate a high-side 6000 MHz LO (on the existing 31.25 MHz frequency grid), moving the image to 6212.5 MHz, outside all four filters' passbands. Recheck the LTC5510 at 6000 MHz and 3.3 V, the new pattern copy at 4000 MHz, LO leakage and all delays before adopting it. Otherwise add a mixer/image-reject architecture or a filter that actually rejects 5362.5 MHz; changing only the reported NF convention does not fix the receiver.

### F02 — Transmit budget exceeds declared SFP+ Power Level II

- **Severity / confidence / question:** major; verified against the design budget (actual current still needs measurement); A2, E1.
- **Place:** `sim/chain_budget.py:95-104`, `tools/identity.py:30-31`, `docs/HOST_REQUIREMENTS.md` H6; U202 and both ONET8501P limiters.
- **Evidence:** The regenerated budget totals **545 mA transmitting**, which is **1.80 W at 3.30 V** and **1.88 W at H6's 3.45 V**. It also gives 1.74 W with the transmitter held on in `sim/heat.py`. The EEPROM generator sets byte 64 to `0x02`, explicitly Power Level II, whose documented project budget is 1.5 W. The 100 µs slot length does not impose a 50% duty ceiling, and H6 asks for 600 mA *continuous*. A host can therefore legitimately hold TX_DISABLE low while the module exceeds its declaration. Margin is worse at guaranteed limits: each ONET8501P is 61 mA maximum rather than the 48 mA typical used in the budget (ONET8501P p.4, supply-current row), adding up to 26 mA before other tolerances. Even the unarmed 288 mA typical becomes 0.994 W at 3.45 V, leaving essentially no Level-I start-up margin.
- **Smallest fix:** Establish a worst-case measured current budget. Either reduce PA/current and enforce a duty/power ceiling that keeps every permitted state within Level II, or declare Level III and explicitly require a host that supports it. Do not rely on an informal 50% transmit duty assumption.

### F03 — Open/short ruggedness and disabled-PA feedthrough are unqualified

- **Severity / confidence / question:** major; likely risk, absence of a qualification verified; A3, A4 (also A1/B1 for feedthrough).
- **Place:** U202 pins 3, 5, 13 and U203 at (39.2, 2.75) and (44.3, 2.35) mm; `gen/circuit.py` `transmit()`.
- **Evidence:** TQP5525 p.2 gives only +5 dBm maximum CW input into 50 Ω; p.3 demonstrates spurious stability into **VSWR 6:1, all phases**, at 5 V and +28 dBm, not survival into an open or short at 3.3 V. No open/short or all-phase ruggedness rating appears in the supplied sheet. The same sheet specifies 8 µA shutdown current but no disabled RF isolation. Thus the nominal −10.6 dBm PA input is safe, and 19 dBm is below the BGS12WN6's 26 dBm CW operating limit (BGS12WN6 p.3, Table 3), but the required open/short survival and absence of 5575 MHz LO radiation through the disabled PA cannot be inferred. In RX the attenuator remains at its last software setting and U203 connects the antenna to the receiver, leaving only PA off-isolation plus one switch's minimum isolation to suppress the LO.
- **Smallest fix:** On an evaluation board, measure PA off-isolation and all-phase open/short behaviour at the actual supply/input. Force maximum attenuation whenever RX_ON is high or ARM_N is high (hardware, not just software), and add a series RF switch/limiter or other protection if measured leakage or reflected stress fails the claims.

### F08 — Oscillation-free operation is not demonstrated

- **Severity / confidence / question:** major (a required claim is unverified, not a proven oscillation); verified limitation of the evidence; B2.
- **Place:** `sim/field/chain.py` `Net`, `GAIN`, `leak()`; `sim/field/model.py` model description; all four LNAs and U202.
- **Evidence:** The regenerated closed-shell field model reports good copper-only margins, but it substitutes 50 Ω or typical gain for every chip because no device S-parameters exist. Its leak survey covers only 5.0–6.5 GHz, ignores supply/ground coupling, and does not model device reverse isolation or mismatched stability circles. The LNAs are used near the edge of their specified 4.9–5.9 GHz range; meaningful low-frequency and >6.5 GHz loop gain is unknown. No `topopen` result is supplied in `sim/field/results/`; an attempted independent open-shell solve was incomplete at the cutoff and is not used as evidence, and it has the same chip/supply limitations even when it converges.
- **Smallest fix:** Treat oscillation tests as a gate before production: swept spectrum and VNA measurements from below 1 GHz through harmonics, shell open and closed, TX/RX/transition/unarmed states, and open/short/various antennas. Obtain device S-parameters where possible and add supply/ground coupling to the stability model; do not infer unconditional stability from the present copper-only loops.

### F09 — The claimed internal TX→RX calibration loop cannot operate

- **Severity / confidence / question:** major; verified from the control netlist; B5/G2.
- **Place:** `docs/HOST_REQUIREMENTS.md` H8; `gen/circuit.py` `transmit()`, `receive()`, `intermediate()`, `control()`; U203, U301, U302, U303, U304 and U401.
- **Evidence:** H8 says “The module can also loop its own transmitter to its receiver, which measures the whole path.” In a transmit slot, TX_ON=1 and RX_ON=0: U202 feeds U203's RF1, U301 connects its input to R301 (49.9 Ω), both receive LNAs are disabled, LTC5510 EN=0 and TRF37D73 PWDN=1. In a receive slot the receiver turns on but PA_EN=0. There is no independent receiver-enable or loopback switch and no state in which the PA and receiver operate together. An antenna/external path can loop power, but that is not the claimed internal whole-path measurement.
- **Timing consequence:** The 5 ps claim therefore lacks the stated self-calibration evidence. The data sheets also do not provide the needed group-delay temperature coefficients for the limiters, LNAs, filters and PA. PE43711 alone specifies up to 48° relative phase across states (p.5, Table 3), equivalent to **23.0 ps at 5787.5 MHz**, so attenuator changes must be excluded after calibration.
- **Smallest fix:** Correct H8 and require an external known delay for the first-board calibration. Add PA_OUT/RX test points or a deliberately attenuated, independently controlled loop on the next revision; measure TX/RX differential delay over temperature and slot duty before claiming 5 ps. Freeze attenuator state during a calibrated flight.

### F10 — The shell's general tolerance does not hold INF-critical dimensions

- **Severity / confidence / question:** major; verified; D1/D2.
- **Place:** `mech/ORDER.md` tolerance setting and drawing notes; `mech/shell.py` `TOP_R`, `TOP_F`, `REAR`, `SHOULDER`, and the latch `prism` in `tray()` at x=41.8 mm.
- **Evidence:** The order permits ordinary ISO 2768 class m, stated as ±0.1 mm through 6 mm and ±0.2/±0.3 mm for the larger dimensions in `shell.py`. INF-8074i Table 1 requires latch-boss **Z = 0.45 ±0.05 mm** and **AF = 2.6 ±0.05 mm**. The drawn 0.45 mm post and 2.6 mm width can therefore be delivered at 0.55 mm and 2.70 mm, outside both allowed ranges. The same general tolerance exceeds **B = 8.6 ±0.1**, **C = 8.5 ±0.1**, **U = 41.8 ±0.15**, and **S = 45.0 ±0.2 mm**. A nominally correct CAD model can consequently be manufactured to the order and fail the agreement/latch. INF's AG latch-front radius requirement is also not called out; the generated latch face has no explicit radius operation.
- **Smallest fix:** Put explicit tolerances on every INF-critical feature in both PDF drawings and the shop notes: at least Z and AF ±0.05 mm, B/C ±0.1 mm, U ±0.15 mm and S ±0.2 mm; call out the AG radius and inspect these dimensions. Keep class m only for noncritical features. Test the first shell in a real cage before ordering more, as the existing order already recommends.

### F11 — Latch strength still needs a physical proof test

- **Severity / confidence / question:** note; suspected, no failure proven; D1/D3.
- **Place:** `mech/shell.py` `tray()`, latch `prism` at x=39.4–41.8, y=±1.3, z=−0.45…0.1 mm.
- **Evidence:** INF-8074i Table 2 requires 90–170 N retention without damage, while `shell.py` checks geometry only and no material allowable or strength calculation is supplied. The latch's narrow rear section is 0.22 mm², but it is **not** the sole load path: the trapezoidal boss also fuses to the tray over about `(2.6+0.4)/2×2.4 = 3.6 mm²`. Thus a rear-section-only shear calculation would be misleading and is not used to claim failure. The actual stress distribution, front radius and antenna torque remain unverified.
- **Smallest fix:** Add the AG front radius from F10 and proof-test a machined shell beyond 170 N, including repeated extraction and antenna-cable pulls. Use finite-element analysis if the first design must be accepted without destructive testing.

### F04 — Capacitors are not counted at effective value under bias

- **Severity / confidence / question:** minor (stability margin unproven); verified analysis omission; F1/A2.
- **Place:** C901, C904 and C905 at (5.8,0.4), (15.0,0.8), (16.6,0.8) mm; `gen/lib.py` `C_CODES`; `gen/circuit.py` `supplies()`.
- **Evidence:** These are 1 µF, 10 V, X5R 0201 capacitors (`GRM033R61A105ME44D`) used at 3.0–3.3 V. TPS7A2030 p.6, Recommended Operating Conditions notes 2–3 requires **0.47 µF effective** at both input and output, not merely nominal markings. No generator or simulation includes DC-bias, initial tolerance or temperature derating; all use `1u`. The supplied offline records contain no manufacturer bias curve from which to prove the minimum. The same omission affects PA/load-step calculations using 10 µF 0603 and 100 nF 0201 parts.
- **Smallest fix:** Obtain the exact stocked parts' bias/temperature data. Use larger packages/higher-voltage parts or parallel capacitors so C904/C905 remain ≥0.47 µF effective over all conditions; rerun inrush and PA-step budgets with effective values.

### F05 — PA thermal-pad stencil does not follow Qorvo

- **Severity / confidence / question:** minor; verified; C3/F2.
- **Place:** U202 at (39.2,2.75) mm; `hardware/lib/RabbitEars.pretty/QFN-20-1EP_4x4mm_P0.5mm_EP2.5x2.5mm.kicad_mod`, four unnamed paste pads.
- **Evidence:** The placed footprint has four 1.01 × 1.01 mm paste apertures at (±0.625,±0.625) mm. Qorvo TQP5525 p.10, “Stencil Aperture,” shows a **3×3** windowed array and gives the recommended metal/via pattern. The copper EP is the correct nominal 2.5 × 2.5 mm and has 25 ground vias, so this is a solder-volume/voiding mismatch, not a wrong pin map. It matters because the thermal model assumes a reliable paddle-to-board path.
- **Smallest fix:** Copy Qorvo p.10's peripheral metal and 3×3 stencil dimensions into a PA-specific footprint generated by `gen/footprints.py`; inspect the first panels' paddle solder and via filling.

### F06 — SMA shims and final jack retention are not fully specified

- **Severity / confidence / question:** minor; verified; D3/F2.
- **Place:** J2 at (53.3,0) mm; `mech/ORDER.md` “The small parts” and assembly steps 1–3; release “BY HAND AFTERWARDS.”
- **Evidence:** The jack is designed for a 1.57 mm board while the PCB is 1.0 mm. Both order documents require **0.57 mm shims** under the lower legs and say to order them separately, but there is no shim drawing, footprint outline, material, thickness tolerance or supplier/part number. The assembly instruction is only “finger tight and an eighth of a turn”; no controlled torque or vibration-retention check is specified. These omissions leave the required ground-leg seating, RF launch geometry and antenna-torque path to the assembler.
- **Smallest fix:** Add a dimensioned conductive shim drawing (or choose a jack for 1.0 mm), material/finish and tolerance to the release, plus the jack maker's recommended nut torque and a vibration check. Keep the existing instruction that the nut, not the solder joints, carries antenna loads.

### F07 — RX_ON is not defined with the control rail absent

- **Severity / confidence / question:** minor; verified; A1.
- **Place:** U502 pin 4, U203/U301 pin 6, U302/U303 enable via 47 Ω, U304 pin 5; `gen/circuit.py` `control()` and `receive()`.
- **Evidence:** With 3V0 absent but 3V3 present, the SN74LVC1G14 output is unpowered/high impedance. No resistor pulls RX_ON to a valid level, yet it drives both BGS12WN6 CTRL inputs (high must not exceed VDD), two LNA enables and the mixer EN. This violates the review group's “no input floats” rule and leaves switch/receiver state indeterminate. R504 already holds TX_ON/PA_EN low, so this does **not** establish an unwanted-radiation path and is not rated a blocker.
- **Smallest fix:** Add `R514 = 100 kΩ` from RX_ON to GND in `control()`. This selects the PA/50 Ω-load path and keeps the receiver off while U502 is unpowered, without driving any input above its absent 3V0 supply.

## 4. Section 7 answered by number

### A1 — Silence
The NOR/pull-resistor interlock is correct in the verified truth table: only ARM_N=0 and TX_DISABLE=0 enables the PA, while reset/brown-out defaults and R504 fail silent. The exceptions are F07 (RX_ON floats without 3V0, although PA_EN remains pulled off) and F03 (disabled-PA feedthrough is unspecified). A stuck I2C bus cannot disarm an already-armed module; H9's TX_DISABLE/rail-cut procedure is therefore essential.

### A2 — Supplies
The 10 nF CT gives about 3.9 ms/V at 5 V bias and roughly 6–7 mA capacitor-charging current, so live insertion is gentle. PA dropout remains a known failure: at 3.20 V the switch and simulated plane consume about 32 mV, leaving only 18 mV before ground/via/pour drops, and 3.135 V is already below TQP5525's 3.15 V minimum. F02 shows the power declaration is also exceeded, while F04 leaves LDO stability capacitance unproven.

### A3 — Power amplifier
Pin use, PA_EN thresholds, detector load, VCC bypassing and the two 220 pF/2 Ω de-Q networks match TQP5525 p.8; nominal RF input −10.6 dBm is far below its +5 dBm absolute maximum. F03 records that open/short ruggedness and disabled isolation are not specified, and F08 that stability is not demonstrated. F05 corrects the thermal-pad stencil to Qorvo's pattern.

### A4 — Receiver while sending
Using minimum 21 dB isolation per BGS12WN6 switch, nominal own-TX leakage is about −2 dBm at RX_1 and −23 dBm at disabled U302, safely below their +26/+10 dBm limits; another module at 1 m gives about −30 dBm at U302. Open/short reflected PA stress and the transition are not guaranteed by these 50 Ω numbers (F03). The delayed RX return prevents the receiver turning on before the PA's 0.8 µs maximum turn-off.

### A5 — Limiters
Both ONET8501P pin maps, RATE straps (11 GHz for U101, 2.2 GHz for U402), 1 nF offset capacitors and CML AC coupling are correct. Their shared 0x44 address is safe because U402 SCK is held high and its SDA has the documented internal 100 kΩ pull-up; ADS7128 DNP/DNP deliberately selects 0x10. U101 must be programmed for the intended output swing, and weak-signal U402 output is not always fully limited as quantified in Table 5.5.

### B1 — One-bit-pattern idea
The 5 Gb/s NRZ-image calculation and ideal-edge MSK mask regenerate as documented, but the best out-of-band case has only 0.9 dB margin before real edges/filter spread. F01 is fundamental: the 5362.5 MHz image is inside every filter and raises receive NF to 7.6 dB. Receive-slot 5575 MHz radiation through the disabled PA is not quantified (F03).

### B2 — Gain and stability
The stored closed-shell copper-only loops have at least 21 dB computed margin at the worst local LNA loop and more on long loops. That is useful but insufficient: F08 documents 50 Ω chip substitutions, no device S-parameters, no supply coupling and only a 5.0–6.5 GHz leak survey. Open-shell solving was started, but it was incomplete and is not evidence for the final verdict.

### B3 — Matches
Regenerated field results support the short RF links: worst listed interchip return loss is about −16 dB, jack launch −23.4 dB at 5787.5 MHz, and the zero-link mixer match is much better than the optional 0.8 nH/0.3 pF network. The 0.32/0.25 mm line recomputes to 50.3 Ω and the jack pad to 49.4 Ω. Actual chip/filter reflections and tolerance remain unmeasured, so these are not guaranteed matches.

### B4 — IF chain
The independent network run gives −1.8 dB at 212.5 MHz, about −16.9 dB at 325 MHz and −34.5 dB at 400 MHz, with the intended supply feeds and 3 dB pad. At the −60 dBm example the limiter sees about 37 mVpp and limits; at the 1 km budget it sees only about 1.8 mVpp and remains linear. F01, not the IF topology, is the verified NF failure.

### B5 — Picoseconds
F09 verifies that H8's claimed internal TX-to-RX calibration loop cannot operate in any implemented control state, and no adequate delay-temperature dataset exists. PE43711's 48° relative phase range is 23.0 ps at 5787.5 MHz, so its setting must remain fixed after calibration. A 5 ps claim therefore awaits external-loop and thermal measurements.

### B6 — Slot timing
PA turn-off ≤0.8 µs meets the 1 µs stop target, and switches take ≤0.22 µs. Worst 3 µs RX delay plus 0.6 µs mixer start fits H9's 4 µs receive hold-off; LNA start is ≤155 ns. IF-amplifier turn-off can overlap PA start by 1.4 µs, a small extra transient current not in the steady TX budget.

### C1 — RF/high-speed grounding and coupling
In1/In4 are continuous grounds, the PA has 25 ground vias and each LNA has three; the regenerated board reports 319 planned vias plus 61 stitching vias. Stored field results do not show a copper-only TX/RX loop closure. Real chip/supply/shell behaviour remains excluded as described in F08.

### C2 — Contacts, pairs and slow lines
All 20 contacts match INF-8074i Figure 3 in number, side, net and mating order; contact 9 is intentionally RS1. TD/RD have module-side AC coupling, top ground references except the short contact launch voids, and the 50.3 Ω nominal microstrip result is verified. In3 and bottom slow routing pass DRC without crossing the supply-only In2 layer.

### C3 — Land patterns
Every logical pin and all 136 pad-1 placements were checked against the supplied package/terminal drawings, including mirrored U401/U503 and the directional filters/balun. No wrong pin or reversed part was verified; D501 still requires the release's human preview because its rotation is not proven by pin number. F05 is the one concrete footprint mismatch: generic PA paste windowing rather than Qorvo's 3×3 array.

### C4 — Vias, contacts and finish
The release correctly asks for epoxy-filled/capped in-pad vias, a bare PA thermal patch, 1.0 mm thickness and a 0.3 mm ×45° double-sided bevel. ENIG is not INF's 0.38 µm hard-gold contact system and is suitable only for limited insertion cycles. No vias are in the sliding contact areas.

### D1 — Shell versus INF-8074i
Nominal shell dimensions follow the agreement's 13.6/8.6 mm cage front, 15.3 mm nose, 45 mm rear distance and latch placement. F10 shows that the general ISO 2768-m order nevertheless permits out-of-spec latch Z/AF and B/C/U/S dimensions. F11 requires a physical retention test rather than claiming strength from CAD.

### D2 — Milling
The STEP/PDF designs use machinable open pockets, 0.65–0.8 mm walls and blind M2 holes; thin-wall and thread capability must be confirmed with the shop. F10 requires explicit critical tolerances instead of generic class m. No undercut that obviously prevents milling was found in the source review, but toolpath verification was not checked with CAM.

### D3 — Assembly, mechanics, heat and leakage
The existing shell/copper geometry check found 13 close regions and none on a non-ground net; assembly order and PA thermal pad are essential, with an air gap being unacceptable in the thermal model. F06 leaves the required SMA shims and nut torque underspecified. Cage extraction, vibration, antenna pull, RF leakage through openings and thermal rise were not measured.

### E1 — Ordinary SFP host behaviour
The identity generator produces valid checksums and addresses are 0x10, 0x44, 0x48 and 0x50 without collision; MOD_ABS is grounded, TX_FAULT/LOS are open-drain, and contact 9 tolerates SFP+ RS1. Zero transceiver codes deliberately make ordinary switches reject the module, so it is not a plug-and-play fibre replacement. F02 shows that a host supporting it must also exceed the declared Level-II budget or the design must be limited.

### E2 — ECP5 host requirements
H1–H7 and H9 are plausible constraints, with H9 correctly covering receiver hold-off and reset disarming. H4 still needs a real CML-to-LVDS fanout/bias choice and proof of RXD_LDR bandwidth, and the host transmit PLL noise is unknown. H8's internal-loop statement is wrong for this netlist (F09).

### F1 — BOM
All 48 lines were compared with the offline JLCPCB records for exact MPN, value, package and stock; the passive voltage/current ratings are adequate for the placed DC use. F04 records unverified effective ceramic values, F05 the PA stencil, and F06 the separate jack/shim requirements. The 120 nH line was verified by Murata's R12 suffix because JLC's description omits its value.

### F2 — Assembly, panel and release
The complete offline release passes: 70.4 × 70 mm panel of two, 47 assembled codes, 264 placements per panel, rails/fiducials/tooling, 40 mouse bites and clean board/panel DRC. Both-side assembly and 0201 placement remain preview-sensitive, especially D501 and all directional parts; the jack, shims and depanel/sanding are manual. No live stock or web verification was possible.

### G1 — Is this the right first board?
The radio-head architecture is worth prototyping, but these files should not be released as a production-ready order. For the first four, add PA_OUT/RX test access, an external or independently controlled attenuated loop, current/thermal measurement points and options for LO/image/filter changes. Fix the concrete findings first and use the four boards for the missing RF, timing, stability and cage measurements.

### G2 — Document and source agreement
Regeneration confirms 136 parts, 96 nets and 48 order lines as documented. The material contradictions are F01 (reported 7.6 dB image-inclusive NF versus the 6 dB claim), F02 (Level II versus TX watts), and F09 (claimed internal loop versus control states). PLAN's opening status is stale where it says the shell is not designed; later sections and the CAD files supersede it.

### G3 — Blind fault-injection checks
Seven faults were planted only in the clone. Wrong PA supply and PA_EN wiring were caught by `gen/circuit.py`; reversed filters caused eight generator faults plus DRC/release failure; a PCB net rename caused short/mask/parity errors; synthetic metal over PA_IN was caught by `check_shell.py`. Removing one PA paddle via still passed DRC and `sim/heat.py` incorrectly kept its hard-coded 25-via result; changing ONET's typed minimum to 2.0 V also passed, proving the model cannot validate incorrect data-sheet entries. All source changes were restored and final DRC again reports zero violations, unconnected items and parity errors.

## 5. Section 4 verification tables

### 5.1 Every IC, filter, balun and switch pin
All 217 logical pins (including exposed pads and repeated references) are listed. Repeated physical ground/paste lands with the same logical pin are consolidated. Net names and sides come from the placed PCB, cross-checked to `hardware/checks/netlist.net`; requirements and viewpoints come from the supplied data sheets, not from the model checks.

| Ref.pin | Data-sheet name (top view unless noted) | PCB net | Required range / function | Verdict and source |
|---|---|---|---|---|
| U101.1 | GND | GND | Ground / board reliability as maker directs | OK — ONET8501P p.3 Fig.2/pin table; p.4 recommended conditions |
| U101.2 | DIN+ | TD_PA | 100 Ω differential input+ | OK — ONET8501P p.3 Fig.2/pin table; p.4 recommended conditions |
| U101.3 | DIN- | TD_NA | 100 Ω differential input− | OK — ONET8501P p.3 Fig.2/pin table; p.4 recommended conditions |
| U101.4 | GND | GND | Ground / board reliability as maker directs | OK — ONET8501P p.3 Fig.2/pin table; p.4 recommended conditions |
| U101.5 | COC1 | COC111 | 1 nF to COC2 for offset loop | OK — ONET8501P p.3 Fig.2/pin table; p.4 recommended conditions |
| U101.6 | COC2 | COC112 | 1 nF to COC1 for offset loop | OK — ONET8501P p.3 Fig.2/pin table; p.4 recommended conditions |
| U101.7 | DIS | CHAIN_OFF | High disables output; low enables | OK — ONET8501P p.3 Fig.2/pin table; p.4 recommended conditions |
| U101.8 | LOS | unconnected-(U101-LOS-Pad8) | Open-drain loss output; host pull-up / NC where unused | OK — ONET8501P p.3 Fig.2/pin table; p.4 recommended conditions |
| U101.9 | VCC | 3V0 | 2.95–3.6 V ONET; 2.8–5.0 V SKY; 3–3.45 V TRF; 1.65–5.5 V gates; 1.8–5.5 V EEPROM | OK — ONET8501P p.3 Fig.2/pin table; p.4 recommended conditions |
| U101.10 | DOUT- | PAT_N | CML output−, on-chip 50 Ω back termination | OK — ONET8501P p.3 Fig.2/pin table; p.4 recommended conditions |
| U101.11 | DOUT+ | PAT_P | CML output+, on-chip 50 Ω back termination | OK — ONET8501P p.3 Fig.2/pin table; p.4 recommended conditions |
| U101.12 | VCC | 3V0 | 2.95–3.6 V ONET; 2.8–5.0 V SKY; 3–3.45 V TRF; 1.65–5.5 V gates; 1.8–5.5 V EEPROM | OK — ONET8501P p.3 Fig.2/pin table; p.4 recommended conditions |
| U101.13 | RATE1 | 3V0 | RATE1,RATE0=10: 11 GHz; 00: 2.2 GHz | OK — ONET8501P p.3 Fig.2/pin table; p.4 recommended conditions |
| U101.14 | RATE0 | GND | RATE1,RATE0=10: 11 GHz; 00: 2.2 GHz | OK — ONET8501P p.3 Fig.2/pin table; p.4 recommended conditions |
| U101.15 | SCK | SCL | I2C clock; U402 held high to prevent writes | OK — ONET8501P p.3 Fig.2/pin table; p.4 recommended conditions |
| U101.16 | SDA | SDA | I2C data; host pull-up; U402 NC with SCK high | OK — ONET8501P p.3 Fig.2/pin table; p.4 recommended conditions |
| U101.17 | GND | GND | Ground / board reliability as maker directs | OK — ONET8501P p.3 Fig.2/pin table; p.4 recommended conditions |
| U102.1 | V_ENABLE | EN12 | On 2.5–3.5 V; off 0–0.2 V | OK — SKY65404-31 p.2 pin table; p.3 Tables 2–5; p.5 Fig.10 |
| U102.2 | GND | GND | Ground / board reliability as maker directs | OK — SKY65404-31 p.2 pin table; p.3 Tables 2–5; p.5 Fig.10 |
| U102.3 | RF_IN | CH_1A | 4.9–5.9 GHz; enabled abs max +1 dBm SKY; +5 dBm TQP | OK — SKY65404-31 p.2 pin table; p.3 Tables 2–5; p.5 Fig.10 |
| U102.4 | RF_OUT | CH_2 | Matched RF output | OK — SKY65404-31 p.2 pin table; p.3 Tables 2–5; p.5 Fig.10 |
| U102.5 | GND | GND | Ground / board reliability as maker directs | OK — SKY65404-31 p.2 pin table; p.3 Tables 2–5; p.5 Fig.10 |
| U102.6 | VCC | 3V0 | 2.95–3.6 V ONET; 2.8–5.0 V SKY; 3–3.45 V TRF; 1.65–5.5 V gates; 1.8–5.5 V EEPROM | OK — SKY65404-31 p.2 pin table; p.3 Tables 2–5; p.5 Fig.10 |
| U102.7 | GND | GND | Ground / board reliability as maker directs | OK — SKY65404-31 p.2 pin table; p.3 Tables 2–5; p.5 Fig.10 |
| U103.1 | V_ENABLE | EN13 | On 2.5–3.5 V; off 0–0.2 V | OK — SKY65404-31 p.2 pin table; p.3 Tables 2–5; p.5 Fig.10 |
| U103.2 | GND | GND | Ground / board reliability as maker directs | OK — SKY65404-31 p.2 pin table; p.3 Tables 2–5; p.5 Fig.10 |
| U103.3 | RF_IN | CH_3A | 4.9–5.9 GHz; enabled abs max +1 dBm SKY; +5 dBm TQP | OK — SKY65404-31 p.2 pin table; p.3 Tables 2–5; p.5 Fig.10 |
| U103.4 | RF_OUT | CH_4 | Matched RF output | OK — SKY65404-31 p.2 pin table; p.3 Tables 2–5; p.5 Fig.10 |
| U103.5 | GND | GND | Ground / board reliability as maker directs | OK — SKY65404-31 p.2 pin table; p.3 Tables 2–5; p.5 Fig.10 |
| U103.6 | VCC | 3V0 | 2.95–3.6 V ONET; 2.8–5.0 V SKY; 3–3.45 V TRF; 1.65–5.5 V gates; 1.8–5.5 V EEPROM | OK — SKY65404-31 p.2 pin table; p.3 Tables 2–5; p.5 Fig.10 |
| U103.7 | GND | GND | Ground / board reliability as maker directs | OK — SKY65404-31 p.2 pin table; p.3 Tables 2–5; p.5 Fig.10 |
| U201.1 | D0 | GND | Parallel bit unused in serial; grounded | OK — PE43711 p.3 Table 2; pin-configuration table; p.12 power-up settings |
| U201.2 | VDD | 3V0 | 2.3–5.5 V PE43711; 1.65–3.6 V BGS12WN6 | OK — PE43711 p.3 Table 2; pin-configuration table; p.12 power-up settings |
| U201.3 | P/S | 3V0 | High selects serial interface | OK — PE43711 p.3 Table 2; pin-configuration table; p.12 power-up settings |
| U201.4 | GND | GND | Ground / board reliability as maker directs | OK — PE43711 p.3 Table 2; pin-configuration table; p.12 power-up settings |
| U201.5 | RF1 | TX_1 | Switch throw 1; no DC | OK — PE43711 p.3 Table 2; pin-configuration table; p.12 power-up settings |
| U201.6 | GND | GND | Ground / board reliability as maker directs | OK — PE43711 p.3 Table 2; pin-configuration table; p.12 power-up settings |
| U201.7 | GND | GND | Ground / board reliability as maker directs | OK — PE43711 p.3 Table 2; pin-configuration table; p.12 power-up settings |
| U201.8 | GND | GND | Ground / board reliability as maker directs | OK — PE43711 p.3 Table 2; pin-configuration table; p.12 power-up settings |
| U201.9 | GND | GND | Ground / board reliability as maker directs | OK — PE43711 p.3 Table 2; pin-configuration table; p.12 power-up settings |
| U201.10 | GND | GND | Ground / board reliability as maker directs | OK — PE43711 p.3 Table 2; pin-configuration table; p.12 power-up settings |
| U201.11 | GND | GND | Ground / board reliability as maker directs | OK — PE43711 p.3 Table 2; pin-configuration table; p.12 power-up settings |
| U201.12 | GND | GND | Ground / board reliability as maker directs | OK — PE43711 p.3 Table 2; pin-configuration table; p.12 power-up settings |
| U201.13 | GND | GND | Ground / board reliability as maker directs | OK — PE43711 p.3 Table 2; pin-configuration table; p.12 power-up settings |
| U201.14 | RF2 | TX_2 | Switch throw 2; no DC | OK — PE43711 p.3 Table 2; pin-configuration table; p.12 power-up settings |
| U201.15 | GND | GND | Ground / board reliability as maker directs | OK — PE43711 p.3 Table 2; pin-configuration table; p.12 power-up settings |
| U201.16 | LE | ATT_LE | Serial latch; pull low at rest | OK — PE43711 p.3 Table 2; pin-configuration table; p.12 power-up settings |
| U201.17 | CLK | ATT_CLK | Serial clock; pull low at rest | OK — PE43711 p.3 Table 2; pin-configuration table; p.12 power-up settings |
| U201.18 | SI | ATT_SI | Serial data; pull low at rest | OK — PE43711 p.3 Table 2; pin-configuration table; p.12 power-up settings |
| U201.19 | C16 | GND | Parallel bit unused in serial; grounded | OK — PE43711 p.3 Table 2; pin-configuration table; p.12 power-up settings |
| U201.20 | C8 | GND | Parallel bit unused in serial; grounded | OK — PE43711 p.3 Table 2; pin-configuration table; p.12 power-up settings |
| U201.21 | C4 | GND | Parallel bit unused in serial; grounded | OK — PE43711 p.3 Table 2; pin-configuration table; p.12 power-up settings |
| U201.22 | C2 | GND | Parallel bit unused in serial; grounded | OK — PE43711 p.3 Table 2; pin-configuration table; p.12 power-up settings |
| U201.23 | C1 | GND | Parallel bit unused in serial; grounded | OK — PE43711 p.3 Table 2; pin-configuration table; p.12 power-up settings |
| U201.24 | C0.5 | GND | Parallel bit unused in serial; grounded | OK — PE43711 p.3 Table 2; pin-configuration table; p.12 power-up settings |
| U201.25 | GND | GND | Ground / board reliability as maker directs | OK — PE43711 p.3 Table 2; pin-configuration table; p.12 power-up settings |
| U202.1 | GND | GND | Ground / board reliability as maker directs | OK — TQP5525 p.2 DC table; p.3 electrical table; p.8 application circuit |
| U202.2 | GND | GND | Ground / board reliability as maker directs | OK — TQP5525 p.2 DC table; p.3 electrical table; p.8 application circuit |
| U202.3 | RF_IN | PA_IN | 4.9–5.9 GHz; enabled abs max +1 dBm SKY; +5 dBm TQP | OK — TQP5525 p.2 DC table; p.3 electrical table; p.8 application circuit |
| U202.4 | GND | GND | Ground / board reliability as maker directs | OK — TQP5525 p.2 DC table; p.3 electrical table; p.8 application circuit |
| U202.5 | PA_EN | TX_ON | High 1.8 V…VCC1; low 0…0.45 V | OK — TQP5525 p.2 DC table; p.3 electrical table; p.8 application circuit |
| U202.6 | GND | GND | Ground / board reliability as maker directs | OK — TQP5525 p.2 DC table; p.3 electrical table; p.8 application circuit |
| U202.7 | DET_ALT | unconnected-(U202-DET_ALT-Pad7) | Not used at 3.3 V; NC | OK — TQP5525 p.2 DC table; p.3 electrical table; p.8 application circuit |
| U202.8 | GND | GND | Ground / board reliability as maker directs | OK — TQP5525 p.2 DC table; p.3 electrical table; p.8 application circuit |
| U202.9 | VCC3 | 3V3 | 3.15–5.25 V TQP5525 | OK — TQP5525 p.2 DC table; p.3 electrical table; p.8 application circuit |
| U202.10 | DET | PA_DET | Detector output; 27 kΩ and 220 pF to GND | OK — TQP5525 p.2 DC table; p.3 electrical table; p.8 application circuit |
| U202.11 | GND | GND | Ground / board reliability as maker directs | OK — TQP5525 p.2 DC table; p.3 electrical table; p.8 application circuit |
| U202.12 | GND | GND | Ground / board reliability as maker directs | OK — TQP5525 p.2 DC table; p.3 electrical table; p.8 application circuit |
| U202.13 | RF_OUT | PA_OUT | Matched RF output | OK — TQP5525 p.2 DC table; p.3 electrical table; p.8 application circuit |
| U202.14 | GND | GND | Ground / board reliability as maker directs | OK — TQP5525 p.2 DC table; p.3 electrical table; p.8 application circuit |
| U202.15 | GND | GND | Ground / board reliability as maker directs | OK — TQP5525 p.2 DC table; p.3 electrical table; p.8 application circuit |
| U202.16 | GND | GND | Ground / board reliability as maker directs | OK — TQP5525 p.2 DC table; p.3 electrical table; p.8 application circuit |
| U202.17 | GND | GND | Ground / board reliability as maker directs | OK — TQP5525 p.2 DC table; p.3 electrical table; p.8 application circuit |
| U202.18 | VCC3 | 3V3 | 3.15–5.25 V TQP5525 | OK — TQP5525 p.2 DC table; p.3 electrical table; p.8 application circuit |
| U202.19 | VCC2 | 3V3 | 3.15–5.25 V TQP5525; 3.1–3.5 V LTC5510 | OK — TQP5525 p.2 DC table; p.3 electrical table; p.8 application circuit |
| U202.20 | VCC1 | 3V3 | 3.15–5.25 V TQP5525; 3.1–3.5 V LTC5510 | OK — TQP5525 p.2 DC table; p.3 electrical table; p.8 application circuit |
| U202.21 | GND | GND | Ground / board reliability as maker directs | OK — TQP5525 p.2 DC table; p.3 electrical table; p.8 application circuit |
| U203.1 | RF2 | RX_1 | Switch throw 2; no DC | OK — BGS12WN6 p.2 Table 1; p.3 Tables 2–3; p.9 Fig.2/Table 11 |
| U203.2 | GND | GND | Ground / board reliability as maker directs | OK — BGS12WN6 p.2 Table 1; p.3 Tables 2–3; p.9 Fig.2/Table 11 |
| U203.3 | RF1 | PA_SW | Switch throw 1; no DC | OK — BGS12WN6 p.2 Table 1; p.3 Tables 2–3; p.9 Fig.2/Table 11 |
| U203.4 | VDD | 3V0 | 2.3–5.5 V PE43711; 1.65–3.6 V BGS12WN6 | OK — BGS12WN6 p.2 Table 1; p.3 Tables 2–3; p.9 Fig.2/Table 11 |
| U203.5 | RFIN | ANT_1 | Switch/mixer/IF RF input; no DC on BGS | OK — BGS12WN6 p.2 Table 1; p.3 Tables 2–3; p.9 Fig.2/Table 11 |
| U203.6 | CTRL | RX_ON | High 1.0 V…VDD; low −0.3…0.45 V | OK — BGS12WN6 p.2 Table 1; p.3 Tables 2–3; p.9 Fig.2/Table 11 |
| U301.1 | RF2 | RX_2 | Switch throw 2; no DC | OK — BGS12WN6 p.2 Table 1; p.3 Tables 2–3; p.9 Fig.2/Table 11 |
| U301.2 | GND | GND | Ground / board reliability as maker directs | OK — BGS12WN6 p.2 Table 1; p.3 Tables 2–3; p.9 Fig.2/Table 11 |
| U301.3 | RF1 | RX_LOAD | Switch throw 1; no DC | OK — BGS12WN6 p.2 Table 1; p.3 Tables 2–3; p.9 Fig.2/Table 11 |
| U301.4 | VDD | 3V0 | 2.3–5.5 V PE43711; 1.65–3.6 V BGS12WN6 | OK — BGS12WN6 p.2 Table 1; p.3 Tables 2–3; p.9 Fig.2/Table 11 |
| U301.5 | RFIN | RX_1 | Switch/mixer/IF RF input; no DC on BGS | OK — BGS12WN6 p.2 Table 1; p.3 Tables 2–3; p.9 Fig.2/Table 11 |
| U301.6 | CTRL | RX_ON | High 1.0 V…VDD; low −0.3…0.45 V | OK — BGS12WN6 p.2 Table 1; p.3 Tables 2–3; p.9 Fig.2/Table 11 |
| U302.1 | V_ENABLE | EN32 | On 2.5–3.5 V; off 0–0.2 V | OK — SKY65404-31 p.2 pin table; p.3 Tables 2–5; p.5 Fig.10 |
| U302.2 | GND | GND | Ground / board reliability as maker directs | OK — SKY65404-31 p.2 pin table; p.3 Tables 2–5; p.5 Fig.10 |
| U302.3 | RF_IN | RX_3 | 4.9–5.9 GHz; enabled abs max +1 dBm SKY; +5 dBm TQP | OK — SKY65404-31 p.2 pin table; p.3 Tables 2–5; p.5 Fig.10 |
| U302.4 | RF_OUT | RX_4 | Matched RF output | OK — SKY65404-31 p.2 pin table; p.3 Tables 2–5; p.5 Fig.10 |
| U302.5 | GND | GND | Ground / board reliability as maker directs | OK — SKY65404-31 p.2 pin table; p.3 Tables 2–5; p.5 Fig.10 |
| U302.6 | VCC | 3V0 | 2.95–3.6 V ONET; 2.8–5.0 V SKY; 3–3.45 V TRF; 1.65–5.5 V gates; 1.8–5.5 V EEPROM | OK — SKY65404-31 p.2 pin table; p.3 Tables 2–5; p.5 Fig.10 |
| U302.7 | GND | GND | Ground / board reliability as maker directs | OK — SKY65404-31 p.2 pin table; p.3 Tables 2–5; p.5 Fig.10 |
| U303.1 | V_ENABLE | EN33 | On 2.5–3.5 V; off 0–0.2 V | OK — SKY65404-31 p.2 pin table; p.3 Tables 2–5; p.5 Fig.10 |
| U303.2 | GND | GND | Ground / board reliability as maker directs | OK — SKY65404-31 p.2 pin table; p.3 Tables 2–5; p.5 Fig.10 |
| U303.3 | RF_IN | RX_5A | 4.9–5.9 GHz; enabled abs max +1 dBm SKY; +5 dBm TQP | OK — SKY65404-31 p.2 pin table; p.3 Tables 2–5; p.5 Fig.10 |
| U303.4 | RF_OUT | RX_6 | Matched RF output | OK — SKY65404-31 p.2 pin table; p.3 Tables 2–5; p.5 Fig.10 |
| U303.5 | GND | GND | Ground / board reliability as maker directs | OK — SKY65404-31 p.2 pin table; p.3 Tables 2–5; p.5 Fig.10 |
| U303.6 | VCC | 3V0 | 2.95–3.6 V ONET; 2.8–5.0 V SKY; 3–3.45 V TRF; 1.65–5.5 V gates; 1.8–5.5 V EEPROM | OK — SKY65404-31 p.2 pin table; p.3 Tables 2–5; p.5 Fig.10 |
| U303.7 | GND | GND | Ground / board reliability as maker directs | OK — SKY65404-31 p.2 pin table; p.3 Tables 2–5; p.5 Fig.10 |
| U304.1 | TEMP | unconnected-(U304-TEMP-Pad1) | Temperature diode; NC allowed | OK — LTC5510 p.2 limits/pinout; p.12 pin functions; pp.17–19 applications; p.26 |
| U304.2 | IN+ | MIX_P | Mixer RF+, DC block required | OK — LTC5510 p.2 limits/pinout; p.12 pin functions; pp.17–19 applications; p.26 |
| U304.3 | IN- | MIX_N | Mixer RF−, DC block required | OK — LTC5510 p.2 limits/pinout; p.12 pin functions; pp.17–19 applications; p.26 |
| U304.4 | LGND | GND | LGND / intended analog or logic function | OK — LTC5510 p.2 limits/pinout; p.12 pin functions; pp.17–19 applications; p.26 |
| U304.5 | EN | RX_ON | High >0.9 V TPS7A20; >1.8 V LTC5510; low <0.3/0.5 V respectively | OK — LTC5510 p.2 limits/pinout; p.12 pin functions; pp.17–19 applications; p.26 |
| U304.6 | VCC1 | 3V3_RX | 3.15–5.25 V TQP5525; 3.1–3.5 V LTC5510 | OK — LTC5510 p.2 limits/pinout; p.12 pin functions; pp.17–19 applications; p.26 |
| U304.7 | VCC2 | 3V3_RX | 3.15–5.25 V TQP5525; 3.1–3.5 V LTC5510 | OK — LTC5510 p.2 limits/pinout; p.12 pin functions; pp.17–19 applications; p.26 |
| U304.8 | IADJ | IADJ | 1 kΩ to GND for 3.3 V / 94 mA | OK — LTC5510 p.2 limits/pinout; p.12 pin functions; pp.17–19 applications; p.26 |
| U304.9 | GND | GND | Ground / board reliability as maker directs | OK — LTC5510 p.2 limits/pinout; p.12 pin functions; pp.17–19 applications; p.26 |
| U304.10 | OUT- | IF_N | Open-collector IF−; supply feed required | OK — LTC5510 p.2 limits/pinout; p.12 pin functions; pp.17–19 applications; p.26 |
| U304.11 | OUT+ | IF_P | Open-collector IF+; supply feed required | OK — LTC5510 p.2 limits/pinout; p.12 pin functions; pp.17–19 applications; p.26 |
| U304.12 | GND | GND | Ground / board reliability as maker directs | OK — LTC5510 p.2 limits/pinout; p.12 pin functions; pp.17–19 applications; p.26 |
| U304.13 | GND | GND | Ground / board reliability as maker directs | OK — LTC5510 p.2 limits/pinout; p.12 pin functions; pp.17–19 applications; p.26 |
| U304.14 | LO- | LO_N | LO−, AC grounded as application | OK — LTC5510 p.2 limits/pinout; p.12 pin functions; pp.17–19 applications; p.26 |
| U304.15 | LO+ | LO_P | LO+, DC block; ≤+10 dBm | OK — LTC5510 p.2 limits/pinout; p.12 pin functions; pp.17–19 applications; p.26 |
| U304.16 | GND | GND | Ground / board reliability as maker directs | OK — LTC5510 p.2 limits/pinout; p.12 pin functions; pp.17–19 applications; p.26 |
| U304.17 | GND | GND | Ground / board reliability as maker directs | OK — LTC5510 p.2 limits/pinout; p.12 pin functions; pp.17–19 applications; p.26 |
| U401.1 | VCC | 3V3_RX | 2.95–3.6 V ONET; 2.8–5.0 V SKY; 3–3.45 V TRF; 1.65–5.5 V gates; 1.8–5.5 V EEPROM | OK — TRF37D73 p.3 pin table; p.4 §6.1; p.5 §6.3–6.4 |
| U401.2 | RFIN | IF_5 | Switch/mixer/IF RF input; no DC on BGS | OK — TRF37D73 p.3 pin table; p.4 §6.1; p.5 §6.3–6.4 |
| U401.3 | NC (ground recommended) | GND | Ground / board reliability as maker directs | OK — TRF37D73 p.3 pin table; p.4 §6.1; p.5 §6.3–6.4 |
| U401.4 | NC (ground recommended) | GND | Ground / board reliability as maker directs | OK — TRF37D73 p.3 pin table; p.4 §6.1; p.5 §6.3–6.4 |
| U401.5 | PWDN | TX_ON | High disables; low enables; internal pull-down | OK — TRF37D73 p.3 pin table; p.4 §6.1; p.5 §6.3–6.4 |
| U401.6 | NC (ground recommended) | GND | Ground / board reliability as maker directs | OK — TRF37D73 p.3 pin table; p.4 §6.1; p.5 §6.3–6.4 |
| U401.7 | RFOUT | IF_6 | IF output with 470 nH supply feed | OK — TRF37D73 p.3 pin table; p.4 §6.1; p.5 §6.3–6.4 |
| U401.8 | NC (ground recommended) | GND | Ground / board reliability as maker directs | OK — TRF37D73 p.3 pin table; p.4 §6.1; p.5 §6.3–6.4 |
| U401.9 | GND | GND | Ground / board reliability as maker directs | OK — TRF37D73 p.3 pin table; p.4 §6.1; p.5 §6.3–6.4 |
| U402.1 | GND | GND | Ground / board reliability as maker directs | OK — ONET8501P p.3 Fig.2/pin table; p.4 recommended conditions |
| U402.2 | DIN+ | LIM_P | 100 Ω differential input+ | OK — ONET8501P p.3 Fig.2/pin table; p.4 recommended conditions |
| U402.3 | DIN- | LIM_N | 100 Ω differential input− | OK — ONET8501P p.3 Fig.2/pin table; p.4 recommended conditions |
| U402.4 | GND | GND | Ground / board reliability as maker directs | OK — ONET8501P p.3 Fig.2/pin table; p.4 recommended conditions |
| U402.5 | COC1 | COC421 | 1 nF to COC2 for offset loop | OK — ONET8501P p.3 Fig.2/pin table; p.4 recommended conditions |
| U402.6 | COC2 | COC422 | 1 nF to COC1 for offset loop | OK — ONET8501P p.3 Fig.2/pin table; p.4 recommended conditions |
| U402.7 | DIS | GND | High disables output; low enables | OK — ONET8501P p.3 Fig.2/pin table; p.4 recommended conditions |
| U402.8 | LOS | LOS | Open-drain loss output; host pull-up / NC where unused | OK — ONET8501P p.3 Fig.2/pin table; p.4 recommended conditions |
| U402.9 | VCC | 3V3_LIM | 2.95–3.6 V ONET; 2.8–5.0 V SKY; 3–3.45 V TRF; 1.65–5.5 V gates; 1.8–5.5 V EEPROM | OK — ONET8501P p.3 Fig.2/pin table; p.4 recommended conditions |
| U402.10 | DOUT- | RDL_N | CML output−, on-chip 50 Ω back termination | OK — ONET8501P p.3 Fig.2/pin table; p.4 recommended conditions |
| U402.11 | DOUT+ | RDL_P | CML output+, on-chip 50 Ω back termination | OK — ONET8501P p.3 Fig.2/pin table; p.4 recommended conditions |
| U402.12 | VCC | 3V3_LIM | 2.95–3.6 V ONET; 2.8–5.0 V SKY; 3–3.45 V TRF; 1.65–5.5 V gates; 1.8–5.5 V EEPROM | OK — ONET8501P p.3 Fig.2/pin table; p.4 recommended conditions |
| U402.13 | RATE1 | GND | RATE1,RATE0=10: 11 GHz; 00: 2.2 GHz | OK — ONET8501P p.3 Fig.2/pin table; p.4 recommended conditions |
| U402.14 | RATE0 | GND | RATE1,RATE0=10: 11 GHz; 00: 2.2 GHz | OK — ONET8501P p.3 Fig.2/pin table; p.4 recommended conditions |
| U402.15 | SCK | 3V3_LIM | I2C clock; U402 held high to prevent writes | OK — ONET8501P p.3 Fig.2/pin table; p.4 recommended conditions |
| U402.16 | SDA | unconnected-(U402-SDA-Pad16) | I2C data; host pull-up; U402 NC with SCK high | OK — ONET8501P p.3 Fig.2/pin table; p.4 recommended conditions |
| U402.17 | GND | GND | Ground / board reliability as maker directs | OK — ONET8501P p.3 Fig.2/pin table; p.4 recommended conditions |
| U501.1 | A | TX_DISABLE | Logic input; 5.5 V tolerant LVC | OK — SN74LVC1G02 pin table and recommended operating conditions |
| U501.2 | B | ARM_N | Logic input; 5.5 V tolerant LVC | OK — SN74LVC1G02 pin table and recommended operating conditions |
| U501.3 | GND | GND | Ground / board reliability as maker directs | OK — SN74LVC1G02 pin table and recommended operating conditions |
| U501.4 | Y | TX_ON | Logic output | OK — SN74LVC1G02 pin table and recommended operating conditions |
| U501.5 | VCC | 3V0 | 2.95–3.6 V ONET; 2.8–5.0 V SKY; 3–3.45 V TRF; 1.65–5.5 V gates; 1.8–5.5 V EEPROM | OK — SN74LVC1G02 pin table and recommended operating conditions |
| U502.1 | NC | unconnected-(U502-NC-Pad1) | No connect; grounding permitted only where maker recommends | OK — SN74LVC1G14 pin table and recommended operating conditions |
| U502.2 | A | RX_WAIT | Logic input; 5.5 V tolerant LVC | OK — SN74LVC1G14 pin table and recommended operating conditions |
| U502.3 | GND | GND | Ground / board reliability as maker directs | OK — SN74LVC1G14 pin table and recommended operating conditions |
| U502.4 | Y | RX_ON | Logic output | OK — SN74LVC1G14 pin table and recommended operating conditions |
| U502.5 | VCC | 3V0 | 2.95–3.6 V ONET; 2.8–5.0 V SKY; 3–3.45 V TRF; 1.65–5.5 V gates; 1.8–5.5 V EEPROM | OK — SN74LVC1G14 pin table and recommended operating conditions |
| U503.1 | IO2 | CHAIN_OFF | ADC/GPIO; CHAIN_OFF | OK — ADS7128 p.4 pin table; p.16 Table 2; §8.4.1 power-up/reset |
| U503.2 | IO3 | ATT_LE | ADC/GPIO; attenuator LE | OK — ADS7128 p.4 pin table; p.16 Table 2; §8.4.1 power-up/reset |
| U503.3 | IO4 | ATT_CLK | ADC/GPIO; attenuator CLK | OK — ADS7128 p.4 pin table; p.16 Table 2; §8.4.1 power-up/reset |
| U503.4 | IO5 | ATT_SI | ADC/GPIO; attenuator SI | OK — ADS7128 p.4 pin table; p.16 Table 2; §8.4.1 power-up/reset |
| U503.5 | IO6 | RATE_SEL_S | ADC input; RATE_SEL via 10 kΩ | OK — ADS7128 p.4 pin table; p.16 Table 2; §8.4.1 power-up/reset |
| U503.6 | IO7 | TX_ON_S | ADC input; TX_ON via 10 kΩ | OK — ADS7128 p.4 pin table; p.16 Table 2; §8.4.1 power-up/reset |
| U503.7 | AVDD | 3V0 | 2.35–5.5 V | OK — ADS7128 p.4 pin table; p.16 Table 2; §8.4.1 power-up/reset |
| U503.8 | DECAP | DECAP | 1 µF to GND | OK — ADS7128 p.4 pin table; p.16 Table 2; §8.4.1 power-up/reset |
| U503.9 | GND | GND | Ground / board reliability as maker directs | OK — ADS7128 p.4 pin table; p.16 Table 2; §8.4.1 power-up/reset |
| U503.10 | DVDD | 3V0 | 2.35–5.5 V | OK — ADS7128 p.4 pin table; p.16 Table 2; §8.4.1 power-up/reset |
| U503.11 | ADDR | unconnected-(U503-ADDR-Pad11) | Both address resistors DNP selects 0x10 | OK: DNP/DNP is a defined 0x10 selection — ADS7128 p.4 pin table; p.16 Table 2; §8.4.1 power-up/reset |
| U503.12 | ALERT | unconnected-(U503-ALERT-Pad12) | Open-drain alert; NC here / host pull-up for TMP117 | OK — ADS7128 p.4 pin table; p.16 Table 2; §8.4.1 power-up/reset |
| U503.13 | SCL | SCL | I2C clock; host pull-up | OK — ADS7128 p.4 pin table; p.16 Table 2; §8.4.1 power-up/reset |
| U503.14 | SDA | SDA | I2C data; host pull-up; U402 NC with SCK high | OK — ADS7128 p.4 pin table; p.16 Table 2; §8.4.1 power-up/reset |
| U503.15 | IO0 | PA_DET | ADC/GPIO; PA detector input | OK — ADS7128 p.4 pin table; p.16 Table 2; §8.4.1 power-up/reset |
| U503.16 | IO1 | ARM_N | ADC/GPIO; ARM_N | OK — ADS7128 p.4 pin table; p.16 Table 2; §8.4.1 power-up/reset |
| U503.17 | GND | GND | Ground / board reliability as maker directs | OK — ADS7128 p.4 pin table; p.16 Table 2; §8.4.1 power-up/reset |
| U504.1 | SCL | SCL | I2C clock; host pull-up | OK — AT24C02M5 p.2 Fig.1-1/Table 1-1; recommended conditions |
| U504.2 | GND | GND | Ground / board reliability as maker directs | OK — AT24C02M5 p.2 Fig.1-1/Table 1-1; recommended conditions |
| U504.3 | SDA | SDA | I2C data; host pull-up; U402 NC with SCK high | OK — AT24C02M5 p.2 Fig.1-1/Table 1-1; recommended conditions |
| U504.4 | VCC | 3V0 | 2.95–3.6 V ONET; 2.8–5.0 V SKY; 3–3.45 V TRF; 1.65–5.5 V gates; 1.8–5.5 V EEPROM | OK — AT24C02M5 p.2 Fig.1-1/Table 1-1; recommended conditions |
| U504.5 | WP | EE_WP | High write-protects; TP501 can ground to program | OK — AT24C02M5 p.2 Fig.1-1/Table 1-1; recommended conditions |
| U505.1 | SCL | SCL | I2C clock; host pull-up | OK — TMP117 Table 5-1; I2C address and ALERT sections |
| U505.2 | GND | GND | Ground / board reliability as maker directs | OK — TMP117 Table 5-1; I2C address and ALERT sections |
| U505.3 | ALERT | TX_FAULT | Open-drain alert; NC here / host pull-up for TMP117 | OK — TMP117 Table 5-1; I2C address and ALERT sections |
| U505.4 | ADD0 | GND | GND selects 0x48 | OK — TMP117 Table 5-1; I2C address and ALERT sections |
| U505.5 | V+ | 3V0 | 1.8–5.5 V | OK — TMP117 Table 5-1; I2C address and ALERT sections |
| U505.6 | SDA | SDA | I2C data; host pull-up; U402 NC with SCK high | OK — TMP117 Table 5-1; I2C address and ALERT sections |
| U505.7 | GND | GND | Ground / board reliability as maker directs | OK — TMP117 Table 5-1; I2C address and ALERT sections |
| U901.1 | VIN | VHOST | 0.8 V to VBIAS | OK — TPS22965 p.3 pin table; p.4 §7.3; p.16 application information |
| U901.2 | VIN | VHOST | 0.8 V to VBIAS | OK — TPS22965 p.3 pin table; p.4 §7.3; p.16 application information |
| U901.3 | ON | VHOST | High >1.2 V; must not float | OK — TPS22965 p.3 pin table; p.4 §7.3; p.16 application information |
| U901.4 | VBIAS | VHOST | 2.5–5.7 V | OK — TPS22965 p.3 pin table; p.4 §7.3; p.16 application information |
| U901.5 | GND | GND | Ground / board reliability as maker directs | OK — TPS22965 p.3 pin table; p.4 §7.3; p.16 application information |
| U901.6 | CT | SS | 10 nF slew-rate capacitor to GND | OK — TPS22965 p.3 pin table; p.4 §7.3; p.16 application information |
| U901.7 | VOUT | 3V3 | VOUT / intended analog or logic function | OK — TPS22965 p.3 pin table; p.4 §7.3; p.16 application information |
| U901.8 | VOUT | 3V3 | VOUT / intended analog or logic function | OK — TPS22965 p.3 pin table; p.4 §7.3; p.16 application information |
| U901.9 | GND | GND | Ground / board reliability as maker directs | OK — TPS22965 p.3 pin table; p.4 §7.3; p.16 application information |
| U902.1 | IN | 3V3 | Filter input / supply input according to reference | OK — TPS7A2030 pin table; p.6 recommended conditions notes 2–3 |
| U902.2 | GND | GND | Ground / board reliability as maker directs | OK — TPS7A2030 pin table; p.6 recommended conditions notes 2–3 |
| U902.3 | EN | 3V3 | High >0.9 V TPS7A20; >1.8 V LTC5510; low <0.3/0.5 V respectively | OK — TPS7A2030 pin table; p.6 recommended conditions notes 2–3 |
| U902.4 | NC | unconnected-(U902-NC-Pad4) | No connect; grounding permitted only where maker recommends | OK — TPS7A2030 pin table; p.6 recommended conditions notes 2–3 |
| U902.5 | OUT | 3V0 | Filter output / regulated output according to reference | OK — TPS7A2030 pin table; p.6 recommended conditions notes 2–3 |
| FL101.1 | IN | PAT_1 | Filter input / supply input according to reference | OK: pin map and direction match bottom-view terminal table — DEA165538BT-2236B1-H p.1 shapes/terminal functions (top and bottom views) |
| FL101.2 | GND | GND | Ground / board reliability as maker directs | OK: pin map and direction match bottom-view terminal table — DEA165538BT-2236B1-H p.1 shapes/terminal functions (top and bottom views) |
| FL101.3 | OUT | CH_1 | Filter output / regulated output according to reference | OK: pin map and direction match bottom-view terminal table — DEA165538BT-2236B1-H p.1 shapes/terminal functions (top and bottom views) |
| FL102.1 | IN | CH_2A | Filter input / supply input according to reference | OK: pin map and direction match bottom-view terminal table — DEA165538BT-2236B1-H p.1 shapes/terminal functions (top and bottom views) |
| FL102.2 | GND | GND | Ground / board reliability as maker directs | OK: pin map and direction match bottom-view terminal table — DEA165538BT-2236B1-H p.1 shapes/terminal functions (top and bottom views) |
| FL102.3 | OUT | CH_3 | Filter output / regulated output according to reference | OK: pin map and direction match bottom-view terminal table — DEA165538BT-2236B1-H p.1 shapes/terminal functions (top and bottom views) |
| FL201.1 | IN | ANT_1 | Filter input / supply input according to reference | OK: pin map and direction match bottom-view terminal table — DEA165538BT-2263A1-H shapes/terminal functions and electrical table |
| FL201.2 | GND | GND | Ground / board reliability as maker directs | OK: pin map and direction match bottom-view terminal table — DEA165538BT-2263A1-H shapes/terminal functions and electrical table |
| FL201.3 | OUT | ANT | Filter output / regulated output according to reference | OK: pin map and direction match bottom-view terminal table — DEA165538BT-2263A1-H shapes/terminal functions and electrical table |
| FL301.1 | IN | RX_4A | Filter input / supply input according to reference | OK: pin map and direction match bottom-view terminal table — DEA165538BT-2236B1-H p.1 shapes/terminal functions (top and bottom views) |
| FL301.2 | GND | GND | Ground / board reliability as maker directs | OK: pin map and direction match bottom-view terminal table — DEA165538BT-2236B1-H p.1 shapes/terminal functions (top and bottom views) |
| FL301.3 | OUT | RX_5 | Filter output / regulated output according to reference | OK: pin map and direction match bottom-view terminal table — DEA165538BT-2236B1-H p.1 shapes/terminal functions (top and bottom views) |
| T301.1 | UNBAL | RX_7 | 50 Ω unbalanced port | OK — HHM1752A2 p.1 shapes/terminal functions (top and bottom views) |
| T301.2 | GND | GND | Ground / board reliability as maker directs | OK — HHM1752A2 p.1 shapes/terminal functions (top and bottom views) |
| T301.3 | BAL1 | MB_N | 200 Ω balanced leg 1 | OK — HHM1752A2 p.1 shapes/terminal functions (top and bottom views) |
| T301.4 | BAL2 | MB_P | 200 Ω balanced leg 2 | OK — HHM1752A2 p.1 shapes/terminal functions (top and bottom views) |
| T301.5 | GND | GND | Ground / board reliability as maker directs | OK — HHM1752A2 p.1 shapes/terminal functions (top and bottom views) |
| T301.6 | NC | unconnected-(T301-NC-Pad6) | No connect; grounding permitted only where maker recommends | OK — HHM1752A2 p.1 shapes/terminal functions (top and bottom views) |

### 5.2 Pad 1 and orientation
| Ref | Value | Side / native rotation | Pad-1 net at x,y mm | Upload rotation | Orientation verdict |
|---|---|---|---|---:|---|
| C101 | 100n | top / 0° | TD_P at 6.480,2.300 | 0 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| C102 | 100n | top / 0° | TD_N at 6.480,3.050 | 0 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| C103 | 3p3 | top / 0° | PAT_P at 13.130,2.750 | 0 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| C104 | 3p3 | top / 0° | PAT_N at 13.130,3.450 | 0 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| C105 | 3p3 | top / 0° | CH_4 at 27.030,2.750 | 0 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| C106 | 3p3 | top / 0° | CH_1 at 16.530,2.750 | 0 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| C107 | 3p3 | top / 0° | CH_2 at 20.130,2.750 | 0 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| C108 | 3p3 | top / 0° | CH_3 at 23.430,2.750 | 0 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| C111 | 1n | bottom / 0° | COC111 at 9.420,4.900 | 180 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| C112 | 100n | bottom / 0° | 3V0 at 12.080,4.300 | 180 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| C113 | 100n | bottom / 0° | 3V0 at 12.080,2.000 | 180 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| C121 | 0p3 | top / -90° | CH_1A at 17.800,3.130 | 270 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| C122 | 100n | top / 0° | 3V0 at 20.130,1.600 | 0 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| C131 | 0p3 | top / -90° | CH_3A at 24.700,3.130 | 270 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| C132 | 100n | top / 0° | 3V0 at 27.030,1.600 | 0 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| C201 | 100n | top / 180° | 3V0 at 29.620,1.300 | 180 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| C202 | 3p3 | top / 0° | TX_2 at 35.580,2.750 | 0 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| C203 | 100n | top / 0° | 3V3 at 37.580,-0.300 | 0 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| C204 | 100n | top / 180° | 3V3 at 39.670,-0.300 | 180 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| C205 | 10u | bottom / 0° | 3V3 at 38.725,-0.400 | 180 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| C206 | 220p | bottom / 0° | 3V3 at 35.880,0.200 | 180 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| C207 | 10u | bottom / 0° | 3V3 at 41.625,4.700 | 180 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| C208 | 220p | bottom / 0° | 3V3 at 41.780,3.500 | 180 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| C209 | 220p | bottom / 0° | PA_DET at 41.780,2.600 | 180 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| C210 | 3p3 | top / 0° | PA_OUT at 42.280,2.750 | 0 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| C211 | 100n | top / -90° | 3V0 at 44.600,3.430 | 270 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| C301 | 100n | top / 180° | 3V0 at 43.540,-1.850 | 180 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| C302 | 3p3 | top / 180° | RX_2 at 42.170,-3.400 | 180 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| C303 | 3p3 | top / 180° | RX_6 at 31.120,-3.400 | 180 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| C304 | 0p3 | top / 90° | MB_P at 27.820,-2.580 | hand | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| C305 | 3p3 | top / 180° | MM_P at 25.670,-2.500 | 180 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| C306 | 3p3 | top / 180° | MM_N at 25.670,-3.300 | 180 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| C307 | 3p3 | top / 90° | CARRIER at 22.330,0.770 | 90 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| C308 | 3p3 | top / -90° | LO_N at 21.600,0.130 | 270 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| C309 | 10n | bottom / 0° | 3V3_RX at 22.320,-5.000 | 180 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| C310 | 3p3 | top / 180° | RX_4 at 38.020,-3.400 | 180 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| C311 | 3p3 | top / 180° | RX_5 at 34.720,-3.400 | 180 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| C321 | 0p3 | top / 90° | RX_3 at 40.350,-3.780 | 90 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| C322 | 100n | top / 180° | 3V0 at 38.020,-2.200 | 180 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| C331 | 0p3 | top / 90° | RX_5A at 33.450,-3.780 | 90 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| C332 | 100n | top / 180° | 3V0 at 31.120,-2.200 | 180 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| C401 | 6p8 | top / 90° | IF_1 at 17.000,-3.520 | 90 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| C402 | 6p8 | top / 180° | IF_N at 18.880,-3.500 | 180 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| C403 | 1n | top / 180° | IF_1 at 16.980,-2.550 | 180 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| C404 | 27p | top / -90° | IF_2 at 15.400,-1.580 | 270 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| C405 | 4p3 | bottom / 0° | IF_3 at 17.320,-3.600 | 180 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| C406 | 27p | bottom / 180° | IF_4 at 18.280,-1.650 | 0 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| C407 | 1n | bottom / 0° | IF_4 at 19.220,-3.600 | 180 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| C408 | 100n | bottom / 180° | 3V3_RX at 20.520,-2.500 | 0 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| C409 | 1n | bottom / -90° | IF_6 at 24.800,-2.880 | 270 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| C410 | 1n | top / 180° | IF_8 at 14.380,-1.700 | 180 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| C411 | 1n | top / 0° | LIM_N at 13.420,-2.700 | 0 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| C412 | 100n | top / 180° | RDL_P at 7.120,-1.900 | 180 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| C413 | 100n | top / 180° | RDL_N at 7.120,-2.650 | 180 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| C421 | 1n | bottom / 0° | COC421 at 10.420,-4.900 | 180 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| C422 | 100n | bottom / 0° | 3V3_LIM at 8.280,-3.600 | 180 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| C423 | 100n | bottom / 0° | 3V3_LIM at 8.280,-1.600 | 180 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| C501 | 100n | bottom / -90° | 3V0 at 30.100,2.080 | 270 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| C502 | 1u | bottom / 180° | 3V0 at 18.670,3.570 | 0 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| C503 | 1u | bottom / 180° | DECAP at 18.670,4.300 | 0 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| C504 | 100n | bottom / 0° | 3V0 at 43.580,-0.900 | 180 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| C505 | 220p | bottom / 0° | RX_WAIT at 29.780,4.720 | 180 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| C901 | 1u | bottom / 0° | VHOST at 5.480,0.400 | 180 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| C902 | 10n | bottom / 0° | SS at 12.120,-1.100 | 180 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| C903 | 10u | bottom / 0° | 3V3 at 10.575,0.200 | 180 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| C904 | 1u | bottom / 0° | 3V3 at 14.680,0.800 | 180 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| C905 | 1u | bottom / 0° | 3V0 at 16.280,0.800 | 180 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| C906 | 1u | bottom / 0° | 3V3_RX at 26.480,-4.200 | 180 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| D501 | RB521S-30 | bottom / 0° | RX_WAIT at 31.800,3.600 | 180 | Pin 1 cathode on RX_WAIT, pin 2 anode on TX_ON; correct for the fast-rise RC circuit. Preview check still required |
| FB901 | 120R | bottom / 0° | 3V3 at 26.315,-3.200 | 180 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| FB902 | 120R | bottom / 0° | 3V3 at 10.415,-3.600 | 180 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| FL101 | DEA165538BT-2236B1-H | top / 0° | PAT_1 at 14.625,2.750 | 0 | Input on the upstream net and output downstream; top-view mark and bottom-view terminal map agree |
| FL102 | DEA165538BT-2236B1-H | top / 0° | CH_2A at 21.525,2.750 | 0 | Input on the upstream net and output downstream; top-view mark and bottom-view terminal map agree |
| FL201 | DEA165538BT-2263A1-H | top / 0° | ANT_1 at 45.325,2.350 | 0 | Input on the upstream net and output downstream; top-view mark and bottom-view terminal map agree |
| FL301 | DEA165538BT-2236B1-H | top / 180° | RX_4A at 36.625,-3.400 | 180 | Input on the upstream net and output downstream; top-view mark and bottom-view terminal map agree |
| J1 | SFP plug | bottom / 0° | GND at 2.250,3.400 | hand | Contact 1 is bottom-side ground at y=+3.4; INF-8074i Fig.3 order matches |
| J2 | SMA jack | top / 0° | ANT at 50.400,0.000 | hand | Centre conductor on ANT, grounds both faces; hand-solder with shims (F06) |
| L201 | 10n | top / 180° | ANT at 47.105,0.600 | 180 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| L401 | 470n | top / 0° | 3V3_RX at 17.915,-1.600 | 0 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| L402 | 82n | top / 180° | IF_P at 18.885,-2.550 | 180 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| L403 | 82n | top / 0° | 3V3_RX at 17.915,-4.450 | 0 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| L404 | 20n | top / 90° | IF_2 at 15.400,-3.515 | 90 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| L405 | 120n | bottom / 0° | IF_2 at 15.415,-3.600 | 180 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| L406 | 20n | bottom / 180° | IF_4 at 18.285,-2.600 | 0 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| L407 | 470n | bottom / 180° | 3V3_RX at 25.385,-4.300 | 0 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| R104 | 49R9 | top / 0° | PAT_NT at 14.590,4.050 | 0 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| R105 | 75R | top / 0° | CARRIER at 28.630,2.750 | 0 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| R121 | 47R | top / 0° | 3V0 at 15.940,1.650 | 0 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| R131 | 47R | top / 0° | 3V0 at 22.990,1.650 | 0 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| R206 | 2R | bottom / 0° | DQ18 at 35.490,1.100 | 180 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| R208 | 2R | bottom / 0° | DQ9 at 43.290,3.500 | 180 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| R209 | 27k | bottom / 0° | PA_DET at 43.290,2.500 | 180 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| R301 | 49R9 | top / 180° | RX_LOAD at 42.060,-2.200 | 180 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| R302 | 1k | bottom / 180° | IADJ at 20.110,-5.000 | 0 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| R303 | 0R | top / 180° | MB_P at 27.080,-2.500 | 180 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| R304 | 0R | top / 180° | MB_N at 27.080,-3.300 | 180 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| R321 | 47R | top / 180° | RX_ON at 41.610,-1.100 | 180 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| R331 | 47R | top / 180° | RX_ON at 34.710,-1.300 | 180 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| R401 | 300R | bottom / 0° | IF_7 at 24.190,-0.600 | 180 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| R402 | 18R | bottom / 180° | IF_7 at 23.210,-0.600 | 0 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| R403 | 300R | bottom / 180° | IF_8 at 21.310,-0.600 | 0 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| R404 | 49R9 | top / 180° | LIM_T at 14.410,-3.650 | 180 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| R501 | 4k7 | bottom / 0° | 3V0 at 24.590,4.100 | 180 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| R502 | 10k | bottom / 180° | 3V0 at 26.060,0.350 | 0 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| R503 | 10k | bottom / 90° | 3V0 at 24.400,2.360 | 90 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| R504 | 10k | bottom / 0° | TX_ON at 31.690,4.810 | 180 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| R505 | 10k | bottom / 0° | ATT_LE at 35.490,3.750 | 180 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| R506 | 10k | bottom / 0° | ATT_CLK at 33.590,4.810 | 180 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| R507 | 10k | bottom / 0° | ATT_SI at 29.590,-0.620 | 180 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| R508 | 100k | bottom / 0° | RATE_SEL at 14.390,-1.750 | 180 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| R509 | 10k | bottom / 0° | TX_ON at 34.690,2.600 | 180 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| R510 | 10k | bottom / 0° | 3V0 at 27.590,-0.600 | 180 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| R511 | 100k | bottom / 180° | RS1 at 6.410,-3.200 | 0 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| R512 | 10k | bottom / 180° | TX_ON at 30.810,3.750 | 0 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| R513 | 10k | bottom / 0° | RATE_SEL at 14.390,-0.700 | 180 | Non-polar two-terminal part; package/value checked; no electrical rotation constraint |
| TP501 | pad | bottom / 0° | EE_WP at 34.000,-4.200 | hand | Single test pad on EE_WP; no polarity |
| T301 | HHM1752A2 | top / 180° | RX_7 at 29.700,-3.400 | 180 | Unbalanced pin 1 faces U303; balanced pins 3/4 face mixer; correct 180° placement |
| U101 | ONET8501P | top / 0° | GND at 9.137,2.250 | 0 | Pin-1 net and package top-view agree with the data sheet; JLCPCB pad-number/rotation check passes |
| U102 | SKY65404-31 | top / -90° | EN12 at 17.946,1.750 | 270 | Pin-1 net and package top-view agree with the data sheet; JLCPCB pad-number/rotation check passes |
| U103 | SKY65404-31 | top / -90° | EN13 at 24.846,1.750 | 270 | Pin-1 net and package top-view agree with the data sheet; JLCPCB pad-number/rotation check passes |
| U201 | PE43711 | top / 0° | GND at 30.600,0.750 | 270 | Pin-1 net and package top-view agree with the data sheet; JLCPCB pad-number/rotation check passes |
| U202 | TQP5525 | top / 0° | GND at 37.263,1.750 | 270 | Pin-1 net and package top-view agree with the data sheet; JLCPCB pad-number/rotation check passes |
| U203 | BGS12WN6 | top / 180° | RX_1 at 44.100,1.950 | 180 | Pin-1 net and package top-view agree with the data sheet; JLCPCB pad-number/rotation check passes |
| U301 | BGS12WN6 | top / 180° | RX_2 at 42.950,-3.400 | 180 | Pin-1 net and package top-view agree with the data sheet; JLCPCB pad-number/rotation check passes |
| U302 | SKY65404-31 | top / 90° | EN32 at 40.204,-2.400 | 90 | Pin-1 net and package top-view agree with the data sheet; JLCPCB pad-number/rotation check passes |
| U303 | SKY65404-31 | top / 90° | EN33 at 33.304,-2.400 | 90 | Pin-1 net and package top-view agree with the data sheet; JLCPCB pad-number/rotation check passes |
| U304 | LTC5510 | top / 180° | unconnected-(U304-TEMP-Pad1) at 23.837,-1.925 | 180 | Pin-1 net and package top-view agree with the data sheet; JLCPCB pad-number/rotation check passes |
| U401 | TRF37D73 | bottom / 0° | 3V3_RX at 21.450,-2.450 | 90 | Pin-1 net and package top-view agree with the data sheet; JLCPCB pad-number/rotation check passes |
| U402 | ONET8501P | top / 180° | GND at 12.062,-1.450 | 180 | Pin-1 net and package top-view agree with the data sheet; JLCPCB pad-number/rotation check passes |
| U501 | SN74LVC1G02DCKR | bottom / 0° | TX_DISABLE at 27.363,2.250 | 0 | Pin-1 net and package top-view agree with the data sheet; JLCPCB pad-number/rotation check passes |
| U502 | SN74LVC1G14DCKR | bottom / 180° | unconnected-(U502-NC-Pad1) at 28.587,3.550 | 180 | Pin-1 net and package top-view agree with the data sheet; JLCPCB pad-number/rotation check passes |
| U503 | ADS7128 | bottom / 180° | CHAIN_OFF at 22.663,2.050 | 0 | Pin-1 net and package top-view agree with the data sheet; JLCPCB pad-number/rotation check passes |
| U504 | AT24C02 | bottom / 0° | SCL at 28.663,-2.050 | 90 | Pin-1 net and package top-view agree with the data sheet; JLCPCB pad-number/rotation check passes |
| U505 | TMP117 | bottom / 0° | SCL at 41.513,-1.950 | 180 | Pin-1 net and package top-view agree with the data sheet; JLCPCB pad-number/rotation check passes |
| U901 | TPS22965 | bottom / 0° | VHOST at 7.350,1.150 | 180 | Pin-1 net and package top-view agree with the data sheet; JLCPCB pad-number/rotation check passes |
| U902 | TPS7A2030 | bottom / 0° | 3V3 at 14.463,4.050 | 0 | Pin-1 net and package top-view agree with the data sheet; JLCPCB pad-number/rotation check passes |

**Underside checks by hand.** U503 (bottom, native 180°) has pin 1 `CHAIN_OFF` at (22.663,2.050), pin 16 `ARM_N` at (21.950,1.337), and EP17 ground at (21.200,2.800); the sequence follows the mirrored QFN correctly and its upload rotation is 0°. U401 (bottom, native 0°) has pin 1 `3V3_RX` at (21.450,-2.450), pin 5 `TX_ON` at (23.350,-3.950), pin 7 `IF_6` at (23.350,-2.950), and EP9 ground at (22.400,-3.200); this matches the WSON viewed from below and its upload rotation is 90°. These were traced against the data-sheet pin views, not inferred from the release script.

### 5.3 Twenty SFP contacts
INF-8074i Figure 2 dimensions were compared to the placed pads: contacts 1–10 are on B.Cu and 11–20 on F.Cu; pitch is 0.8 mm and pad width 0.6 mm. Ground starts at 0.50 mm, power at 0.90 mm, and other signals at 1.30 mm, giving ground→power→signal mating. The tongue is 9.2 mm wide, board thickness is 1.016 mm nominal, and the release requests a 0.3 mm ×45° bevel on both faces. Contact 9 deliberately remains RS1 rather than ground.

| Contact | Side | Net | Centre x,y mm | Pad length × width mm | Mating start mm |
|---|---|---|---|---|---|
| 1 | bottom | GND | 2.250,3.400 | 3.50 × 0.60 | 0.50 |
| 2 | bottom | TX_FAULT | 2.650,2.600 | 2.70 × 0.60 | 1.30 |
| 3 | bottom | TX_DISABLE | 2.650,1.800 | 2.70 × 0.60 | 1.30 |
| 4 | bottom | SDA | 2.650,1.000 | 2.70 × 0.60 | 1.30 |
| 5 | bottom | SCL | 2.650,0.200 | 2.70 × 0.60 | 1.30 |
| 6 | bottom | GND | 2.650,-0.600 | 2.70 × 0.60 | 1.30 |
| 7 | bottom | RATE_SEL | 2.650,-1.400 | 2.70 × 0.60 | 1.30 |
| 8 | bottom | LOS | 2.650,-2.200 | 2.70 × 0.60 | 1.30 |
| 9 | bottom | RS1 | 2.250,-3.000 | 3.50 × 0.60 | 0.50 |
| 10 | bottom | GND | 2.250,-3.800 | 3.50 × 0.60 | 0.50 |
| 11 | top | GND | 2.250,-3.400 | 3.50 × 0.60 | 0.50 |
| 12 | top | RD_N | 2.650,-2.600 | 2.70 × 0.60 | 1.30 |
| 13 | top | RD_P | 2.650,-1.800 | 2.70 × 0.60 | 1.30 |
| 14 | top | GND | 2.250,-1.000 | 3.50 × 0.60 | 0.50 |
| 15 | top | VHOST | 2.450,-0.200 | 3.10 × 0.60 | 0.90 |
| 16 | top | VHOST | 2.450,0.600 | 3.10 × 0.60 | 0.90 |
| 17 | top | GND | 2.250,1.400 | 3.50 × 0.60 | 0.50 |
| 18 | top | TD_P | 2.650,2.200 | 2.70 × 0.60 | 1.30 |
| 19 | top | TD_N | 2.650,3.000 | 2.70 × 0.60 | 1.30 |
| 20 | top | GND | 2.250,3.800 | 3.50 × 0.60 | 0.50 |

### 5.4 Autonomous power and control states
Switch state “TX” means RFIN–RF1 on both BGS12WN6; “RX” means RFIN–RF2. Attenuator state is software-dependent after initialization.

| Autonomous state | ARM_N | TX_ON / PA_EN | RX_ON / U203,U301 | Limiter/attenuator | What can reach antenna / verdict |
|---|---|---|---|---|---|
| Live insertion before U901 rises | Pulled to 3V0 when present | 0 by R504; PA supply also off | Undefined while 3V0 is absent | CHAIN_OFF pulled high; DSA unpowered | No PA drive or supply. No intentional radiation |
| 3.3 V slowly rising, 3V0 below logic validity | Follows 3V0 high through R502 | 0 by R504 independent of gate validity | Not firmly biased until U502 is valid | R503 disables U101; DSA powers at 31.75 dB | Hardware PA pull-down is the safety path; switch state does not enable PA |
| Host on, unconfigured/unknown | 1 | 0 / off | 1 / RX,RX after delay | U101 disabled; DSA 31.75 dB initially | External receive only; no intentional TX |
| Host off or TD/RD host unpowered | 1 | 0 / off | 1 / RX,RX | Same | No intentional TX; no host output is needed for safety |
| Host reset with H9 followed | 1 after I2C disarm, or rail cut | 0 / off | 1 / RX,RX | Last DSA setting | Silent. Reset alone does not disarm — accepted H9 dependency |
| Unconfigured ECP5 TX_DISABLE pull-down 150 µA | 1 | 0 / off | 1 / RX,RX | Same | R501 gives ≥2.295 V at 3.0 V, above 2.0 V VIH; host must not add a stronger pull-down |
| Armed, TX_DISABLE low (TX slot) | 0 | 1 / on | 0 / TX,TX | U101 enabled by software; DSA programmed | 5787.5 MHz carrier intentionally radiates |
| Armed, TX_DISABLE high (RX slot) | 0 | 0 / off | 1 / RX,RX after 1.5–3 µs | U101 makes LO; DSA remains last setting | Intended receive only; disabled-PA LO feedthrough unqualified (F03) |
| TX_DISABLE changes at any moment | Previous software bit | NOR responds immediately; PA off ≤0.8 µs | Immediate TX entry; RX return delayed 1.5–3 µs | Last settings | PA stop meets 1 µs nominal claim; receiver usable after H9's 4 µs |
| 3.135 V host | Unchanged | Logic safe; PA below 3.15 V minimum after any drop | Logic safe | Same | Silent when disabled, but TX performance is not guaranteed (known supply issue) |
| 3.465 V host | Unchanged | Logic safe | Logic safe | Same | Interlock safe; 3.3 V loads/FB901 must keep TRF37D73 ≤3.45 V, little margin |
| I2C SDA or SCL stuck | Holds prior bit; reset cannot be written | TX_DISABLE still directly gates PA | Follows TX_DISABLE | Last settings | Cannot newly arm/disarm over bus. Radiation only if previously armed AND TX_DISABLE low; cut rail or use TX_DISABLE |
| ADS7128 brown-out/reset | GPIOs become analog inputs; R502 →1 | 0 / off | 1 / RX,RX | R503 →disable; DSA pulls LE/CLK low | Safe default after reset |
| 3V0 regulator off while 3V3 remains | 0 through R502 to off rail | 0 by R504 / off | Floating at U502 output and loads | U101/U201/logic unpowered | PA remains off; RX_ON lacks a defined pull resistor but cannot enable radiation |
| TX held on continuously | 0 | 1 / on | 0 / TX,TX | Last DSA setting | Intentional radiation; 1.74 W thermal and Level-II power concerns (F02) |

### 5.5 Stage levels and stress
Levels are conducted power at each named pin, from the regenerated `sim/chain_budget.py` and `sim/field/chain.py`, with independent limit checks. “Own TX leakage” uses the BGS12WN6 **minimum** 21 dB RFIN-to-RF2 isolation at 5150–5925 MHz (p.5, Table 5), not its typical 26 dB.

| State | Stage / pin | Input dBm | Output dBm | Compression / absolute limit | Verdict |
|---|---|---:|---:|---|---|
| TX, nominal limiter 450 mVpp/side | U101 DOUT / PAT_P | host pattern | −20.1 line | Host must remain within ONET input range; output amplitude is programmable | OK if host swing/register settings are enforced |
| TX | FL101 OUT / CH_1 | −20.4 | −21.8 | Passive filter | OK |
| TX | U102 RF_IN→RF_OUT | −21.9 | −8.9 | +1 dBm enabled abs max; IP1dB −5 min / OP1dB +9 typ | 20.9 dB below enabled abs max |
| TX | U103 RF_IN→RF_OUT | −10.6 | +1.8 | +1 dBm enabled abs max; IP1dB −5 min | Input 5.6 dB below worst IP1dB; output compressed in budget |
| TX | U201 RF1→RF2 | −8.0 | −10.6 | +23 dBm CW operating; +31 dBm abs max | 31 dB margin to abs max |
| TX | U202 RF_IN→RF_OUT | −10.6 | +19.4 | +5 dBm abs max input; P1dB +30 min at 5 V, 3.3 V value estimated | Input safe; output target plausible, not guaranteed |
| TX | U203 PA port→antenna port | +19.1 | +18.6 | +26 dBm CW, +30 dBm short-pulse | 6.9 dB CW margin in 50 Ω; mismatch behaviour F03 |
| TX | FL201 OUT / J2 | +18.2 | +17.2 | Filter rated in project to +31 dBm | OK |
| RX slot LO | U103 RF_OUT / CARRIER | −12.7 in | −0.1 | +1 dBm abs max is input, not output | OK |
| RX slot LO | U304 LO+ | — | −2.2 | Recommended LO drive around 0 dBm; +10 dBm abs max | OK; 3.3 V/5.8 GHz gain still estimated |
| RX slot, PA disabled | U202 RF_IN | −12.2 | unqualified | +5 dBm abs max | Input safe; feedthrough unknown — F03 |
| RX example −60 dBm antenna | U302 RF_IN→RF_OUT | −62.9 | −49.9 | +1 dBm enabled abs max | Large margin |
| RX example | U303 RF_IN→RF_OUT | −51.6 | −38.6 | +1 dBm enabled abs max | Large margin |
| RX example | U304 IN± / OUT± | −40.3 | −39.8 IF | +15 dBm abs max RF; P1dB ≈+11 dBm typ at 5 V | Large margin; conversion gain at 3.3 V is estimated |
| RX example | U401 RFIN→RFOUT | −41.6 | −21.6 | +10 dBm abs max; output P1dB ≈+16 dBm typ | Large margin |
| RX example | U402 DIN+ after 3 dB pad | −24.6 | limited CML | 10 mVpp for full limiting; ≈37 mVpp here | Fully limited in this −60 dBm example |
| 1 km nominal link | U402 DIN+ | −51.1 | not fully limited | ≈1.8 mVpp input vs 10 mVpp full-limiting | Amplifies, but “clean square” must be bench-verified |
| Own TX, worst switch isolation | U203 RF2 / RX_1 | +19.4 common | −1.9 leaked | +26 dBm CW switch limit | Safe at switch |
| Own TX, worst switch isolation | U302 RF_IN disabled | −22.9 at RX_2 | −23.1 after block | +10 dBm disabled abs max | >32 dB margin |
| Own TX, downstream off parts | U303 / U304 / U401 | ≤−38 / ≤−53 / very small | off | Disabled LNA +10 dBm; mixer +15 dBm; IF +10 dBm | Safe by large margins |
| Another module 1 m away | J2 / U302 RF_IN | −26.7 / −29.6 | normal RX | +1 dBm enabled abs max | >29 dB margin; free-space, 2 dBi each end |
| Open/short jack | U202 / U203 | reflected +19 class | unknown | Only VSWR 6:1 stability documented for PA | Not proven — F03 |

## 6. Checked and found right

- `gen/circuit.py`: 136 parts, 96 nets, 48 order lines and no model errors; `gen/draw.py`: 458 schematic pins, netlist/model equality, zero ERC errors/warnings and no plotted-text overlap.
- `gen/board.py` and `tools/drc.py`: no placement/copper faults, DRC violations, unconnected items or parity errors. `gen/panel.py` and `mfg/make_release.py` complete successfully using the offline caches.
- The transmit interlock truth table, default pulls, ADS7128 DNP/DNP address selection, both limiter straps and all 217 IC/filter/balun/switch logical pins agree with the data sheets. No incorrect exposed-pad grounding was found.
- All 20 SFP contacts have the correct side, signal, order and stagger. Their 9.2 mm tongue, 1.016 mm nominal thickness and ordered bevel agree with INF-8074i.
- The PA application circuit, supply/enable levels and nominal stage stresses are correct in 50 Ω. Two-switch isolation leaves particularly large margin at the disabled receive LNA.
- The stored copper solutions reproduce good short-link and jack results; independent runs confirm 50.3 Ω microstrip, 49.4 Ω jack-pad impedance and the intended 212.5 MHz IF band-pass.
- All 48 BOM lines match their cached MPN/value/package records. The identity EEPROM image and both checksums validate, and the address map has no conflict.
- Existing mechanical proximity data plus newly exported board copper give zero non-ground contacts within 0.45 mm. Nominal shell dimensions and the thermal-pad concept are sound, subject to F06/F10/F11.
- Seven blind tests confirm useful checker sensitivity and expose two limitations: thermal via count is hard-coded, and typed limits are not independently validated. Faults were reverted and the final board again passes DRC.

## 7. Could not check, and how to check it

- **Nothing was measured.** Use a VNA, spectrum analyzer, RF power meter, noise-source/NF analyzer, oscilloscope and current probe for matches, output power, image/LO leakage, NF, compression, stop time, current steps and wideband oscillation. Test open/short and several antennas, shell open/closed and every control state.
- **FreeCAD could not be rerun:** `~/.local/bin/freecadcmd` points to a missing target. I read `shell.py`, its PDFs/STEP-related source data and used the existing `mech_touch.json` with newly exported copper. A working FreeCAD 1.1 should rerun `mech/shell.py`; real cage fit, extraction and >170 N pull tests remain necessary.
- **No network:** current JLCPCB stock/rules, manufacturer DC-bias curves, 6061 allowables, SMA torque, and current SFF-8431/SFF-8472 power-level wording were not retrieved. Obtain these, a live assembly preview and CAM toolpath review before ordering.
- **Device evidence is incomplete:** no chip S-parameters, measured mixer performance at 3.3 V/5.8 GHz, PA disabled isolation or open/short ruggedness, and no delay-temperature data. Use vendor models where available and otherwise measure the actual assembled parts over temperature.
- **Open-shell EM work was not completed or relied upon.** The closed-shell stored results omit chip reflections and supply coupling; one attempted open-shell port completed with only −0.6 dB tail convergence and another was stopped by the solver's energy-growth watchdog. Rerun converged models, then confirm physically.
- **Host implementation was not built.** H4's fanout/bias and RXD_LDR speed, ECP5 PLL phase noise, gateware timing and the reset/disarm sequence need the intended ECP5 host and gateware. No serial ports, instruments, mains switches or other hardware were accessed.
- **Mechanical/environmental claims are unmeasured:** latch wear, vibration at 3 g, antenna torque, thread strength, shim tolerances, RF leakage through shell openings, and component/shell temperatures need mechanical and thermal tests. The thermal scripts are estimates only.

## 8. Publishing concerns

No data-sheet text, page images or crops are reproduced. No personal details are included. Paths are repository-relative or use `~/...`. Other review directories and `CLAUDE_CODE_CHAT.md` were not read.

## 9. Commands, scripts and patches

Set `M=~/pcbs/wireless-white-rabbit`, `D=$M/design_reviews/2026-12-24_Kimi-K3.1-Pro`, `EM=~/.local/micromamba/envs/em/bin/python`, and `TMPDIR=$D/work/big/tmp`, `OMP_NUM_THREADS=4`. The reviewed commit is `fac848a`.

1. Created `RUN.md` and the report skeleton, then ran `git clone -q --no-hardlinks $M $D/project`; created `work/big/tmp` and `patches`; linked `datasheets` read-only and copied the two JLC cache files.
2. Read the requested sources in order. In `project/`, ran `python3 gen/circuit.py`, `gen/draw.py`, `gen/board.py`, `tools/drc.py -v`, `gen/panel.py`, and `mfg/make_release.py`. Log: `work/baseline.log`.
3. `~/.local/bin/freecadcmd mech/shell.py` failed because its target is absent. Exported the schematic with `~/.local/kicad10/AppDir/AppRun kicad-cli sch export pdf -o $D/work/schematic.pdf hardware/RabbitEars.kicad_sch` and rendered all seven sheets for inspection.
4. Ran `$EM sim/field/chain.py`, `python3 sim/chain_budget.py`, `sim/pattern_mask.py`, `sim/heat.py`, `sim/supply_drop.py`, `sim/networks.py`, and `tools/identity.py A001 261224`; checked the identity with `tools/identity.py --check build/identity_A001.bin`. Logs: `baseline.log`, `additional.log`.
5. Extracted local-only data-sheet text with `pdftotext -layout`; inspected supplied terminal/land-pattern images. Ran KiCad Python `work/extract_board.py`, then `work/pin_audit.py`, `work/orientation_audit.py`, and `work/bom_audit.py`; embedded their tables with `work/embed_tables.py`.
6. Exported copper with `FIELD_BASE=$D/work/big/fieldopen $EM sim/field/model.py export`; ran `tools/check_shell.py` and `sim/field/model.py dry topopen`. Log: `geometry_checks.log`.
7. Attempted selected `topopen` ports with four threads under `nice -n 19`; output is `topopen.log`. It was incomplete at the cutoff and no result from it supports a finding.
8. Ran `$EM sim/line_study.py` and `sim/launch_study.py`; log: `transmission_lines.log`.
9. Ran `python3 work/blind_checks.py`, which planted/restored seven faults. Individual `blind_*.log` files preserve results. Restored sources, regenerated the board and confirmed zero DRC/unconnected/parity errors.
10. Finalized all report sections and added the finish time to `RUN.md`. `git status` shows only the regenerated `hardware/RabbitEars.kicad_pcb` modified in the clone.

No proposed-fix patches were created; `patches/` is empty. Every fix is stated in its finding. All intentional fault injections were confined to `project/` and restored; no project script was run in the original tree.
