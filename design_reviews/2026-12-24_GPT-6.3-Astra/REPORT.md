# RabbitEars rev A - independent pre-order review (fac848a)

## 1. Verdict

**Do not order this revision as a working radio, or the shells as a matched kit.** No hardware measurements.

1. The source and PA are not safely sequenced or jointly inhibited (M4/M7). Scope both enables and conducted RF through reset, stuck writes and every slot edge.
2. The gain budget admits too little LO and TX even at minimum attenuation (M26); at 1 km even nominal gain does not assure limiting (M19). Measure both paths and run a cabled two-head sensitivity and timing test.
3. The dimensional stack admits jams, shorts and loss of PA cooling (M15). Gauge first articles with real board, jack, solder and thermal pad through the whole insertion and release stroke.

Likeliest other "dead" bring-up cases: starved limiter or collector (M9/M11, scope at pins under steps), blank/late EEPROM or rejected port (M13, controlled programmer and bus trace), drains under U201 or bad fine joints (M12/m11, CAM check and X-ray). No verified universal pin swap. Fix before a restricted, screened engineering lot; that lot still has to establish stability, timing and ruggedness.

## 2. Findings, worst first

|ID|Severity|Confidence|Question|Title|Smallest fix|
|---|---|---|---|---|---|
|M4|major|verified|A1,E2|GPIO direction write alone can arm, and arming does not gate LO|Preload, read back, enable last; interlock the source|
|M7|major|verified|A1,A3,B1,B6|RX intentionally drives RF into the disabled PA|Disconnect or dump the TX tap until PA ready|
|M5|major|verified|A3,A4,B6|Open/short and stop-time claims use the wrong PA conditions|Restrict loads, qualify at 3.3 V, add protection|
|M28|major|verified|A1,E2|ECP5 weak-pull calculation does not cover an unpowered bank|Sequence cage and fanout; use fail-safe inhibit independent of GPIO|
|M2|major|verified|A1,E1|RATE_SEL can overdrive U503 even at full power|Drop R513 and locally terminate IO6, or isolate and divide|
|M3|major|verified|A1,B6,E2|Both input edges can violate the PA interlock gate's spec|Use qualified Schmitt inputs and tighten H5|
|M10|major|verified|A1,A2,E1|No guaranteed 13 ms start, 6 mA inrush or controlled shutdown|Sequence U901 and hold RF reset on independent power-good|
|M14|major|verified|A1,A5,C2,E1|AC coupling passes TD while U101 is unpowered; full MSA swing exceeds its overload rating|Require quiet input until ready and set swing limits|
|M26|major|verified|A3,B1,B3|The low-gain case has no way up; the LO has no level control|Measure paired TX/LO gain, reserve headroom and add trim|
|M19|major|verified|B4,B5,E2|At 1 km there is no assured square wave at the host|Specify a noisy one-bit receiver and prove acquisition/phase|
|M25|major|verified|B1,B3,B4|6 dB is not supported for the wanted sideband at the jack|Budget the image explicitly; add rejection or revise the target|
|M15|major|verified|D1,D2,D3|Allowed shell and board tolerances include interference and loss of heat contact|Datum and tolerance mating features, gauge a first article|
|M21|major|likely|D3,C4|During cover placement the hold-down sweeps the mixer EN solder toe|Notch or move rail and check populated swept volume|
|M11|major|verified|A2,B4,E2|L403 alone can spend 72 mV of the mixer's 100 mV H6 allowance|Lower DCR, budget each collector and sequence EN locally|
|M9|major|verified|A2,A5,B5|The limiter's 5 mV rail budget starts outside the regulator accuracy spec|Guarantee headroom at U902, check effective bypass and actual pin minimum|
|M22|major|verified|A2,A4,B6,E2|600 mA has no demonstrated margin; separate LNA enables omitted|Budget drive current, slot overlap and high PA current|
|M13|major|verified|E1,E2,A2|Identity and mode power do not make this safe on an ordinary port|Restrict to a qualified cage and a private power grant|
|M1|major|verified|B5,E2|H8's end-to-end calibration loop does not exist|Calibrate against a second coherent head; change H8|
|M24|major|verified|B5,B6,E2|Naive slot pairing alone can spend the 5 ps; propagation eats the guard|Schedule at a common epoch, range-gate and interpolate|
|M27|major|verified|B5,E2|Shared pattern delay enters the two-way offset almost undiminished|Measure serializer, TX and LO phase per start and under load|
|M29|major|verified|B5,E2|800 Mb/s is a grade-specific ceiling, not a sampling specification|Specify -8, bank, clocks, capture qualification and phase reconstruction|
|M20|major|verified|A3,C3,F1|DC drain is neither a 5.8 GHz part model nor surge protection|Measure launch with real L201 and design transient return|
|M17|major|verified|D1|Legal rounded cage can foul straight cover even at nominal part size|Relieve long corners and use a minimum-cage gauge|
|M18|major|verified|D1,D3,C3|Jack solid understates lower legs; flange stack consumes the PCB datum|Model real legs and hardware; fixture the clamped assembly|
|M16|major|verified|D1,D2|General tolerances cannot deliver the specified latch and stops|Control critical dimensions and edge breaks on drawings|
|M23|major|likely|D2,D3|M2 side ligament below the shop's cited minimum; square internal steps|Move holes, relieve mating corners and get tool-access review|
|M12|major|verified|C4,F2|Nine paste-centred holes per board absent from via callout|Explicitly fill/cap both drill sizes; confirm fabrication map|
|M6|major|verified|B1,G2|The quoted 100 kHz mask result uses 500 kHz averaging|Compare actual repeating sequences at the specified resolution|
|M8|major|verified|A1,B5,F1|No guaranteed 30 dB adjustment or serial low margin|Use calibrated whole-dB states, verify interface and range|
|m13|minor|verified|B1,B2,C1,C2|The unused limiter output is not a matched broadband load|Route and terminate the balance leg as RF; isolate control vias|
|m16|minor|verified|A4,B4|3 dB IF pad does not guarantee limiter headroom at 1 m|Measure individual pins, fit alternate pad or switch IF gain|
|m17|minor|verified|A1,G3|Interlock test passes with both inhibiting pulls individually reversed|Assert defaults, timing population and a separate maker pin map|
|m18|minor|verified|F2,G3|A backward D501 passes the upload orientation gate|Check both diode ends explicitly and require a stripe inspection|
|m19|minor|verified|C1,G3|An RF width change leaves both DRC and stored field results green|Check actual routes and bind solved data to the input geometry|
|m20|minor|verified|F2,G3|A missing PA BOM line still produces a successful release|Derive expected placements independently from fitted PCB parts|
|m14|minor|verified|B2,C1|Not a continuous plane with local returns everywhere|Shorten switch and bypass returns; move serial/detector vias|
|m15|minor|verified|C2,E2|Only part of the pair is near 100 ohm in section|Model the mated contact, short necks and capacitors together|
|m9|minor|verified|C4,F2|Finger finish and registration left to chance|Require performance-equivalent finish, profile-to-Cu and wear checks|
|m10|minor|verified|F1|Two TDK families already flagged for new designs|Reserve exact stock and characterize replacements|
|m11|minor|likely|C3,F2|0.22 square paste transfer needs its own process window|Approve thin or stepped stencil with assembler|
|m12|minor|verified|F2,B3|DNP differential matching cap still gets paste|Exclude C304/C1304 from stencil or explicitly approve printing|
|m5|minor|verified|C3,F1|FL201 has the other filter's lands|Give 2263 its own footprint and rerun launch check|
|m21|minor|verified|C3,B3|Jack centre land is staggered at the opposite end|Agree pad registration with connector maker and qualify actual launch|
|m22|minor|verified|D3,E1,C4|Jack hardware can defeat host chassis isolation|Agree a host bonding scheme or isolate the panel hardware|
|m6|minor|verified|F1,G2|Thermometer order code silently changes grade|Name TMP117AIDRVR throughout or source the M grade|
|m8|minor|verified|F1,F2,G3|Release skips stock and cost of L405|Skip only value comparison, still check the order|
|m7|minor|verified|G3,F2|Standalone DRC can exit success on opens|Include unconnected_items in exit condition|
|m4|minor|verified|A3,C3|Power and LNA pads differ from reference geometry|Review apertures, ground return and RF layout before release|
|m2|minor|verified|E1,B5|Setting polarity alone does not make TX_FAULT a thermal trip|Program limits, mode and polarity, verify after power cycle|
|m3|minor|verified|A5,B1,G2|Budget requires programmed swing, not a documented reset state|Program U101; measure U402 on power-up|
|m1|minor|verified|E1,E2|H5 omits bus rise time, stretch and power sequencing|Specify pulled-up bus load and delayed discovery|
|m23|minor|verified|E2,G2|H4 overlooks the frequency-loop force bit|Correct H4; test this path without relying on it|
|N1|note|verified|G2|Conflicting release status|Refresh PLAN against this commit|

## 3. Findings in detail

Locations are (x,y) mm from the tongue edge and centre, positive toward J2 and down as seen from above, including for back-side (B) parts. Unless specified, locations give part origins; see 5.2 for pad 1.

### M23 - Thinner than the two rear skirts (major, verified dimensions, likely DFM risk)

`mech/shell.py:36-42,61-73,87-105`, `mech/drawing.py:18-25`, tray and cover drawings, (56.5,+/-5.55). Within a half-width 6.8 wall even the drawn 1.6 pilot leaves **0.45** to the outside. M2 full diameter leaves **0.25** (6.8-5.55-1); 0.50 to each 55/58 end. Cover clearance hole has only 58-56.5-1.1=**0.40** rearward-to-free-edge ligament. All before position error or deburr. `mech/ORDER.md` cites 0.5 least and mentions 0.65 skirts, not these. A ligament isn't necessarily subject to the shop's free-wall rule, but a breakthrough or thread bulge also eats the 0.10 nesting gap. M2x5 penetrates about 4.10 after 0.90 roof vs 4.50 full thread, **0.40** nominal bottom allowance before lead/runout and tolerance; M2x4 gives 3.1 engagement. 1.6 by 6 pilot is plausible for a controlled bottom tap, not an automatic hand-tap substitution.

R1.5 in the main pocket does not round the **reentrant** corners where rectangular hold-down ribs meet walls, hook windows/inside steps or the little floor supports. The 1.10 high side slot above a 0.65 lip needs access from the side, not just a 3 mm end mill from below. Pocket relief and wall bosses also change tool reach. Move centres inward while retaining clearance to the 6.6 jack slot (e.g. |y|=5.05 gives 0.75 on both sides at M2 major), increase end distances as needed, specify corner relief, cutter radii and screw envelope in both files; get tool-path/fixture, pull-out and flatness approval. Likely needs side setups and sacrificial support. No showstopper proven for a capable shop.

### M21 - The fitting path is tighter than the final fit (major, likely risk, verified swept envelope)

`mech/shell.py:64-67,144-165`, U304.5 RX_ON (22.975,-4.7375). `work/fit.py` on supplied STEP, `work/fit.log`: no final intersection. At -2.2 insertion offset, however, the cover rail x=24.9..28 becomes **22.7..25.8**, y starts at -5.30, underside just 0.10 over PCB. It intersects the project's own reduced U304 courtyard box by **0.214 mm3**, also at three approach heights, and through -0.4 of the slide. The moving checks use bare PCB/jack and tray, not these component boxes. **Not** proof the package collides: the 4 mm body ends near -4.9. But the actual EN pad runs to **-5.275**, only 0.025 lateral to a moving metal rib, overhung within the very 0.15 board shift the static check allows. A solder fillet, tilt or gouge there can short the receiver command. Shorten/relieve that rail past the whole swept envelope, check populated motion and actual fillets including tolerances and isolate if necessary.

### M22 - The 600 mA margin can disappear (major, verified undercount and stress case, not measured)

`sim/chain_budget.py` supply table, `gen/circuit.py:70-99,129-144`, U102/103/302/303.1 and .6, U502.4, J1.15/16. SKY65404-31 p.3 table 4 distinguishes **drain** 11/15 mA typ/max from **enable** 2.3/3.0 mA at 3 V. The two always-on parts alone add ~4.6 mA to the script's counted drain; all four in RX ~9.2 mA, already above the entire 5 mA "attenuator, switches, logic, sensors" bucket. Actual EN voltages are slightly lower so measure. Substitute TQP5525 p.2's 470 mA **typical at +22 OFDM**, not a maximum nor the predicted current at +19: 545+50+4.6 = **599.6 mA**. Two 61 instead of 48 mA limiters and 15 instead of 11 mA drains make it 634 mA before other errors. Conversely, at the original 420 mA estimate and the same IC maxima, about 584 mA. RX typ plus enables near 297, before device spread.

On TX request, IF current need not be zero as PA starts (TRF37D73 p.5 tOFF to **10% RF power** 1.4 us, not supply current; mixer turn-off 0.6 us typical, LTC5510 p.5). Overlap of 545+53+88=686 mA before LNA currents is an envelope to test, not a waveform. Measure all steps and enforce current, headroom and duty constraints; power down RX first or stagger PA ramp and delay unblank. Don't interpret "600 mA continuous and in 100 us steps" as a sub-us impedance mask.

### M19 - Carrier tracking is not a clean IF waveform (major, verified budget/spec mismatch)

`sim/chain_budget.py` receive and range outputs, `gen/circuit.py:174-187`, U402.2/3 (10.6,-2.2). Even **accepting** +17.2, 4 dB combined antenna gain, 107.7 free-space loss and 35.4 gain gives **-51.1 dBm** at the limiter. Into the assumed 50 ohm single-ended load this is sqrt(50 x 10^(-8.11)) = 0.623 mV rms, **1.76 mVpp** sine. Even doubling the effective impedance gives only 2.49 mVpp at the same power. Compare 20 mVpp for assured limiting in the ONET8501P p.5 test and even the 5 mV typical 2.125 Gb/s sensitivity (neither a 212 MHz sine spec). Their noise estimate -49.6 dBm is **larger** than the signal. The 79.7 dB-Hz figure helps only *after* correlation/averaging. It cannot be used to establish limiting, correct edge count, LOS, BER or a clean clock before correlation.

Budget gain/threshold and stationary as well as moving sensitivity with the actual single-leg interface. Measure no-signal and weak-signal output, sample a **noisy** bitstream and correlate the transmitted waveform including frequency offset; test false locks, slips, amplitude-to-phase and recovery. If a clean square is really required, narrow bandwidth or add carrier recovery and switched IF gain with near-range protection. Adding 21 dB fixed gain to cross 20 mVpp is not safe over the required range. This challenges the interface claim, not the possibility of estimating time below 0 dB pre-detection SNR.

ONET p.7 table 3: default RATE 00 LOS threshold **15 mVpp**, well above the desired signal. Don't gate RD acquisition on LOS deassertion.

### M24 - Equal frequency does not mean equal range (major, verified counterexample to sufficiency of H1-9)

`docs/HOST_REQUIREMENTS.md:27-28`, `docs/RESEARCH_2026-12-23.md:34-40,90`, host timestamps at J1.12/13/18/19, path at J2.1. The research **does** mention a symmetric order. Make it mandatory and specify how to implement it: a perfectly ordinary AB, AB sequence, subtracting consecutive slot-centre phases and dividing by two, leaves v x 100 us / (2c) = **5.003 ps** at 30 m/s radial, even with a perfect radio. At 10 us it is 0.500 ps, not <0.001. This is systematic; the sign follows the range rate. At 1 km the flight time is **3.336 us**, 33.36 at 10 km. With aligned 0..100 TX/RX slots and H9 the launched interval [1,99] arrives [4.336,102.336] at 1 km; valid local samples [4,99] overlap only **94.66 us**, 64.64 at 10 km. The last part arrives during local TX. Allow for range uncertainty, analog delay, switch recovery, and clock offset at acquisition.

Interpolate unwrapped forward observations on either side of the reverse observation to the **same physical epoch**, or solve a joint motion/clock model. With +/-100 us and constant 3 g acceleration the half-difference interpolation residual becomes a x (100 us)^2/(4c) = **0.000245 ps** for straight radial motion. This does not remove clock curvature, rotation/phase-centre change, fade or multipath motion. Use actual correlation centroids, not slot indices. Track ~579 Hz Doppler, 0.364 rad per 100 us at the carrier. At a 200 us revisit, half a cycle of radial change takes only ~0.86 ms at 30 m/s; flag missed epochs and reacquire, do not silently unwrap across a fade. Not evidence that a symmetric estimator cannot work.

### M27 - A common TX/LO path need not cancel (major, verified phase coefficient, actual drift unknown)

J1.18/19 -> U101.2/3 (10.6,3) through U103 to C105.2 (27.67,2.75), `gen/circuit.py:81-99,148-155`, H8 and `PLAN.md` section 2. For a low-side LO, IF phase is **received RF minus LO**. A positive delay in the local RF transmit chain causes lag in the remote observation; one in the local LO path causes *advance* in the local observation. Express directional phase as lag divided by 2 pi fc. With clocks and path taken out, A -> B contains `T_A + RF_B - (fl/fc) LO_B + (fi/fc) IF_B`. Thus taking forward minus reverse over two gives a local A term `(T_A - RF_A + 0.96328 LO_A - 0.03672 IF_A)/2`. Include the phase of the sampling reference with its appropriate sign, don't count the oscillator twice. This is about **unobserved signal-path delay after the reference pickoff**, not clock steering.

So the same extra 6 ps between serializer and tap in both modes on just A produces **5.89 ps** apparent clock change, not 0.22 or zero. Opposite 3 ps changes on the two heads do the same. Without a bound even a few ps of asynchronous FIFO, output buffer, filter, limiter or temperature walk matters. A shared physical delay in *reciprocal* jack/antenna sections instead tends to cancel. Measure the correct signed combination with per-start, per-code and temperature calibrations; tap the RF and LO relative to host references on at least one test assembly. M1 explains why DDMTD alone cannot do that.

### M25 - Count the image once, but do count it (major, verified calculation, not measured NF)

`sim/chain_budget.py:62-110`, J2.1 to U304.2/3 (22,-2.9), U401.2, U402.2/3. 5575-212.5 = **5362.5 MHz** is in both 5150..5925 filters, both LNAs' and balun's passbands. No image discriminator. `work/radio.py` uses a matched 290 K Friis model, referred to signal in **one** sideband. Pre-mixer losses 2.94/1.64/1.70 before/between/after 13 dB, NF 1.2 LNAs give **19.72** net gain (not 26), NF 4.30. If the assumed mixer 13 dB is SSB with equal conversion, its own added factor is Fm-2, not twice Fm. At equal image response the total factor is 2 Fpre + (Fm-2)/Gpre + (Fpost-1)/(Gpre Gm); 0.5 dB conversion, 1.8 loss then 20 gain/3.3 NF then pad. **7.47 dB**, not <=6. At 1.0 dB LNA NF and 0.46 switches still **7.20**. Even omitting added mixer/IF noise, 4.30+3.01=7.31. Image weight has to be **below -3.96 dB** relative on the first budget, with no extra wanted loss, merely to touch 6. No evidence of that. Equal image gain is a test case, not a measured fact. `LTC5510` pp.3-5 explicitly use SSB and evaluation losses, not this match/frequency.

Even with the image contribution removed the same model gives 4.63 nominal, **6.52** if switch losses reach 0.75 each, FL201 1.00, FL301 2.0, SKYs 11 gain/1.5 NF and other terms fixed (stress combination, not a joint spec). Characterize conversion, both noise bands, blockers and gain across actual lots, supply and T. If needed tune the **interstage** preselector after U302 for 5.7875, not another lossy element ahead of it. Quote SSB, DSB and effective sensitivity separately. For example a 5362.5 blocker can be just as effective as an in-channel one.

### M26 - Only downwards trim (major, verified margin gap, not predicted yield)

`gen/circuit.py:81-116,149-152`, U101.11 (10.6,3), U103.4, R105, U201.5, U202.3, U304.15. Even granting a matched system and the **typical** 30.5 PA gain, take U101 AMP=11 low 700 mVpp, 35 ps edges (ONET p.5), LNA gains 11 (Skyworks p.3 table 4), 2 dB filters plus same 0.24 pads each, 2.8 dB DSA (PE43711 p.4), no programmed attenuation. `work/radio.log` gives **+10.2 dBm** linear at J2, LO **-9.8** in RX. Even using 1.8 filters instead gives only +10.6/-9.4. Against +14 minimum and even the extrapolated -6 LO this cannot be trimmed out. Conversely 1100 mVpp, 25 ps, gains 16, nominal filters and 2.4 DSA project +28.9 at the switch, +8.8 TX at the mixer LO and +6.6 RX. Do **not** take these last figures as actual: U103 is already near compression and the PA cannot be extrapolated there. Neither bound is a guaranteed joint corner, nor is there a guaranteed PA gain at 3.3 V. This issue persists *before* arguing about real mismatch, PA power and timing.

Sort/measure both common paths; provide switchable gain or reserve several dB before an adjustable split, RF sampling access to LO, and a characterized limiter or safe limit on PA drive. Bring up at high attenuation and lower with an external meter and current cutout. A detector after the PA does not measure LO sufficiency or protect the mixer; it has no feedback to U101 in RX.

### M20 - A bleed is not protection (major, verified gap, damage not demonstrated)

`gen/circuit.py:104-125`, J2.1 (50.4,0), L201 (46.62,0.6), FL201.3, U203.5. Murata LQW15AN10NG00D p.1: 10 nH +/-2% **at 100 MHz**, Q>=25 at 250 MHz, SRF **minimum 5.5 GHz**, 0.17 ohm max DC, 500 mA thermal. SRF may be below or above 5.7875. Ideal j364 ohms is not bounded here. In a parallel-C illustration, 5.5 GHz SRF means 84 fF and **-j3.4 kohm** rather than +j364. Don't infer a bad launch solely from SRF either: a high impedance may be fine.

At DC a biased active antenna/cable is essentially shorted. A 100 pF cable at 100 V stores 0.5 uJ, could launch order 2 A into 50 ohms; even 1 A/ns through 10 nH takes 10 V, before placement inductance. Illustrations, not device survival tests. No explicit clamp, specified pulse current, filter withstand, coordinated chassis return or system-level jack qualification. Specify passive unbiased antenna only, discharge/ground before mating, short path to chassis, evaluate low-C RF ESD protection at jack and rerun its launch, isolation, NF and conducted/static tests in both states. HBM and a DC drain cannot sign off a charged cable. Rule 5.

In particular, BGS12WN6 p.2 table 1 **does** give IEC contact results +/-8 and +/-6 kV, but per RF port with **27 and 56 nH** shunts respectively, not 10 nH on the far side of a ceramic filter. FL201 p.3 gives 1 kV HBM, 150 V MM and 500 V CDM, not immunity of this assembly.

`work/radio.py` reterminates the saved jack matrix at the actual frequency. With Q20 series and **no** internal parallel C I reproduce -23.35 dB jack S11. Adding the above capacitance at the lumped port gives **-17.50** and about **4 degrees** change in transmission (~1.93 ps), very little loss change. Sensitivity illustration; physical geometry already models some parasitics, not a correction to add blindly.

**Better nominal case:** I found the matching Murata base number in the offline v45 series model collection. Interpolating complex S21, `Z = 100 (1/S21 - 1)` for its pure series two-port (checked S11+S21=1), gives **20.94+j572.81 ohm** at 5787.5 and **18.06+j528.76** at 5575. `work/coil.log`: terminating the same `jack` column at the first Z gives S11 **-20.97**, S21 **-0.264 dB**, 32.72 vs 34.03 degrees. Thus no indication of a large nominal loss from this substitution. Different reference planes, installed capacitance, lot spread and pulse handling remain untested. This is not evidence of a surge rating.

### M17 - Four cage corners are missing from the fit test (major, verified counterexample)

`mech/shell.py:58-78,160-169`, `mech/drawing.py:18`, e.g. x=32, y=+/-6.8, z=0 and 8.6. INF-8074i pp.16-19 table 4 AD/AE/AT, fig.7B Z-Z. Take a 13.90 x 8.80 straight interior with R0.65 inside corners (beyond the taller front section). Nominal rectangular 13.60 x 8.60 centred has 0.15 and 0.10 gaps. At even a **0.10 x 45** allowed edge break, one endpoint is sqrt((0.65-0.15-0.10)^2+(0.65-0.10)^2) = **0.680 > 0.65** from the corner centre: outside by 0.030. The other endpoint is at 0.673. Translating worsens the opposite corner. The 0.4 entry chamfer is at x=-3.2, not along these edges. This is an allowed limiting pair, not a claim all cages jam. Specify longitudinal radii (e.g. match or exceed the cage radius while keeping wall and roof thickness), positive dimensional clearance and straightness; test with a representative radiused GO gauge, then actual cages.

