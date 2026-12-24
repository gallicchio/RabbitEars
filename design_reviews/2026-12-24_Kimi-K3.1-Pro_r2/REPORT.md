# RabbitEars rev A independent design review

Reviewed commit: `aaccba2`. Coordinates below are board-local millimetres unless stated otherwise; KiCad page coordinates subtract (120, 80).

## 1. Verdict

**Do not order as it is.** No new wrong pin, orientation or interlock fault was found, but known open items remain decisive. Apply new fixes B3/B4/D2/D1. Any order after those fixes should be only an explicitly experimental first pair whose purpose is to bound the following three risks:
1. **Receive sensitivity:** image-inclusive NF is 8 dB, not 6; measure conversion gain/NF and weak-limiting with a calibrated source.
2. **Host/ruggedness:** unarmed power is typically 1.028 W at 3.45 V and PA open/short survival is unknown; use contact-current measurements and a protected mismatch test.
3. **RF/timing:** B3's PA input network and picosecond thermal drift are unmeasured; use VNA/output-power tests and temperature-dependent phase measurements.
Likely dead-board causes are insufficient host voltage/current, an unstable or mismatched PA, inadequate receive sensitivity, and a latch that does not fit; catch them respectively with loaded-host tests, spectrum/current tests into open/short, a calibrated receiver test, and a real-cage insertion/extraction test.

## 2. Findings table

| ID | Severity | Confidence | Question | Title | Smallest fix |
|---|---|---|---|---|---|
| B3 | minor | verified | A3/B3 | PA input DC block differs from Qorvo's evaluated circuit | Fit the evaluated 10 pF input network or measure/verify the 3.3 pF match at 3.3 V |
| B4 | minor | verified | B4/G2 | Receive budget still uses the old IF-filter loss | Use the computed 2.3 dB at 187.5 MHz instead of 1.8 dB and refresh stale network frequencies |
| D2 | minor | verified | D1 | Shell nose exceeds the SFP recommended outside-cage length | Shorten the nose by 1.25 mm or explicitly require the extra bezel clearance and test insertion |
| D1 | note | verified | E1/G2 | Power-level and IF documentation is internally stale | Make the brief agree with the Level-III EEPROM and H6; change residual “about 200 MHz” text to 187.5 MHz |

## 3. Findings in full

### B3 — PA input DC block differs from Qorvo's evaluated circuit

- **Severity/confidence/question:** minor; verified; A3/B3.
- **Place:** C202/U202 pin 3 at x=35.9–39.2, y=2.75; `gen/circuit.py:99-100`.
- **Evidence:** TQP5525 page 8's evaluated application circuit and BOM specify **C1 = 10 pF, 0402** at RF_IN. RabbitEars fits **3.3 pF, 0201**. The 30.5 dB gain used in the output budget comes from the evaluated part/circuit, but the field solver represents the PA as 50 Ω and cannot show the effect of this different network on input return or gain. This is a match/verification gap, not a calculated power failure.
- **Smallest fix:** use Qorvo's 10 pF input arrangement if space permits, or retain 3.3 pF only after a VNA/power measurement at 3.3 V confirms the required ±3 dB output range and stability.

### B4 — Receive budget uses the old IF-filter loss

- **Severity/confidence/question:** minor; verified; B4/G2.
- **Place/evidence:** `sim/networks.py:1-5,55-73` still prints 5787.5/212.5 MHz and computes **-2.3 dB at 187.5 MHz**, but `sim/chain_budget.py:70` retains **-1.8 dB**. The regenerated output is in `work/networks.log`. This overstates receive gain by 0.5 dB; because the block follows the mixer, its NF effect is small.
- **Smallest fix:** parameterize the network script by the current FC/LO/IF and use its computed 187.5 MHz loss in the budget.

### D2 — Shell nose exceeds the SFP recommended outside-cage length

- **Severity/confidence/question:** minor; verified; D1.
- **Place:** `mech/shell.py:26-30,45`; cover from STOP = 44.35 mm to FRONT1 = 58.30 mm.
- **Evidence:** the cover extends **13.95 mm** beyond the cage-front datum. INF-8074i page 17, Table 4, AV gives **12.7 mm maximum recommended** plug extension outside the cage. `mech/shell.py` checks outside width and height but not AV. This does not alter the latch datum, but it can interfere with a bezel designed only to the agreement's recommended envelope.
- **Smallest fix:** shorten the nose 1.25 mm if the jack assembly permits, or add the 13.95 mm requirement to host clearance instructions and try the first shell in the actual bezel/cage.

### D1 — Stale power-level and IF statements

- **Severity/confidence/question:** note; verified; E1/G2.
- **Place/evidence:** the review brief's section 6 says the module declares Level II, while `docs/HOST_REQUIREMENTS.md:25` and `tools/identity.py` byte 64 = `0x22` declare Level III. `docs/HOST_REQUIREMENTS.md:78-79` still says “about 200 MHz” although the same document and simulations specify 187.5 MHz.
- **Smallest fix:** update the brief and host-documentation strings; retain the generated Level-III identity.

## 4. Section 7 answered by number

### A. Would it be dead, or do harm?

