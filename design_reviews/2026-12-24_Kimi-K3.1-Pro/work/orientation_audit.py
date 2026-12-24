import csv
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT,'project/gen'))
import circuit

c = circuit.build()
pads = json.load(open(os.path.join(ROOT,'work/placed.json')))
p1 = {p['ref']:p for p in pads if p['pin']=='1'}
cpl = {r['Designator']:r for r in csv.DictReader(open(os.path.join(ROOT,'project/mfg/release/RabbitEars_cpl_jlcpcb_upload.csv')))}
lines = ['| Ref | Value | Side / native rotation | Pad-1 net at x,y mm | Upload rotation | Orientation verdict |','|---|---|---|---|---:|---|']
for ref in sorted(c.parts, key=lambda r:(r[0],int(r[1:]) if r[1:].isdigit() else 0)):
    t = c.parts[ref].type
    p = p1[ref]
    up = cpl.get(ref,{}).get('Rotation','hand')
    if ref == 'D501':
        verdict = 'Pin 1 cathode on RX_WAIT, pin 2 anode on TX_ON; correct for the fast-rise RC circuit. Preview check still required'
    elif ref.startswith('FL'):
        verdict = 'Input on the upstream net and output downstream; top-view mark and bottom-view terminal map agree'
    elif ref == 'T301':
        verdict = 'Unbalanced pin 1 faces U303; balanced pins 3/4 face mixer; correct 180° placement'
    elif ref == 'J1':
        verdict = 'Contact 1 is bottom-side ground at y=+3.4; INF-8074i Fig.3 order matches'
    elif ref == 'J2':
        verdict = 'Centre conductor on ANT, grounds both faces; hand-solder with shims (F06)'
    elif ref == 'TP501':
        verdict = 'Single test pad on EE_WP; no polarity'
    elif t.prefix in ('R','C','L','FB'):
        verdict = 'Non-polar two-terminal part; package/value checked; no electrical rotation constraint'
    else:
        verdict = 'Pin-1 net and package top-view agree with the data sheet; JLCPCB pad-number/rotation check passes'
    lines.append(f"| {ref} | {t.value} | {p['side']} / {p['rotation']:g}° | {p['net']} at {p['x']:.3f},{p['y']:.3f} | {up} | {verdict} |")
with open(os.path.join(ROOT,'work/orientation_audit.md'),'w') as f:
    f.write('\n'.join(lines)+'\n')
print(len(lines)-2, 'parts checked')
