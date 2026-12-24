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