- **A1 — Silence:** U501's actual Nexperia B/A/C truth table gives TX_ON = NOT(TX_DISABLE OR ARM_N), with Schmitt inputs and partial-power-down tolerance. ADS7128 wakes with all channels as analog inputs; R502/R503 hold ARM_N/CHAIN_OFF high, R504 holds PA_EN low, and PE43711 page 9 guarantees 31.75 dB at startup in serial mode. No radiation-enabling power-up, brownout, open-pin or stuck-bus state was found; see the full state table. A reset intentionally does not disarm, so H9(c) remains essential. The already-known host-power issue (GRADES F02) persists despite silence. Disabled-PA LO feedthrough is not specified and is not included in the copper-only leak model.
- **A2 — Supplies:** The load switch's nominal charging current is about 8 mA, not a hot-plug surge problem. At H6's 3.20 V minimum, load-switch plus warm In2 drop leaves only about 18 mV before vias/return; at an ordinary 3.135 V, TQP5525's 3.15 V minimum is not met (already an open item). `sim/host_edges.py` shows ZCU102 needs at least 3.221 V at 128-µs slots and 3.654 V at 30 µs; avoid the documented 25–40-µs resonance. The PA step is isolated from 3V0 by the LDO, but phase load transient was not measured. TPS7A20's 0.47-µF effective output minimum is met by the recommended 1-µF nominal part at the data sheet's 50% derating assumption; the known F02 issue exceeds Level-I unarmed.
- **A3 — Power amplifier:** All 21 pins and the exposed pad agree with Qorvo. VCC1/2/3, PA_EN, detector, de-Q RC networks and 25 ground vias are present; PA_EN high is 3V0 and never exceeds VCC1. Input stays below the +5-dBm absolute maximum even with limiter/LNA maxima. **B3** changes Qorvo's 10-pF input block to 3.3 pF without a chip model; The known F03/M7 open/short item has no infinite-VSWR survival evidence. Bypasses match the main application values, but supply margin is very small.
- **A4 — Receiver while sending:** Minimum common-to-off isolation is 15 dB at 5/6 GHz in each switch. +19.2 dBm PA output therefore gives about -11.4 dBm at disabled U302, far below its +10 dBm disabled-input maximum; R301 sees only about 2.6 mW. RX_ON falls promptly on transmit and rises after the RC hold-off. H9's quiet pattern and 1-µs margins are required during the uncharacterized transition. Another module at 1 m delivers about -26.5 dBm, safe for the enabled +1-dBm input limit.
- **A5 — Limiters:** U101 RATE1/RATE0=10 selects 11 GHz; U402=00 selects 2.2 GHz. DIS polarity, COC1/COC2 capacitors and supplies agree with ONET8501P p3–6. Both use address 0x44, but U402 SCK is tied high and its isolated SDA has the internal 100-kΩ pull-up, so bus writes cannot reach it. U101's 900-mV setting is programmable; U402's power-up amplitude is not documented and must be checked against the host receiver. LOS needs the host's external pull-up. Supply margin at the first limiter is only a few mV at worst, as PLAN already notes.

### B. Does it do what it is for?

- **B1 — Idea:** Actual `gateware/patterns/{5,2.5}/info.json` gives worst ideal-edge out-of-band bins -31.03/-24.37 dB; 2-ps high/low skew degrades these to -17.7/-18.6 dB, so the known mask margin is not robust. The 40-bit LO pattern at 5625 MHz has no computed line beating into 187.5 MHz. Typical chain levels are +17.2 dBm TX and -1.7 dBm LO. Known F01: low-side conversion also accepts 5437.5-MHz image noise and produces 8 dB effective NF, not 6. Disabled-PA LO residue at the antenna cannot be quantified from the available documents.
- **B2 — Gain and stability:** Regenerated copper-only loop analysis has at least 21 dB margin at 5–6.5 GHz with the shell and more on the open board, using maximum 16-dB LNA gain. No maker S-parameters, supply coupling or chip reverse isolation beyond typical tables is in that solve, and it stops at 6.5 GHz although broadband stability was requested. Therefore it is useful evidence, not proof of “nothing oscillates”. A network analyzer and spectrum search over supply/slot/antenna states are required.
- **B3 — Matches:** Independent rerun found all solved two-port copper losses ≤0.38 dB at the working frequencies and returns ≥15 dB. The four 0.3-pF LNA networks lose only about 0.12–0.34 dB. The mixer model is right: Table 1 is parallel-equivalent; converting interpolated 53.42+j101.38 Ω to series gives 41.81+j22.04 Ω, essentially the design's 41+j22. My independent result is -25.7 dB return and 0.18-dB loss. Jack with 10 nH is -23.9 dB/0.30 dB. **B3** is the unverified PA input-block change. Chip S-parameters remain unavailable.
- **B4 — IF chain:** DC feeds and output voltages pass the coil checks. The independent network run gives -2.3 dB at 187.5 MHz and steep rejection beyond 325 MHz; **B4** records that the budget still used 1.8 dB. Noise alone at U402 is about 0.7 mV rms, below the “few mV” comfortable limiting range, so weak-input behavior needs the planned bench test. Component temperature coefficients and group-delay drift are not available; no stable-delay claim can be made from the ideal network.
- **B5 — Picoseconds:** The shared limiter/filter/LNA path enters nearly in full: the documented 6-ps one-module drift becomes 5.9 ps of clock error. No maker supplies delay-versus-temperature data for those parts, and no measurement exists. The 187.5/5812.5 ratio suppresses IF-edge delay to 0.032 of carrier time, but does not remove shared-path or host-serializer drift. Slot-dependent PA heating and supply-driven LO phase need a temperature/phase measurement; the thermometer alone is not a correction model.
- **B6 — Slot timing:** PA enable rise/fall is 0.4/0.8 µs maximum, switches 0.5 µs maximum, LNAs 0.155 µs maximum and mixer enable about 0.6 µs. The RC/Schmitt hold-off is 1.5–3 µs, consistent with those values; H9's 1-µs quiet margins and receive start ≥4 µs are necessary. ZCU102 adds 0.15–0.60 µs to the rising command, so its documented 4.5-µs receive start applies. The attenuator needs 1.6 µs to settle and H11 correctly leaves it alone during timing.

### C. Layout

- **C1 — RF/high-speed return and coupling:** `work/check_copper.py` measured 100% filled-In1 coverage beneath every RF track except intentional clearances: ANT 47.8%, CARRIER 98.9%, RX_1 99.0%, MM_N 98.3%; the jack launch void is deliberate. All other RF tracks are 100%. Ground lands have three vias per small LNA, 25 at U202 and multiple at the other ICs. TX/RX coupling is evaluated by the 3-D field model; the remaining limits are chip models, supplies and out-of-band coverage.
- **C2 — Contacts, differential pairs, slow lines:** `work/extract_tracks.py` gives TD pre/post-cap lengths 2.6805/2.6800 and 2.2039/2.1003 mm; worst P/N mismatch is 0.104 mm, about 0.6 ps, with no pair vias. RD mismatch is smaller. AC capacitors are on the module as required. In1 is a continuous shield between top RF and In3 slow routes; no routing split of the supply planes was found. Contact 9 is passive RS1, but has first-mate length (documented exception in 5.3).
- **C3 — Land patterns:** Pin-by-pin placement and JLCPCB's own drawings passed for all 25 non-two-pin part types. TDK's filter split-ground lands, 2263A1-specific antenna-filter land and balun geometry agree. SKY's compact JLC land is rotated 90° from the maker drawing and has smaller pads but correct ordering. U202 uses 0.4/0.2-mm vias rather than Qorvo's example 0.35/0.25; the order's filled/capped process explicitly supports the chosen geometry.
- **C4 — Vias, exposed copper, contacts:** The release asks for epoxy-filled/capped 0.4/0.2-mm vias, 948 in the panel, including in-pad vias. The underside PA mask opening is intentional and connects thermally through the required pad, not electrically. Gold-finger bevel and width/thickness instructions are present. ENIG 2-uinch is not INF's typical hard gold and is a known insertion-life limitation. Contact 9 is not grounded; no via lies in any sliding contact.

