import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
report = os.path.join(ROOT, 'REPORT.md')
s = open(report).read()

def read(name):
    return open(os.path.join(ROOT, 'work', name)).read().strip()

def replace(old, new):
    global s
    assert s.count(old) == 1, old
    s = s.replace(old, new)

replace('In progress. Net names are taken from the regenerated netlist; requirements are independently checked against the supplied data sheets.',
        'All 217 logical pins (including exposed pads and repeated references) are listed. Repeated physical ground/paste lands with the same logical pin are consolidated. Net names and sides come from the placed PCB, cross-checked to `hardware/checks/netlist.net`; requirements and viewpoints come from the supplied data sheets, not from the model checks.\n\n' + read('pin_audit.md'))
replace('In progress.\n\n### 5.3 Twenty SFP contacts',
        read('orientation_audit.md') + '''\n\n**Underside checks by hand.** U503 (bottom, native 180°) has pin 1 `CHAIN_OFF` at (22.663,2.050), pin 16 `ARM_N` at (21.950,1.337), and EP17 ground at (21.200,2.800); the sequence follows the mirrored QFN correctly and its upload rotation is 0°. U401 (bottom, native 0°) has pin 1 `3V3_RX` at (21.450,-2.450), pin 5 `TX_ON` at (23.350,-3.950), pin 7 `IF_6` at (23.350,-2.950), and EP9 ground at (22.400,-3.200); this matches the WSON viewed from below and its upload rotation is 90°. These were traced against the data-sheet pin views, not inferred from the release script.\n\n### 5.3 Twenty SFP contacts''')
replace('In progress.\n\n### 5.4 Autonomous power and control states',
        'INF-8074i Figure 2 dimensions were compared to the placed pads: contacts 1–10 are on B.Cu and 11–20 on F.Cu; pitch is 0.8 mm and pad width 0.6 mm. Ground starts at 0.50 mm, power at 0.90 mm, and other signals at 1.30 mm, giving ground→power→signal mating. The tongue is 9.2 mm wide, board thickness is 1.016 mm nominal, and the release requests a 0.3 mm ×45° bevel on both faces. Contact 9 deliberately remains RS1 rather than ground.\n\n' + read('contacts_raw.md') + '\n\n### 5.4 Autonomous power and control states')
replace('In progress.\n\n### 5.5 Stage levels and stress', read('state_audit.md') + '\n\n### 5.5 Stage levels and stress')
replace('In progress.\n\n## 6. Checked and found right', read('level_audit.md') + '\n\n## 6. Checked and found right')
open(report, 'w').write(s)
print('embedded five verification tables')
