"""Fault-injection fixtures. Run in the review directory, after baseline generation.
The PCB tests work on copies inside the clone; the model and order tests use
the project's actual check functions with changed input objects.
"""
from copy import deepcopy
import csv
import json
import os
from pathlib import Path
import re
import runpy
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

work = Path(__file__).resolve().parent
project = work.parent / "project"
os.chdir(project)
sys.path[:0] = [str(project / d) for d in ("gen", "tools", "mfg")]
import board_info as bi


def move(c, ref, pin, net):
    old = c.parts[ref].net[pin]
    if old is not None:
        c.nets[old].remove((ref, pin))
    c.parts[ref].net[pin] = net
    if net is not None:
        c.nets[net].append((ref, pin))


def electrical():
    import circuit
    import draw
    import identity
    from model import Level

    def test(name, change, state=circuit.STATES, extra=circuit.EXTRA):
        c = circuit.build()
        change(c)
        c.check(state)
        c.tree(extra)
        try:
            circuit.interlock(c)
            inter = 'OK'
        except AssertionError:
            inter = 'TRIP'
        errors = sorted({x[1] for x in c.findings if x[0] == 'error'})
        print(name, 'rules', len(c.findings), errors, 'interlock', inter,
              'first', c.findings[0][2] if c.findings else '-')

    def same(c):
        pass

    test('baseline', same)
    test('PA on 3V0', lambda c: move(c, 'U202', '20', '3V0'))
    test('VHOST valley via propagated 3V3', same,
         [dict(name="valley", set={'VHOST': (3.135, 3.135), '3V3': (3.12, 3.12)})])
    test('U501 high=1.3 V', lambda c: c.pin('U501','4').spec.update(voh=Level(v=1.3)))
    test('U902 overloaded', same, extra={'3V0': [('synthetic', 350)]})
    test('R502 pulldown not pullup', lambda c: move(c, 'R502', '1', 'GND'))
    test('R503 pulldown not pullup', lambda c: move(c, 'R503', '1', 'GND'))
    test('C505 dnp', lambda c: setattr(c.parts['C505'], 'dnp', True))
    test('D501 reversed', lambda c: (move(c, 'D501','1','TX_ON'), move(c,'D501','2','RX_WAIT')))
    test('U301 wrong CTRL', lambda c: move(c,'U301','6','TX_ON'))
    test('U301 RF throws swapped', lambda c: (move(c,'U301','1','RX_LOAD'),move(c,'U301','3','RX_2')))
    test('mixer ground pad disconnected', lambda c: move(c, 'U304','17',None))
    test('VCC3/NC swapped', lambda c: (move(c,'U202','9','GND'),move(c,'U202','8','3V3')))
    test('U304 collector to 3V0 via L403', lambda c: move(c,'L403','1','3V0'))
    test('SFP TD+ and TD- swapped', lambda c: (move(c,'J1','18','TD_N'),move(c,'J1','19','TD_P')))
    test('LNA EN mistaken 10k', lambda c: setattr(c.parts['R321'],'value','10k'))
    test('DSA unloaded VOL row changed to .2 VDD',
         lambda c: c.pin('U503','3').spec.update(vol=Level(frac=.2)))
    test('DET onto clock', lambda c: move(c,'U202','10','SCL'))
    c = circuit.build()
    net = draw.kicad_nets(bi.NETLIST)
    assert not draw.compare(c, net)
    net['U301','1'], net['U301','3'] = net['U301','3'], net['U301','1']
    print('draw RF swap only', draw.compare(c, net))
    move(c,'U301','1','RX_LOAD')
    move(c,'U301','3','RX_2')
    print('draw RF swap in both', draw.compare(c, net))
    image = bytearray(identity.image('QA01','261224'))
    for ix in (2, 65, 96):
        x = image.copy()
        x[ix] ^= 1
        print('EEPROM change at', ix, identity.faults(x))
    image[0] = 0
    image[63] = sum(image[:63]) % 256
    print('EEPROM wrong identifier with valid sum', identity.faults(image))