### D. Shell

- **D1 — SFP dimensions:** Source geometry follows the latch datums S/T/U/V/Z and the 13.7/8.6-mm front envelope. Worst checked front width is 13.8 mm into a 13.9-mm cage; top height is exactly 8.8 mm into the 8.8-mm worst cage, leaving no numerical margin there. **D2:** the 13.95-mm nose exceeds recommended AV by 1.25 mm. The latch and extraction strip have never been tried; this remains a first-pair test, not a production-proven fit.
- **D2 — Machining:** The 0.6-mm skirts/front pocket exceed the shop's stated 0.5-mm minimum but are below its 0.8-mm recommendation; 1.5-mm inner radii match the deep-pocket guidance. The latch is accessible from the underside and no hidden undercut was found in the source. M2 tapping availability is explicitly unresolved; leaving 1.6-mm holes for hand tapping is a workable fallback. Tight drawing dimensions and the no-edge-break latch note are present.
- **D3 — Assembly, mechanics, heat, leakage:** Assembly order correctly transfers antenna pull to the nut/front wall rather than solder joints, and the two-screw hook retains the cover. The 1.0-mm thermal pad is mandatory: estimated PA junction-to-shell is 32 K with it and impossible with an air gap. Shell rise estimates are 16 K in the host-board case, 29 K with fans and 54 K alone in still air, excluding host heat. Jack-slot/rear leakage and antenna torque/vibration were not independently solved or measured; verify shielding and torque on the first pair.

### E. SFP side

- **E1 — Ordinary host behavior:** Identity is at 0x50, ADS7128 at 0x10, TMP117 at 0x48 and ONET at 0x44; U402 is isolated from that shared ONET address. No 0x51/A2 device exists, deliberately. Zero transceiver codes should make an ordinary switch reject rather than use the radio. MOD_ABS is grounded, TX_FAULT/LOS are open-drain, RATE_SEL/RS1 are passive 100-kΩ inputs. Known F02: the unarmed receive chain exceeds Level-I at 3.45 V, and the identity generator itself says Linux ignores the higher-power bits when byte 94 is zero.
- **E2 — Host requirements / ECP5:** No impossible module-side requirement was found. H1's separate dual, H2's integer-rate clocks, H4's separate noisy-RD sampling path and H8's word-clock measurement address real ECP5 limitations. The -8-speed-grade 800-Mb/s DDR limit and need for a small buffer are explicit. H6/H7/H9/H10 must be implemented together; an ordinary fibre port cannot use the radio. The host board and its actual transceiver eye/jitter were not available to measure.

### F. Order

- **F1 — BOM and component ratings:** All 48 generated lines were checked by `mfg/make_release.py` against cached JLCPCB MPN, value and stock; the release succeeds. Main IC voltage/current/RF ratings were independently checked as tabulated above. The LDO's 1-µF nominal capacitors are consistent with its 0.47-µF effective requirement at 50% derating. High-frequency 0201 loss/ESL models and ceramic bias derating are otherwise estimates. TDK filter/balun NRND status affects a second order, not immediate manufacturability. Eight ONET parts exactly cover four modules, with no spare.
- **F2 — Assembly, panel, release:** Regenerated panel is 70.4×70.0 mm with rails, tooling/fiducials, 40 mouse bites and clean KiCad checks. Both-side release contains 47 assembled codes and 262 placements per two-module panel; DNP C304 gets no paste. Filled/capped vias, bevel, ENIG and hand-soldered shimmed SMA instructions are present. No actual JLCPCB placement preview or factory confirmation was seen; the release correctly requires it before payment.

### G. Whole

- **G1 — Right board / testability:** A radio head is a reasonable first experiment and uses the host's existing transceiver, but it is not a general SFP optic. The first four should prioritize current, output spectrum, receive NF/weak limiting, antenna mismatch, thermal drift and cage fit. Add grounded test pads for 3V3/3V0, TX_DISABLE, ARM_N, TX_ON and RX_ON; a coax test injection point, TX/RX loop option and RF gate before the PA would greatly shorten bring-up. The already-listed timer, loopback and ground-via improvements belong in rev B.
- **G2 — Document consistency:** **D1** records stale Level-II/“about 200 MHz” wording; **B4** records the old IF loss and frequencies. Other regenerated headline figures agree: 135 parts/95 nets/48 lines, 53.3×11.4×1.0-mm board, 5812.5/5625/187.5 MHz, +17.2 dBm, -1.7 dBm LO and 5.0/8.0-dB single/image NF. PLAN's +5-ps claim remains unproven rather than numerically contradicted.
- **G3 — Blind checks:** Four planted faults were restored. Wrong U501 configuration made `gen/circuit.py` fail its interlock assertion (`work/blind_gate.log`). Moving U202 onto U203 made `gen/board.py` report courtyard overlaps and fail (`blind_overlap.log`). A wrong 49.9-Ω MPN made `mfg/make_release.py` stop with the exact mismatch (`blind_release.log`). Changing every W50 line from 0.32 to 0.20 mm still produced **0 board faults and 0 DRC/unconnected/parity violations** (`blind_width.log`): no geometric check verifies the intended impedance.

## 5. Section 4 tables

### 5.1 Every IC, filter, balun and switch pin

Method: `work/extract_design.py` enumerated the model pins; `gen/draw.py` proved that model identical to `hardware/checks/netlist.net`, and `work/extract_pcb.py` independently read the placed pads. Pin names below are the **makers' top-view names**, correcting merely cosmetic aliases in `gen/lib.py`. “All” means every numbered pin is explicitly listed in the compact `pin:name=net` sequence. Supply/function verdicts apply to normal rails; the separate findings cover non-pin-level evidence gaps.

