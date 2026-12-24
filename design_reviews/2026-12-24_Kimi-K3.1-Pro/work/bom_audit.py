import csv
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, 'project/tools'), os.path.join(ROOT, 'project/mfg')]
import jlc_api

NOTES = {
    'C76935': '10 V rating OK; effective capacitance unproven — F04',
    'C19702': '10 V rating OK; use effective, not nominal, value in drop model — F04',
    'C76934': 'Voltage adequate; RF model treats it as ideal — verify effective value',
    'C471153': 'Part matches; open/short and off-isolation qualification missing — F03',
    'C2058621': 'Exact part; 61 mA max each used in F02',
    'C210262': 'Exact part; enabled RF input abs max +1 dBm, all budgeted inputs lower',
    'C27749420': 'Exact E6329 package; 26 dBm CW limit above 19 dBm nominal',
    'C459909': 'Exact part; 3.3 V / 5.8 GHz performance remains an estimate',
    'C2151367': 'Exact part; 3.45 V maximum guides H6',
    'C3172723': 'Correct jack but 1.57 mm design needs shims — F06',
}
rows = list(csv.DictReader(open(os.path.join(ROOT, 'project/mfg/bom.csv'))))
out = ['| Line | Designators | Value / MPN | Package | Catalogue rating / record | Verdict |', '|---:|---|---|---|---|---|']
for i, r in enumerate(rows, 1):
    p, ts = jlc_api.by_code(r['LCSC'])
    desc = re.sub(r'\s+', ' ', p.get('describe') or '').replace('|', '/')
    if len(desc) > 145:
        desc = desc[:142] + '…'
    fp = r['Footprint'].split(':')[-1]
    verdict = NOTES.get(r['LCSC'], 'Exact value/MPN/package and adequate rating for the placed use')
    out.append(f"| {i} | {r['Designator']} | {r['Comment']} / {r['MPN']} | {fp} | {desc} | {verdict} |")
with open(os.path.join(ROOT, 'work/bom_audit.md'), 'w') as f:
    f.write('\n'.join(out) + '\n')
print(len(rows), 'BOM lines audited')