### M18 - J2 is the PCB's longitudinal locator (major, verified geometry gap)

`mech/shell.py:130-141,178-191`, `gen/footprints.py:87-95`, J2 (53.3,0), Amphenol 132289 single-sheet component end view and notes 7-8. The **lower** ground legs extend **1.85** below the 1.73 opening, not the 1.02 used for both sets in the check. With top pin sitting on z=3.266 they reach z=-0.314, not +0.516. They start x=48.55; tray opening starts x=48.3 with R1 corners; at y=4.76 it only opens at 49.3-sqrt(1-0.56^2)=48.472, **0.078 mm** nominal horizontal clearance. Even just a +0.20 leg length tolerance consumes that if held at that edge. And the 9.52 by 7.92 flange top is at z=3.646+3.96=7.606 vs roof 7.70: **0.094 mm** before thickness, placement and solder. Not an assertion of nominal collision.

Axially, 53.30+1.65=54.95 vs tray back of wall x=55.00. Taking up the 0.05 with the nut moves the PCB unless fixtured. Flange dimension alone has +/-0.20 per drawing block, larger than U's +/-0.15; the 53.3 cut and where the jack is soldered also count. Do not torque the solder to compensate. Fixture actual board tip, flange seating and latch together; open up leg pockets/radii and roof, check shoulder against slot, reject bad axial stacks. 1.73-1.016-0.57=0.144 total nominal solder/gap, not a solid press fit; use measured plated shims on both legs, allow for tolerances and solder. Check real 8 AF nut, washer, wrench, SMA thread and ground before ordering.

Reproduced with OCC on supplied solids: `work/fit.log` nominal lower leg minimum normal distance **0.064**, +0.2 length intersects by **0.0106 mm3** per tested leg. Barrel radial clearance 0.125; flange gaps 0.094 and 0.050 as above.

### M15 - Two outer spans do not close the assembly (major, verified allowed stack, not certain interference)

`mech/shell.py:28-44,59-96,138-177`, `mech/ORDER.md`, both drawing notes. Using **the project's own** class-m allowances and board width tolerance:

- Cover bore 11.70 - 0.20 vs board 11.40 + 0.20 = **-0.10** total diametral clearance, even after perfect sanding. Same bore vs tray 11.50 + 0.20 = **-0.20**. Front bore 13.80 - 0.20 vs wall 13.60 + 0.20 likewise. Nominal 0.10 per side between metal parts is not a worst case. Tray top at z=7.70 and roof underside at 7.70 have zero nominal relief. Width, height, actual support-plane offsets and screw-hole registration are independent.
- Hold-down gap from support = 1.016 + 0.10 = 1.116: a 1.10 board leaves **16 um** before any machining variation, solder mask, bow, burr or misalignment. A thin board instead can lift over 0.2. Thermal gap under U202 (39.2,2.75 B patch) is 0.40, desired crush only 0.10; even just +0.10 post-to-support error eliminates preload. No specified compression force, gap tolerance, or hold-down directly opposite. `sim/heat.py`'s 16 K/W assumes full contact over 8.37 mm2: 3 x 3 on 2.7 x 3.1 can overlap only **8.10** even perfectly centred. A thin air gap dominates (50 um over 8.1 at 0.027 W/mK = 229 K/W in this path; planes provide others).
- At (56.5,+/-5.55), 2.2 holes give only 0.10 radial nominal clearance on M2; even pitch 11.1 +/-0.2 independently on each piece admits 0.20 per side misregistration when centred. Slot-to-tab vertical play nominally 0.10 at bottom/0.20 at top. End positions and six heights of ideal shapes do not establish sliding fit of toleranced, populated parts.

Select/call out actual thickness and routed widths, machine from common datums, budget relative positions including floor, wall and hook, add relief/lead-ins, checked nonconductive compliant retention or controlled preload and specify the pad by compressed thickness/force. Gauge with shim packs, contact film, instrumented dummy and hot tests before a quantity order.

### M16 - Latch, shoulder and kick-out dimensions aren't ordinary shop dimensions (major, verified)

`mech/shell.py:23-39,99-110,162-171`, `mech/drawing.py` general tolerance notes, latch (41.8,0), stop x=44.3. INF-8074i p.6 table 1 and figs.1A/B. Z 0.45 +/-0.05 and AF 2.6 +/-0.05 vs stated +/-0.1 small-size assumption (even applicability below 0.5 needs specifying); blanket 0.1-0.2 edge break at the working face can materially reduce engagement. V 2.50 +/-0.05 is a **tray to cover** dimension set through screws/hooks, U 41.80 +/-0.15 to the PCB edge is set through the soldered jack, nut and tray, not the same machining as the post. Even a single 41.8 cut at +/-0.3 fails that budget. Nominal S=45 +/-0.2 also spans two pieces. R 0.65 +0.1 >0.7, J 28.6 -0.2 <28.5. The cover's nominal 8.6+0.2 = 8.8 equals the project's minimum cage height (zero running clearance), not the module B max 8.7. A scalar bounding box and no explicit mated connector, springs, actuator or bezel in the check are not a tolerance analysis. Dimension from seated hard stops including axial PCB datum, exempt latch from general deburring, specify radii and engagement tolerances, fit and **release** test at both cage limits. Don't order paired shells on "nothing tighter" notes.

### M11 - Two more supply pins than the model counts (major, verified margin failure at low host corner)

`gen/circuit.py:149-164`, `gen/lib.py:143-150`; U304.10/11 (22,-2.9) via L403 (18.4,-4.45) / L401 (18.4,-1.6). LTC5510 p.5 DC table specifies **pins 6,7,10,11** at 3.1-3.5 V. Pages 14/20: ~32 mA per open collector (measure at 1k IADJ). The model marks outputs analog; neither choke is in its rail budget. At 3.135 V the entire drop allowance is 35 mV. Using catalog 0.66 ohm for L401 costs 21.1 mV; 90 mohm FB901 x (90+53) mA costs 12.9 mV, leaving **1 mV** for switch and copper. Even 16 mohm x 288 mA takes 4.6 mV. Worse, **C167487's cached description is 2.24 ohm**, 71.7 mV through L403. At H6's 3.20 V and the project's 28 mohm switch allowance only 100-71.7-12.9-8.1 = **7.3 mV** remains on OUT- before tracks and return. A 20% DCR rise alone (~50 K if copper) loses another 14.3 mV. This is a stress calculation, not proof every part fails; obtain DCR and actual currents at temperature. Use a lower-DCR 82 nH or raise the guaranteed loaded minimum. TRF RFOUT's L407 can similarly lose up to 43 mV at 65 mA if all flowed there.

LTC5510 pp.22-23 prohibit EN before VCC and EN > VCC+0.3; recommend >1 ms ramp, <=20 V/ms. EN rides the LDO rail via U502, not sensed behind FB901; a normal slow start is favorable, hot bounce and shutdown unproved. Add collector rails to the checker, verify choke DCR hot, enforce a loaded host minimum and gate EN by local power-good. R302=1k is **right** per p.22 table 7 (<1200 MHz), 90 mA typical, not the 94 mA in `gen/lib.py` and circuit comment (1k8 case).

Extended to the **saved** six-layer copper, including the connector fingers, local pours, plated barrels and ground, `work/rails.py` at 60 um: **103.35 mV** contact-to-OUT- loss at 297.2 mA RX, i.e. **3.097 V at H6 minimum** even with no DCR heating in the parts. Simultaneously OUT+ loses 52.62 mV; do not overlook collector imbalance. This uses a high DCR and switch case, not a production prediction. See A2 for assumptions.

### M12 - Thermal drills the order does not count (major, verified geometry, shop treatment unknown)

`hardware/lib/RabbitEars.pretty/pSemi_QFN-24-1EP_4x4mm_P0.5mm_EP2.75mm.kicad_mod`, pad 25, `mfg/make_release.py:266-277`. U201 EP (32.5,2), nine **plated through pads**, not PCB_VIAs, 0.45/0.25 on x=31.6/32.5/33.4, y=1.1/2/2.9. Each drill is exactly under the centre of a 0.68 square paste window. The 470 ordinary vias are all 0.40/0.20. Instructions based on the latter alone can leave nine solder drains and a wicking/void or underside bump risk despite a "vias filled" tick. Identify all 18 additional holes on the panel explicitly as thermal vias to fill, planarize and copper cap, zero component leads there; get CAM confirmation or convert to the same via class as the rest. Not claiming the fab would necessarily miss them.

Confirmed in the actual `RabbitEars-panel-PTH.drl` header: T1 0.200 **ViaDrill**, T2 0.250 **ComponentDrill**; `FABRICATION_NOTES.txt` calls out 940 T1 only. `FOOTPRINT_CHECK.txt` flags the extra pSemi pads but the release only makes missing holes fatal.

### M9 - Accuracy headroom is not dropout (major, verified)

`gen/circuit.py:30-52`, U902.1/5 (15.6,3.1 B), C904/905, U101.9/12 (10.6,3). TPS7A20 **DBV** p.6 electrical characteristics guarantee +/-1.5% only at VIN >= Vnom+0.3 = **3.300 V at the LDO**. At the H6 floor there is at most 200 mV headroom even *before* losses, at 3.135 V only 135 mV. Even nominal 3.300 at J1 falls short after U901. A fixed 100 mV dropout model is not a guarantee of 2.955 V or PSRR. Even within spec there is only 5 mV before ONET p.4's 2.95 V; e.g. a 61 mA limiter alone consumes that in 82 mohm of feed plus return. Not a demonstrated dropout at typical current.

TPS7A20 p.6 DBV dropout row is 145 mV at **300 mA, 95%** criterion, not the actual light-load error; p.7 PSRR uses 1 V headroom. Page 5 notes 2-3 require >=0.47 uF **effective** output, recommend same input. A 1 uF -20% part retaining 50% is 0.40 uF (stress example, not a measured GRM curve); count the distributed parallel network and its inductance. Require e.g. 3.35-3.43 V at contacts *under steps* with verified <=50 mV to IN, or use a rail solution guaranteed over actual VIN and loads; spec effective local CIN/COUT, scope U101 in both slots. Check U401 upper limit too. Rules 1,7.

### M10 - Ramp estimate uses a different circuit (major, verified)

U901.1-4 (8.3,0.4 B) VIN, VBIAS and ON all strapped to VHOST; C902=10 nF at pin 6, C901=1 uF ahead of switch (5.8,0.4 B). `gen/circuit.py:30-51`. TPS22965 slew equation 1 is for **5 V bias**, tabulated start assumes VIN and VBIAS already settled before ON. Neither holds on insertion. 13.4+0.39*10000=3913 us/V, 12.9 ms at 3.3, is illustrative only. Even then there are three nominal 10 uF after the switch (C903/205/207), not 25 uF total by markings; 30/3913 mA x 1000 = 7.67 mA plus other caps and actual loads as they start. Upstream C901 charges outside that control: 3.3 uC nominal in 1 us means 3.3 A average for that interval if the source supports it. Bounce and ESR/host L set peak. On collapse VOUT can exceed VIN (p.4 recommended conditions); U902 OUT must not exceed IN+0.3 (p.5 absolute). No independent power-good holds enable off through partial dips. Don't assume the discharge switch or a momentary off resets U503.

TPS22965 pp.15-16 also warn of body-diode backflow for CL>CIN. Host bulk helps while connected only. C902 must withstand CT up to 12 V. Use a delayed, hysteretic enable with the specified bias sequence, supervisory inhibit and discharge/reverse protection as needed; qualify hot-plug current, both rails, detector and PA_EN for real source impedance, pull-up backfeed, slow and interrupted starts. Specify minimum off depth/time by measured reset, not by host reset pulse (U504 alone calls for <0.7 V for >=300 us, AT24C02 p.8).

The quoted 28 mohm worst case is a reasonable **allowance**, not the promised test: pp.5-6 specify 25 mohm max at VIN=3.3, **bias 5**, or 28 at VIN=bias 2.5, both at 200 mA. Neither is 3.20 bias at 545 mA. The model's fixed 15 mV even rounds 545 x 0.028 down.

### M7 - H9 protects edges, not the receive interval (major, verified)

`gen/circuit.py:94-124,143-155`, R105 (28.95,2.75), U201.5/14 (32.5,2), C202, U202.3/5 (39.2,2.75). Qorvo TQP5525 **p.4** timing diagram (not p.2) orders VCC, PA enable, RF on; reverse at stop. H9 removes the carrier around transitions. But 1 us into RX the 5575 MHz **RF** is back at the input of the disabled PA, through the same 75 ohm and the same last TX attenuation. No switch, no independent LO, no off-state drive or feedthrough spec. This is in the PA's gain band. The 8 uA shutdown row is with **no RF**. A sudden TX_DISABLE change with a nonquiet pattern also violates ordering. A logic-low PA_EN does not constitute guaranteed silence at J2.

Use a normally dumped series/shunt RF gate between tap and PA (maintain tap load in both modes), opened to PA only after PA bias settles; blank first on removal of either permission, then drop bias, then transfer switches. Qualify isolation, timing and failure on loss of power. Rebudget loss. Rewriting the serial attenuator per edge over 400 kHz is not a 1 us fix. This is a sequence/spec violation, not proof of PA damage.

### M6 - Wrong comparison bandwidth (major, verified)

`sim/pattern_mask.py:11-28`, `PLAN.md` sections 2,8, U101.11 to J2.1. The statistic **after** summing into 100 kHz bins is a five-bin moving average before *both* max searches. Thus it tests neither the claimed worst 100 kHz nor a single line. Also 2^20 bits truncate 8192 chips at 5 Gb/s and 31.25 Mchip/s to 6553.6 chips. A random truncated sequence need not resemble a realizable periodically repeated, continuous-phase code. Do not use the 0.9 dB as a margin. Remove smoothing, sweep frequency alignment and actual data patterns including boundaries, then measure gated and continuous spectra, harmonics and LO separately. This is a defect in evidence, not a regulatory verdict.

`sim/pattern_rates.py:filt`, `sim/pattern_mask.py:20-22` also apply **three identical** interpolated responses. At 4425 MHz FL101/102 are 27.1 typical but **20 minimum** each (2236 p.3); FL201 (2263 p.3) has **no** attenuation row between 3800 and 5150. At the carrier's 4212.5 copy even 2236 has no 3850..4400 row. There is no FL201 at all in the LO feed. Do not credit the plan's "27 dB down in each filter" or the tail of a piecewise linear sketch as a guaranteed rejection. The filters cannot help against products still in their own passband.

`work/waves.py` independently reproduces -20.93 and gets **-20.70** with smoothing off for that record (so this change alone does **not** fail it). For an actually repeating balanced 3000-chip example, seed 2, 30 ps linear 20-80 edges, arbitrary-position 100 kHz bins, the same filter approximation gives **-21.04** at equal edge timing but **-13.00** near 5000 MHz if rising edges are advanced and falling edges delayed 2.5 ps each. Pulse-width bias fills the NRZ null, concentrating a line at the bit rate. Not claiming this skew, or the assumed 5 GHz filter skirt, occurs. Separately the 20-chip (3200-bit) repeats put **10.1..11.3 dBm** in a 3 kHz bin at +17 in band; 100-chip seed 2 still gives **8.32**, over the plan's +8 screen. A long enough balanced repeat is cheap compared with relying on an arbitrary pattern. Check the actual gating, run lengths, pulse widths, code and data, not only ideal symbol rate.

### M5 - The PA does not come with this guarantee (major, verified gap, not verified damage)

`gen/circuit.py:103-128`, U202.3/5/13 (39.2,2.75), U203.3/5 (44.3,2.35), J2.1 (53.3,0); H9. TQP5525 p.2 DC **note 1** puts even the 0.8 us max rise/fall at **5 V, 25 C**. The 3.3 V table gives typical gain, EVM power and current only. Page 3 stability is a spur test at +28 dBm, 6:1, 5 V, 25 C, not survival at arbitrary phase/open nor a decay-to-mute guarantee. BGS12WN6 tables 1/3 give +30 absolute and +26 CW operating only at 1:1. A matched intervening loss L reflects an open/short with |Gamma|=10^(-L/10); need >=1.46 dB just to reduce it to 6:1. Nominal filter+launch 0.63+0.25 gives 0.817, ~9.9:1 at the switch; another 0.46 dB gives ~6.5:1 before interconnect at the PA. Real phases can help **or hurt**. A full reflection doubles a local travelling voltage (+6 dB voltage-equivalent); not twice the delivered power. The forward detector is not reflected-power protection.

For first spin use known terminated, attenuated paths only, no live antenna changes; require current cutout, controlled load-pull through open/short phases and time-resolved RF into rated loads over V/T before relaxing. For unconditional operation add reflected-wave inhibit/isolation or specify a rugged chain, and verify worst-case blanking independently of host pattern. Rules 1,4,5.

### M4 - Not an explicit arm transaction, nor an RF mute (major, verified logic; leakage magnitude unknown)

`gen/circuit.py:189-221,242-257`, U503.16/.1 (21.2,2.8 B), U101.7 (10.6,3), U501.2. ADS7128 pp.14,17 table 4, 30,36-37 tables 17-20: defaults analog, but output **value and drive are zero**. With TX_DISABLE already low, writing PIN_CFG=0x3e then GPIO_CFG=0x3e (normal setup of GPIO1..5) sinks ARM_N and CHAIN_OFF before any value or attenuation has been loaded. Stop or lose the bus there and the PA stays on. No write to GPO_VALUE needed. Open drain is also the wrong default for the three pulled-down serial pins. Conversely set only bit 2 of both masks: PA disabled but the limiter and common amplifiers run, RX_ON selects the antenna, mixer has LO. No logic enforces source-off when disarmed. This is not a claim that a normal EEPROM read arms it.

Require hardware default high TX_DISABLE through init/recovery; verify BOR and safe reset, set GPO_VALUE bits 1,2 **high first**, push-pull bits 3-5, set directions/pin mux, verify, program maximum attenuation, then intentional arm last with quiet TD. Make the PA request positive-true with a pull-down and reset-low latch, or qualify with a separate reset-dominant arm/watchdog. Force source disable on disarm irrespective of GPIO2 and verify RF isolation separately. A timeout/power-good must actually remove permission, not depend on the same stuck bus. Define a measurable off/RX mask: literal zero and a live in-band receiver LO are different requirements.

ADS7128 pp.17,23-24,32-33,70-73: disable autonomous trigger and ZCD updates as well (0xE9, 0xE7 default zero); once enabled GPIO isn't necessarily a static latch. With optional CRC on, **a CRC error blocks even the ordinary disarm write** to 0x0B until cleared; 0x00/01 remain accessible. Keep GPIO0 input: a push-pull write there fights DET with no series resistor. IO7 through R509 can sink/source ~0.3 mA but cannot normally overpower U501; if U501 is high-Z and IO7 driven high the 10k/10k divider with R504 is ~1.5 V, **not** a valid enable low. Not an independent mute.

### M2 - Series R is not level translation (major, verified)

`gen/circuit.py:198-220`, J1.7 -> R513 (14.9,-0.7 B) -> U503.5 (21.2,2.8 B). R508 is on the **host** side. ADS7128 pp.4-6 pin table and 7.1/3/5: AIN6/GPIO6 max AVDD+0.3, recommended analog <=AVDD+0.1, GPIO input leakage 100 nA max. A legal 3.45 V high via 10k drops only 1 mV at that leakage, vs 3.30 V absolute at nominal and 3.255 at rail low. Even 3.135 V exceeds the analog recommendation at 3.0. With the module down, R limits hypothetical clamp current to ~0.32 mA, well below 10 mA, **not** a guarantee of voltage or absence of backfeed. `gen/lib.py:185-192` cannot certify that interface. Remove the unused readback, tie IO6 locally, keep R508; if needed use a fail-safe buffer or disconnected divider until power good. Rule 4/6. Not a prediction of immediate damage.

### M3 - Static logic is not the transition spec (major, verified)

U501.1/2 (28.2,1.6 B), R501/R502, `gen/circuit.py:190-214`; H5 permits nearly 100 ns. SN74LVC1G02 pp.5-6 sections 7.3/5: at 3.0 V limit **10 ns/V**; a 90 ns linear full swing at 3.3 is 27 ns/V. On ARM_N release even just 4 pF typical gate capacitance with 10k gives 40 ns RC, 40 ns/V at 2 V; open TX_DISABLE 4k7 gives 19 ns/V there. Gate inputs are not specified Schmitt. This matters particularly during disarm, hot plug and FPGA tristate; no demonstrated false pulse, but clean switching is not guaranteed. Use a pin-verified dual-Schmitt-input NOR or condition both inputs; check thresholds at 2.95 V, discharge, delay and load. Demand fast edges at **the pins**, not just H5 at the cage. `gen/lib.py:166-177` also uses the 100 uA VOH/VOL row for all loads; R504 alone draws ~300 uA on TX, before PA and C505.

Even the 2.0/0.8 input rows are for 3.0..3.6, not the whole 2.955..3.045 LDO band. At 3 V there is a useful 2.4/0.4 at 16 mA for **U501** (PA high >=1.8, low <=0.45; IF shutdown >=2). Don't transfer this to U502: even that high would not suffice to guarantee EN32/33 >=2.5 after R321/331. Seek explicit VOH >=2.642 at >=6 mA over actual rail and temperature plus ground offset; check <=0.2 off. Check the Schottky pulse into 220 pF separately (660 pC to 3 V, ~66 mA average if done in 10 ns vs U501's 50 mA **continuous** absolute, not a pulse rating). A bounded series charge resistor or qualified timing element is preferable.

### M1 - No simultaneous self-loop (major, verified)

`docs/HOST_REQUIREMENTS.md:27` (H8), `gen/circuit.py:86-158,175-180,199-221`. U501.Y keys U202.PA_EN (39.2,2.75) **and** U401.PWDN (22.4,-3.2 B). Once TX_ON rises, U502 takes both switches, both RX LNAs and U304.EN (22,-2.9) out of receive. In steady RX the PA is disabled. Even forcing RX on would feed the same pattern to LO and TX via C307 and R105; its self-beat is DC, not the 212.5 MHz in the IF passband. There is no independent offset tone, sampler or calibrated delay line. DDMTD of a word clock is not a measurement through the serializer, U101, RF or the receive sampler. Remove the loop claim; specify a cabled, attenuated second coherent head with known directional delays, temperature sweep and per-start epoch check, or add a deliberate offset calibration path. Even measuring a sum does not identify its directional difference.

Quantitative check from Lattice FPGA-DS-02012-3.4 table 3.26 pp.74-75, FPGA-TN-02206-1.8 pp.22,52-53: geared T1 bridge **5..7 word clocks**, FIFO not bypassable at 16/20 bits. With 20-bit raw words at 5 Gb/s a **one**-word latency change is 4 ns. DDMTD phase modulo that word is unchanged. But the transmitted tone advances 23.15 cycles per word and the LO 22.30: residuals **54 and 108 degrees**, not zero. A possible latency, not evidence each start varies. Detect integer latency independently, compare code as well as modulo phase after every reset and clock change.

### M28 - Powered-down FPGA is not a 150 uA pull-down (major, verified uncovered condition)

`docs/HOST_REQUIREMENTS.md:24,28` H5/H9, J1.3 (2.65,1.8 B) via R501 to U501.1, J1.12/13 to H4 buffer. FPGA-TN-02039-2.5 p.23 does give ordinary GPIO a weak pull-down during configuration. FPGA-DS-02012-3.4 pp.52-54 sections 3.6-9, tables 3.5-7: hot socket current is **additional** to active pull. Even the top/bottom LVCMOS allowance of 1 mA is much greater than `(2.955-2.0)/4.747` = **201 uA** total sink budget. Left/right banks can give a low-impedance path to ground above VCCIO, and even between paired pins before core POR. Not covered by normal I/O leakage. With a merely illustrative 100 ohm series and 0.4 V clamp at a dead bank, D would be ~0.45 V, a valid **enable** if A survived. Not an assertion of measured clamp voltage or of a particular host pin assignment.

Also consider the live H4 splitter driving a ramping left/right bank (LVDS table 3.13 does give +/-10 uA on/off within spec, not arbitrary intermediate rails or pin reconfiguration), SCL, SDA and status pulls. Keep cage and fanout off or isolated until all relevant bank/core rails good, make loss of configuration/power force an independent hardware inhibit and clear arm, choose qualified pads with an actual host power sequence. Test both rail orders including standby with scope and current sensing. A pre-reset software write doesn't cover independent rail loss. Rules 4,6.

### M29 - H4's ordinary input is not an ordinary edge counter (major, verified limit and counterexample)