| Ref / source and required range or function | Every pin: name=net | Verdict |
|---|---|---|
| **U901 TPS22965**, pin table/equation 1; VIN 0.8–5.7 V, VBIAS 2.5–5.7 V | 1:VIN=VHOST; 2:VIN=VHOST; 3:ON=VHOST; 4:VBIAS=VHOST; 5:GND=GND; 6:CT=SS; 7:VOUT=3V3; 8:VOUT=3V3; 9/EP:GND=GND | Pass; slow-start and off-state analysis in A2 |
| **U902 TPS7A2030**, section 5; 3.0-V regulator | 1:IN=3V3; 2:GND=GND; 3:EN=3V3; 4:NC=open; 5:OUT=3V0 | Pins and nominal capacitors pass; see A2's effective-capacitance check |
| **U101 ONET8501P**, p3 Figure 2/pin description, p4 recommended conditions; VCC 2.95–3.6 V | 1:GND=GND; 2:DIN+=TD_PA; 3:DIN−=TD_NA; 4:GND=GND; 5:COC1=COC111; 6:COC2=COC112; 7:DIS=CHAIN_OFF; 8:LOS=open; 9:VCC=3V0; 10:DOUT−=PAT_N; 11:DOUT+=PAT_P; 12:VCC=3V0; 13:RATE1=3V0; 14:RATE0=GND; 15:SCK=SCL; 16:SDA=SDA; 17/EP:GND=GND | Pass; 11-GHz strap, COC capacitor and bus address agree |
| **FL101 TDK DEA165538BT-2236B1-H**, p2 terminal functions | 1:IN=PAT_1; 2:GND=GND; 3:OUT=CH_1 | Pass |
| **U102 SKY65404-31**, p2 Table 1, p2–3 Tables 2–4; VCC 2.8–5.0 V | 1:V_ENABLE=EN12; 2:GND=GND; 3:RF_IN=CH_1A; 4:RF_OUT=CH_2; 5:GND=GND; 6:VCC=3V0; 7/EP:GND=GND | Pass |
| **FL102**, same TDK drawing | 1:IN=CH_2A; 2:GND=GND; 3:OUT=CH_3 | Pass |
| **U103**, same SKY tables | 1:V_ENABLE=EN13; 2:GND=GND; 3:RF_IN=CH_3A; 4:RF_OUT=CH_4; 5:GND=GND; 6:VCC=3V0; 7/EP:GND=GND | Pass |
| **U201 PE43711**, p24 Figure 35/Table 9; VDD 2.3–5.5 V, serial mode | 1:C0.25(D0)=GND; 2:VDD=3V0; 3:P/S=3V0; 4:GND=GND; 5:RF1=TX_1; 6–13:GND=GND; 14:RF2=TX_2; 15:GND=GND; 16:LE=ATT_LE; 17:CLK=ATT_CLK; 18:SI=ATT_SI; 19:C16(D6)=GND; 20:C8(D5)=GND; 21:C4(D4)=GND; 22:C2(D3)=GND; 23:C1(D2)=GND; 24:C0.5(D1)=GND; 25/EP:GND=GND | Pass; p9 confirms 31.75-dB startup in serial mode |
| **U202 TQP5525**, p2 ratings, p8 application, p9 pin table; VCC 3.15–5.25 V | 1:NC=GND; 2:GND=GND; 3:RF_IN=PA_IN; 4:GND=GND; 5:PA_EN=TX_ON; 6:NC=GND; 7:DET_ALT=open; 8:NC=GND; 9:VCC3=3V3; 10:DET=PA_DET; 11:GND=GND; 12:GND=GND; 13:RF_OUT=PA_OUT; 14:GND=GND; 15:GND=GND; 16:GND=GND; 17:GND=GND; 18:VCC3=3V3; 19:VCC2=3V3; 20:VCC1=3V3; 21/EP:GND=GND | Pins pass (NC pins may be grounded); B3 and the known ruggedness item remain |
| **U203 BGS12SN6**, p8 Table 2, p9–11 ratings/Table 6, p12 Figure 2/Table 7; VDD 1.8–3.5 V | 1:RF2=RX_1; 2:GND=GND; 3:RF1=PA_SW; 4:VDD=3V0; 5:RFin=ANT_1; 6:CTRL=RX_ON | Pass; low selects PA, high RX |
| **FL201 TDK DEA165538BT-2263A1-H**, p2 terminal functions | 1:IN=ANT_1; 2:GND=GND; 3:OUT=ANT | Pass |
| **U301**, same BGS tables | 1:RF2=RX_2; 2:GND=GND; 3:RF1=RX_LOAD; 4:VDD=3V0; 5:RFin=RX_1; 6:CTRL=RX_ON | Pass; low selects termination, high RX |
| **U302**, same SKY tables | 1:V_ENABLE=EN32; 2:GND=GND; 3:RF_IN=RX_3; 4:RF_OUT=RX_4; 5:GND=GND; 6:VCC=3V0; 7/EP:GND=GND | Pass |
| **FL301**, same TDK drawing | 1:IN=RX_4A; 2:GND=GND; 3:OUT=RX_5 | Pass |
| **U303**, same SKY tables | 1:V_ENABLE=EN33; 2:GND=GND; 3:RF_IN=RX_5A; 4:RF_OUT=RX_6; 5:GND=GND; 6:VCC=3V0; 7/EP:GND=GND | Pass |
| **T301 TDK HHM1752A2**, p2 top/bottom views and terminal functions | 1:UNBAL=RX_7; 2:GND=GND; 3:BAL1=MB_N; 4:BAL2=MB_P; 5:GND=GND; 6:NC=open | Pass; 180° placement intentionally swaps balanced legs without crossing |
| **U304 LTC5510**, pin functions, p18–19 Tables 1–3, p26; VCC 3.1–3.5 V | 1:TEMP=open; 2:IN+=MIX_P; 3:IN−=MIX_N; 4:LGND=GND; 5:EN=RX_ON; 6:VCC1=3V3_RX; 7:VCC2=3V3_RX; 8:IADJ=IADJ; 9:GND=GND; 10:OUT−=IF_N; 11:OUT+=IF_P; 12:GND=GND; 13:GND=GND; 14:LO−=LO_N; 15:LO+=LO_P; 16:TP=GND; 17/EP:GND=GND | Pass; TP correctly grounded; 3.3-V/5.8-GHz performance remains an open item |
| **U401 TRF37D73**, section 5 pin table, 6.3/6.5; VCC 3.0–3.45 V | 1:VCC=3V3_RX; 2:RFIN=IF_5; 3:NC=GND; 4:NC=GND; 5:PWDN=TX_ON; 6:NC=GND; 7:RFOUT=IF_6; 8:NC=GND; 9/PowerPAD:GND=GND | Pass; grounding NC pins is explicitly recommended |
| **U402 ONET8501P**, same p3/p4 tables | 1:GND=GND; 2:DIN+=LIM_P; 3:DIN−=LIM_N; 4:GND=GND; 5:COC1=COC421; 6:COC2=COC422; 7:DIS=GND; 8:LOS=LOS; 9:VCC=3V3_LIM; 10:DOUT−=RDL_N; 11:DOUT+=RDL_P; 12:VCC=3V3_LIM; 13:RATE1=GND; 14:RATE0=GND; 15:SCK=3V3_LIM; 16:SDA=open; 17/EP:GND=GND | Pass; 2.2-GHz strap, SCK held high isolates shared 0x44 address; SDA has internal 100-kΩ pull-up |
| **U501 Nexperia 74LVC1G57**, p3 Tables 3/4, Figure 8; inputs 5.5-V tolerant | 1:B=GND; 2:GND=GND; 3:A=TX_DISABLE; 4:Y=TX_ON; 5:VCC=3V0; 6:C=ARM_N | Pass; with B=0, C=0 gives Y=NOT A and C=1 forces Y=0: exactly NOR, with Schmitt inputs |
| **U502 SN74LVC1G14DCKR**, Figure 4-2/Table 4-1, section 5.3 thresholds | 1:NC=open; 2:A=RX_WAIT; 3:GND=GND; 4:Y=RX_ON; 5:VCC=3V0 | Pass |
| **U503 ADS7128**, pin table and p16 Table 2; AVDD/DVDD 2.35–5.5 V | 1:AIN2/GPIO2=CHAIN_OFF; 2:AIN3/GPIO3=ATT_LE; 3:AIN4/GPIO4=ATT_CLK; 4:AIN5/GPIO5=ATT_SI; 5:AIN6/GPIO6=open; 6:AIN7/GPIO7=TX_ON_S; 7:AVDD=3V0; 8:DECAP=DECAP; 9:GND=GND; 10:DVDD=3V0; 11:ADDR=open; 12:ALERT=open; 13:SCL=SCL; 14:SDA=SDA; 15:AIN0/GPIO0=PA_DET; 16:AIN1/GPIO1=ARM_N; 17/EP:GND=GND | Pass; DNP/DNP at ADDR deliberately selects 0x10; all GPIOs default to analog inputs |
| **U504 AT24C02M5**, p2 Figure 1-1; fixed address 0x50 | 1:SCL=SCL; 2:VSS=GND; 3:SDA=SDA; 4:VCC=3V0; 5:WCB=EE_WP | Pass; high WCB protects identity |
| **U505 TMP117**, Figure 5-1/Table 5-1; address 0x48 | 1:SCL=SCL; 2:GND=GND; 3:ALERT=TX_FAULT; 4:ADD0=GND; 5:V+=3V0; 6:SDA=SDA; thermal pad=GND | Pass; ALERT is open-drain and needs host pull-up |

