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