`docs/HOST_REQUIREMENTS.md:23`, J1.12/13 (2.65,-2.6/-1.8 F). FPGA-DS-02012-3.4 pp.57,65-67 table 3.22: centered GDDRX2 input **800/655.8/555.6 Mb/s** for -8/-7/-6 (commercial conditions); aligned **800/700/624**. Only -8 reaches H4 at all, no "or more" margin. Left/right LVDS, dedicated PCLK/ECLK routing. FPGA-TN-02035-1.3 p.69 fig.8.6/table 8.10: IDDRX2F is appropriate with **400 MHz ECLK and 200 MHz SCLK**, four samples/word; ALIGNWD moves a bit. The 0.321 ns setup and hold each at -8 are for centered synchronous data. A moving noisy IF is **not** centered. Metastable/uncertain samples, high/low aperture differences and word alignment have to be contained and measured; don't propagate uncertain decisions directly to control logic.

Even ignoring noise, an exactly 800 MS/s sign sampler sees 212.5/800 = **17/64**. For an unmodulated sine, the set of possible zero-crossing boundaries repeats in 64 samples; both half-cycles use the same grid. Without dither there are 64 phase cells **5.625 degrees = 2.70 ps carrier-equivalent wide**. More slots alone do not refine a stationary observation. Conversely 800 MS/s is not intrinsically too slow: even 300 MHz is below Nyquist for the fundamental. The harmonics of a square and the limiter's wideband noise alias. Test sample bias, dithering from noise/data, clipping, lock, slip flags and phase residual on real code across all relative phases and temperatures. Specify exact speed grade, bank, PLL, timing closure, uncertainty handling and coherent calibration of receive sampling epochs.

This is **not** a claim that 5G parts ship too slow: the actual UM5G order codes on pp.101,103 are -8. It is the lack of a sampling and phase guarantee (especially M19) that matters.

### M8 - Use the 5.8 GHz rows (major, verified spec gap)

U201.16-18 (32.5,2), U503.2-4 (21.2,2.8 B), `gen/lib.py:115-122,185-192`, `PLAN.md` sections 1,4. PE43711 pp.3-5 tables 2-3: 0.25 dB error bounds end at 4 GHz, half steps at 5. At 5-6 only **1 dB** steps specified, error +/-(0.25+0.06 A); at 31 dB that allows **28.89 dB** before any PA compression reduces range further. 31.75 is a valid power-up code, not a minimum attenuation. RF table at 3.3 V vs 3.0 here. Relative phase 48 degrees typical at 4-6 GHz is **23 ps** carrier-equivalent, not a limit. ADS7128 p.6 VOL max is 0.2 AVDD at 2 mA, not model 0.4 V: 0.609 at 3.045 against 0.600 max. Actual load tiny (17.5 uA input, pulldown assists), likely fine, no guaranteed margin from that row. Characterize codes and power/phase on each module, freeze during timing, verify lows at corners; if hard span required add coarse range or vary U101 amplitude with recalibration.

### M13 - Not a generic SFP power or fault contract (major, verified)

`tools/identity.py:6-12,25-39`, `docs/HOST_REQUIREMENTS.md` H6, J1.15/16 (2.45,-0.2/+0.6), U504 (29.8,-3 B), U505.3. INF-8074i pp.21-22 B table 1 note 8 allows joined supplies but 300 mA and, with the specified filtering, <=30 mA additional inrush. The **estimated** RX load 288 mA has just 12 mA left, and is 0.998 W at 3.465; +13 mA in the two limiters *each* going from typical to p.4 max would already exceed both ceilings if other loads stayed fixed. At 3.3 the budget TX slot is **1.80 W**, equal TX/RX averages 1.37 W; even assuming a 1.5 W **average** allowance, maximum TX duty with those currents is (1.5/3.3-0.288)/(0.545-0.288) = 65%, 57% at 3.45. Continuous TX or a stuck slot is a different load. Not finding fault with the decision to use more power: there is **no mode/duty enforcement**. Check cold/max, unprogrammed and startup separately.

Generated test serial QA01, date 261224: base/extended checks **8A/00** (00 is a valid sum here), 03/04 identifier, 00 connector, no transceiver bit, NRZ 50 x 100 Mb/s, space-padded vendor/part/rev, options 02 1A. INF pp.32-37 tables 3.1-6: all-zero transceiver codes deliberately noncompliant; 64 is reserved there, not proof of a grant. SFF-8472 bit semantics **not checked** (no local spec); no 0x51 control/status device or enforcement even if the bit is correct. Byte 65 advertises TX_FAULT with reset semantics but no connection from TX_DISABLE to TMP117 (compare INF pp.24-28, 10 us reset). LOS is IF amplitude, not validated carrier; Rate Select correctly not advertised. Use a private allowlist plus explicit power approval, bounded TX duration, real fault/reset semantics or clear the option, current protection and safe ejection. Program/read back *before* installing, not part of the assembler order. Don't assume an ordinary switch recognizes the radio or retries identity, and don't arm on vendor string alone.

### M14 - Quiet means no transitions during power-up (major, verified spec gap)

`gen/circuit.py:55-78`, `docs/HOST_REQUIREMENTS.md` H7/H9. J1.18/19, C101/C102 (6.8,2.30/3.05), U101.2/3 (10.6,3). INF p.22 notes 7/9 allow 500..2400 mVpp differential TD; ONET8501P p.5 overload **2000**, not 2400. This is a functional limit, not the p.4 +/-2.5 differential absolute. Worse, individual DIN absolute 0.5..4.0, with no unpowered-drive guarantee. The module delays its own rails, not mating of the TD pins: with VCC near zero a host playing even 1010 through 100 nF can swing a pin below ground; DIS is not input isolation. No safe unpowered common mode or clamp current shown. Even RD may be only 250..350 mVpp in the low swing state vs 370 min in note 7. Add quiet/tristate through insertion, settling and power loss, 500..1200 mVpp controlled TD at module, valid RD threshold and per-leg limits including overshoot. For arbitrary hosts require tolerant front end or disconnect. Rule 6.

### m16 - The upper end of the IF range (minor, verified threshold, possible overload)

`gen/circuit.py:174-187`, `sim/chain_budget.py` pad justification, U401.7 (22.4,-3.2 B) through R401..404 to U402.2/3 (10.6,-2.2). ONET pp.3-5 specifies **100 between** the inputs, not a guaranteed pair of 50 ohm shunts. At 212.5 MHz neglect 1 nF reactances (~0.75 ohm each). With only the 100 and R404 return, load 149.9, input to pi pad 84.7 not 50. Solving with a 50 ohm Thevenin driver gives Vdiff/Vmatched = 0.711 vs 0.708 using 50 per leg. Thus even **+13 dBm available at U401 output** gives 2.01 Vpp, at the 2000 mVpp overload row. A +20 peer, +4 combined gains at 1 m in free space gives -23.7, hence **+14.7** linear out at nominal gain or +20.7 at LNA gains of 16. Actual U401 compresses; its lone +16.5 OP1 table point is at **2 GHz**. At +16.5, ~3 Vpp differential is still below the +/-2.5 V absolute *differential*, but in the 100-only case the positive leg swings ~2.25 V peak around an unverified bias vs **0.5..4.0 V** absolute. Real common mode matters. Not predicting destruction. Measure both legs and recovery vs drive, use more attenuation or gain switching at close range and retain the weak-signal path. Don't direct-connect two boards. See `work/radio.log`.

### m15 - Differential steps (minor, verified model, not an eye failure)

`gen/copper.py:35-42` J1.12/13/18/19 to U402.10/11 and U101.2/3, x=1.3..9.14. `work/pairs.py` puts symmetric versions of actual slices into `sim/em_lib/xsec.py`, **not** `sim/line_study.py` (single-ended only). At 2.5 GHz: 0.60 fingers at 0.80 pitch, 0.20 to side GND and cut In1 over solid In2 give **76.8** differential; 0.30 after fingers gives **99.2**; 0.20 on 0.75 after caps gives **119.7** with 0.20 gap or 124.4 no side ground; 0.50 pitch neck **111.2** with 0.20 gap. Single-step reflection relative to 100 at either extreme ~0.1 to 0.13. Comparable at 5.79. Actual short runs and spring inductance may compensate; INF sets the pads. Specify pair coupon, check whether slightly wider cap exits help, include the capacitor pads, asymmetry, via antipads, spring wipe/stub and host connector in TDR/Sdd/Sdc and loaded pattern tests before changing geometry.

### m13 - The other half of the launch (minor, verified geometry, effect unmeasured)

U101.10 (12.0625,3.25) -> C104 -> R104. `gen/project.py:8-9` RF_NETS omits PAT_N/PAT_NT, `gen/routes.json` routes the negative leg on **0.127** copper with 1.120 + 1.981 mm of track including bends; positive PAT_P starts at 0.25. `work/metal.log` finds 0.109 mm of PAT_NT centreline off In1 ground by U902 supply vias. Even before routing, at the **787.5 MHz** fundamental C104=3.3 pF is -j61 ohm, so 49.9-j61 on 50 reflects ~0.52 in magnitude; C103 also feeds a stopband. ONET8501P pp.4-6 levels are for loaded outputs. Reactive loads and asymmetry can give common-mode swings and data-dependent crossing shifts. Keep both legs short, ground the dummy load locally, consider broadband AC termination with measured S parameters, check voltage/current including the broad fundamental and the real filter reflection.

### m14 - RF bypass and control neighbors (minor, verified layout risk)

`gen/copper.py` LINES, NECKS and `pad_via()`, `gen/routes.json`, `sim/field/model.py:245-262`; measurements from `work/metal.log`. U203.2 (44.1,2.35) ground pad edge to nearest ground via centre is **0.825** mm, U301.2 **0.312**, C132.2 **1.157**. These are lower bounds on the path, not opens; e.g. even 0.3 nH is j11 ohm. BGS12WN6 p.5 table 5 isolation includes its application board, not these returns. On F, an SDA via approaches RX_1 within **0.140** at (44.5,-2); PA_DET within **0.110** of CARRIER at (22.9,0.5), SCL within **0.138** of MM_N near (25.86,-3.63). Antipads cut into all three projected edges. `model.py` uses a perfect In1 floor, 5/50 ohm drains on the other vias and shorted 100 nF bodies, not these return slots and coupled control lines. Try moving the vias, seating a ground via nearer each switch, shortening C132's return, and re-solving the affected launches. Keep management traffic off during timing samples; measure detector rectification and LO/switch spurs with bus active.

### m9 - Gold colour is not a wear spec (minor, verified)

`mfg/make_release.py:266-277`, `gen/panel.py:19-28`, J1 x=0..4. INF p.9 A2 gives a typical 0.38 um hard Au over 1.27 um nickel or a **performance equivalent**. 2 microinch ENIG = 0.0508 um, about 1/7.5 that gold thickness and not hard gold. No equivalence demonstrated. The remark specifies tongue **width** but not ±0.05 leading offsets, 0.1 position or central registration of the array to the cut. Ask for a measured first article (plating, bevel, over-pad thickness and edge-to-land), qualify a limited cycle count/contact resistance under vibration or use a finger-capable shop. Not a prediction of failed first insertion.

### m10 - Supply beyond four (minor, verified)

`mfg/bom.csv:13,27` FL101/102/301, T301 (locations in 5.2). TDK 2236 and HHM1752A2 dimension pages (p.2) already carry the manufacturer's new-design warning. Not an immediate stock failure. Reserve enough including rework, request lifecycle notices and a second source with measured loss/phase, not merely a footprint match.

### m11 - Small prints (minor, likely risk, dimensions verified)

U203 (44.3,2.35) and U301 (43.15,-3), all pins, `gen/footprints.py:106-111`. PG-TSNP-6-10 p.10 fig.3 has 0.20 +/-0.05 terminals on 0.4 pitch. **F_Paste Gerber** has actual 0.22 x 0.22 rectangles. Aperture-to-wall area ratio w/(4t) is **0.55** at 100 um foil, 0.46 at 120, 0.69 at 80. If using 0.66 as a screening target (engineering assumption, not a vendor rejection), t <=83 um. No foil/transfer or reduced print requirement in order. Confirm fine powder, cut, foil, mask registration and bigger QFN window volumes with factory, inspect paste and X-ray joints. 0201 paste is already smaller than copper (0.360 x 0.318 roundrect vs 0.46 x 0.40). Don't apply blanket reductions.

### m12 - Stuffing option reaches the stencil (minor, verified)

`gen/circuit.py:145`, C304 (27.82,-2.9) and panel C1304. Gone from BOM and CPL but present in the actual F_Paste Gerber (x=27.82, y=49.255/49.945 on first unit in plot coordinates). Uncontrolled solder on precisely the shunt where tenths of pF matter, not necessarily a short. Suppress DNP paste in export, not just procurement, or get assembler sign-off and measure as printed. I tried removing only the two anonymous paste pads during panelization: KiCad **correctly** rejected both library mismatches. Do not disable that rule.

### m8 - Missing stock line (minor, verified)

`mfg/make_release.py:89-104`, L405 (15.9,-3.6 B), C113123. When there is no numerical inductance in `describe` (true of cache), the BY_NUMBER `continue` skips quantity, stock **and cost** for the 120 nH part, not just the parsing exception. Still in upload. Condition only the comparison, require its exact MPN, then execute normal procurement logic. Available in snapshot, not a current shortage. Running that correction gives **12 to buy** (not just four to fit), $0.0526 each, **$0.6312** missing. `work/fixed-order.log`: missing stock and wrong 47n value now both stop generation.

### m6 - Sensor substitution is not just suffix expansion (minor, verified)

`mfg/bom.csv:49`, `mfg/make_release.py:45-48,80-89`, U505 (42.4,-2.6 B). The BOM says TMP117**M**AIDRVR but C699536's cached componentModelEn is TMP117AIDRVR; MODEL overrides the comparison. TMP117 Package Option Addendum, packaging table: 117M (0..85 C) vs T117 (-55..150). Same DRV pins, no demonstrated need for the M variant, but the nominal BOM and the purchase disagree. Use the exact stock MPN in `gen/lib.py` and remove this exception. Compare actual grades/accuracy before using sensor-based phase compensation.

### m17 - Boolean assertions don't check the inhibiting defaults (minor, verified)

`gen/circuit.py:189-223,242-257` R502.1 (26.06,0.35 B), R503.1 (24.4,2.36 B), C505.1 (29.78,4.72 B). Move the supply end of either 10k to ground in an otherwise consistent model, or DNP the delay cap: **zero findings**, interlock says OK. Each is consequential. Require explicit pull directions, values and fitted flags, EN loads, RF throw mapping, EP and physical pin identities in a separate golden test, not more truth-table text. Test the negative fixtures in G3 against it. No such reversed pull on the real board.

### m18 - One safety-relevant rotation remains manual (minor, verified)

`mfg/make_release.py:119-157`, D501.1 (31.8,3.6 B). `named()` requires >=3 pairs. A deliberate 180 degree error even on **this polarized** two-terminal passes `place()` unlike U503. `PLACEMENT_CHECKS.txt` correctly says not proven. It is the current **right** way relative to cache; reversing it would remove TX-tail holdoff and insert delay on RX shutdown instead. Require numbered overlap at both ends of diodes irrespective of count, once part polarity is established, and inspect stripe and waveform.

### m19 - The saved solve is not a board regression test (minor, verified)

`hardware/RabbitEars.kicad_pro:4-19`, `gen/board.py:199-215`, `sim/field/chain.py:25-41`, CARRIER (22.33..28,0.77). From 0.32 to 0.10 on the 5.67 mm segment passes DRC. The floorplan uses pad-centre tree distances, not paths, widths or references. A normal `chain.py` still reports the same tap because it reads saved columns. Bind to a canonical geometry/stack/material/load/solver digest, require a refresh on mismatch, and separately check trace widths and gaps incl intentional necks. Not an accusation that the delivered solve is known stale.

### m20 - Comparing a BOM with itself (minor, verified)

`mfg/make_release.py:212-231`, U202 (39.2,2.75) and panel U1202. `work/blind.py omit` removed just the U202 row from a private BOM. **Full release succeeded**, 46 codes, 262 placements, both PAs missing from CPL; the assembly job is selected by the same BOM used for the count. Conversely the *actual* order contains both. Compare sets and quantities against populated PCB refs with independent, explicit exceptions for J1, J2, TP501, DNP and panel features. Stop on missing codes or duplicate designators, not just inconsistent listed codes. A stale BOM is enough; ERC/DRC are not population checks.

### m7 - Exit status misses the opens list (minor, verified by injection)

`tools/drc.py:17-24` exit test: counts three lists but fails on only violations or schematic parity. Deleting ANT_1 between U203.5 (44.50,2.35) and FL201.1 (45.325,2.35) leaves one open but returns 0. Include `unconnected_items`; do not rely on exit 0 as a continuity test. **Panel and release already have extra defenses**, G3.

### m5 - Two different TDK drawings (minor, verified)

FL201.1-3 (45.9,2.35), `gen/footprints.py:23-25,97-99`. 2236 p.2 does call for 0.25 x 0.70 ends on +/-0.575 and split central 0.50 x 0.245 lands with 0.210 slot. **2263 p.5** instead shows ends 0.25 x 0.55 on +/-0.555 (gap 0.23), **solid** 0.40 x 0.60 centre and one via; its evaluation dielectric is 0.10 not 0.2084. The shared footprint has overlap and correct polarity, but 27% larger end paste, different ground current and capacitance on the very first RX element. Give the antenna part separate lands, verify filled-via clearance, repeat w4/jack and assembly overlay; alternatively obtain supplier approval of the present lands.

### m21 - Read the jack's 0.30 between the two extension lines (minor, verified)

`gen/footprints.py:87-95`, J2.1 (50.4,0), J2.2 (50.55,+/-4.25 F/B). 132289 sheet 1 recommended PCB top layout: 5.20 x 1.50 signal, 4.90 x 1.60 grounds at 8.50 pitch. The **relative** 0.30 puts the longer centre land farther toward the connector; inboard ends are flush. On the placed board signal spans **47.8..53.0**, grounds **48.1..53.0**. All connector ends are flush and the extra copper extends **inward**. Not a reading of setback by scaling an undimensioned picture. Enough nominal overlap with 4.75 legs; not a proven RF defect. Keep edge clearance; e.g. move the grounds back 0.30 relative to the signal in `sma()` if the maker concurs, or accept the deviation after a populated coupon test. Include vias, hand solder and shims; re-solve the launch if changed.

### m22 - An unintended chassis bond on some hosts (minor, verified path, resistance unknown)

J2.2 to J1 grounds, x=50.55..58. `gen/footprints.py:87-95`, `mech/shell.py:100`, `mech/ORDER.md` finish and assembly step 3. Grounded SMA barrel, washer and nut clamping a bare tray, bare cover intended to contact cage. No isolation called out. INF-8074i p.20 B2 advises separating chassis/shield and circuit ground (also host fig.4A p.11). The module can tie them together even where the host deliberately doesn't; aluminium oxide or mask is not controlled insulation. Check DC continuity and common-mode RF with the assembled host, vibration and ESD; agree a deliberate bond with the specific host or provide a dimensioned insulating mounting and controlled RF/ESD path, rechecking thermal pad, clearance and thread length. Not claiming an isolation safety rating is required.

### m4 - Non-reference RF footprints (minor, verified)

`gen/footprints.py:23-29,43-49`, see `work/pads.log`. U202.21 at (39.2,2.75) has 2.50 square metal and 0.825 x 0.25 outer pads on 4.70 span vs TQP5525 p.10 2.70 metal/2.50 mask, 0.70 x 0.25 on 4.40, 25 holes 0.508 pitch recommended 0.25 finished vs 0.50/0.20. Pin overlap looks plausible. U102/103/302/303 pads 1-6 expressed in Skyworks fig.11 frame are 0.30 x 0.28 centred at +/-0.704, EP 0.80 x 1.30 vs drawing 0.35 x 0.25, centres about 0.725, EP 0.70 x 1.20 plus tabs. Same pitch, not the same gap/capacitance. Inspect stencil/voids by X-ray; either use maker lands or validate the deviations, including RF retune. Not evidence of a bad pin map.

### m3 - Swing is a setting (minor, verified)

`sim/chain_budget.py:78-88` runs the chain at **900 mVpp differential**, not the 600 mVpp in `PLAN.md` section 4. ONET8501P pp.4-6 tables use 01 at 3.3 V typical. Tables 5-19 pp.10-13 give mappings, not a complete reset image. 00/01 or 10/11 select 300/600/900; only 00,01,11 have swing rows. Dropping 900 to 600 loses 3.52 dB before compression; to 300 loses 9.54. Set/read back DIS/OCDIS, PEADJ, AMP=11 and rate override on U101.15/16 (10.6,3) before enabling. No such access on U402 (10.6,-2.2); determine POR swing, offset loop and host threshold margin across starts, add bus isolation/select option if needed. No claim that POR is 00.

### m2 - No useful factory over-temperature threshold (minor, verified)

`docs/HOST_REQUIREMENTS.md` TX_FAULT paragraph, `gen/circuit.py:218-225` U505.3 (42.4,-2.6 B). TMP117 pp.26-28 sections 7.6.3-5: POL resets active-low, good for initial fault-high indication with host pull-up. But high limit 0x6000 at 1/128 C is +192 C, low 0x8000 is -256 C, outside even sensor operation. Changing only POL does **not** turn this into a useful high-temp alarm. Choose thresholds, hysteresis/therm mode, averaging and polarity; commit and read back after power cycling. This senses board, not junction, and does not directly gate PA_EN.

### m1 - Bus contract (minor, verified)

H5 (`docs/HOST_REQUIREMENTS.md:24`), J1.4/5 to U503.14/13, U504.3/1 (29.8,-3 B), U505.6/1 (42.4,-2.6 B), U101.16/15. ADS7128 p.7 sections 7.6/8 limits rise to 120 ns even in the grouped slow modes, stretches SCL up to 1.4 us in one shot (averaging p.16 longer); ONET p.9 allows 300 ns. With a 4k7 host pull, 30-70% RC implies only 30 pF for 120 ns; at 10k just 14 pF. EEPROM alone allows 8 pF on SDA (p.4 table 3-2); 400 kHz alone promises neither slew nor clock stretching. Its VIH table 3-3 ends at VCC+0.5 (absolute 6.5): at 2.955 V and 3.45 V pull-up only 5 mV to spare, no operating guarantee mid-ramp. Specify capacitance, active rise assist or suitably sized pull-ups within **all** sink ratings, stretch/recovery support and wait/retry after MOD_ABS. Probe loaded bus during live insertion.

Also INF-8074i B4 pp.30-31 caps the serial ID clock at **100 kHz**. Do discovery there, not at H5's 400 kHz. A faster private mode is a separate requirement, not a reason for one fixed clock across unknown modules. Slowing the clock does not itself fix slew.

### m23 - H4's negative statement is too strong (minor, verified)

`docs/HOST_REQUIREMENTS.md:23` H4, J1.12/13 to DCU1. Automatic retraining is as described (FPGA-TN-02206-1.8 p.30 section 8.8), but **p.103 channel CH_18 bit 6, fc2dco_floop**, explicitly forces the DCO to the frequency loop, distinct from bit 7 forcing the data loop. Try this on the bench, checking reset overrides, valid parallel data, phase, slips and re-entry to fibre mode. A forced DCO is **not** a documented deterministic raw sampler at 212.5 MHz; no basis for deleting the LVDS option on that evidence. The same table set provides CH_16 bit 3 for the separate low-rate path.

### N1 - Stale status (note, verified)

`PLAN.md:7-9` says no shell is designed and the copper is only partly simulated; sections 7-8 describe a design, a check and a solved set of windows. Section 5 cites INF figure 2 for contact staging (see 5.3 below). Use one dated status and point to the specific geometry and limitations actually evaluated. Document issue, no pad.

## 4. Answers to the brief

### A - Power, protection and startup

**A1.** No general silence proof. See M2-4,7,10,13,14 and **5.4**. With good rails and no writes, open or low TX_DISABLE is correctly dominated by the 10k ARM_N pull-up; R503 also disables the limiter and R505-507 keep the shift interface low. R501 worst passive high with the asserted 150 uA host sink plus 5 uA U501 leakage and 1% R is 2.955 - 0.155 x 4.747 = **2.219 V**. Compare 2.0 at 3 V, not proof through a slow ramp. A host pulldown of 10k alone would make it 2.004; a low driver need sink ~0.65 mA plus other board pulls. Check the series resistor, host pin default and clamp with core off. R508/511 never mute RF. R504 only controls a released output. R509 senses, not an independent interlock. C505 delays RX, **not** PA activation. No physical filter substitutes for the missing off gate.