No wrong pin-to-net connection was found. In particular, the new U501 is not the old plain NOR: its actual B/A/C truth table was evaluated explicitly.

### 5.2 Pad 1 and orientation from placed pads

Coordinates are board-local from `work/pads.csv`, read with KiCad 10's `pcbnew`, not copied from `gen/place.py`. “Top-view” drawings are mirrored when comparing underside parts. All placements below passed both pin-number geometry and `mfg/make_release.py`'s independent JLCPCB drawing/placement check. Sources: ONET p3; SKY p1–2 and p6; PE43711 p24–25; TQP5525 p9–10; BGS12SN6 p12–13; LTC5510 package/pin drawing; TDK filter/balun p2; respective vendor package drawings for the remaining ICs; Amphenol 132289 drawing for J2.

| Ref | Side / degrees | Pad 1 x,y | Ref | Side / degrees | Pad 1 x,y |
|---|---:|---:|---|---:|---:|
| U101 | F / 0 | 9.137, 2.250 | U402 | F / 180 | 12.062, -1.450 |
| U102 | F / -90 | 17.946, 1.750 | U103 | F / -90 | 24.846, 1.750 |
| U302 | F / 90 | 40.204, -2.400 | U303 | F / 90 | 33.304, -2.400 |
| U201 | F / 0 | 30.600, 0.750 | U202 | F / 0 | 37.262, 1.750 |
| U203 | F / 180 | 44.100, 1.950 | U301 | F / 180 | 42.950, -3.400 |
| U304 | F / 180 | 23.838, -1.925 | T301 | F / 180 | 29.700, -3.400 |
| FL101 | F / 0 | 14.625, 2.750 | FL102 | F / 0 | 21.525, 2.750 |
| FL301 | F / 180 | 36.625, -3.400 | FL201 | F / 0 | 45.345, 2.350 |
| U401 | B / 0 | 21.450, -2.450 | — | — | — |
| U501 | B / 0 | 27.363, 2.250 | U502 | B / 180 | 28.588, 3.550 |
| U503 | B / 180 | 22.662, 2.050 | U504 | B / 0 | 28.662, -2.050 |
| U505 | B / 0 | 41.512, -1.950 | U901 | B / 0 | 7.350, 1.150 |
| U902 | B / 0 | 14.463, 4.050 | D501 | B / 0 | 31.800, 3.600 |
| J2 | F / 0 | 50.400, 0.000 | — | — | — |

**Hand checks of two underside parts.** U501's placed sequence is B/GND/A on one side and Y/VCC/C opposite; after mirroring the bottom view it agrees with Nexperia Figure 2, and B=GND/C=ARM_N is the intended NOR. U503's pin 1 is right/down at 180°, with pins 1–4, 5–8, 9–12 and 13–16 proceeding around the QFN in the same direction as TI's top-view pinout after mirroring. D501 pad 1 is the cathode (`RX_WAIT`), pad 2 the anode (`TX_ON`); the release explicitly asks for its stripe check. All other 0201 resistors, capacitors and inductors are non-polar, so pad 1 has no electrical orientation requirement; their two landed pads use the expected 0603-metric outlines. C304 is DNP and has no paste.

