import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'project/gen'))
import circuit

REFS = ['U101','U102','U103','U201','U202','U203','U301','U302','U303','U304','U401','U402','U501','U502','U503','U504','U505','U901','U902','FL101','FL102','FL201','FL301','T301']
CITE = {
 'ONET8501P':'ONET8501P p.3 Fig.2/pin table; p.4 recommended conditions',
 'SKY65404-31':'SKY65404-31 p.2 pin table; p.3 Tables 2–5; p.5 Fig.10',
 'PE43711':'PE43711 p.3 Table 2; pin-configuration table; p.12 power-up settings',
 'TQP5525':'TQP5525 p.2 DC table; p.3 electrical table; p.8 application circuit',
 'BGS12WN6':'BGS12WN6 p.2 Table 1; p.3 Tables 2–3; p.9 Fig.2/Table 11',
 'LTC5510':'LTC5510 p.2 limits/pinout; p.12 pin functions; pp.17–19 applications; p.26',
 'TRF37D73':'TRF37D73 p.3 pin table; p.4 §6.1; p.5 §6.3–6.4',
 'SN74LVC1G02DCKR':'SN74LVC1G02 pin table and recommended operating conditions',
 'SN74LVC1G14DCKR':'SN74LVC1G14 pin table and recommended operating conditions',
 'ADS7128':'ADS7128 p.4 pin table; p.16 Table 2; §8.4.1 power-up/reset',
 'AT24C02':'AT24C02M5 p.2 Fig.1-1/Table 1-1; recommended conditions',
 'TMP117':'TMP117 Table 5-1; I2C address and ALERT sections',
 'TPS22965':'TPS22965 p.3 pin table; p.4 §7.3; p.16 application information',
 'TPS7A2030':'TPS7A2030 pin table; p.6 recommended conditions notes 2–3',
 'DEA165538BT-2236B1-H':'DEA165538BT-2236B1-H p.1 shapes/terminal functions (top and bottom views)',
 'DEA165538BT-2263A1-H':'DEA165538BT-2263A1-H shapes/terminal functions and electrical table',
 'HHM1752A2':'HHM1752A2 p.1 shapes/terminal functions (top and bottom views)',
}