ADS7128 pp.8,23-24,33-34: no reset pin. Allow 5 ms after AVDD valid (>=2.35) and 5 ms for a software reset; RST self-clears. General call 00/06 resets it, 00/04 re-evaluates address, not permission. A genuine reset returns the analog pin mux and sets BOR (status bit 0, write one to clear); check CRC_ERR_FUSE too. A truncated I2C command is not that reset. I found no qualifying rail dip depth/duration, monotonicity guarantee or timing guarantee on removal of the old GPIO drive during that dip. Do not confuse EEPROM POR or FPGA reset times with ADS reset. Bound the ramp and **hold hardware inhibit independently**. Read back, exercise every interrupted write, deliberately reset and verify outputs electrically in a screened box. Even DIS high has a finite 5 mVrms output entry (ONET p.5), not a spectral limit at the antenna.

**A2.** M9-11,13,22. At the H6 contacts I get the following independently (`work/rails*.log`, mV **drop**, 45 um mesh). Equal and opposite distributed currents on the saved copper; ground includes actual pours and holes approximated by conductive pads with 20 um vertical barrel walls, no shell. 35/15.2 um outer/inner, resistivity 1.72e-8 x 1.197 ohm m at 70 C as in `sim/supply_drop.py`; ideal source spots x=2.8 at both supply fingers and six grounds, **not** MOD_ABS. Loads: script figures plus LNA enables, illustrative PA split 10/20/35/35% on 20/19/18/9, 32 mA per mixer collector, 46 of 53 mA via L407, 28 mohm switch and 90 mohm beads. Third column substitutes 470 mA PA, 61 each limiter, 15+3 each active LNA. No guarantee all coincide, not true maxima. Local ground included; no host, dynamic, lead, plating spread, thermal gradients or regulator error. Solver puts 3V0 at its own LDO output; U101 rows measure from there.

|To|549.6 mA TX|297.2 mA RX|635 mA TX stress|
|---|---:|---:|---:|
|U901 output incl supply fingers|16.99|9.19|19.63|
|U902 IN|20.30|11.35|23.52|
|U101.12 from U902 OUT|0.62|0.70|0.80|
|U402.12|28.31|19.43|33.75|
|U202.9 / .18|36.04 / 34.93|12.21 / 12.21|41.04 / 39.80|
|U304.6|24.38|28.26|27.97|
|U304.11 / .10|off|52.48 / 103.19|off|
|U401.1|24.38|30.33|27.97|

60 um cross-check differs at the critical PA and mixer pins by <0.2 mV. The 3V0 copper itself is **good**; the input guarantee isn't. PA pin 9 at 3.20 is ~3.164, 14 mV left, 9 in stress, not 18. At 3.135 the same load approximation gives 3.099; switch and PA operating limits, not predictions under undervoltage. At 3.465 H6 is already violated, and U401 can exceed 3.45 whenever its total drop is under 15 mV (e.g. light shutdown load, low switch R and bead DCR). Do not count drop as clamping.

At nominal 3.3, equal host 0.1 ohm feeds in parallel take 27.5 mV at 550 mA, before socket and shared rail. The 252 mA slot difference on two **effective** 100 uF capacitors alone moves 1.26 mV/us or 126 mV/100 us. At the PA itself a 0.42 A step on nominal 20 uF moves **21 mV/us**, twice that at half C. Even 14 mV needs local source impedance below 33 mohm for the unsupplied part of that step; 1 nH x 0.42 A/0.1 us adds 4.2 mV. These are limiting examples, not additive worst cases if the source participates. Specify impedance versus frequency, damping of cage LC, allowable overshoot/removal and ripple at the pins. Test both slot edges. FB901 at 143 mA and FB902 at 48 have comfortable **current** margin; neither isolates at slot frequency. U902 rated 300 mA vs ~106 typical RX; startup, bypass and dropout conditions still apply. At 20 mV residual supply change the entire 5 ps would require <0.25 ps/mV for a single direct delay; no such pushing bound for U101, U103, the LO or shared ground. Measure phase against the reference while modulating current; H6 doesn't specify it.

**A3.** Pin-by-pin 5.1, power 5.5, M3/5/7/20/26, m4. Compared with Qorvo p.8 circuit/BOM and p.9 top pinout: VCC1 direct OK (R7=0, optimization **above** 4.5); all three rails tied, both VCC3 feeds, no missing bias pin. C203/204 100 n each, C205/207 10 u, C206/208 220 p with 2 ohm R206/208 for damping, not series DC drops. Check actual RF bypass loops and bottom-side bulk vias. Pin 5 polarity right, **sequence wrong** in RX. Alternate detector left open, pin 10 loaded within nominal EVB resistor tolerance but shared with ADC; 27k x 220 p gives 5.94 us external RC scale before detector drive and sampling, not a sub-us shutdown. Calibrate RF vs detector, source resistance, acquisition time and saturation at the actual voltage and temperature. Never source GPIO0. Input block 3.3 p instead of 10 p (-j8.3 vs -j2.75 ideal), output has extra block. Capture AM/PM, harmonics, decay, supply and detector at RF reference planes; schematic equivalence is not stability.

Largest input? **No warranted bound for arbitrary pattern, mismatch or oscillation**. Even a deliberately optimistic 1.10 differential, instantaneous edges, 16+16 gain, zero filter loss, 2.4 DSA, same trace allowances gives +2.3 at PA (only 2.7 to matched +5 absolute), +12.4 at mixer LO (vs +10); it already predicts U103 input -1.5, beyond IP1. Cannot call this realizable or a safe maximum. Loss of the LO termination alone in an ideal tee changes PA branch gain from -9.54 to 20 log10(100/175) = -4.86; U304 should retain match when disabled, but not a missing part. A sustained 50 ohm bench load and calibrated upper code limit are essential; open-load headroom not proved even with an input well below +5. No transmitter until both powers are checked.

**A4.** Settled and peer cases 5.5. The **first** leak for our forward signal is *throw to throw* at U203, not the same as the second common-to-RF2. BGS printed p.5 table 5 at 0 dBm, test board: typical 33 + 26, min 25 + 21. Thus at +20.5 in, allowing 0.34 and 0.25 board losses, -39.1 typ or -26.1 min-isolation at U302. A reflected wave at common sees only **21** in the first switch. With a full reflection at J2 and 2 x 1.35 dB loss it can give +17.3 back at common, -3.7 into RX_1 before U301. Neither linearity nor isolation at high VSWR is specified. Disabled SKY S11 as bad as 0 dB, not an absorbing terminator.

An important bypass in `sim/field/results/top.npz` **not printed** in the chain summary: `work/radio.log` drives `pao` with all ports at 50. At 5787.5 the pad coupling to `s1r` is **-22.90**, `s2r` -44.18, `a3i` -49.08 dB, peaking at -21.62/-42.71/-47.26 over the sampled 5..6.5 GHz band. For +20.8 at PA, that's -2.1 reaching the first RX throw through copper alone, and **-28.3** at U302 even without traversing switches. These are alternative paths, not cascaded losses, nor independent measured phasors. A sign of the scale: aligning -4.5, -3.7 and -2.1 at RX_1 would give ~+6.2 dBm. With U301 settled to load there is substantial remaining margin. If U301 stays through to RX and U302 is on, one such composite can exceed **+1**. During transfer there is no specified isolation, no demonstrated break-before-make and no enforced RF blank on arbitrary D/A edges. Even one unisolated +20 burst exceeds **+10**. Do not claim it occurs; time resolve these signals across loads with a low drive first, enforce blanking and separated sequencing, consider an independent receive limiter after NF review.

**A5.** ONET8501P pp.3-13, 5.1, M9/14/19, m3/13/16. Strap 10 on U101 selects default D (reg 7) 11 GHz, not Nyquist-limited, 00 on U402 default A (reg 4) 2.2 GHz, not an IF noise filter. Only one 7-bit 0x44; U402 hard SCK high + internal pull on SDA, no writes. I2CDIS default clear; don't set it. Read registers 0..11 and selected rate/LOS 14/15 at cold and warm start on U101. Confirm effective external DIS alongside bit 3, offset cancellation on (OCDIS=0), no emphasis, setting 11 before budgeting 700..1100 mVpp. No guaranteed POR image found for all these controls, especially U402's inaccessible amplitude/threshold. 3.0 is within 2.95..3.60 under M9 conditions, **not** a rescaling of 3.3 typical curves.

C111/C421 connect **between** COC pins, not to ground. ONET pp.5-6 gives built-in ~80 kHz and external 330 pF ~20 typ/45 max kHz, not the fitted 1 nF. Fitting f proportional to 1/(Cext+110 pF) gives ~7.9 kHz, tau ~20 us, 4 us only 0.20 time constants. This is a baseline/overload-recovery experiment to do, not 20 us of RF onset delay. Keep code DC balanced across blanks, measure post-TX baseline on weak/no signal, try 330 p if needed. 100 n across each AC-coupled leg sees about 100 ohm source+load, nominal 16 kHz corner; check actual C and launches. C410/411 form a much higher but still sub-IF corner (~1.6 MHz with 100 ohm per leg).

### B - RF and timing

**B1.** Sound frequency arithmetic, not yet a specified radio. 5 Gb/s UI 200 ps, ratios 463/400 and 223/200: 400/200-bit continuous-tone repeats. In `work/waves.py`, sign of the phase sampled mid-UI, one side of 0.90 Vpp differential -> +/-0.225 into 50. Tone near 787.5 remade at 5000+787.5 has peak `(4/pi) 0.225 abs(sinc(5787.5/5000))` with normalized sinc, times `sinc(f tr20-80/0.6)` for linear edges. DFT plus hold gives -18.54/-19.39/-20.23 dBm at 0/25/35 ps; LO image of 575 gives -20.78/-21.56/-22.35. Lower copies at 4212.5/4425 are **stronger** (-16.42/-19.48 at 30 ps). At 3.75 the nearby copy 5462.5 is in band and 4.0 leaves 6212.5 too close. Keep 5.0. M6/M26 and 5.5 on limits.

At 35 ps this particular TX tone also makes **5512.5 at -19.84 dBc** and 5862.5 at -30.68; the LO makes 5925 at -22.36, 5625 at -27.15, 5525 at -29.02. Filters don't guarantee removing any of these. An RF input at 5787.5 mixes also to 162.5 and 262.5 with the +/-50 LO spurs, in or near the IF passband. Not necessarily a one-for-one spur level through a limiting LO stage. LO leakage back to the RF input with 5775/5825 components can also self-mix at 200/250. `radio.log` even gives `lop` to individual mixer IN lands -48.83/-54.17 dB at LO with other ports matched; these are **not** the chip's LO-to-IN isolation nor a differential result. The LO at -2 with a -34 dBc spur and 48 dB coupling would put that spur near -84 there vs wanted ~-67 at 1 km. Test offsets, intermodulation and coherent false measurements with antenna terminated.

5575 is attractive for the 4425 copy and sensible IF; **not clean or invisible** (M7/M25). Leakage via actual mixer reverse LO, T301, both reverse LNA paths and through switches has no 5.575 guarantee; `LTC5510` p.3 < -50 dBm LO-IN applies only to 3300 MHz, p.26 shows LO-**OUT**. A separate, possibly larger path from -11.8 at disabled PA with unknown off forward gain Goff, 21 dB isolation and about 1.64 more loss gives **-34.4 + Goff** at J2. `field.log` direct -94 or -98 pad coupling misses both of those paths. No finite level can be promised from this. Compare conducted and radiated spectra for no writes, D high, disarmed, RX, 1010, wrong and interrupted patterns, TX and slot edges, including shell seams.

U101 remakes slope, not phase. ONET p.5 has 1 ps rms random and 4..5 ps pp typical deterministic / up to 15 ps pp for some K28.5 tests, **not** this waveform or a temperature limit. 1 ps common time error is 2.08 degrees; a zero-mean Gaussian 1 ps reduces the coherent carrier by only 0.006 dB (`exp(-(2 pi f sigma)^2/2)` amplitude) while making phase noise. H3's 0.5 ps and a hypothetical independent 1 ps give 1.12 ps before TX PLL, supply, pattern-dependent duty and threshold errors. Correlated or low-frequency error won't average as edge jitter does. Measure actual periodic pattern against steered clock, slope/threshold and integrated residual phase including <1 kHz wander.

**B2.** Not a stability sign-off. 13+13+30.5 = 56.5 is device gain. Remove ~1.64 interstage, 9.74 tap and ~2.71 to PA: **42.4 dB** from U102 input to PA output; with 16+16+33, 50.9. Thus a coherent -42 dB feedback path could matter; -52 gives ~10 dB scalar margin at typical. `field.log` pairwise peaks over 5..6.5: direct PA to first/second input -112.1/-96.8, around PA -70.8 and U103 -37.2, through RX pair -84.6. For these *particular* loops even the assumed high gains leave substantial room. No independent maximum of 33 for PA; `chain.py` does not even print a local U303 loop, full multiport eigenvalues, open-lid data or a supply path. `top.npz` has seven driven columns, 40 observed rows, 50 MHz grid 2..10 GHz plus exact tones. No `topopen` in saved set. Largest singular value 1.009 means **1.018** power ratio, not 1.009 power; small numerical error, not validation of deep nulls. Narrow resonances and mesh convergence unresolved.

SKY p.3 at 3 V/25 C gives S12 -26 typ/-20 high, S11/S22 up to -6. Even 16-20=-4 dB in reverse-product magnitude is not unconditional stability: two reflectors multiply by `|Gs Gl / ((1-S11 Gs)(1-S22 Gl))|`, potentially ~4 at unit reflections and favorable phase using those magnitudes. Not saying these phases or limits coincide. Stopbands, disabled LNAs, the output switch and arbitrary antenna all introduce large reflections. OOB verify below 1 GHz, around 2.5, 4.2..4.6 and beyond 6 including image harmonics; do not extrapolate table 4. No reverse or stability factors for the complete PA installation. The IF amplifier itself reaches 6 GHz. PEC floor/side/lid, absorbing ends, lossy drains at vias, no biased packages or host and no shared-impedance coupling underestimate some paths. A single mutual 0.1 nH is j3.6 ohm at RF, not an RF short. Also check bias oscillation/PDN anti-resonances, ground via loops, lid contact, daughterboard and switch edges with source present and absent. Measure biased S and reverse, K with |Delta| or mu over frequency, loaded network return ratios including supply ports, then no-drive/current/spectrum/load-pull tests with both covers, V/T, codes and faulted slots. Stability and survival are different.

**B3.** Do not change matches based on naked pad-to-pad loss:

|Interface|Evidence and decision|
|---|---|
|U102/103/302/303|SKY fig.10 0.5 pF shunt on 50 gives source ~27-j25. At 5787.5 `field.log` with 0.3 gives 26-j16, 24-j13, 29-j19, 24-j15, modeled -0.23/-0.34/-0.13/-0.23 dB *if* pins conjugate to example. 0.2..0.4 spans -0.12..-0.57 in the two-frequency study. Keep 0.3 as first experiment, not a measured noise match. 0.6 nH missing in supply corresponds to j22; verify bypass and enable return. With S22 -6 and 2236 RL 10 even one interface has reflection-product magnitude .158 and ~-1.27..+1.50 dB interference variation relative to no re-reflection|
|T301 and U304 RF|p.18 table 1 **parallel** interpolation 53.1 parallel j103 -> 41.9+j21.6. T301 p.3 50:200, RL >=10 unbalanced; amplitude/phase tolerances in 5.1. A bare direct 200 into 42+j22 transmits 4x200x42/(242^2+22^2) = 57%, -2.45 dB. With actual lines, open C304 and assumed 0.2 nH each link `field.log` sees 213-j23, -0.22 to mixer vs 19-j50, -5.46 with the paper match. Even 0.8 nH alone -0.62. Keep links/open; include link ESR/L, solder, output common mode, balun imbalance and T. Datasheet 6 GHz example uses 1:1 plus different match, not evidence against this custom network|
|R105, LO, U201|50 parallel 125 = 35.7 at ideal tee, -1.58 through/-9.54 tap. p.19 table 2 with 0.1 u blocks interpolates 39.24+j10.60 at 5575, 38.92+j12.45 at carrier. Approximate these as pin loads on solved w6 (already contains 3p3 bodies), LO- 0.05 ohm port termination. At LO, `radio.log` matched case -1.84/-9.46, U103 return -14.86; altered -1.89/-9.92, return **-11.87**. Sweep DSA Gamma at its typical 16 dB RL: -2.07..-1.70 through and ~2.4 degrees phase span. TX tap -10.71..-9.92 instead of -9.38. Sensitivity only, don't count the evaluation blocks twice in a final model|
|DSA, PA, switches|PE43711 pp.4-5 4..6 insertion 2.4 typ/2.8 max, return 16 typ; TQP5525 p.3 ~10 dB returns **5 V**. Even with perfect line the nominal product .05 gives ~0.9 dB pp interference. Switch RL 11 min, FL201 12 min, line itself ~-16 between. Include dynamic mismatch, cap electrodes, missing die and load phase; test each code and shutdown|
|J2|M18/M20. Solved jack alone -10.7 looking back, -23.4 with ideal 10 nH model. Response sensitive to L/C, plane cut, real stepped metal, shims, screw seating and 1.016 dielectric stack. Require VNA launch coupon and assembled S11, forward/reflected over antenna phases, not a 50 ohm connector label|

**B4.** `gen/circuit.py:158-187` checked from 5.1 nets. OUT+ through L402 to IF_1 and OUT- through C402, L403 from OUT- to bypassed 3V3_RX and C401 to ground: balanced-to-single-ended lattice, not two series resonators. sqrt(244 x 50)=110.5; at 212.5 MHz 82 nH is j109.5 and 6.8 pF -j110.1. L401 feed j628 is finite. LTC p.20 table 4 near 244 parallel 0.60 pF. C403 DC block, parallel 20 n/27 p at each end of series 120 n/4.3 p (216.6 and 221.6 MHz resonances), C407 block. No DC path through C402 to ground. `work/radio.py` reduces ladder to one complex load, solves three lattice nodes and differences transfer phase at +/-5 kHz. Q30 for L401, 25 for 82/120, 35 for 20, ESR 0.1 for capacitors as comparison, ideal bypass/50 load. No PCB parasitics in baseline.

|MHz|150|181.25|200|212.5|225|243.75|275|300|
|---|---:|---:|---:|---:|---:|---:|---:|---:|
|dB available to load|-7.22|-2.50|-1.98|-1.81|-1.78|-1.96|-2.79|-8.22|
|group ns|12.41|8.56|7.69|7.33|7.15|7.10|8.97|7.19|

155.75..288.5 half-power, equivalent noise width 128.3 MHz referred to centre (1..1000 integration); external differential load 219+j123. Supports roughly 130 MHz, not flat group delay. Reducing all Q to 60% costs another dB. **Cross-check with actual part families** (`work/coil.log`, method M20): at 212.5 MHz Murata models for 20/82/120 nH give 0.89+j26.99, 3.65+j107.02 and 5.15+j158.31 ohm, respectively. With these at L402..406, keeping the 470 nH approximation, I get **-1.82 dB, 7.23 ns, +2.01 degrees** relative phase shift (~0.97 ps at carrier), -2.73/-1.71 at 181.25/243.75. AC resistances, not DCRs. Include real IF vias, current-injected supply and C0G parasitics.

L407 ideal j628 vs test 100 nH j134; ensure high Z at 212.5, safe DCR at temperature and no self-resonant or wideband gain peaking. U401 uses C408 at VCC, C409 DC block, not a voltage-output logic gate. TI p.5 gain **22 at 400 MHz** and NF/OP1 at 2 GHz; 20/3.3/16 are proxies. R401..404 per m16. With no incident carrier at 290 K, -174+81.08+7.47+35.37 = **-50.1 dBm**, ~0.70 mV rms at ideal 50 before U402's own input noise, self products or aliasing. Expect chatter or unsaturated analog, not useful LOS timing. B5 covers drift; measure IF amplitude/phase and overload release in addition to DC rails.

**B5.** No defensible 5/20 ps closure. M1/M24/M27. 5 ps is 10.42 degrees, ~1.50 mm path; 20 ps ~6 mm. The ideal thermal-noise estimate in `work/levels.log` (~0.11 ps in 1 kHz, ~0.25 per coherent slot) is encouraging, not a link demonstration. Single-cycle ambiguity 172.79 ps, half-difference jumps 86.39. A whole UI time error is 200 ps. With 79.7 dB-Hz less 2 dB quantization and 100 us coherent, SNR ~5900; even an ideal unknown-phase envelope estimate at 15 MHz rms bandwidth has delay scale `1/(2 pi B_rms sqrt(2 SNR))` ~98 ps per slot (illustrative optimistic bandwidth). A chip is 32 ns. Ground calibration, coherent starts, joint phase/range history and slip detection are not optional. Explicitly handle code resets, PLL slips, stalls, alternating direction and word alignment.

Temperature sum, **not a claim of known coefficients**: for A subtract B, apply M27 with k in ps/K and insert any phase-only drift as degrees/K divided by 2.0835. Thus `k_A = 0.9816 k_shared + 0.5 k_TXonly - 0.5 k_RXRF + 0.4816 k_LOonly - 0.01836 k_IF` in a uniform-temperature approximation. Shared includes TD driver/trace, both common filters, U101, U102/103, matching, launch until split; TX-only DSA/PA/throw; RXRF both receive switch paths, LNAs, FL301, balun and mixer phase; LO-only branch and differential conversion; IF includes lattice, gain, limiter, RD fanout and sampling/clock skew with appropriate sign. Reciprocal FL201/jack/antenna assumption needs identical RF phase centres/loads. No measured k's, so **unknown terms stay in the sum**:

- Lattice `radio.log`: +1% all L gives +9 ps group change but +1.338 ps equivalent carrier lag; +1% all external C gives +15 ps group and +1.313 ps carrier. Illustrative +100/+30 ppm/K for 40 K -> **0.695 ps** phase, 0.35 one-head half-difference (~0.009 ps/K); +2%/+5% gives 9.17 ps static uncalibrated, C405 alone +0.25 pF gives 2.48. Don't convert dispersion by multiplying *group* delay by frequency ratio. Recalibrate the code template too.
- 30 mm of line at assumed 6 ps/mm and 100 ppm/K effective delay TC is 0.018 ps/K, ~0.71 ps over 40 K in the shared term. Even if just these two examples and signs added, ~1.06 ps, not a total error. Over 40 K on one end the full remaining allowance from zero for 5 ps is **0.125 ps/K** net, 0.50 for 20. For a single 1 ns shared filter delay 125 ppm/K alone consumes nearly the former. Need phase vs T including both frequencies and shared sign, not just gain slopes. No guaranteed temperature coefficients of phase for ICs, filters, sampling path, LO, loaded switch, antenna or cable. DSA phase typical 48 degrees spans 23 ps; freeze code or recalibrate. A mere 1 degree unexplained phase is 0.48 ps.
- PA 1.29 W dissipation x 100 us = 129 uJ; in a hypothetical 1 mJ/K effective local mass at most ~0.13 K that pulse, 0.01 mJ/K gives ~13 K before conduction. At steady 50% duty a single 17 K/W junction pole with those C values would give peak-to-valley `P R tanh(t_slot/(2 R C))` ~0.065 or 6.3 K. No transient Zth or phase-pushing curves here, no bound from mean case temperature. Capture phase within slots after cold soak, steady alternating and stuck TX, with TMP117 plus junction proxy, versus pattern and load. The slow thermometer cannot follow that waveform.

Also test fades, multipath, antenna phase versus angle and polarization, rotation between slots, near-field host scattering and airflow. A moving echo of voltage ratio 0.3 can shift one carrier observation by asin(0.3) = 17.5 degrees (~8.4 ps); only common, time-aligned reciprocal phase cancels. With two coherent references and a controlled attenuated bidirectional link, swap heads and cables, heat one side at a time, reset and change codes, compare the predicted clock to a separate reference at **both** 10 and 125 MHz outputs, then introduce known path rate/acceleration and dropouts. Record bias, phase residual vs slot time, slips and peak drift, not just short-term rms.

**B6.** H9 vs control, t=0 at command at the module. No timing guarantee. Source shape and command propagation skew, clock-domain crossings and actual pin thresholds require margins in addition to:

|Event|Time from local control change|What is missing|
|---|---|---|
|Power reaches devices|BGS p.8 table 10 tPUP 5.8/7 us typ/max, ADS 5 ms, plus unbounded ramp|Keep inhibit long after power mates. Don't conflate tPUP with switch time|
|DSA / limiter changes|PE43711 p.5 275 ns switching, 1.6 us settling typical **after** serial load; ONET p.6 disable 20 ns row, p.5 LOS 2.5..80 us|Not feasible per edge over bus: even 9 clocks at 400 kHz =22.5 us. No verified offset, phase or LOS settle by +4|
|Enter TX, D falls|U501 keys immediately after gate delay; D501 charges C505 then U502 drives R low. SKY fall 60/90 ns typ/max, BGS 160/220 ns to 90%, mixer ~0.6 us, U401 ~1.4 us off|No delay before PA_EN; RF can arrive before RX safe on unexpected D. IF tail/current can outlive +1. PA 0.4/0.8 only M5|
|Return to RX, D rises|PA off request, IF starts now (0.6 us typ). D501 reverse, R512 discharges C505. Both switches then <=220 ns at test conditions, SKY rise 125/155 ns, mixer 0.6 typ from R|After a 3 us delay only **0.4 us** nominal margin to +4 at mixer, no phase settling limit. LO active again at +1, PA still selected until R. M7|

`t = RC ln((Vstart - VOL)/(VT- - VOL))`, ignoring leakage. 10k 1% x 220 pF 5% -> 2.069..2.333 us. At 3.0 to 0 V, to guarantee 1.5..3 solely by this formula would need VT- **>=0.83 and <=1.45 V** for those RC limits. VT-=0.7 would give 3.40 us at high RC, 1.6 gives 1.30 us at low RC. These are examples, not TI thresholds. Include actual VOH, VOL, charge sharing, leakage returning to TX_ON, stray C, R504 and R509, U502 drive and both propagation delays. 10 uA reverse leakage is equivalent to 0.1 V in 10k; brief pulses need not start at 3 V. Don't infer a guaranteed band without the missing D501/U502 data. H9 quiet from -1..+1 makes sense as **additional** protection (ideal 1010 at 2.5/7.5, not necessarily mute with distortion). Specify shutdown level, add an asynchronous RF blank plus sequencer, and start with longer, measured guards accounting for flight time and all resets. A commanded blank before an edge cannot cover an unscheduled edge.

### C - Layout

**C1.** Used **filled saved copper**, not just generator intentions. `work/metal.py` -> `work/metal.log`: one row per RF/pair net including the unused leg and R301 branch, and a separate census of every ground land. Intersect polygons with In1 ground, add annuli as disks; also sample track centres at <=40 um spacing to nearest top ground and GND via. Pad boxes for via counts; includes edge hits, not proof of low L or of fill. `gen/stack.py`: F 35 um, 208.4 um prepreg to 15.2 um In1, Er assumed 4.4; In2 split power, In3 routing, In4 other ground, B 35 um. No routing the main signal through a via to change layer. Not every line has the order coupon's 0.32 width and 0.25 coplanar gap.

|Route group|Ground underneath and at sides (mm unless area)|
|---|---|
|PAT_P through CH_4; PAT_N to R104|All **track centres** over In1 except 0.109 on dummy PAT_NT (m13); PAT_1 and CH_3 have 0.0149 and 0.0067 mm2 missing at edges. Nearest F ground can be 0.72 from centre. 0.25/0.28 and tiny tee necks as well as 0.32|
|CARRIER, LO_P/N, TX_1/2, PA_IN/OUT, PA_SW, ANT_1|Centres over ground; CARRIER 8.734 sum incl branch, at worst 2.096 to nearest via and 0.567 to top ground. Edge voids 0.0329/0.0035/0.0160/0.0017 mm2 respectively on CARRIER/LO_P/TX_1/ANT_1. PA_SW and switch breakouts narrow to 0.22|
|ANT to J2|Intentional x>=47.55 cut through all four inside layers. Of 7.899 mm2 off In1, 0.301 also off B ground near transition; top ground as far as 1.50 from centre. J2 grounds 30 centres per leg (same drills both faces). Don't replace this section with an ordinary microstrip calculation|
|RX_LOAD, RX_1 through RX_7, MB/MM/MIX pairs|Centres over In1, except no exception needed for the switch crossing: x=44.2 has a continuous ground slice. RX_1 edge void 0.0178 mm2. MB_P, MM_P/N and MIX_N edge misses 0.0151, 0.0100/0.0128, 0.0004. MB_P up to 1.193 to nearest F ground vs 0.449 on MB_N despite equal lengths. Max via distance 2.048 on MM_P|
|TD_*, RD_* and RDL_*|Each pre-cap track starts with 0.30 over the intentional finger void. In2 covers fingers; another 0.0187 mm2 of RD_P at LOS antipad lacks both. TD_PA misses 0.0217 mm2 at edge. Longest centre to nearest GND via 2.275 (TD_N), to F ground 1.017 (TD_PA). C2|

Good dense EP fields: U101/402 nine each, U102/103/302/303 three each, U202 25, U304 ten. U201 counts **14** incl component holes (M12). T301 both grounds and FL201/301 both half-lands have centres, FL101/102 instead 0.083..0.127 to nearest, SKY side returns up to 0.554, switches and bypass exceptions m14. No DC opens inferred. Lateral separation of swept lane copper excluding the deliberate LO feed: closest ANT_1/RX_1 0.255 at U203, PA_SW/RX_1 0.58, PA_OUT/RX_1 1.587, CARRIER/MB_P 2.795; TD_P/RD_P >=3.40. Not all separated by a via wall. `field.log` encouraging direct isolation, B1/B2 and A4 on what these numbers omit. A return detour around a hole, a grounded pad shared with a live bypass, or proximity at a switch pin is not described by the nearest via alone.

**C2.** J1 copper/staging 5.3, zoomed pair impedances m15. Both legs AC blocked once each: C101/102 and C412/413 100 nF 0201, not the RF 3p3. Track sums excluding pads and cap bodies TD 2.680+2.204 vs 2.680+2.100, RD 2.680+2.019 vs 2.680+2.100; at ~5.9 ps/mm, geometrical skews about **0.61 and 0.48 ps**. Not yet crossing jitter or clock error. With 50 ohm source and termination per side the high-pass tau per leg is 10 us nominal (16 kHz); 200 ps bits and a balanced tone are fine, a long asymmetric idle or baseline step at turn-on isn't. Check actual effective C, GHz ESL, DC bias, skew into the **terminated, biased** host fanout and during alternate states. No DC coupling to logic implied.

`metal.log` F/In3/B track sums: SCL 4.49/23.36/25.88, SDA 13.24/34.91/29.35, PA_DET 8.31/32.84/10.82, RX_ON 27.59/22.63/8.00, TX_ON 12.55/9.65/13.38. Six or seven vias each; there are also **top** control lines. TX_DISABLE 26.06 entirely B, no vias. IF_3..5 entirely B; IF_6..8 use In3. At x=25.75 the detector on In3 nearly follows CARRIER with intervening In1; ordinary broadside coupling should be much less than at vias (m14), since In1 and In4 largely screen In3/B. But the power split and through antipads change return paths. Check analog pickup at detector, rectification on control lines, and IF-to-LO feedthrough; measure false locks with I2C and TX swinging. No quantitative NEXT/FEXT qualification.

**C3.** Maker pages and orientations 5.1-2. T301 land width 0.30, length 0.50, gap 0.25 along rows/0.50 between, exact HHM p.2; switch pad 0.22 vs 0.20 nominal terminal, 0.4 grid, plausible (not a guaranteed paste process, m11). FL101/102/301 follow 2236; FL201 doesn't follow 2263 (m5). LNA ground/side lands and PA metal, mask and via geometry m4. SMA pitch, surfaces, widths and lengths right, longitudinal stagger m21 and mechanical installation M18. Preserve pin polarities; don't blindly adopt the cache's single central filter pad or change an RF pad without repeating both assembly and RF checks.

**C4.** `metal.log`: **273** distinct 0.20 drill centres inside same-net surface pad boxes, **298** if touching by drill radius, before the nine U201 holes. Not just EP grounds: e.g. 24 on 3V0, even two CHAIN_OFF. Specify epoxy fill, planarize, copper cap, plated thickness, flatness/dimple and void criteria on *both* drill tools including the holes classified as component, both faces; no substitution with tenting or mask plugs. Check section and X-ray. Earliest via x=4.25, lands end 4.00. No spring runs over a drilled contact. Check **outer and inner** copper recession at the bevel and routed slots after tolerance, not just no vias. See m9, M12 and 5.3.

Back thermal opening `gen/place.py:18`, `gen/board.py:58`, x=38..40.7, y=1.2..4.3: ~8.362 of 8.370 mm2 GND in polygon screen, nearest foreign Cu 3V3 just **0.1875** beyond the opening. Good nominal allocation, not extra space for metal. Keep bare ENIG, flat and paste-free; specify dimensioned electrically insulating pad with controlled crush, no conductive grease or lateral shunt, mask registration and no overhang onto parts. M15/D3 on contact and dissipation.

One contact caveat from the same polygon union (`min x` by layer): inners begin at 0.5005, outer copper at 0.500, clear of nominal bevel. But **ground fill is also present in front of delayed fingers**. At x=0.51, F GND spans y=-4.057..4.10 continuously; B also has a broad run from -2.457 to +4.057. Only mask keeps the springs off ground before the intended lands. Not a short in intact mask; qualify wipe/wear and insertion resistance or keep pours off the exposed contact approach. Don't gold-plate by stripping that whole band of mask.

### D - Shell

**D1.** Not a tolerance-qualified SFP; M15-18, M21, M23. Below is my dimension ledger for INF-8074i A1 table 1 pp.6-8 (X-Y section and latch detail viewed), connector A7 table 3/fig.6 pp.14-15, cage A8 table 4/figs.7A-B pp.16-19. Values mm. Cavity height is not constant. The STEP coordinates are relative to the **board**, not the cage front. No SFP+ normative drawing locally.

|Items|Comparison and decision|
|---|---|
|A,B,C,D,J|Front 13.6 x 8.6, rear 13.3 x 8.5; nominal within 13.7/8.6/8.5/13.4 +/-0.1 but widths already at low end. Transition starts 25.4-(-3.2)=28.6. M16,17. Cage C/AD >=13.9, AE >=8.8, AT radii up to 0.65. A<=48.8 overall vs seated 47.5 to rear does not establish latch or spring preload.|
|E,F,G,H,K,X,Y,AA|15.3 nose, +0.85 each side nominal within 1.0 projection, no module springs at F/G (optional, H<=2); no spring contact force or corrosion check. Length 61.2 shell, 69.2 incl SMA, 13.7 and 21.7 beyond stop vs 56.5/9 reference, not binding optical shape. AA 8.6. Wall reaches -1, 10.2 washer on 3.646 axis reaches -1.454..8.746 within 2 protrusion nominal; include actual fastener heads. At 16.25 pitch about 0.95 between two noses, **not** wrench room. Fig.5 bezel cut 15.25 +/-0.1 by 10.4 +/-0.1: nose must stay outside, verify bezel setback, cage grounding fingers, neighbors and H5 cable access. Dust-plug AV-AW-AX not radio specs.|
|L,M,N,P,Q,R|Lower lip 1.1 x 45 right at minimum. Rear shoulder z=5.25, M=1.984 vs 2 +/-0.25; N=2.25 +/-0.10 determined by supports and actual seating. P,Q see 5.3. R 0.65 nominal; opening 12.0 vs connector width <=11.2, but check pocket end radii and spring reach.|
|S,T,U,V|41.8-(-3.2)=45, 41.8-7.2=34.6, 41.8 to tip, 44.3-41.8=2.5; nominal right. Opening 37.1 from front vs cage floor AN <=35. Rear at 47.5 vs AM <=45.6 asks at least ~1.9 kickout deflection at full seating if aligned; need the real spring curve. Axial and angular retention not verified.|
|W,Z,AB,AC,AD,AE,AF,AG|No integral tines or actuator (W 1.7, AC 45 deg, AD 0.3, AE 6.3 actuator features not directly implemented; actuation optional). Z 0.45, AB 2.4, AF 2.6 nominal. Sharp rectangular shoulder corners unlike detail Y; agree AG radii explicitly, not generic 0.1 break. No side play allocation: cage AR minimum 2.95 minus post 2.6 leaves 0.175/side at **widest** point; opening tapers. AJ 2.35 +/-0.10 vs V 2.5 gives 0.15 axial play nominal at front, zero with spec limits; AK 2.8 +/-0.1 gives only 2.25+2.7-2.5-2.4=0.05 far-end room even before tolerances on the post.|
|Release|Cage B latch reach <=8.3, AQ width <=5.1, AU spring gap >=5.8, AL lead-in >=0.5; W opening 9.2 +/-0.15 for AB >=7.5 from front. Tool 6.0 wide can exceed 5.8. Rigid gap 9.05-8.60 = 0.45 before latch compliance, not guaranteed 0.6. The suggested 2 mm insertion if measured **from cage front** ends before AJ; may lift the lead-in but not proved. If measured from the radio front it cannot even reach the cage. Provide a gauged, retained or externally accessible release, test in a populated bezel. Fig.5/A6 expects tool-free access.|
|Connector|Slot A minimum 9.32 minus Q maximum 9.30 = 0.02 total at tight limit, before centring; figs.1A/2 true-position matters. G<=1.35, H>=2.6, M<=5.4 relative host seating plane, not guarantees of angular clearance. From figs.4A/B and 7A, using 11.5-4.5=7 front offset, 34.5+0.9 guide position, table 3 D=9.2 and U,N references 4.5,0.8 gives illustrative insertion 44.3-(7+35.4)+(9.2-4.5-0.8)=5.8 vs P>=6, Q contact <=3 (~2.8 onto tongue at that limit). On B, C901 first pad x=5.25, R511 x=5.12, i.e. inside that envelope, relying on entry chamfer T>=1 and real contact geometry. Do not mistake the 7.5 shoulder cut for a component keepout. Check actual cage/socket CAD including leads and solder at both axial stops or move both clear.|

Acceptance: instrument A4 p.12 table 2 insertion <=40 N, extraction <=11.5, kickout 11.5..22, retention 90..170 without damage below 90; cage latch >=180; test module 50 cycles, host 100. Not checked for force or fatigue; no claim a tester may safely yank on the SMA.

**D2.** `work/fit.py` imports one OCC volume per supplied STEP, 4.201/1.772 g at 2.70 g/cm3; drawings identify correct pilot and separate 6H tapping op. Main 7.7 pocket R1.5 exceeds the order guide 1.27 suggestion, but M23, floor 0.5 under U504/U902, 0.65 skirts, narrow hooks, inside corners and post need explicit DFM. Require clamping/warp plan, tapped and gauged sample and no burrs, no finish buildup. A nominal solid is not CAM acceptance.

**D3.** In `work/fit.log` six intermediate lifts of the loaded board clear the tray, nominal closed parts clear one another, hook resists +0.4 lift (0.719 mm3 geometric overlap), but see moving-rail M21. With the flange seated, 12.70-1.65-3.0-0.5-1.6=5.95 nominal protrusion after 8 AF nut and washer vs script's 5.90. Jack p.1 permits 3.5 panel. Not a minimum usable mating thread: include thread runout, tolerance, antenna shoulder. Slot is open and wider than the barrel; there is no D-flat key capturing the SMA. Nut friction and washer preload must carry antenna torque before it reaches solder or allows rotation/lift. Finger tight plus 1/8 turn on 36 tpi advances 0.088, not a torque specification. As a scale, 10 g at 50 mm at 3 g is 0.015 N m before resonances. Require strain support, anti-rotation/locking compatible with RF ground, verified wrench, torque, pull, vibration and fretting tests, and a tip-position fixture through soldering. PCB can move until it seats; no guaranteed crush (M15).

`work/heat.log` nominal 1.35 W, 0.64 W PA; recalculating via barrels with 0.2 finished ID and 20 um Cu outside gives 1.016e-3/(390 x 25 x pi x (0.22e-3) x 20e-6)=7.54 K/W vs 9.2 using inside metal. Pad 0.4 mm x 1/(3 x 8.1 mm2) =16.5 K/W, total incl 17 junction-to-paddle about 41, **26 K** junction rise over block average, ~53 K continuously. At 40 C ambient plus the script's 69 K continuous still-air rise, even shell temperature would be 109 C vs PA **case survival** 100 C p.2; even 53 K average rise puts the block near 93 before paddle-to-shell. Cage 16 K assumes cold host and both surfaces effective, not guaranteed. Limit duty and current, verify pad compression, soak closed and open with thermocouples at paddle proxy, board and cage, characterize TMP117 lag. No thermal-cut hardware here. At 5.8 GHz lambda0 ~52 mm; a ~12 mm rear opening, longitudinal seam, slotted connector wall and imperfectly grounded switch/host are not a closed PEC box. Near-field and radiated scans with antenna loads, screws and neighboring cages needed.

### E - Host

**E1.** Expect mechanical presence, not acceptance or a working optical link. No host tested. J1.6 asserts MOD_ABS low immediately on mating, well before a guaranteed EEPROM ACK. A legitimate switch can declare fault, reject the ID, or remove power; one that blindly deasserts TX_DISABLE still should not key a freshly reset PA. M2, M3, M4, M7, M10, M13, M14 and 5.4 on why not a safe universal plug-in. No module knowledge, no arm, no RF guarantee. Budget chassis path m22.

|7-bit address / contact|Actual behavior and host consequence|
|---|---|
|0x50 (A0/A1 wire bytes)|U504 AT24C02M5/TR pp.8-12 tables 4-1/2: E bits assumed low in five-pin part; verify on exact stock. 256-byte memory with one-byte offset. >=70 us from valid VCC and 1..500000 us/V rise, in addition to upstream delays. Recover interrupted protocol by p.9 sequence **with TX hardware inhibited**. Not programmed by this release|
|0x51 (A2/A3)|No diagnostics device or standard soft control here. Not the upper half of U504. Expect NACK, check that no package aliases it. Tools don't implement a digital diagnostic/power negotiation state machine|
|0x44|Only U101 ONET p.8; U402 electrically disconnected from both bus lines. Don't try to set RX gain here|
|0x48|U505 TMP117 pp.21-22 table 7-2. Also responds on SMBus alert response read (wire 0x19, seven-bit 0x0C) when alert active; can clear alert. 35 ms typical stuck bus timeout resets its **interface**, not the radio|
|0x10; general call|U503 ADS7128 pp.15-16,23-24. 00/06 can reset **both** U503 and U505, 00/04 resamples ADC address. Isolate per cage; don't share with board sensors/probes at these addresses or another unselected SFP. No indiscriminate probe writes, no dependence on generic bus clear to disarm|
|J1.2/.8|Host open-drain pulls needed (INF pp.21-22 notes 1,5). Initially expect high fault from inactive active-low sensor. Configure real limits and polarity (m2); no TX fault reset or latch as optics. RX_LOS is U402's amplitude decision even when not receiving, likely high on a useful weak correlation (M19), not a data-valid strobe. Never use either as a hardware trip|
|J1.7/.9|100k down each; no actual rate control, only RS0 sensed (M2). No VeeR via 9 by intent; a classic module in this same host **can short driven RS1 to ground**. Keep RS1 high-Z until identified, bound any series drive/fault current; not a generic push-pull output|

`tools/identity.py`, INF pp.32-38, M13: QA01's bytes 0..12 are `03 04 00 00 00 00 00 00 00 00 00 03 32`; 13..19 zero, 20..35 `RabbitEars radio`, 36..39 zero incl unspecified OUI, 40..55 `RABBITEARS`, 56..59 `A`, space-padded, 60..62 zero, 63 `8A`, 64..67 `02 1A 00 00`, 68..83 serial, 84..91 `261224` and two spaces, 92..127 zero incl 95 `00`. Upper 128 not generated. Use unique IDs, date and known upper contents in a fixture with quiet TD and D high; ground TP501 during writes only. 128 x 5 ms = 0.64 s wait plus bus time; ACK-poll with timeout or allow full delay, don't cross 8-byte pages. Release WP, cycle, compare **all bytes** with intended binary, verify write protection. The two sums and string checked by `--check` are neither full verification nor authorization (G3). Confirm ID, configuration version, pin mode, power and explicit operator permission before any non-ID access.

**E2.** A plausible *research host*, not a sufficient contract. I found local vendor PDFs in the cited host's data-sheet collection and used them directly, not a host schematic or its designer's conclusions. DS = FPGA-DS-02012-3.4; TN = FPGA-TN-02206-1.8. No bitstream or routed host tested.

|Rule|Cross-check / change before freezing host|
|---|---|
|H1|**LFE5UM5G**, not plain UM or U. DS p.47 table 2.14 confirms 1/2/2 duals for 25/45/85 in caBGA381; only 1 in 285. Lattice -45 pinout CSV CABGA381: D0 ref Y11/Y12, D1 Y19/W20; e.g. D1 CH0 TX W13/W14 and RX Y14/Y15. TN pp.25-27 one TX PLL per dual; no /4. Two duals is sensible|
|H2|TN pp.13,27,78-79 tables 6.1,8.1,17.1: **200 x25** raw 8 or 10 base, **250 x20** raw 10, yes. For 4G, 200 x20 uses 10 and 250 x16 uses **8**, not just a PLL edit. 125 x25 only 3125. With **only** 200 on D1 the listed ratios cannot make 1.25G; for normal fibre provision 62.5 x20 or 125 x10 e.g. via selectable D0 reference sharing (TN pp.26-28), or validate 250 x10 /2. Normal profile, CDR, reset and pin routing need a build, not just arithmetic|
|H3|DS p.77 table 3.29 50..320 MHz, +/-1000 ppm, 40..60% duty, 200..1000 ps 20-80 edges, 200 mVpp..2 x VCCA differential with individual pins 0..VCCA+0.4, 100 ohm or HiZ. Specify source, coupling, reference bias and termination. 0.5 ps maps to **1.04 degrees**, not a guarantee at TD (DS p.74 table 3.25 5G entries TBD). Add close-in, differential supply, phase transfer and cold-restart measurement at serializer output. Do not use spread spectrum|
|H4|M19/M29/m23. Keep the split, no stub. Require linear-in-time, no squelch/CDR, input common-mode bias and termination at splitter, valid noise/pulse behavior, independent outputs for LVDS and CML, and low additive jitter/phase drift at IF as well as a 1.25G fibre eye. RXD_LDR TN pp.43-44 is worth a test, no speed assurance. Ordinary automatic CDR retraining is the wrong loop and even lock detection is 200 typ/500 us max (p.30), **longer than a slot**|
|H5|Separate pins good; don't hard-drive MOD_ABS, status or open-drain bus. E1, M2/3/28 and m1. LVCMOS33 DS table 3.12 VIH/VIL 2.0/0.8, VOH >=VCCIO-0.4, VOL <=0.4 at rated load. With 0.65 mA, series drop of 0.4 V already at 615 ohm; set values for **both** clamp and levels, not generic series R. Keep D asserted through reset, initially leave both RS pins high-Z|
|H6|M9-11/13/22 and A2. Require voltage and impedance **at contacts** incl connector and transients, limit duration/duty, sense current, make cage independently switchable without I/O backfeed. Specify initial low-power envelope as well as successful negotiation|
|H7|No second set of caps on existing module links is sensible. After a **buffer** begins a new electrical link, check bias/coupling anew. DS pp.58,73,76 tables 3.13/24/27: LVDS pins 0..2.4, CM 0.05..2.35, differential threshold +/-100 mV; SerDes input 150..1760 mVpp, CM 0.6..VCCA internal DC or 0.1..VCCA+0.2 internal AC with pin limits. Choose termination/CM bits TN pp.102-103. Driver amplitude +/-25%, 50 ps is a **minimum** rise/fall, RL row ends at 1.6 GHz. H7's 2 dB at one frequency says nothing about reflections, phase or crossing jitter. Require mask and Sdd/Sdc over frequency, M14 swing and startup, m15 necks|
|H8|M1/M27; `tx_pclk` on primary, 250 MHz for 20 bits or 312.5 for 16. TN pp.52-53 table 10.2 n.7 explicitly calls for **further 2:1 gearing in core above 3.2G**. Plan 40/32-bit pipeline at 125/156.25 MHz and check fast boundary, ordering, alignment and reset in open flow. 100 us is **500,000 bits** or 3,125 chips; 160 bits/chip. "A few thousand bits" only as a short repeat (M6) or with streaming/pattern synthesis. Use a timestamped code and keep phase through turns. Also discipline the local sampling strobe. DDMTD does not assign word number|
|H9|M4/5/7/24/28 and B6. Make quiet mean two different things: no transitions on an unpowered input, and measured spectral/RF limits around slot edges. Include uncontrolled resets, clock stalls, host and I2C faults, propagation and settling. Start with inhibit and a dummy load and do not auto-rearm|