### 5.3 Twenty SFP contacts

INF-8074i page 9 Figure 2 and page 10 Figure 3 were used in the same top-view orientation as the board (rotating the whole drawing does not change pin order). Pads are 0.60 mm wide on 0.80 mm pitch. Edge starts are 0.5 mm for first-mate ground, 0.9 mm for second-mate power and 1.3 mm for third-mate signals; all end at x=4.0 mm. The tongue is 9.2±0.1 mm wide, board/order thickness 1.0 mm (1.016 mm nominal stack), and the order requests a 0.3 mm ×45° bevel on both faces. No via is in a contact.

| Pin | Side | Agreement name / net | y (mm) | Mating / verdict |
|---:|---|---|---:|---|
| 1 | B | VeeT / GND | 3.4 | First; pass |
| 2 | B | TxFault / TX_FAULT | 2.6 | Third; open-drain TMP117, pass |
| 3 | B | Tx Disable / TX_DISABLE | 1.8 | Third; interlock input, pass |
| 4 | B | MOD-DEF(2) / SDA | 1.0 | Third; pass |
| 5 | B | MOD-DEF(1) / SCL | 0.2 | Third; pass |
| 6 | B | MOD-DEF(0) / GND (MOD_ABS) | -0.6 | Third; grounded presence indication, pass |
| 7 | B | Rate Select / RATE_SEL | -1.4 | Third; 100 kΩ to ground, pass |
| 8 | B | LOS / LOS | -2.2 | Third; U402 open-drain, pass |
| 9 | B | VeeR in SFP; RS1 here / RS1 | -3.0 | **Not grounded**, intentionally; 100 kΩ to ground. It has the 0.5-mm ground-pad start rather than 1.3-mm signal start; harmless passive early contact, but a documented exception to third-mate sequencing |
| 10 | B | VeeR / GND | -3.8 | First; pass |
| 11 | F | VeeR / GND | -3.4 | First; pass |
| 12 | F | RD− / RD_N | -2.6 | Third; pass |
| 13 | F | RD+ / RD_P | -1.8 | Third; pass |
| 14 | F | VeeR / GND | -1.0 | First; pass |
| 15 | F | VccR / VHOST | -0.2 | Second; pass |
| 16 | F | VccT / VHOST | 0.6 | Second; pass |
| 17 | F | VeeT / GND | 1.4 | First; pass |
| 18 | F | TD+ / TD_P | 2.2 | Third; pass |
| 19 | F | TD− / TD_N | 3.0 | Third; pass |
| 20 | F | VeeT / GND | 3.8 | First; pass |

### 5.4 Self-entered states and antenna exposure

Logic was evaluated from the actual U501 truth table, not just `model.py`. H=high, L=low, Z=unpowered/high impedance. U203/U301 both use CTRL=RX_ON: low selects PA/termination, high selects the receive path. “RX path” is not itself an emission; any unwanted LO feedthrough through the disabled PA is uncharacterized (B2). The quiet-pattern rule H9 is essential around every transition.

| State | ARM_N | TX_ON / PA_EN | RX_ON / switches | Attenuator / antenna result |
|---|---|---|---|---|
| Live host, first power, unconfigured | H by R502 | L / L | H after RC delay / RX path | 31.75 dB startup; U101 disabled by CHAIN_OFF=H; PA off, no asked emission |
| Unknown/ordinary host | H | L / L | H / RX path | Same; known F02: receive chain can exceed 1 W even though silent |
| Host off, no cage power | 0 V | L by R504 / L | 0 V / unpowered | No source; host inputs are AC-coupled or tolerant/passive |
| 3.3 V slowly rising, U901 not settled | H once 3V0 rises | L; cannot exceed 3V0 / L | Initial L, then H / RX path | PA remains below its 1.8-V enable threshold until logic valid; attenuator initializes at maximum |
| 3.135 V at contacts | H before arming | L / L | H / RX path | Silent; PA's 3.15-V minimum is not guaranteed after drops (known open item), so arming cannot guarantee rated output |
| 3.465 V at contacts | H before arming | L / L | H / RX path | Silent; above H6 but below IC absolute maxima; known F02 worst supply-range power is worse |
| I2C stuck before arming | H | L / L | H / RX path | No register change; silent |
| I2C stuck after arming | Retains prior value | TX_DISABLE controls | Normal interlock | Can continue only if already armed **and** enabled; no new command is possible |
| ADS7128 reset/brownout | H by R502 | L / L | H after delay / RX path | GPIOs return to inputs; CHAIN_OFF=H and attenuator controls pulled low; silent |
| TX_DISABLE falls while armed | L | H / H | L promptly / PA and termination | Antenna connected to PA; host must already play quiet pattern, then coded carrier |
| TX_DISABLE rises while armed | L | L / L | Held L for 1.5–3 µs, then H / delayed RX | PA turns off in ≤0.8 µs; switch/LNA delay protects U302; quiet pattern remains required |
| Host reset/reconfiguration after arming | **Stays L** | Depends on TX_DISABLE | Depends on TX_DISABLE | H9(c) must disarm or cut power first. This accepted limitation is not a hardware reset interlock; an unknown ZCU102 transistor state cannot be assumed safe |
| TX_DISABLE open | H by R501 | L / L | H / RX path | Silent even if armed |
| TX_DISABLE low while unarmed | H | L / L | H / RX path | Silent; U501 C=H forces Y=L |

The 74LVC1G57 inputs are 5.5-V tolerant and support partial power-down; the SN74LVC1G14 also supports partial power-down. R504 keeps PA_EN low when its gate is unpowered. No additional radiation-enabling state was found. The accepted reset persistence and unknown disabled-PA feedthrough prevent a stronger “nothing at the antenna under every possible waveform” claim than the interlock alone can support.

### 5.5 Stage levels and stress

These are regenerated typical levels from `work/simulations.log`; input/output are dBm unless noted. Compression limits are not absolute-maximum ratings. The RX example uses -60 dBm at the jack simply to show each stage; the 1-km budget is -86.5 dBm. A second module one metre away gives about -26.5 dBm, safely below the enabled LNA's +1 dBm absolute maximum.

