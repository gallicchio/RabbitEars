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