10 and 125 MHz: 5 ps = **0.018 and 0.225 degrees** respectively, adequate rounding in H document. 250 MHz retimer can place both rising trains on whole ticks; 10 MHz period is 25 ticks, no exact 50% duty on rising ticks alone. The **200 MHz option alone** cannot make evenly spaced 8 ns edges by retiming to its 5 ns grid. Specify coherent 250 separately if using that option, synchronously reset dividers and measure delays **through** output drivers and cables. Even the research note's illustrative 1..3 ps/K radio differential and 5..10 ps/K output driver estimates (section 2, not data for this board) would amount to 20..60 ps in a one-head half-difference and 200..400 ps direct over 40 K. Loop back the outputs, calibrate per start, and include their reference planes in the acceptance test.

### F - Order

**F1.** Audit by CSV line. Exact cached `componentModelEn` unless expansion/substitution shown; `work/assembly.py` checks quantity/ref/package, both uploads and board value. Below **catalog** = snapshot description only, not a guaranteed manufacturer rating. Device operating ranges, exceptions, EP, function and power tests are in 5.1/5.5; no extrapolation of DC power or low-frequency capacitance to microwaves. Unless noted, no local lot-specific passive sheet, DC-bias curve or RF data. The rows name the ordered parts, not similar alternatives.

|Line, code|Actual model, package|Value, rating/use decision|
|---|---|---|
|2 C122837|TPS22965DSGR DSG8|6 A class, 0.8..5.7 via VBIAS limits; M10|
|3 C76935|GRM033R61A105ME44D 0201|1 u 10 V X5R 20%; voltage OK, **effective** C904/5, C502/3 etc not proved, M9|
|4 C15195|CL05B103KB5NNNC 0402|10 n 50 V X7R 10%, CT rating OK; CT change alters startup|
|5 C19702|CL10A106KP8NNNC 0603|10 u 10 V X5R 10%, 3 x; do not assume 30 u hot/bias, measure impedance|
|6 C963429|TPS7A2030PDBVR SOT23-5|3.0 V 300 mA, M9|
|7 C76891|BLM15PD121SN1D 0402|Murata p.3 rating row 120 ohm +/-25% at 100 MHz, 1.3/0.9 A, 90/105 mohm initial/after test. Current OK, M11; not 120 ohm at 5.8|
|8 C76934|GRM033R61A104KE15D 0201|100 n 10 V X5R 10%, DC rating OK; check antiresonance, C under bias and TD/RD discontinuities|
|9 C2058621|ONET8501PRGTR RGT16|2.95..3.6, 2 per module, all 8 needed, M9/14/19|
|10 C1523|0402B102K500NT 0402|1 n 50 V X7R 10%; IF Xc 0.75 ohm ideal, COC corner not guaranteed|
|11 C85872|GJM0335C1E3R3BB01D 0201|3.3 p 25 V C0G; Xc 8.33 ohm, cancelled by ~0.23 nH at carrier. Confirm lot tolerance/ESL and RF V|
|12 C25120|0402WGF499JTCE 0402|49.9 ohm, 1%, 62.5 mW (+18 dBm), steady loads OK; not a full PA dump|
|13 C2651072|DEA165538BT-2236B1-H 1.6 x 0.8|50 ohm 1 W, good band, m10|
|14 C210262|SKY65404-31 QFN6|2.8..5, 4.9..5.9 GHz; match and EN conditions matter|
|15 C76927|GRM0335C1HR30BA01D 0201|0.3 p 50 V C0G; Xc 92 ohm. Exact tolerance needed; sensitivity in B3|
|16 C25118|0402WGF470JTCE 0402|47 ohm 1%; 3 mA gives 0.42 mW; drop matters|
|17 C144811|AC0201JR-0775RL 0201|75 ohm 5%, 50 mW 25 V. ~1.5x attenuator input power dissipated for 50 ohm, OK nominal|
|18 C470929|PE43711B-Z QFN24|2.3..5.5, 6 GHz; M8/12|
|19 C471153|TQP5525 QFN20|3.15..5.25, +5 input absolute under conditions; M5/7|
|20 C161418|GRM0335C1H221JA01D 0201|220 p 50 V C0G 5%; good timing dielectric, not a 0.125 ohm bypass at RF without parasitics|
|21 C270630|0402WGF200KTCE 0402|2 ohm 1%; AC damping only. 177 mA rms gives 62.5 mW, check ripple|
|22 C25771|0402WGF2702TCE 0402|27k 1%; <0.06 mW at 1.2 V, near EVB|
|23 C27749420|BGS12WN6E6329XTSA1 TSNP6|BOM base name, 0.7 x 1.1, 1.65..3.6 V, +26 matched CW; m11|
|24 C2835388|DEA165538BT-2263A1-H 1.6 x 0.8|31 dBm CW, m5|
|25 C90642|LQW15AN10NG00D 0402|10 nH 2% 500 mA, 5.5 GHz minimum SRF; nominal S2P M20|
|26 C3172723|132289 SMA|Hand part; 50 ohm DC..18 GHz drawing note 2, not qualified with shims; M18|
|27 C531385|HHM1752A2 0603|50:200, 4.9..5.95 GHz, m10|
|28 C106228|RC0201JR-070RL 0201|0 links 50 mW catalog; pulse/current not specified, no bias current expected. Not zero reactance|
|29 C459909|LTC5510IUF#PBF QFN16|BOM base, 3.1..3.5 mode, M11|
|30 C11702|0402WGF1001TCE 0402|1k 1%; even 1.9 mA gives 3.6 mW|
|31 C913544|LQW15CNR47K10D 0402|470 nH 10% 350 mA 0.66 ohm, currents OK; Q/SRF at IF not established|
|32 C167487|LQW15AN82NG00D 0402|82 nH 2% 130 mA 2.24 ohm; DC stress M11, IF Q ~29 B4|
|33 C1576|0402CG6R8C500NT 0402|6.8 p C0G 50 V, get absolute tolerance|
|34 C167469|LQW15AN20NG00D 0402|20 nH 2% 370 mA 270 mohm; no intentional DC on shunts; IF Q ~30 B4|
|35 C1557|0402CG270J500NT 0402|27 p 5% C0G 50 V|
|36 C113123|LQW15ANR12J00D 0402|120 nH by code; **no** value, Q, current or DCR in description; series AC, IF Q ~31 and X consistent with 119 nH B4, m8|
|37 C56585|0402CG4R3C500NT 0402|4.3 p C0G 50 V, get absolute tolerance; especially sensitive series resonance|
|38 C2151367|TRF37D73IDSGR DSG8|BOM base, 3..3.45, RF/thermal and timing below|
|39 C25102|0402WGF3000TCE 0402|300 ohm 1%, pad shunts|
|40 C25084|0402WGF180JTCE 0402|18 ohm 1%, pad series; entire matched pad dissipates ~22 mW for +16.5 input|
|41 C25900|0402WGF4701TCE 0402|4k7 1%, ~2 mW asserted; M3|
|42 C25744|0402WGF1002TCE 0402|10k 1%, <=1.3 mW at 3.5; M2-4, timing|
|43 C25741|0402WGF1003TCE 0402|100k 1%, <=0.13 mW, intentional high impedance|
|44 C113520|SN74LVC1G02DCKR SC70-5|1.65..5.5, M3|
|45 C8523|RB521S-30 SOD523|30 V 200 mA catalog, reverse leakage rating 30 uA at 10 V not a 3 V timing curve; verify polarity|
|46 C35740|SN74LVC1G14DCKR SC70-5|1.65..5.5 catalog; exact negative threshold and loaded drive **not checked**|
|47 C2867992|ADS7128IRTER RTE16|2.35..5.5 analog; M2/4|
|48 C565361|AT24C02M5/TR SOT23-5|2 kbit 1.7..5.5, 5 ms writes|
|49 C699536|TMP117AIDRVR DRV6|Regular grade not ordered M in BOM, m2/6|

All 0402 resistor rows above catalog 50 V 62.5 mW before hot derating; measure RF impedance of the three 49R9 terminations and 75 ohm tap. X5R parts require checking temperature as well as bias and ageing, especially near U202. Rule 2 not closed by a stock string.

**F2.** `work/panel.log`, `work/release.log`, `work/assembly.log` and 5.2. It actually buys **five 2-up panels = ten PCB units**, populates two panels = four units (140 top/124 bottom placements per assembled panel). No order for a lone fifth PCB. 70.4 x 70.0, 15.6 rails, 8 spine, 2 route, 23.4 pitch, left ends exposed for a shared bevel; 3 asymmetrically arranged fiducials both faces 1 Cu/2 mask, 4 x 2 tooling, 7 closed contours. Four 4-wide tabs per unit at x=28.5/48.5 on -y, 15.5/48.5 on +y. Five 0.50 holes on 0.75 pitch per tab; nearest **placed** pad 1.45 from row or >=1.20 from hole edge by script; J2 excluded. Actual drill tools 40 bites + 4 NPTH, 940+18 PTH. See M12; confirm support during both reflows and depanel fixture, bit radius, filing/sanding with ESD and conductive-dust protection. 53 fitted 0201/board, nearest outer pad edges F 0.425 U304, B 0.380 R302/0.390 C309. Confirm reachable at routed slots, tongue and jack end, first-side retention, no interference with support pins. No room for unreviewed assembler changes.

`FOOTPRINT_CHECK.txt` flags split TDK centres, extra pSemi pads, and catalogue-centre differences; signed overlay finds worst SC70 centre offset 0.264 along the long land, not a pin swap. Do not treat `LAND_WARN=0.50` or the plot preview as a tolerance proof on a 0.40 pitch switch. Enforce actual overlap, verify every mark and D501 stripe on **both copies**, not just a rotation formula. Only use `*_jlcpcb_upload.csv`. m11/12 on stencil. J1, TP501 and J2 not machine parts; J2 separate hand operation after routing. Confirm with shop that bevel, ENIG, edge registration, stack and all plugged drills can be combined. No live stock or capability check.

### G - Whole system

**G1.** Keep a host-driven one-antenna radio head and the second RX protection switch. First remove dependencies, not the very parts the experiment must characterize. Drop rate readback, provide independent source/PA interlocking and fault latch, fix the rail and ordering margins, reserve test access, and agree that the first experiment is conducted, not an antenna test. Don't buy four variations with no repeat unit. With only eight limiters, reserve stock **including assembly losses** before releasing; if buying five panels, use spare bare units for metrology and passive coupons. My split after fixes:

1. Units 1 and 2 same stuffed reference. Bring up independently in a current-limited host fixture with no live TD until ready, observe inhibits and unpowered inputs first. Then run a coherent **bidirectional** cabled pair with known attenuation and overdrive protection. For +20 max to -86.5 target allow ~106.5 dB path, stepped with calibrated shielding/bypass leakage floor; do not start at the near-peer limit. Swap A/B, cables and slots. Log temperature, current, code, packet centroid, phase, loss of lock and phase vs restart.
2. Unit 3 instrumented, PA positively inhibited/isolated initially. Use existing series C103/C202/C307 and R303/304 as breakpoints with defined terminations, and the IF DC blocks for coax or differential injection. Plan adjacent ground and de-embedded probe launches **instead of** 5.8 GHz test-pad stubs. Preserve C304 as a paste-free option. Measure mixer and image conversion, IF step/phase, weak/no-signal and overload, DSA trim and detector transfer. Characterize PA last. Don't cut DC to a shared gain chain and then apply RF.
3. Unit 4 mechanical and thermal, not a different radio: instrumented cover, compression witness, temporary thermocouples and strain relief; compare to the two references for loaded phase, heat and oscillations. Gauge a blank tongue/full-size dummy and actual jacks before any populated insertion. Measure the first milled pair before buying its mate.

Add paired small signal/GND probe access for VHOST, post-switch, 3V0 near U101, PA feeds, collector **supply sides** and detector, ARM_N, CHAIN_OFF, TX_ON, RX_WAIT, RX_ON and serial LE, outside rail sweeps. Include removable probe loading in the RC and RF models. Bring provision, independent power cutoff and a coherent epoch marker into the fixture; no EEPROM fixture path once closed. Put same-stack TRL/through lines, the launch, the finger pair and return transitions on spare substrate/test panel with fab agreement, not in the bevel path. Prioritize measured startup/leakage, current and bilateral phase over Ethernet.

**G2.** Disagreements that change decisions, in addition to the condition-specific findings:

|Claim|What to write instead|
|---|---|
|`PLAN.md` status, sections 4,7,8|N1. `field.log` 10 nH result is 0.30 dB at 5787.5, not 0.25; switch-filter worst displayed return -15.8 not strictly <=-16. The quoted line lengths are straight distances, not routed sums; C1. In1/In4 aren't literally unbroken, and In3/B also carry IF|
|Sections 2-4,8 vs simulations|m3 600 vs 900; M6 a smoothed out-of-band peak, not a worst line, 27 dB typical not each filter minimum; M5 switching time at 5 V. TQP p.3's -45 dBm/MHz second harmonic is **also** 5 V, +27.5, VHT20 MCS0, not the MSK board. Don't publish the resulting 29 dB allowance as compliance margin|
|Section 3 vs brief and section 8|`PLAN` already acknowledges image noise; 4.6 isn't 7.6 and both aren't <=6. 26 dB is only the sum of LNA gains, ~19.7 to the mixer. 80 dB-Hz isn't instantaneous SNR. M19/25. `levels.log` uses a 20 dB **additional** dish link gain at unchanged TX power. Reducing that end from +17.2 to +12 costs **5.2 dB** one way; don't assume symmetric margin. Check the allowed power calculation separately|
|Section 5 / H9 / identity|Contact pattern fig.2 **and** numbering fig.3. Static interlock is not silence. Section 8's 2.955 and 15 mV aren't guaranteed on this supply, nor 6 mA at insertion. R302 correct despite 94 mA comment (M11). H8 no self-loop, H4 m23, H5 m1, H6 no host power grant. Temperature polarity alone not enough|
|`mech/ORDER.md` and procurement|ISO-m fit not demonstrated; the 0.15 per side is nominal board to cover, not tray-to-cover or after sanding tolerance. 5 panels not five individual boards, 4 populated; 48 BOM lines incl hand jack, 47 codes in upload, 46 in automated price check. At cached 0.0526 x12 L405 adds ~$0.63 before fees, m8. ~$205/4 is ~$51 **parts only**; PLAN correctly retracts the small-lot $100 target. m6 sensor suffix|

Rules 1..9 in the brief: **1** M3/5/8-11/26 test conditions; **2** m6/8, F1 missing maker curves; **3** no definite unintended floating functional input found at steady power (intentional NC, internal pulls and ADDR strap in 5.1); require host pulls and verify unpowered/transition defaults; **4** M2/7/11/14/28; **5** M5/20; **6** M2/10/11/14/28; **7** M9/10, A2; **8** identity power bit lacks a local normative source, N1/G2; **9** m7/17-20 and G3. A green summary is useful but **not** an independent spec check.

**G3. Blind checks.** `work/blind.py` -> `work/blind-{model,pcb,order,shell}.log`. One fault at a time unless explicitly stated. Fresh circuit objects and modified in-memory net/stock/placement inputs, copied board in clone `build/`, real KiCad checks, altered shell footprint list from my STEP extraction then restored. These are tests of the named layers, not scores for the whole process. All baseline controls passed. No planted faults in the design being reviewed.

|Planted fault|What caught it; what missed it|
|---|---|
|Move U202.20 to 3V0; impose 3.135 **and** derived 3.12; force U501 VOH=1.3; add 350 mA to 3V0|`Circuit.check`/`tree`: 2 supply errors; 5 supply/headroom; 2 logic-high; 443>300 mA respectively|
|Replace U503.3 low model by 0.2 x DVDD|`check` actually fails, 0.61>0.60 at U201 CLK; M8. Short DET to SCL instead: unpowered-drive error|
|Reverse D501 logically; U301 CTRL on TX_ON|No model electrical findings, **both trip** `interlock()`|
|R502/R503 to ground instead (separately), C505 DNP, R321=10k|Neither checker trips. The RC and the 47 ohm drive are not proved by checking the logic nets|
|Swap U301 RF1 and RF2; open U304.17; exchange U202.9/8 nets; feed L403 from 3V0; swap J1 TD +/-|No model findings or interlock failure. `draw.compare` on a **drawing-only** U301 swap reports 4 discrepancies, same mistake on both sides none. Intended illustration of common-mode model errors|
|Drop both ANT_1 tracks|`tools/drc.py`: 0/1/0, exit **0**. `gen/panel.py` sees 2 opens, exits **1**. Release also rereads `unconnected_items` at lines 207-210|
|Widen ANT_1 to 1.6, narrow CARRIER to 0.08, change board U202 value only|DRC exits 1: short/clearance/mask (9), width (1), parity (1 warning), respectively. At 0.10 instead **all green**, m19|
|Move R512 under PA (39.2,2.75 B); move a tab to (19.6,-1)|`gen/board.py` one thermal-area fault. `panel.room()` 0.53 at R302, below 1 mm threshold. Did not send either to fabrication|
|Move M21 rib over mixer; put a test patch on U304.1|`tools/check_shell.py` on 13 stationary contact boxes OK; added moving box catches RX_ON, flags 1 of 14. Small patch on TEMP NC: **passes**; `unconnected` excluded, not safe to short every such pad. FreeCAD motion check itself unavailable|
|Override upload rotation by 180 at `place`|Catches U503 bottom (3.32 mm vs 0.06), U203 (0.89 vs 0.02), FL201 (1.14 vs 0.25), T301 (1.40 vs 0.11); accepts C121 (symmetric, correct), D501 (m18)|
|Set stock=0 and substitute a value at `codes`|Stops for U101, U505 and C121 stock, or C121 3p3. **Accepts** stock 0 or 47n for L405 (**m8**); actual C113123 snapshot 17403, unit price $0.0526, reported total contribution $0|
|Remove PA line, leave PCB and schematic intact|Whole offline `make_release.main()` with alternate input/output directories succeeds, `work/blind-omit.log`, m20|
|Change EEPROM bytes 2 or 65, then separately 96 or identifier with recomputed sum|`identity.faults` catches first two, not last two (96 outside both sums; tests vendor, not model). Byte-compare against the intended image, not merely `--check`|

## 5. Mandatory audits

### 5.1 Pin by pin against the schematic netlist

Source of **nets**: `hardware/checks/netlist.net`, cross-joined on (ref,pin) to placed pads by `work/pads.py`. Source of **functions**: local PDFs named by part below, not the symbol or typed model. Slash-separated cells follow ref/pin order; a single net applies to all pins in its group. EP is numbered as in KiCad. NC in net column means deliberate open. OK means function/map consistent, **not** a guarantee of levels, heat, RF or startup. Conditional and missing evidence called out. Top = looking at marked package face, not looking through PCB; for B see mirror checks in 5.2. Voltages in V.