| Stage / state | Input → output | Limit / verdict |
|---|---|---|
| Host → U101 | 0.5–1.2 Vpp differential at contacts; U101 set to 900 mVpp differential output | ONET8501P p4: 2.0 Vpp operating overload, ±2.5 V absolute; output range 700–1100 mVpp at 900 setting. Pass |
| U102, TX common chain | -21.7 → -8.7 | SKY65404 p2–3: input IP1dB -5 dBm minimum, enabled absolute +1 dBm. Pass; typical output P1dB about 9 dBm |
| U103, TX common chain | -10.4 → +2.0 | Same limits. Pass; input margin 5.4 dB to minimum IP1dB, output typical margin 7 dB |
| U201, minimum attenuation | -7.8 → -10.4 | PE43711 p3: +23 dBm CW operating, +31 dBm absolute. Pass |
| U202, TX | -10.4 → +19.5 after modeled compression | TQP5525 p2: RF input absolute **+5 dBm**. Even +1.74 dB for maximum limiter swing and +6 dB for maximum two-LNA gain gives about -2.7 dBm, passing input. Output power/ruggedness is not guaranteed; known F03 |
| U203 / FL201 / J2, TX | +19.2 at switch; +18.2 at antenna filter; **+17.2 at jack** | BGS12SN6 p9–11: +30 dBm CW operating, +32 absolute; FL201: +31 dBm CW. Pass forward levels; target +17±3 dBm is typical, not guaranteed |
| U103 → U304 LO in RX | +0.4 at U103 output; **-1.7 at LO+** | LTC5510's -6 to +6 dBm LO range is specified only to 5 GHz; p26 shows operation to 6 GHz at 5 V. Level plausible, 3.3-V performance unverified |
| U302, RX example | -63.3 → -50.3 | Enabled input absolute +1 dBm. Large margin |
| U303, RX example | -51.9 → -38.9 | Same; large margin |
| T301 → U304 RF | -39.2 → -40.6; mixer IF output -40.1 | No stress. Mixer conversion gain/NF at 3.3 V and 5.8 GHz is explicitly an estimate |
| U401, IF | -41.9 → -21.9 | Typical output P1dB +16 dBm; large margin. PWDN high in TX |
| U402, return limiter | -24.9 at input; CML output to host | Far below ±2.5 V differential absolute input; output amplitude register's power-up value is not documented, so 300/600/900-mV choices need a host-level check |
| **U302 disabled during TX** | +19.2 at U203 RF1; about **-11.4 at U302 input** after two minimum 15-dB common-to-off isolations and copper | Disabled LNA absolute **+10 dBm**. Pass by >21 dB. At +22 dBm PA output, still about -8.6 dBm |
| R301 during TX | About +4.2 dBm after first off-isolation | About 2.6 mW in 49.9 Ω, within an ordinary 0402 resistor's power rating; pass |
| Another module 1 m away | About -26.5 dBm at receive antenna input | Enabled LNA +1 dBm absolute; pass with large margin |
| Open/short jack | Full reflection at U202 output | **Not decided by level arithmetic**; known F03. Switch/filter forward-power ratings still pass |

No input floats except intentional maker-approved NC/DNP cases. AC coupling prevents host DC at the limiter inputs; control inputs that can be driven while a rail is off are either 5.5-V tolerant/partial-power-down parts or passive 100-kΩ inputs. The numerical budget does not establish stability, gain spread, temperature spread or mismatch survival; those are listed separately rather than hidden behind a “pass”.

## 6. Checked and found right

- **Regeneration:** `gen/circuit.py`, `gen/draw.py`, `gen/board.py`, `tools/drc.py -v`, `gen/panel.py` and `mfg/make_release.py` all completed: 135 parts, 95 nets, zero ERC/DRC/unconnected/parity faults, clean 70.4×70.0-mm panel and successful offline release. Logs: `work/generation_and_order.log`, `work/release_final.log`.
- **Independent pin audit:** every IC/filter/balun/switch pin and exposed pad was compared with its maker's table and the placed net. No wrong connection was found. U501's new configurable-gate truth table is correctly wired as a Schmitt NOR; U304's TP pin and all mandatory exposed grounds are correctly handled.
- **Orientation:** all 25 non-two-pin placements plus J2/D501 were read from `hardware/RabbitEars.kicad_pcb` and checked against maker/JLC drawings. Two underside parts (U501/U503) were transformed by hand. DNP paste suppression and the bottom diode instruction are present.
- **RF copper:** independent filled-polygon analysis confirmed the ground reference under the RF routes. Independent track extraction found ≤0.104-mm host-pair length mismatch. The solved mixer match was independently reproduced after correctly converting Table 1 from parallel to series impedance; the design's 41+j22 Ω is appropriate.
- **Field results:** `sim/field/chain.py` was rerun. Returns/losses, tap, LNA input networks, jack and copper-only loop margins agree with the report. A **fresh openEMS w3 solve completed all nine ports**; its mixer result (-23.1 dB, 0.23 dB) independently matches the kept result (-23.3 dB, 0.23 dB), with reciprocity error 0.004 (`work/field_w3_rerun.log`, `field_w3_chain.log`). These are passive-copper results, not a substitute for chip S-parameters.
- **Interlock and timing:** state table, switch truth tables, PA/LNA enable thresholds, startup attenuation and RC hold-off agree. `re_guard.v` enforces quiet-time ordering, a 50-ms presence delay, live word clock, watchdog, transceiver ready and maximum TX-low duration; `re_slots.v` withholds coded output when permission is lost.
- **Order:** cached MPN/value/stock and all placement transforms pass. Filled/capped vias, gold-finger bevel, panel rails/fiducials/tooling and hand-jack instructions are present.
- **Blind tests:** the interlock, courtyard and MPN checks caught their planted faults. The intended RF-width fault was not caught, documenting a real coverage limit.
- **Prior-review comparison, after my list was written:** image noise (F01), ordinary-host power (F02), open/short PA ruggedness (F03/M7) and antenna protection (M20) were independently reproduced but removed from the new-findings table as duplicates. Their unresolved status remains visible in section 4 and the verdict. The earlier F04 capacitor concern is correctly graded “no problem”: TPS7A20 section 8.1.1's 1-µF nominal recommendation explicitly assumes 50% effective capacitance and exceeds 0.47 µF.

## 7. Could not check