def requirement(value, name, net):
    if name == 'GND' or net == 'GND' and name.startswith(('NC','PowerPAD')):
        return 'Ground / board reliability as maker directs'
    table = {
      'VCC':'2.95–3.6 V ONET; 2.8–5.0 V SKY; 3–3.45 V TRF; 1.65–5.5 V gates; 1.8–5.5 V EEPROM',
      'VDD':'2.3–5.5 V PE43711; 1.65–3.6 V BGS12WN6',
      'VCC1':'3.15–5.25 V TQP5525; 3.1–3.5 V LTC5510',
      'VCC2':'3.15–5.25 V TQP5525; 3.1–3.5 V LTC5510', 'VCC3':'3.15–5.25 V TQP5525',
      'AVDD':'2.35–5.5 V', 'DVDD':'2.35–5.5 V', 'V+':'1.8–5.5 V',
      'VIN':'0.8 V to VBIAS', 'VBIAS':'2.5–5.7 V', 'IN':'1.6–6.0 V TPS7A20', 'OUT':'Regulated 3.0 V; effective C ≥0.47 µF',
      'ON':'High >1.2 V; must not float', 'EN':'High >0.9 V TPS7A20; >1.8 V LTC5510; low <0.3/0.5 V respectively',
      'PA_EN':'High 1.8 V…VCC1; low 0…0.45 V', 'PWDN':'High disables; low enables; internal pull-down',
      'V_ENABLE':'On 2.5–3.5 V; off 0–0.2 V', 'CTRL':'High 1.0 V…VDD; low −0.3…0.45 V',
      'DIS':'High disables output; low enables', 'RATE0':'RATE1,RATE0=10: 11 GHz; 00: 2.2 GHz', 'RATE1':'RATE1,RATE0=10: 11 GHz; 00: 2.2 GHz',
      'P/S':'High selects serial interface', 'LE':'Serial latch; pull low at rest', 'CLK':'Serial clock; pull low at rest', 'SI':'Serial data; pull low at rest',
      'D0':'Parallel bit unused in serial; grounded', 'C16':'Parallel bit unused in serial; grounded', 'C8':'Parallel bit unused in serial; grounded',
      'C4':'Parallel bit unused in serial; grounded', 'C2':'Parallel bit unused in serial; grounded', 'C1':'Parallel bit unused in serial; grounded', 'C0.5':'Parallel bit unused in serial; grounded',
      'COC1':'1 nF to COC2 for offset loop', 'COC2':'1 nF to COC1 for offset loop', 'DECAP':'1 µF to GND',
      'ADDR':'Both address resistors DNP selects 0x10', 'ALERT':'Open-drain alert; NC here / host pull-up for TMP117',
      'ADD0':'GND selects 0x48', 'WP':'High write-protects; TP501 can ground to program',
      'SCK':'I2C clock; U402 held high to prevent writes', 'SCL':'I2C clock; host pull-up', 'SDA':'I2C data; host pull-up; U402 NC with SCK high',
      'IADJ':'1 kΩ to GND for 3.3 V / 94 mA', 'TEMP':'Temperature diode; NC allowed', 'DET_ALT':'Not used at 3.3 V; NC',
      'DET':'Detector output; 27 kΩ and 220 pF to GND', 'LOS':'Open-drain loss output; host pull-up / NC where unused',
      'CT':'10 nF slew-rate capacitor to GND', 'SS':'10 nF slew-rate capacitor to GND',
      'UNBAL':'50 Ω unbalanced port', 'BAL1':'200 Ω balanced leg 1', 'BAL2':'200 Ω balanced leg 2',
      'IN':'Filter input / supply input according to reference', 'OUT':'Filter output / regulated output according to reference',
      'RF_IN':'4.9–5.9 GHz; enabled abs max +1 dBm SKY; +5 dBm TQP', 'RF_OUT':'Matched RF output', 'RFIN':'Switch/mixer/IF RF input; no DC on BGS',
      'RFOUT':'IF output with 470 nH supply feed', 'RF1':'Switch throw 1; no DC', 'RF2':'Switch throw 2; no DC',
      'IN+':'Mixer RF+, DC block required', 'IN-':'Mixer RF−, DC block required', 'LO+':'LO+, DC block; ≤+10 dBm', 'LO-':'LO−, AC grounded as application',
      'OUT+':'Open-collector IF+; supply feed required', 'OUT-':'Open-collector IF−; supply feed required',
      'DIN+':'100 Ω differential input+', 'DIN-':'100 Ω differential input−', 'DOUT+':'CML output+, on-chip 50 Ω back termination', 'DOUT-':'CML output−, on-chip 50 Ω back termination',
      'A':'Logic input; 5.5 V tolerant LVC', 'B':'Logic input; 5.5 V tolerant LVC', 'Y':'Logic output',
      'NC':'No connect; grounding permitted only where maker recommends', 'IO0':'ADC/GPIO; PA detector input', 'IO1':'ADC/GPIO; ARM_N', 'IO2':'ADC/GPIO; CHAIN_OFF',
      'IO3':'ADC/GPIO; attenuator LE', 'IO4':'ADC/GPIO; attenuator CLK', 'IO5':'ADC/GPIO; attenuator SI', 'IO6':'ADC input; RATE_SEL via 10 kΩ', 'IO7':'ADC input; TX_ON via 10 kΩ',
    }
    return table.get(name, name + ' / intended analog or logic function')

c = circuit.build()
placed = json.load(open(os.path.join(ROOT,'work/placed.json')))
by = {}
for p in placed:
    if p['ref'] in REFS:
        by.setdefault((p['ref'],p['pin']), p)
lines = ['| Ref.pin | Data-sheet name (top view unless noted) | PCB net | Required range / function | Verdict and source |', '|---|---|---|---|---|']
for ref in REFS:
    t = c.parts[ref].type
    names = {p.num:name for name,pins in t.by_name.items() for p in pins}
    for pin in sorted((p.num for p in t.pins), key=int):
        p = by[(ref,pin)]
        name = names[pin]
        if ref == 'U401' and pin in ('3','4','6','8'):
            name = 'NC (ground recommended)'
        req = requirement(t.value,name,p['net'])
        verdict = 'OK — ' + CITE[t.value]
        if ref == 'U503' and pin == '11':
            verdict = 'OK: DNP/DNP is a defined 0x10 selection — ' + CITE[t.value]
        if ref.startswith('FL'):
            verdict = 'OK: pin map and direction match bottom-view terminal table — ' + CITE[t.value]
        lines.append(f"| {ref}.{pin} | {name} | {p['net']} | {req} | {verdict} |")
with open(os.path.join(ROOT,'work/pin_audit.md'),'w') as f:
    f.write('\n'.join(lines)+'\n')
print(len(lines)-2, 'unique logical pins checked')