|Ref, maker view and source|Pin : maker function|Net in schematic|Requirement and result|
|---|---|---|---|
|U101 / U402 TI ONET8501P top p.3 fig.2, pin table; limits pp.4-6|1,4,17 EP : GND|GND|DC and RF return incl die pad OK|
|same|2 DIN+; 3 DIN-|TD_PA,TD_NA / LIM_P,LIM_N|100 ohm between inputs, AC coupled. 20 mVpp for assured limiting under p.5 conditions; overload 2000 mVpp, absolute +/-2.5 V differential, individual 0.5..4.0 absolute, 25 mA continuous. TD only after power valid; IF level conditional, see 5.5|
|same|5 COC1, 6 COC2|COC111,COC112 / COC421,COC422|External C between, not grounded or shorted. C111/C421 1 nF, OK topology, not characterized time constant|
|same|7 DIS|CHAIN_OFF / GND|High disables, inputs >=2 / <=0.8. R503 high at rest, U402 always enabled. OK static|
|same|8 LOS|NC / LOS|Open drain active-high loss, external 10k to VCC specified. U101 unused OK; U402 depends on host pull and threshold; not link-valid|
|same|9,12 VCC|3V0 / 3V3_LIM|2.95..3.6, abs 4; 48 typ 61 max mA at AMP=01. M9 on first, second nominal OK|
|same|10 DOUT-, 11 DOUT+|PAT_N,PAT_P / RDL_N,RDL_P|50 ohm back terminations, both AC out. U101 negative to 49.9 via 3p3 (not broadband); actual loading and swing conditional m3|
|same pp.6-8 tables 1-3|13 RATE1, 14 RATE0|3V0,GND / GND,GND|10 = 11 GHz, 00 = 2.2 GHz. Hardware selection OK unless register override|
|same pp.8-9 serial interface|15 SCK, 16 SDA|SCL,SDA / 3V3_LIM,NC|100k internal pull-ups, 4 V abs, external pulls for bus. U402 clock hard high and data internally biased OK, only U101 at 0x44|
|FL101/102/301 TDK DEA165538BT-2236B1-H pp.2-3 marking/underside, electrical; FL201 -2263A1-H pp.2-3,5|1 Input Port|PAT_1 / CH_2A / RX_4A / ANT_1|Marked end, 50 ohm 5150..5925 MHz; 1 W / FL201 31 dBm CW. Correct direction; m5|
|same|2 GND (two land halves each)|GND|Central termination OK electrically|
|same|3 Output Port|CH_1 / CH_3 / RX_5 / ANT|50 ohm; both types also pass LO and image. OK map|
|U102 / U103 / U302 / U303 SKY65404-31 top p.1 fig.2; pp.2-3 tables 1-5, p.5 fig.10|1 V_ENABLE|EN12 / EN13 / EN32 / EN33|2.5..3.5 on, 0..0.2 off; -0.3..5 abs. 47 ohm x 3 mA loses .141; first two OK DC; RX pair need U502 >=2.641 at load|
|same|2,5 GND; 7 central solder land fig.11|GND|Grounded, EP not a signal in table 1. m4|
|same|3 RF_IN|CH_1A / CH_3A / RX_3 / RX_5A|4.9..5.9 GHz shunt match, -4 dBm typ IP1, +1 on/+10 off abs. Conditional match and headroom|
|same|4 RF_OUT|CH_2 / CH_4 / RX_4 / RX_6|Matched output, blocked off downstream DC. OK|
|same|6 VCC|3V0|2.8..5, 5.5 abs, 15 mA max at test point. OK nominal; 0.6 nH feed of fig.10 omitted|
|U201 PE43711 top p.24 fig.35 table 9, limits pp.2-5|1 C0.25 (D0), 19 C16, 20 C8, 21 C4, 22 C2, 23 C1, 24 C0.5|GND|All parallel inputs tied low in serial mode as required pp.8-9, OK|
|same|2 VDD, 3 P/S|3V0|2.3..5.5 supply, mode high >=1.17 <=3.6; serial maximum attenuation startup, OK|
|same|4,6,7,8,9,10,11,12,13,15,25 EP GND|GND|All required grounded, M12 on assembly|
|same|5 RF1, 14 RF2|TX_1,TX_2|0 VDC required, C105/C307/C202 isolate external bias, +23 CW operating, +31 peak absolute at 50 ohm. OK map|
|same pp.8-10 table 6|16 LE, 17 CLK, 18 SI|ATT_LE,ATT_CLK,ATT_SI|VIL <=0.6, VIH >=1.17, inputs -0.3..3.6 abs. 10k down each, serial LSB first, LE low for shifting; M4/M8|
|U202 TQP5525 top pp.9-10, pp.2-4,8|1,6,8 NC|GND|Spec explicitly allows grounding; model calls them GND. OK|
|same|2,4,11,12,14,15,16,17 GND, 21 backside RF/DC ground|GND|All returns connected, m4|
|same|3 RF_IN|PA_IN|Internal match, +5 dBm absolute CW matched at 25 C, C202=3p3 vs 10p EVB. M7|
|same|5 PA_EN|TX_ON|0..0.45 off, 1.8..VCC1 on, 100 uA max p.2 conditions. Static polarity correct, M3/M5/M7|
|same|7 DET_ALT|NC|Alternate output unused as p.8 OK|
|same|9,18 VCC3; 19 VCC2; 20 VCC1|3V3|All 3.15..5.25, device 6 abs. Direct feed appropriate at 3.3. No margin at ordinary low SFP|
|same|10 DET|PA_DET|R209 27k to ground vs 27.4k and C209 220p; 0.25..0.38 no RF, 0.8..1.2 at +27.5 at 5 V, into U503.15. No 3.3 V calibration, keep ADC input only|
|same|13 RF_OUT|PA_OUT|Matched, C210 extra series block protects switch from DC, M5|
|U203 / U301 BGS12WN6 rev 2.9 printed p.9 fig.2 top tables 11-12 (PDF 11), pp.2-6 tables 1-6|1 RF2|RX_1 / RX_2|High throw RX correct. All RF ports 0 DC, +26 CW 1:1, +30 abs at 25 C|
|same|2 GND; 4 VDD|GND; 3V0|1.65..3.6 operating, 4.2 abs; local bypass OK|
|same|3 RF1|PA_SW / RX_LOAD|Low throw to PA / 49.9 ohm R301, correct|
|same|5 RFIN|ANT_1 / RX_1|Common; reciprocal RF switching path, DC isolation at outside active ports, correct|
|same|6 CTRL|RX_ON|Low -0.3..0.45, high 1.0..VDD. Polarity OK. Compare local VDD with remote driver high, not just same net name|
|T301 TDK HHM1752A2 pp.2-3 top numbering, underside land and electrical|1 unbalanced; 2 GND or DC feed + RF GND|RX_7; GND|50 ohm 4900..5950 MHz, no DC feed required, OK|
|same|3,4 balanced|MB_N,MB_P|200 ohm differential, 170..190 degrees, +/-1.5 dB balance. No specified absolute phase sign here; calibrate inversion|
|same|5 GND, 6 NC|GND, NC|OK; don't ground 6|
|U304 LTC5510 top p.2, pp.5,14 pin functions, 17-23|1 TEMP|NC|Optional diode, <=10 mA forced; open OK|
|same|2 IN+, 3 IN-|MIX_P,MIX_N|1.6 DC bias, -0.3..2.4 absolute, +15 dBm absolute pair; both C305/306 present OK|
|same|4 LGND|GND|DC return ~64 mA, direct GND permissible p.17|
|same|5 EN|RX_ON|>1.8 on, <0.5 off, -0.3..VCC+0.3, never before VCC. M11|
|same|6 VCC1, 7 VCC2|3V3_RX|3.1..3.5, 6 abs; joined and bypassed with C309 10n on B, verify via inductance|
|same|8 IADJ|IADJ|R302 to ground, 1k correct p.22, -0.3..2.7 abs|
|same|9,12,13,17 EP GND; 16 TP|GND|Must solder EP and ground test pin, OK (not ordinary NC)|
|same|10 OUT-, 11 OUT+|IF_N,IF_P|Open collectors, bias via L403/L401, 3.1..3.5, 6 abs, M11|
|same|14 LO-, 15 LO+|LO_N,LO_P|1.7 bias, -0.3..3 DC, <=1.5 differential DC, +10 dBm abs. C308 RF ground and C307 series OK. Drive range only specified to 5 GHz|
|U401 TI TRF37D73 top p.3 DSG, pp.4-5 sections 6.1-6.6, p.9 fig.13|1 VCC|3V3_RX|3.0..3.45, 3.6 abs; 53 typ 65 max mA. H6 OK nominal; J1 3.465 high not guaranteed|
|same|2 RFIN|IF_5|50 ohm, needs DC block C407, +10 dBm abs, OK|
|same|3,4,6,8 NC; 9 PowerPAD|GND|NCs recommended grounded, EP required, OK|
|same|5 PWDN|TX_ON|Internal down, >=2 shuts down, <=0.8 runs; **not** delayed with RX, correct static polarity|
|same|7 RFOUT|IF_6|50 ohm, DC through choke L407, C409 isolates pad. OK topology, check RF feed|
|U501 SN74LVC1G02 top p.3 DCK, pp.4-6|1 A, 2 B|TX_DISABLE,ARM_N|At 3..3.6: high >=2 low <=0.8, inputs 0..5.5, Ioff at zero supply. M3|
|same|3 GND, 5 VCC|GND,3V0|1.65..5.5 operating, 6.5 abs. OK when up|
|same|4 Y|TX_ON|NOR both low, 50 mA continuous absolute, verify transient D501 load|
|U502 SN74LVC1G14DCKR, **exact sheet absent** (1G04 is not it); DCK top as intended, C35740|1 NC; 2 A; 3 GND; 4 Y; 5 VCC|NC; RX_WAIT; GND; RX_ON; 3V0|Schmitt inverter intended, catalog 1.65..5.5; pin fit checked against assembly data only. Get TI pin/threshold/drive tables, do not substitute NOR or 04 characteristics|
|D501 RB521S-30 SOD-523, C8523, **exact sheet absent**|1 cathode, 2 anode (intended)|RX_WAIT,TX_ON|Fast charge, slow discharge. 30 V, 200 mA catalog, verify band and hot leakage, not a maker pin sign-off|
|U503 TI ADS7128 top p.4 RTE, pp.5-8,14-17,36-37|15 AIN0/GPIO0|PA_DET|Analog default 0..AVDD; never configure output against detector. Conditional|
|same|16 AIN1/GPIO1, 1 AIN2/GPIO2|ARM_N,CHAIN_OFF|Input by default, R502/R503 pull high. Open drain low enables, M4|
|same|2 AIN3/GPIO3, 3 AIN4/GPIO4, 4 AIN5/GPIO5|ATT_LE,ATT_CLK,ATT_SI|Analog default, push-pull required to send serial highs. M4/M8|
|same|5 AIN6/GPIO6, 6 AIN7/GPIO7|RATE_SEL_S,TX_ON_S|Input only, abs -0.3..AVDD+0.3, +/-10 mA. **M2** on 5, R509 series on 6|
|same p.77 section 10|7 AVDD, 10 DVDD|3V0|2.35..5.5 and 1.65..5.5 respectively. Tying OK; shared C502 must deliver >=220 nF effective|
|same|8 DECAP, 9 GND, 17 thermal|DECAP,GND,GND|C503 nominal 1 uF to ground (0.1..4.7); EP grounded OK|
|same p.16 table 2|11 ADDR, 12 ALERT|NC,NC|DNP/DNP explicitly gives 0x10, not floating fault. Unused output OK|
|same|13 SCL, 14 SDA|SCL,SDA|0.7/0.3 DVDD logic, up to 5.5, host pulls, m1|
|U504 HGSEMI AT24C02M5/TR p.2 fig.1-1 SOT top, pp.4,8,10 tables 3-1/3,4-1|1 SCL, 3 SDA|SCL,SDA|0.7/0.3 VCC thresholds, no exposed E pins (internally down), 0x50; m1|
|same|2 Vss, 4 VCC|GND,3V0|1.7..5.5, absolute 6.5. OK steady; no dedicated local cap|
|same|5 WCB|EE_WP|R510 high inhibits writing, TP501 grounds to write, OK|
|U505 TMP117 DRV top p.4 fig.5-1 table 5-1, pp.5,21,26-28,33-37|1 SCL, 6 SDA|SCL,SDA|0..5.5, open-drain data, OK with host pulls|
|same|2 GND, 5 V+, 7 thermal pad|GND,3V0,GND|1.8..5.5 over full regular grade, 6 abs. EP grounded allowed; unsoldered preferred for stress accuracy. m6|
|same|3 ALERT, 4 ADD0|TX_FAULT,GND|Open drain configurable; ground selects 0x48. m2|
|U901 TI TPS22965 p.3 DSG left/top vs right/bottom; pp.3-6,15-16|1,2 VIN; 4 VBIAS|VHOST|Both fed, VIN 0.8..VBIAS, VBIAS 2.5..5.7, abs 6. M10|
|same|3 ON|VHOST|>=1.2 on, <=0.5 off, not floating. Tied startup not tabulated|
|same|5 GND, 9 EP; 6 CT|GND; SS|Thermal tied, C902 10n 50 V clears recommended 25, OK|
|same|7,8 VOUT|3V3|Both used, <=VIN, 6 A continuous absolute not current limiting; M10|
|U902 TI TPS7A2030PDBVR p.4 fig.5-4 DBV top, pp.5-7|1 IN, 3 EN|3V3|1.6..6 supply, EN 0..6, >=0.9 on, <=0.3 off. OK tied for normal operation|
|same|2 GND, 4 N/C|GND,NC|OK|
|same|5 OUT|3V0|300 mA, abs lesser of IN+0.3 or 6.5. M9/M10|
|J2 Amphenol 132289 component drawing, PCB top; TP501 board only|1 centre; 2 shell x4; TP501.1|ANT; GND; EE_WP|Hand attach, shims and protection required; TP available only before closing|

### 5.2 Placed pads and orientation

`work/pads.py` and `work/assembly.py` -> `work/pads.log`, `work/assembly.log`. From actual centres, not `place.AT`; in each entry below the coordinates are **pad 1** in mm in the same through-top frame as section 3. K = KiCad CCW angle after flipping local y for B, J = JLC **upload** angle, degrees. Independently placed cached SVG pad centres by rotating about `c_origin` in the upload's component view, reflecting **x** for bottom, and using (X,46.7-Y) for board 1; repeated at -23.4 in the y conversion for +1000 refs. Checked both BOMs, names, faces and centres. No unmatched numbered lands (including D501); this tests the upload, not what a placement machine will do. Marks below refer to the original package-top drawing before placing; UL/LL etc are page corners after orienting as the board library's zero, not at the uploaded angle. Page/pin sources in 5.1.