- **No physical measurement exists.** Use a VNA for every RF input/output and both antenna states; a spectrum analyzer for spurs, oscillation, PA-off LO feedthrough and open/short behavior; a power meter for output flatness. Chip-level S-parameters are absent, so the copper solver cannot prove total match/stability.
- **Power and interlock:** use a current probe/log analyzer and oscilloscope at the cage contacts for startup, brownout, TX_DISABLE edges, PA stop and 100-µs load steps. Exercise stuck I2C, reset and slow rails on ordinary, ZCU102 and Brain-1 hosts. The Brain-1 pod schematic was unavailable offline; obtain it and measure its loaded 3.3-V rail before arming.
- **Receiver:** measure conversion gain and NF at 3.3 V/5.8125 GHz, image-inclusive sensitivity, and the second limiter's threshold/hysteresis with a signal generator and calibrated noise source. The mixer's local performance remains the largest guessed electrical figure.
- **Timing:** use a temperature chamber and a stable phase reference to measure each module's TX/RX/shared-path delay versus temperature and within slots. Host transmit PLL phase noise, transceiver edge asymmetry and eye at 5.8 GHz need a high-bandwidth oscilloscope/phase-noise measurement; they cannot be inferred from the FPGA guides.
- **Radiocompliance:** repeat the pattern test using measured high/low edge skew, then measure conducted/radiated emissions. The ideal-edge scripts are not an FCC measurement.
- **Ruggedness:** test PA open/short/all phases while limiting current and watching temperature; perform charged-cable/IEC ESD on the complete SMA network. No data sheet supplies those system-level results.
- **Capacitors:** TPS7A20 section 8.1.1 explicitly recommends 1 µF nominal for approximately 50% effective capacitance, exceeding the 0.47-µF stability minimum. A biased LCR measurement would still be useful to establish the small remaining margin and transient performance, but this is not a finding.
- **Mechanics:** the supplied `~/.local/bin/freecadcmd` symlink had no target, so `mech/shell.py` and `tools/check_shell.py` could not be rerun (`work/shell.log`). The source, existing STEP and drawings were reviewed instead. Use FreeCAD 1.1 to regenerate them, then a real cage/bezel, extraction tool, torque gauge and vibration/thermal test for the first shells.
- **Manufacturing:** no network means no fresh stock, process or vendor confirmation and no actual JLCPCB preview. Use `--refresh` and inspect the uploaded placement/gerber preview before payment. No commercial EM solver was available; the review used the project's openEMS results and an independent geometry/budget analysis.

## 8. Publishing concerns

The report cites data sheets only by document/page/table and uses board coordinates and relative paths. It contains no data-sheet prose dump, page image, crop, credential, personal contact detail or other reviewer's report. No private conversation log was read. An accidental project-wide grep exposed six lines of an earlier review before the independent list was complete; that event is recorded in `RUN.md`, those lines were not used, and the formal comparison happened only after the independent list. Temporary data-sheet text extraction and the schematic PDF were removed from publishable scratch output. One runtime-owned `copilot-credential-ca-*.pem` under `work/big/tmp/` could not be removed (`Device or resource busy`); it is not review content and was not read. The sandbox owner should exclude that runtime file from publication.

## 9. Commands, scripts and patches

All project execution was in the private clone `project/`; `TMPDIR` was `work/big/tmp` and `OMP_NUM_THREADS=4`. `$EM` denotes `~/.local/micromamba/envs/em/bin/python`, `$KC` denotes `~/.local/kicad10/AppDir/AppRun`, and `$D` this review directory. No original-project script was run.

1. `git clone -q --no-hardlinks <project> $D/project`; created `build`, `work/big/tmp`, `patches`; linked the read-only `datasheets`; copied both offline JLCPCB caches.
2. `python3 gen/circuit.py && python3 gen/draw.py && python3 gen/board.py && python3 tools/drc.py -v && python3 gen/panel.py && python3 mfg/make_release.py` → `work/generation_and_order.log`.
3. `$EM sim/field/chain.py`; `python3 sim/chain_budget.py`, `sim/pattern_mask.py`, `sim/heat.py`, `sim/supply_drop.py` → `work/simulations.log`.
4. `$KC kicad-cli sch export pdf -o $D/work/schematic.pdf hardware/RabbitEars.kicad_sch` (review only; removed before publication).
5. `python3 sim/networks.py`; `python3 sim/host_edges.py` → `work/networks.log`, `work/host_edges.log`.
6. `python3 $D/work/extract_design.py` → `work/pins.md`; `$KC python3.11 $D/work/extract_pcb.py` → `work/pads.csv`; `$KC python3.11 $D/work/extract_tracks.py` → `work/high_speed_tracks.log`.
7. `$KC python3.11 project/sim/field/export.py project/hardware/RabbitEars.kicad_pcb $D/work/field/copper.json`; `$EM $D/work/check_copper.py` → `work/copper_check.log`.
8. `$EM $D/work/check_mixer.py` → `work/mixer_check.log`; this independently validates the parallel-to-series mixer model and does not support a finding.
9. `$EM sim/field/model.py export`; `nice -n 19 $EM sim/field/model.py run w3 2` → `work/field_w3_rerun.log` (fresh openEMS mixer-window solve completed; results in section 6).
10. Blind faults: U501 `In1=3V0`, W50=0.20 mm, U202 moved onto U203, wrong 49.9-Ω MPN. Ran `gen/circuit.py`, `gen/board.py`/`tools/drc.py`, and `mfg/make_release.py` as appropriate; logs are `work/blind_{gate,width,overlap,release}.log`. Restored every source fault and regenerated the clean release.
11. Proposed patches made with `git diff` in the clone: `patches/B4-if-budget.patch`, `patches/D1-host-documentation.patch`, `patches/D2-shell-clearance-note.patch`. Patched simulations were rerun into `work/networks_patched.log` and `work/chain_budget_patched.log`.
12. Read `design_reviews/GRADES_2026-12-24.md` only after the independent findings list; removed duplicate findings and checked the capacitor grading as recorded in section 6.

`work/extract_design.py`, `extract_pcb.py`, `extract_tracks.py`, `check_copper.py`, and `check_mixer.py` are the review's own scripts. No source patch is offered for B3 because choosing its fix requires an RF measurement/layout decision; the other fixes are documentation/simulation corrections.