def orders():
    import make_release as m
    rows = list(csv.DictReader(open('mfg/bom.csv')))
    rows = [r for r in rows if r["Designator"] not in m.HAND]
    by = {r['LCSC']: r for r in rows}
    for code in ('C2058621','C113123','C699536','C76927'):
        p, date = m.jlc_api.by_code(code)
        r = by[code]
        normal, cost = m.codes([r], 2, False)
        print(code, 'procurement lines', len(normal), 'cost', cost, 'real stock', p['stockCount'],
              'expected price', m.jlc_api.unit_price(p, m.jlc_api.order_qty(p, int(r['Quantity'])*4)))
        with patch.object(m.jlc_api, 'by_code', return_value=(dict(p, stockCount=0), date)):
            try:
                result = m.codes([r], 2, False)
            except SystemExit as exc:
                print(code, 'zero stock TRIP', str(exc).splitlines()[-1])
            else:
                print(code, 'zero stock accepted', result)
    for code, val in [('C76927','3p3'),('C113123','47n')]:
        try:
            m.codes([dict(by[code], Comment=val)], 2, False)
        except SystemExit as exc:
            print(code, 'wrong value', val, 'TRIP')
        else:
            print(code, 'wrong value', val, 'accepted')
    b = m.FC.read_board_full(m.PA.PCB)
    fps = {f["ref"]: f for f in b["fps"]}
    codes = {ref: r['LCSC'] for r in rows for ref in r['Designator'].split(',')}
    m.FC.report("mfg/release/RabbitEars_bom.csv", False, False, pcb=m.PA.PCB)
    for ref in ['U503','U203','D501','FL201','T301','C121']:
        part = {ref: (fps[ref], codes[ref])}
        _, _, proven = m.place(part, b)
        orig = m.jlc_rotation.cpl_rotation
        with patch.object(m.jlc_rotation, 'cpl_rotation', lambda *a, **k: (orig(*a, **k)+180)%360):
            try:
                m.place(part, b)
            except SystemExit as exc:
                print(ref, '+180 TRIP', str(exc).splitlines()[-1])
            else:
                print(ref, '+180 accepted, in proven', ref in proven)
    # The two-count and LCSC tests at make_release.py:224-231.
    for missing in ['U202','L405']:
        subset = {k:v for k,v in codes.items() if k!=missing}
        parts = {k:(f,subset[m.base(k)]) for k,f in fps.items()
                 if re.fullmatch('[A-Z]+[0-9]+', k) and m.base(k) in subset}
        good = (len(parts)==2*len(subset) and
                all(not f['dnp'] and f['props'].get('LCSC')==c for f,c in parts.values()))
        print(missing, 'missing from BOM count and LCSC predicates alone pass', good, 'parts', len(parts))


def omit():
    import make_release as m
    with TemporaryDirectory(prefix='omit-', dir=project/'build') as root:
        m.HERE = root
        m.OUT = str(Path(root)/'release')
        data = Path('mfg/bom.csv').read_text().splitlines(True)
        lines = [x for x in data if ',U202,' not in x]
        assert len(lines)+1 == len(data)
        (Path(root)/'bom.csv').write_text(''.join(lines))
        sys.argv = [m.__file__]
        m.main()
        with (Path(m.OUT)/'RabbitEars_cpl_jlcpcb_upload.csv').open() as f:
            refs = {r['Designator'] for r in csv.DictReader(f)}
        print('CPL', len(refs), 'missing', {'U202', 'U1202'}-refs)


def run(label, argv, lines=None, env=None):
    p = subprocess.Popen(argv, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=env)
    with (work/'pids.txt').open('a') as log:
        print(p.pid, label, file=log)
    out, _ = p.communicate()
    print(label, 'exit', p.returncode, flush=True)
    print('\n'.join(x for x in out.splitlines() if not lines or re.search(lines, x))[:1200])
    if 'Traceback' in out or 'FAILED: kicad-cli' in out:
        raise RuntimeError(out[-1200:])
    return p.returncode