|Package: placed pad(s) 1|Face K/J|Drawing check|
|---|---|---|
|U101(9.1375,2.25); U402(12.0625,-1.45)|F 0/0; F 180/180|ONET top 1 left upper, runs down; U402 thus right lower, OK|
|FL101(14.625,2.75), FL102(21.525,2.75), FL201(45.325,2.35); FL301(36.625,-3.4)|F 0/0; last F 180/180|TDK p.2 dot end is input, first three left, last right. 2 split vs one in catalog; m5|
|U102(17.946,1.75), U103(24.846,1.75); U302(40.204,-2.4), U303(33.304,-2.4)|F 270/270; F 90/90|Skyworks figs.2,11: in this zero 1,2,3 run left to right on lower side. TX IN left lower, RX IN right upper, pins 4 opposite, OK|
|U201(30.6,0.75), U202(37.2625,1.75)|F 0/270|Both UL down left edge, RF flows left to right. Correct library quarter turn for both, **not** native upload|
|U203(44.1,1.95), U301(42.95,-3.4)|F 180/180|Infineon p.10 fig.3 mark **lower right** in top view (not bottom drawing's left), i.e. UL here, OK|
|T301(29.7,-3.4)|F 180/180|TDK p.2 top mark by lower-left 1/upper-left 6 end, 1 upper right here; 3/4 left. 0.30 x 0.50 on 0.55 by 1.00 matches|
|U304(23.8375,-1.925)|F 180/180|UF top UL becomes LR, input pins up right, LO below, OK|
|U401(21.45,-2.45); U901(7.35,1.15)|B 0/90; B 0/180|Both DSG UL top-view pin 1, LL through board, OK, different supplier zeros|
|U501(27.3625,2.25); U502(28.5875,3.55)|B 0/0; B 180/180|DCK 3-lead side left then right. 1 lower left then upper right. U502 exact sheet missing|
|U503(22.6625,2.05)|B 180/0|RTE top UL -> upper right through board, OK|
|U504(28.6625,-2.05); U902(14.4625,4.05)|B 0/90; B 0/0|SOT-23-5 three pins on left, 1 at bottom, both OK despite different J|
|U505(41.5125,-1.95)|B 0/180|DRV top UL, here LL, OK|
|D501(31.8,3.6)|B 0/180|KiCad K left, cache no.1 lands left (max miss 0.013); **check physical band**, no maker PDF|
|J1(2.25,3.4), J2(50.4,0), TP501(34,-4.2)|F frame B pad, F, B; 0/-|5.3; jack signal on top, two grounds each side, verify dimension deviations below; TP one pad|
|C304(27.82,-2.58)|F 90/-|0201 shunt option intentionally unstuffed; check paste disposition|

Hand check 1: U901 at (8.3,0.4), mark side up 1 is (-0.95,-0.75) from body, 2 next in +y. Look through board: add (-0.95,+0.75) to get (7.35,1.15) VIN; 2 at (7.35,0.65) VIN, 8 opposite (9.25,1.15) VOUT. Hand check 2: U503 at (21.2,2.8), rotate the mirror 180: (-1.4625,-0.75) -> (+1.4625,-0.75), thus (22.6625,2.05) CHAIN_OFF. Pin 2 below at (22.6625,2.55) LE, 16 at (21.95,1.3375) ARM_N. Both agree with placed copper and netlist.

Every other footprint, **including every 0201**, below. No polarized passives here. Pair axis validated from placed 1->2 and nearest unordered cached lands; worst centre difference 0.079 mm. Pad 1 left/below/right/above centre for K=0/90/180/270. 0201 pitch 0.64 and lands 0.46 x 0.40, 0402 C/R/L pitch 0.96/1.02/0.97, 0603 C pitch 1.55. 37 F +17 B 0201 including DNP. Exact manufacturer package/land sheets unavailable for most passives: cache/body and orientation check **not** maker sign-off. L201 Murata p.1 dimensions 1.0 x 0.6 and FBs BLM15 p.4 1.0 x 0.5 consistent with longitudinal mounting.

|Face K/J, size|Ref(pad 1 x,y)|
|---|---|
|F 0/0 0201|C101(6.48,2.3) C102(6.48,3.05) C103(13.13,2.75) C104(13.13,3.45) C105(27.03,2.75) C106(16.53,2.75) C107(20.13,2.75) C108(23.43,2.75) C122(20.13,1.6) C132(27.03,1.6) C202(35.58,2.75) C203(37.58,-0.3) C210(42.28,2.75) R105(28.63,2.75)|
|F 90/90 0201|C307(22.33,0.77) C321(40.35,-3.78) C331(33.45,-3.78)|
|F 180/180 0201|C201(29.62,1.3) C204(39.67,-0.3) C301(43.54,-1.85) C302(42.17,-3.4) C303(31.12,-3.4) C305(25.67,-2.5) C306(25.67,-3.3) C310(38.02,-3.4) C311(34.72,-3.4) C322(38.02,-2.2) C332(31.12,-2.2) C412(7.12,-1.9) C413(7.12,-2.65) R303(27.08,-2.5) R304(27.08,-3.3)|
|F 270/270 0201|C121(17.8,3.13) C131(24.7,3.13) C211(44.6,3.43) C308(21.6,0.13)|
|B 0/180 0201|C112(12.08,4.3) C113(12.08,2) C206(35.88,0.2) C208(41.78,3.5) C209(41.78,2.6) C422(8.28,-3.6) C423(8.28,-1.6) C504(43.58,-0.9) C505(29.78,4.72) C901(5.48,0.4) C904(14.68,0.8) C905(16.28,0.8) C906(26.48,-4.2)|
|B 180/0 0201|C408(20.52,-2.5) C502(18.67,3.57) C503(18.67,4.3)|
|B 270/270 0201|C501(30.1,2.08)|
|F 0/0 0402|C411(13.42,-2.7) L401(17.915,-1.6) L403(17.915,-4.45) R104(14.59,4.05) R121(15.94,1.65) R131(22.99,1.65)|
|F 90/90 0402|C401(17,-3.52) L404(15.4,-3.515)|
|F 180/180 0402|C402(18.88,-3.5) C403(16.98,-2.55) C410(14.38,-1.7) L201(47.105,0.6) L402(18.885,-2.55) R301(42.06,-2.2) R321(41.61,-1.1) R331(34.71,-1.3) R404(14.41,-3.65)|
|F 270/270 0402|C404(15.4,-1.58)|
|B 0/180 0402|C111(9.42,4.9) C309(22.32,-5) C405(17.32,-3.6) C407(19.22,-3.6) C421(10.42,-4.9) C902(12.12,-1.1) FB901(26.315,-3.2) FB902(10.415,-3.6) L405(15.415,-3.6) R206(35.49,1.1) R208(43.29,3.5) R209(43.29,2.5) R401(24.19,-0.6) R501(24.59,4.1) R504(31.69,4.81) R505(35.49,3.75) R506(33.59,4.81) R507(29.59,-0.62) R508(14.39,-1.75) R509(34.69,2.6) R510(27.59,-0.6) R513(14.39,-0.7)|
|B 90/90 0402|R503(24.4,2.36)|
|B 180/0 0402|C406(18.28,-1.65) L406(18.285,-2.6) L407(25.385,-4.3) R302(20.11,-5) R402(23.21,-0.6) R403(21.31,-0.6) R502(26.06,0.35) R511(6.41,-3.2) R512(30.81,3.75)|
|B 270/270 0402|C409(24.8,-2.88)|
|B 0/180 0603|C205(38.725,-0.4) C207(41.625,4.7) C903(10.575,0.2)|

### 5.3 Contacts and mating

INF-8074i A2 pp.9-10 figs.2-3 read as pictures, B pp.20-22 fig.1/table 1 read as **module**, not host connector. Board rotated 180 degrees in plane from fig.3; y through the top for both sides. F top, B underside. From actual pad bounds, mating group 1/2/3 starts x=0.50/0.90/1.30, ends x=4.00 for all; y centres below. Nominal staging matches even where function differs.

|J1|side, y|INF name|mate|actual net and verdict|
|---|---|---|---|---|
|1|B +3.4|VeeT|1|GND OK|
|2|B +2.6|TX Fault|3|TX_FAULT, open drain but different fault/reset (M13)|
|3|B +1.8|TX Disable|3|TX_DISABLE 4k7 up; high/open inhibits PA only|
|4|B +1.0|MOD-DEF2|3|SDA OK, m1|
|5|B +0.2|MOD-DEF1|3|SCL OK, m1|
|6|B -0.6|MOD-DEF0|3|GND presence, correct late|
|7|B -1.4|Rate Select|3|RATE_SEL, 100k down OK; M2|
|8|B -2.2|LOS|3|LOS from U402, host pull needed|
|9|B -3.0|VeeR|1|RS1, 100k down not a return; deliberate SFP+ compromise|
|10|B -3.8|VeeR|1|GND OK|
|11|F -3.4|VeeR|1|GND OK|
|12|F -2.6|RD-|3|RD_N AC out OK|
|13|F -1.8|RD+|3|RD_P AC out OK|
|14|F -1.0|VeeR|1|GND OK|
|15|F -0.2|VccR|2|VHOST joined permitted|
|16|F +0.6|VccT|2|VHOST joined permitted|
|17|F +1.4|VeeT|1|GND OK|
|18|F +2.2|TD+|3|TD_P AC in OK|
|19|F +3.0|TD-|3|TD_N AC in OK|
|20|F +3.8|VeeT|1|GND OK|

0.60 wide on 0.80 pitch, **opposite** 0.20 offsets of row centres right. Tip 9.2 wide for 7.5, then 11.4 body, total 53.3; nominal 1.0 KiCad, stack sum 1.016, requirement 1.0 +/-0.1 **over contacts**. Bevel both faces 0.3 x 45 degrees by note, nominal 0.2 to longest finger, not a modelled solid. Check finished geometry per m9. Mating order is not power validity: MOD_ABS can assert long before the slow rail or bus is up.

### 5.4 States and transitions

Derived from the connections in 5.1, **not** the five rail snapshots in `gen/circuit.py`. D=TX_DISABLE at U501, A=ARM_N, C=CHAIN_OFF (1 asserts U101 DIS), T=TX_ON **and** PA_EN **and** IF PWDN, R=RX_ON. `RX` = U203 common to RF2, U301 common to RF2, to U302, RX LNAs and mixer enabled. `TX` = U203 common to RF1 (PA), U301 common to RF1 (R301 dump), RX LNAs and mixer disabled. R drives both switches but not synchronously. U102/103 biased whenever 3V0 good, U402 always on with 3V3_LIM. `X` unknown, `-` no powered logic, `*` either, `last` retained if still powered. Logic values are after settling unless arrows or X. "Quiet" below means no commanded drive, **never** a measured isolation guarantee. A quiet TD input, a 1010 pattern, a disabled U101 and a powered-down module are four different cases.

|Event or state|D|A|C|T = PA_EN|R|Switches U203/U301|What can reach J2; consequence|
|---|---|---|---|---|---|---|---|
|Removed or host truly off, no other supplies, discharged|–|–|–|– (R504 down)|–|unpowered, X|No active source; incident RF, charged cable, passive scattering possible. No unpowered RX protection proved|
|Host core off, cage powered by standby|open/0/X|last or 1|last or 1|X if armed|X|per D if valid|Host pin clamps may sink R501, MOD_ABS is ground. A live arm may key the PA into idle data/noise|
|Cage off, other I/O or another card still live|*/X|X|X|X, nominal down|X|unpowered/partial|SDA/SCL, status pulls, D through R501, RATE via R513, AC TD can inject; do not infer POR or isolation|
|Live insertion, ground mates, VccT/R first touch; slow start before 3V0|open then *|X|X|down by R504 only if driver high-Z|X|X|C901 impulse; PA rail and U401 may precede controls. No logic spec in undervoltage. TD later than power does not mean later than soft start|
|Slow ramp through logic threshold, ADS not up, or 3V3 on but local 3V0 absent|*|tracks rail/X|tracks rail/X|X|X|X, then settling|Don't credit pull-ups as logic highs to an unpowered gate, or switch isolation before tPUP. Possible carrier, PA noise or burst. Inhibit externally|
|Rails valid, completed POR, live unknown host/EEPROM reads, unconfigured host with H9 bias|1/open/0|1|1|0|1|RX/RX|No commanded PA even with D=0; **receiver is live**; U101 residual, powered gain/noise, host pickup, other oscillator signals not excluded|
|3.135 at contacts, after POR, or later attempt to run|*|1 or last|1 or last|0 after POR; else NOR if valid|inverse if valid|RX after POR else per R if valid|PA below 3.15 even idle, mixer and ONET margin fail M9/11. Operation/quiet not certified; not necessarily a reset|
|3.465 at contacts, after POR or running|*|1 or last|1 or last|as above|as above|as above|U401 may exceed 3.45 (even in shutdown); RATE stress, possible errors. Not H6|
|3.20..3.45, host in reset **before arm**, TX_DISABLE driven or floating|*|1|1|0|1|RX/RX|Normal default if rails valid. D high margin evaluated in A1. Pull-up rest only, M3|
|A high, source deliberately or accidentally released|*|1|0|0|1|RX/RX|Between any writes: LO or arbitrary filtered TD via U304, off PA, switches or coupling, **disarmed**|
|Armed, source still inhibited|1|0|1|0|1|RX/RX|No deliberate LO; not a receiving guarantee|
|Armed, source still inhibited|0|0|1|1|0|TX/TX|PA bias, residual and amplified noise can reach jack even without valid TD; high current|
|Armed, RX slot; also host reset high with enable bits retained|1|0|0|0|1|RX/RX|5575 via mixer reverse path and off PA, host reset pattern/noise instead if lane changes. H9 does not suppress steady RX LO|
|Armed TX slot; also normal GPIO setup hazard or host reset stuck low after arm|0|0|0|1|0|TX/TX|Pattern, spurs, PA noise. No maximum slot width or temperature trip. ADS can reach this with direction writes alone (M4)|
|Bus held SCL/SDA low or idle during init/run; interrupted transfer|*|last or X|last or X|NOR or X|inverse delayed or X|retain/follow D|Before writes default off; after each accepted write any row above. A partial serial DSA word may later latch on LE. No timeout disarm. CRC lockout M4|
|Valid U503 RST, general-call reset, or genuine brownout reset|*|last/X -> 1|last/X -> 1|last/X -> 0|last/X -> 1|eventually RX/RX|Previous RF until cleared, possible asynchronous tail. DSA/U101 settings not reset by a local ADC reset. Wait, verify BOR, inhibit at cage|
|Short reset of host, short sag, bounce, interrupted removal or fast replug|X/*|last or X|last or X|X|X|X|No external reset pin on U503. Rail may never leave retention; PA can re-key at old attenuation. PA_EN may outrun falling VCC1, EN outrun FB901; M10/11|
|D falls or A falls while other low|0|0|*|0 -> 1|1 -> 0 via D501|RX -> X -> TX|T keys before slowest RX removal. Until both move, PA could see reflective switch, U302 still on. LO, TD or bursts unless independently blanked|
|D rises or A rises during TX|0/1|1/0/1 (either inhibit)|*|1 -> 0|0 for RC then 1|TX -> X -> RX|Antenna **stays on PA** during tail. TX tone if TD hot, then leakage, then live RX; no guaranteed 1 us stop. IF runs before R rises|
|Runt, bounce, simultaneous A/D exchange, D changes again during RC|X|*|*|pulse/X|history/X|any, including mixed|Unequal gate thresholds can briefly satisfy both low. C505 not necessarily charged; arbitrary overlap or shortened holdoff, no minimum pulse rejection|
|Only D changes with A stably high|*|1|*|0|1|RX/RX|Boolean inhibit holds provided valid levels/slew; does not inhibit the source. If only C changes, PA and switches do not follow it|

Complete steady logic is `T = !(D || A)`, `R = !T` after delay, for **both** C states and every DSA code. Any malformed bus configuration is bounded by the physical pin voltages, not by those defaults. When D is high with A low removal of D's drive alone is safe only if R501 wins. Switching requests, I2C loss, RS changes, LOS and over-temperature do **not** themselves clear the latched permission. Actual partial-power outputs and radiation need time-resolved tests, not a stronger assertion in the model.

### 5.5 Levels and limits

Independent **linear** matched budget (`work/radio.py`, `work/waves.py`), dBm except as marked, one useful line or equivalent integrated wanted power, not peak voltage, total pattern power or guaranteed delivery. Rounding 0.1 dB. Assume 900 mVpp differential after limiting, 30 ps 20-80 linear edges, no emphasis, no gain compression, DSA least, 50 ohm terminations except transformed differential ports. Voltage of single-ended sine = sqrt(0.05 x 10^(P/10)) V rms at 50 ohm. Matched gain/loss allowances as in M25/26 and `work/radio.py`, including 0.11 dB extra to PA. Compare `work/levels.log` which adds a -0.3 dB pattern term and a smooth compression law, **not** data at this operating point. Actual overload, unknown drive, mismatched, transitioning, UV and unpowered states are not silently set to zero below. Pin DC limits in 5.1 apply concurrently.

|Common and transmit path|Local TX, 5787.5, in -> out|Local RX, 5575, in -> out|Comparison; off state or other transmitter|
|---|---|---|---|
|TD +/- C101/102, U101 DIN -> DOUT|assume 0.8 Vpp diff -> 0.90 diff; PAT_P -19.8|same -> -21.9|H7 no bound; 20..2000 mVpp functional under test, 0.5..4 V each, +/-2.5 diff, 25 mA absolute, M14. DIS residual 5 mVrms entry, no spectral guarantee|
|C104, R104 dummy|same available line as PAT_P -> dissipated part|same as PAT_P|Entire 450 mVpp square into 50 ~0 dBm, <+18 rating. Reactive at fundamental m13|
|C103, FL101.1 -> .3, C106/C121| -19.8 -> -20.1 -> -21.5 -> -21.6|-21.9 -> -22.2 -> -23.6 -> -23.7|2236 p.3 1 W (+30), incl much bigger incident base tone near -1; no compression spec|
|U102.3 -> .4| -21.6 -> -8.6|-23.7 -> -10.7|SKY tables 2,4 IP1 -5 min/-4 typ, **+1 absolute on / +10 disabled**, ample nominal. Still powered when disarmed|
|C107, FL102.1 -> .3, C108/C131|-8.6 -> -8.7 -> -10.1 -> -10.2|-10.7 -> -10.9 -> -12.3 -> -12.4|+30 as above|
|U103.3 -> .4|-10.2 -> +2.8|-12.4 -> +0.6|same -5/+1/+10, nearest LNA to compression; M26. No separate output rating found|
|C105, division at R105; C307/8 -> U304.15/14|+2.8 -> **+0.7**, mixer disabled|+0.6 -> **-1.5**, enabled|+10 absolute LO to 6 GHz even though no conversion needed in TX. -6..+6 only to 5 GHz; LO termination intended even disabled, pp.18-19. Off supply not qualified|
|R105 -> U201.5 -> .14|+2.8 -> -7.0 -> -9.6|+0.6 -> -9.1 -> -11.7|R105 dissipates ~-5.2/-7.3 vs +17 catalog. PE43711 pp.2-5: +23 CW, +31 peak abs, +31 typ IP0.1. Subtract set attenuation from second number at DSA output, not from LO|
|C202, U202.3 -> .13|-9.6 -> -9.7 -> +20.8|-11.7 -> **-11.8** -> unknown off feedthrough|+5 abs input matched CW 25 C. OP1 +30 min/+32 typ at **5 V**, not 3.3; +22 is EVM. No off-RF, reflected or reverse-power rating found|
|C210, U203.3 -> .5|+20.8 -> +20.5 -> +20.0|off throw -> LO leak unknown; wanted path below|BGS tables 1,3,6: IP0.1 >=30 at 25 C, **+26** operating CW, +30 absolute 1:1. RF1 to common isolation 28 typ/21 min dB at 0 input dBm, not a mute|
|FL201.1 -> .3, L201/J2|+19.6 -> +19.0 -> **+18.7**|wanted below, outbound residual unknown|2263 p.3 +31 CW; ideal +19 implies ~40 mA rms line, 2.82 V peak, reflected voltage can double. L201 0.5 A **DC**, jack drawing gives no applicable absolute or P1. M5/M20|

Compare project soft model TX +1.8 after U103, -10.6 at U202, +19.4 out, +19.1 into switch, **+17.2 at J2** and **-2.2 LO**, not limits. Method issue: `run()` uses a harmonic mean of powers with knee OP1+1.5; at linear prediction OP1 it has already subtracted **2.32 dB**, not 1. IP1 + small-signal gain also isn't compressed OP1. Both models need real AM/AM, AM/PM and total spur loading. At maximum programmed attenuation an ideal 31.75 would give about -41.5/-43.6 at PA input; it is **not** extra isolation on an RX slot after sending at low loss.

Peer cases below use the same +4 dB total antenna gain, line of sight, other module at +17.2 or top of requested range **+20**. 1 m FSPL 47.7 dB, not protection against higher gain, floor reflections or direct cable. Numbers in the last column are the *contribution* of our TX to our off RX circuit, using the illustrative minimum-isolation path (A4), not upper bounds. The active RX columns are also the peer incident levels if a disarmed but powered module has RX_ON high; with no LO no useful IF is implied.

|Receive path, in -> out|1 km -86.5|1 m -26.5|1 m -23.7|Our TX / limiting comparison|
|---|---|---|---|---|
|J2, L201, FL201.3 -> .1|-86.5 -> -86.8 -> -87.4|-26.5 -> -26.8 -> -27.4|-23.7 -> -24.0 -> -24.6|reverse of TX above; +31 CW|
|U203.5 -> .1|-87.8 -> -88.3|-27.9 -> -28.4|-25.1 -> -25.6|from .3 +20.5 -> -4.5 RF1 to RF2, before other paths; +26/+30|
|U301.5 -> .1|-88.7 -> -89.2|-28.7 -> -29.2|-25.9 -> -26.4|-4.8 -> -25.8, selected .3 -> R301 -5.3 vs +18 nominal resistor; +26/+30 switch|
|C302, U302.3 -> .4|-89.4 -> -76.4|-29.4 -> -16.4|-26.6 -> -13.6|-26.1 -> -41.1 assuming -15 dB disabled; IP1 -5, abs +1 on/+10 off|
|C310, FL301.1 -> .3, C311|-76.6 -> -78.0 -> -78.1|-16.6 -> -18.0 -> -18.1|-13.8 -> -15.2 -> -15.3|-41.2 -> -42.6 -> -42.7 vs +30|
|U303.3 -> .4|-78.1 -> -65.1|-18.1 -> -5.1|-15.3 -> -2.3|-42.7 -> -57.7; same SKY limits. Disabled gain -25 typ/-15 max only p.3 conditions|
|C303, T301.1 -> .3/.4|-65.4 -> -66.6|-5.4 -> -6.6|-2.6 -> -3.8|-58.0 -> -59.2, 1.2 max loss. **No** power/P1 found p.3|
|links/blocks, U304.2/3 -> .10/11|-66.8 -> -66.3|-6.8 -> -6.3|-4.0 -> -3.5|-59.4 in via that path, direct board pickup and active LO also; **unknown** off conversion. +15 RF absolute; 8.9 IP1 at 3.3 p.3 is **190 MHz upmix**, none here|
|L401..406 lattice/filter -> U401.2|-66.3 -> -68.1|-6.3 -> -8.1|-3.5 -> -5.3|passive after disabled mixer, no RF output bound. DC on L401/403 dominates in RX; IF_1 voltage -0.45 dB re matched voltage at input power. No P1 on passives|
|U401.2 -> .7, L407|-68.1 -> -48.1|-8.1 -> +11.9|-5.3 -> +14.7|PWDN high; unknown transients. +10 input abs; **+16.5 OP1 at 2 GHz only**, TRF37D73 pp.4-5|
|C409, R401..4, C410/411 -> U402|-48.1 -> -51.1|+11.9 -> +8.9|+14.7 -> +11.7|Equivalent 50 ohm dBm, see m16. At +16.5 in, total pad heat ~22 mW vs 62.5 mW per resistor, ideal matched|
|U402.2/3 -> .10/11, C412/413 to RD|1.77 mVpp -> not assured|1.77 Vpp -> limiting expected|2.44 Vpp -> overload possible|Always live, noise or pickup even in TX. Same absolute and functional DIN as U101. If limiting, **250..1100 mVpp** differential across listed settings at test conditions, not a guaranteed 212.5 MHz square at J1|

**Other sender with local parts off:** (i) During our TX, -23.7 at our jack gives about -25.1 at U203.5, -25.6 into PA arm, ~-25.9 incident *backwards* at U202.13. Separate path U203.5 -> .1 -> U301.5 -> .1 -> U302.3 ~-25.1-21-0.34-21-0.25 = -67.7, then -82.7 out, -84.3/-99.3 at second disabled LNA, ~-101 at mixer. Usually dwarfed by self. (ii) With switches still through to RX but both LNAs disabled, retain the first four RX input levels: -26.6 -> -41.6, -41.8 -> -43.2 through FL301, -43.3 -> -58.3 U303, -58.6 -> -59.8 T301, -60.0 U304, IF unknown. With **on** LNAs and mixer off use -4.0 RF or **+2.0** at gain 16; when on, that higher gain case yields +2.5 mixer out, +0.7 at U401 (below +10), **+20.7 linear** there, not sustainable, and invalidates pad/limiter extrapolation. (iii) During RX a peer also feeds the off PA via U203.5 -> .3, ~-46 at least-isolation estimate. (iv) Fully unpowered: passive feed to first switch ~-25.1; even zero loss from peer to U302 would give -23.7, well below +10 **disabled**, but disabled with valid supplies is not unpowered. No valid unpowered switch, through-IC, rectified DC, limiter, mixer or PA reverse ratings found. No promise for active antennas, ESD, antenna gain outside these assumptions, or close/cabled pair. Transition and open-load countercases A3/A4/B6.

## 6. Checks that came out right

`work/pads.py` -> `work/pads.log`: 136 placements, 458 schematic pin identities including intentional opens, no missing, no board/netlist mismatch after normalizing named no-connects. This checks the actual saved artifacts, not whether a generator gave a pad the correct function.

KiCad 10.0.7 exported seven A3 sheets; reviewed overview and used the Eeschema netlist for connectivity. `tools/drc.py -v` on saved board -> `work/original-drc.log`: 0 violations, 0 opens, 0 schematic parity differences, actually reading all three lists.

`gen/draw.py` -> `work/draw.log`: 136 parts, 458 pins matching, ERC 0/0, 2448 words, zero flagged overlaps. `gen/board.py` -> `work/board.log`: 73 F and 63 B including non-placement items, 0 reported faults. `mfg/make_release.py` -> `work/release.log`: board and panel checks passed, 47 assembly codes, 264 placements/panel, generated files offline. `tools/identity.py QA01 261224` followed by `--check build/identity_QA01.bin` returns ok.

Baseline `gen/circuit.py` -> `work/circuit.log`, 96 nets, 48 lines, zero findings. Its 708 mA VHOST tree sums incompatible states; not a transient measurement. `sim/chain_budget.py` -> `work/levels.log` reproduces +17.2, -2.2, 4.6/7.6 and 545/288; `sim/pattern_mask.py` -> `work/mask.log` reproduces -20.9 under M6's smoothing; `sim/field/chain.py` -> `work/field.log` reproduces -21.2 dB worst listed direct loop under its model. Jack with its 10 nH model is -23.4 dB reflection and **0.30**, not 0.25 dB loss (G2).

`work/metal.log`: regenerated board is **not byte-identical**, but the unordered multisets of all 1,499 exported copper shapes, 479 drilled locations, 519 pad records, 811 tracks and 470 ordinary vias and the placed-part dictionary agree with the saved board. `work/assembly.log`: complete actual machine population on both copies, including both PAs, consistent with the snapshot; D501 **as delivered** has the right numbered-end orientation. `work/contact.log`: 13 nominal stationary metal regions, zero flagged foreign nets using the STEP-derived boxes. No confirmed swapped RF throws, polarity reversal, missing power pin or missing EP net among the parts with applicable drawings. See especially the NC allowances and U304.16 in 5.1, and the limits below.

## 7. Limits of this review and how to close them

**No power, bench, orders, external services or live stock queries.** This is a review of fac848a and the supplied snapshots, not certification. "Verified" means I reproduced the stated connection, discrepancy, counterexample or calculation **under its stated assumptions**, not that a board has failed in that way. In particular I found major gaps in the promised envelope, not proof of an unconditionally dead board. A production distribution cannot be inferred from adding isolated maxima. For each of the eight claims in the brief my remaining release tests are:

|Claim|Not established; evidence to obtain|
|---|---|
|1 Identification, power and silence|Look up current SFF-8472/8419/8432 and relevant SFP+ electrical and actual socket specs; reconcile power-up class, grant, rate selects, EEPROM and read timing. Only INF-8074i and the project assumptions were available for the SFP contract. Get **exact** C35740 and C8523 maker sheets and package marks, ADS retention/reset and ONET reset data. Check bootstrap in an isolated cage simulator with programmable rails and GPIO, I2C analyzer, current probe, fast differential probes and screened, terminated RF monitor. Set a finite off-power limit, frequency range, detector bandwidth and observation window before calling anything silent|
|2 Output and stop|No TD samples or PA transient data at this bias. Obtain the actual host pattern and waveform, check worst codes and cold starts with vector signal analyzer, coupled power heads and triggered zero-span detection on both control edges, including loss of clocks and power. Test +14..+20 at the jack, absolute residue vs 1 us **after inhibit**, occupied bandwidth, clock lines, leakage and harmonics. This isn't a legal mask evaluation|
|3 Receive|Get LTC conversion/LO data at 3.3 V, 5575/5787.5, TRF and ONET performance at IF. Measure gain, differential levels and phase before limiting, Y-factor with calibrated noise source and separate wanted/image responses **at J2**, then correlation SNR, slips, spurious locks and overload recovery down to and past the link threshold. A digital LOS test cannot measure NF|
|4 Stability|I re-used stored EM matrices, did not rerun the field solver or establish its mesh errors. Need measured biased wideband S parameters, packages, terminations, decoupling, coupled supplies and a converged multiport solve with actual shell openings and host. Include both switch states, transitions, open lid and cable phases. VNA, current spectrum, near-field and terminated no-drive scans plus controlled load-pull; a good matched small-signal loop alone is insufficient|
|5 Survival|No transient or reflected-power measurements or vendor assurance in shutdown. Get reverse/disabled/VSWR limits first. Protect the fixture, ramp stress from below, characterize thermal/PA cutout first, then qualified load and ESD testing, remeasure gain/leakage. No direct TX-to-RX cable, blind hot-plug or full-power open test on an unprotected prototype|
|6 Timing|No gateware build, PLL transfer data, noise correlation, measured AM/PM or temperature/strain coefficients. Need constrained host place/route and measured word/bit alignment, jitter and code epoch across resets. Run B5/G1 with lower-noise independent time comparison, then controlled motion and multipath. Define rms bandwidth, flight interval, allowable calibration, valid data fraction and behavior on a slip before comparing to 5/20 ps|
|7 Fit and heat|`work/shell.log`: the specified FreeCAD executable was absent. Gmsh/Open CASCADE on **supplied** STEP, analytic sections and sampled motion are not a rerun of `mech/shell.py`, true swept tolerance solids or actual contact mechanics. Rerun with FreeCAD, compare regenerated parts, model socket, cage, bezel, solder and hardware, and perform D1-D3 gauge, load, vibration and hot tests. No assurance of machining access, release in a dense rack, force or fatigue|
|8 Build|Offline caches do not establish present MPN, inventory, binning, assembly loss allowance, board process, drill treatment or price. Get actual passive sheets, bias/temperature/age curves, current ratings, broadband models and approved substitutions, including reflow history. Get fab, assembly and mill written DFM and stack approvals, inspect dated CAM and rotation preview, section coupons, SPI/AOI and X-ray first articles. No vendor accepted this order here|

The physical test suggestions are gates for the owner, **not** actions performed. Release would require a new saved design and rerunning all dependent checks. Restricting use to a named host and a conducted engineering fixture changes the requirements; it does not make the universal claims true.

## 8. Publishing concerns

Publish the report, run record, small review scripts, sanitized evidence and review diffs only. **Do not archive this directory recursively**: `project/` is a private clone with local Git metadata, generated files, supplier caches and a link to a read-only data-sheet collection. `work/big/` is ignored scratch, including machine-specific temporary state. Neither is part of the public evidence. Retain project licence and copyright notices (`LICENSE`: CERN-OHL-P-2.0 hardware, MIT software); check redistribution terms separately for third-party footprints, 3D models, vendor S parameters and supplier data. Cite source and revision, not copied pages or drawings. `QA01` is synthetic, not an assigned production identity.

Before publishing the design itself, review personal attributions and private conversation references in the host handoff, quoted preview comments in `mfg/jlc_rotation.py` and operator-specific text in generated order notes; don't release conversation logs or workstation paths. `gen/footprints.py:19-20,40-47` also depends on other local board libraries, not just a fresh checkout. Check provenance and preserve the notices on these and the KiCad library copies. Label the board **unbuilt, experimental, not a generic SFP**. Distinguish model output, component test conditions and measurements; don't advertise verified silence, RF compliance, field range, timing performance, interchangeability or permission to radiate. Spectrum authorization is outside this review.

## 9. Reproduction, in order

All work in `D=~/pcbs/wireless-white-rabbit/design_reviews/2026-12-24_GPT-6.3-Astra`; `M=~/pcbs/wireless-white-rabbit`. Local `git clone -q --no-hardlinks "$M" "$D/project"` at fac848a; in the clone `mkdir -p build`, `ln -s "$M/datasheets" datasheets`, copied `tools/jlc_cache.json` and `mfg/jlc_footprint_cache.json` from the respective original directories. No writes to the source tree. Set `TMPDIR=$D/work/big/tmp`, `OMP_NUM_THREADS=4`; `EM=~/.local/micromamba/envs/em/bin/python`.

Replay in a **fresh** review copy at that commit with the same offline caches. From the review directory, Bash `source work/env` in each shell. `job` in that file records PIDs in `work/pids.txt`, uses niceness 19 and CPUs 0-3; the short PIDs are local to the sandbox invocation. KiCad here uses its `sharun` launcher. The following is dependency order; independent jobs and inspections were interleaved. Capture stdout in the corresponding `work/*.log` files if desired.

```bash
mkdir -p work/big/tmp patches
source work/env
cd "$D/project"
git log -1 --format='%h %ci %s'
cp hardware/RabbitEars.kicad_pcb "$W/big/saved.kicad_pcb"
job "$KICAD_APPRUN" kicad-cli version
job "$KICAD_APPRUN" kicad-cli sch export pdf -o "$W/big/schematic.pdf" hardware/RabbitEars.kicad_sch
job "$KICAD_APPRUN" python3.11 "$W/pads.py" "$W/big/saved.kicad_pcb"
job python3 tools/drc.py -v
job python3 gen/circuit.py
job python3 gen/draw.py
job python3 gen/board.py
job "$KICAD_APPRUN" python3.11 "$W/pads.py" hardware/RabbitEars.kicad_pcb rebuilt.json
job python3 gen/panel.py
job python3 mfg/make_release.py
python3 tools/identity.py QA01 261224
python3 tools/identity.py --check build/identity_QA01.bin
job python3 sim/chain_budget.py
job "$EM" sim/pattern_mask.py
job "$EM" sim/networks.py
job "$EM" sim/heat.py
job "$EM" sim/supply_drop.py
job "$EM" sim/field/chain.py
job "$EM" sim/field/model.py export
job "$KICAD_APPRUN" python3.11 sim/field/export.py "$W/big/saved.kicad_pcb" "$W/big/original.json"
job "$KICAD_APPRUN" python3.11 sim/field/export.py hardware/RabbitEars.kicad_pcb "$W/big/generated.json"
cd "$D"
job python3 work/assembly.py
job "$EM" work/metal.py
job "$EM" work/pairs.py
job "$EM" work/rails.py .06
job "$EM" work/rails.py .045
job "$EM" work/waves.py
job "$EM" work/radio.py
job "$EM" work/radio.py ~/pcbs/CostasLink-FMC/datasheets/rf/sparams/passives/murata_lqw15an-00-s-v45 | tail -10
job "$EM" work/fit.py
(cd project && job "$EM" tools/check_shell.py)
for case in model order shell pcb omit; do job python3 work/blind.py "$case"; done
```

`work/fit.py` substitutes for the unavailable `~/.local/bin/freecadcmd mech/shell.py` and supplies the contact JSON. Export the saved board **before** regenerating, or keep the copy as above. `export.log` was a failed board load; the direct export with an explicit board path succeeded (`export-saved.log`). Check `metal.log` for multiset equality rather than diffing UUIDs. `work/blind.py` deliberately changes isolated copies/inputs; see G3 for each result. No faulted PCB or order is an input to the design conclusions.

For source checks use `pdftotext -layout -f N -l N file.pdf -` for tables and `pdftoppm -f N -l N -singlefile -scale-to 1600 -png file.pdf "$TMPDIR/page"` for drawings, inspect at high zoom and discard. See 5.1-3 for makers and pages; INF and LTC are in `datasheets/dl_inf8074/` and `datasheets/dl_ltc5510/`, the host documents and pinouts in `~/pcbs/ECP5-white-rabbit/datasheets/`. Check the two mechanical PDFs against STEP and compare the release Gerbers, Excellon tools, notes, BOM and **upload** CPL, not just the generator's stdout.

### Review patches, after baseline only

These are **generator/check changes tested in the private clone**, not an ECO for the radio or permission to order. `patches/` contains `git diff` of the edited source inputs against fac848a. Rebuild outputs instead of committing UUID churn, external library copies or generated order files. The conclusions in sections 1-8 concern **unpatched** fac848a. I did not guess replacements for missing specifications, reroute an unqualified RF switch, or change machining dimensions without mating parts. Those recommendations need a design choice, a fresh layout and measurements.

|Patch|Demonstrated result|
|---|---|
|`m7-drc.patch`|`work/fixed-pcb.log`: isolated ANT_1 open now returns 1; clean copy 0. Legal-width wrong-impedance trace still not detected|
|`G3-shell-nc.patch`|`work/fixed-shell.log`: baseline 0; both moving-rail and TEMP-contact cases 1. Doesn't generate the trajectory|
|`m17-interlock.patch`|`work/fixed-circuit.log`, `work/fixed-model.log`: same clean baseline; both reversed pulls, missing C505, wrong R321, swapped throws, lifted EP, wrong collector feed, PA and TD swaps now trip. Limited independent physical invariants, **not** an analog simulation or safe arm implementation. Run without Python `-O`|
|`M6-mask.patch`|`work/fixed-mask.log` unsmoothed fixed-bin -20.7 at 5569, matching `waves.py`; still proxy filters and truncated code|
|`M12-release.patch`|Includes m6/8/18/20. `work/fixed-omit.log`: full order stops with both missing PAs named. `fixed-order.log`: D501 180 error now 1.41 vs 0.03 allowed, L405 checked. The last two lines in that log test **only the old two predicates**, not the new set check. `fixed-release.log`: explicit 18-hole fill note, stripe check and 264 placements. Factory agreement still required|
|`m12-dnp-paste.patch`|Dedicated KiCad library variant for unstuffed 0201 caps, not a panel edit. `work/fixed-board.log`, `fixed-draw.log`: 23 footprints, 0 faults, 0 ERC, netlist agrees. `fixed-geometry.log`: unchanged unordered copper/drills/pads, BOM **upload** and CPL byte-identical; F.Paste 578 -> 574 flashes, only C304/C1304 removed, comparing aperture definition and XY, not renumbered D codes|

To repeat, save the baseline F_Paste, upload CPL and upload BOM, then from `D` with the same environment:

```bash
git -C project apply --check "$D"/patches/*.patch
git -C project apply "$D"/patches/*.patch
cd project
job python3 gen/circuit.py
job python3 gen/board.py
job python3 gen/draw.py
job python3 mfg/make_release.py
job "$EM" sim/pattern_mask.py
job "$KICAD_APPRUN" python3.11 sim/field/export.py hardware/RabbitEars.kicad_pcb "$W/big/patched.json"
cd "$D"
for case in model order shell pcb; do job python3 work/blind.py "$case"; done
job python3 work/blind.py omit   # expected failure: missing U1202 and U202
```

All tests offline. Regenerate the library before the sheets on the patched run. For the flash comparison, key each D03 coordinate by its active `%ADD` definition without the aperture number, take multiset differences; for copper use the same unordered comparison as `work/metal.py` with `patched.json` against `original.json`. No other revision or submitted order was changed.