def pcb():
    import panel
    board = Path(bi.PCB)
    src = board.read_text()
    report = Path("build/drc.json")
    old = report.read_bytes()
    fp = Path("build/floorplan.json")
    original_floor = fp.read_bytes()
    with TemporaryDirectory(prefix='fault-', dir=project/'build') as folder:
        hw = Path(folder)/'hardware'
        shutil.copytree(board.parent, hw)
        path = hw/board.name
        env = dict(os.environ, TEST_HW=str(hw))
        cases = {}
        segment = r'\t\(segment\n.*?^\t\)\n'
        def change(text, net, key, before, after):
            matches = [s for s in re.findall(segment, text, flags=re.M|re.S)
                       if '(net "'+net+'")' in s and (not key or key in s)]
            assert matches and (not key or len(matches)==1)
            for s in matches:
                assert not before or before in s
                text = text.replace(s, s.replace(before, after) if before else '')
            return text
        cases['RF open no dangling tracks'] = change(src, 'ANT_1', '', None, None)
        cases['RF wrong width still >= 0.1'] = change(src, 'CARRIER','(start 148 80.77)', '(width 0.32)', '(width 0.1)')
        cases['RF short'] = change(src, 'ANT_1','(start 164.85 82.35)', '(width 0.32)', '(width 1.6)')
        cases['RF thin'] = change(src, 'CARRIER','(start 148 80.77)', '(width 0.32)', '(width 0.08)')
        cases['part value'] = src.replace('(property "Value" "TQP5525"', '(property "Value" "WRONG_PA"')
        try:
            for name, data in cases.items():
                assert data != src
                path.write_text(data)
                run(name, [sys.executable, __file__, 'drc'], env=env)
                if name.startswith('RF open'):
                    run('panel on open', [sys.executable, __file__, 'panel'], 'KiCad|FAULT', env)
                if 'wrong width' in name:
                    run('field summary after width change (kept data)', [os.environ['EM'],'sim/field/chain.py'],
                        'to LO\\+|round U103', env)
            path.write_text(src)
            run('control: clean copy', [sys.executable, __file__, 'drc'], env=env)
            run('part moved into thermal patch', [os.environ['KICAD_APPRUN'], 'python3.11', __file__, 'place', '--inside'],
                'fault|R512|amplifier|overlap', env)
            print('tab near R302', end=' ')
            with patch.object(panel, 'TABS', ((19.6, -1),)):
                print(panel.room(), 'min', panel.PART_ROOM)
        finally:
            report.write_bytes(old)
            fp.write_bytes(original_floor)


def shell():
    touch = Path("build/mech_touch.json")
    old = touch.read_bytes()
    rects = json.loads(old)
    try:
        for name, r in [('closed', None),('moving rib over EN', [22.7,-5.7,25.8,-5.3]),
                        ('small contact on U304.1 NC', [23.8,-1.94,23.86,-1.91])]:
            x = deepcopy(rects)
            if r:
                x['F.Cu'].append(r)
            touch.write_text(json.dumps(x))
            run(name, [os.environ['EM'], 'tools/check_shell.py'])
    finally:
        touch.write_bytes(old)


if __name__ == '__main__':
    op = sys.argv[1]
    if op in ('drc', 'panel', 'place'):
        bi.HW = os.environ['TEST_HW']
        bi.PCB = os.path.join(bi.HW, bi.NAME+'.kicad_pcb')
        if op == 'drc':
            sys.argv.append('-v')
            runpy.run_path('tools/drc.py', run_name='__main__')
        elif op == 'panel':
            import panel
            panel.OUT = str(Path(bi.HW).parent / 'panel')
            panel.PCB = str(Path(panel.OUT) / Path(panel.PCB).name)
            sys.exit(panel.main())
        else:
            import place
            place.AT['R512'] = (39.2, 2.75, 180, 'B')
            runpy.run_path('gen/board.py', run_name='__main__')
    else:
        {'model': electrical, 'order': orders, 'pcb': pcb, 'shell': shell, 'omit': omit}[op]()
