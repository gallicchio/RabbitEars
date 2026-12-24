import json
import os
import pcbnew

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
b = pcbnew.LoadBoard(os.path.join(ROOT, 'project/hardware/RabbitEars.kicad_pcb'))
mm = pcbnew.ToMM
rows = []
for f in b.GetFootprints():
    ref = f.GetReference()
    side = 'bottom' if f.IsFlipped() else 'top'
    rot = f.GetOrientationDegrees()
    for p in f.Pads():
        if not p.GetNumber():
            continue
        q = p.GetPosition()
        pad_side = 'bottom' if p.IsOnLayer(pcbnew.B_Cu) and not p.IsOnLayer(pcbnew.F_Cu) else side
        rows.append(dict(ref=ref, pin=p.GetNumber(), net=p.GetNetname(), x=round(mm(q.x)-120, 5), y=round(mm(q.y)-80, 5), side=pad_side, rotation=rot,
                         w=round(mm(p.GetSizeX()), 5), h=round(mm(p.GetSizeY()), 5), drill=round(mm(p.GetDrillSizeX()), 5)))
with open(os.path.join(ROOT, 'work/placed.json'), 'w') as f:
    json.dump(rows, f, indent=1)
want = {'U101','U102','U103','U201','U202','U203','U301','U302','U303','U304','U401','U402','U501','U502','U503','U504','U505','U901','U902','FL101','FL102','FL201','FL301','T301'}
with open(os.path.join(ROOT, 'work/pins_raw.md'), 'w') as f:
    f.write('| Ref.pin | Net | x,y mm | side / rotation |\n|---|---|---|---|\n')
    for p in sorted((p for p in rows if p['ref'] in want), key=lambda p:(p['ref'], int(p['pin']) if p['pin'].isdigit() else 999)):
        f.write("| {ref}.{pin} | {net} | {x:.3f},{y:.3f} | {side} / {rotation:g}° |\n".format(**p))
with open(os.path.join(ROOT, 'work/contacts_raw.md'), 'w') as f:
    f.write('| Contact | Side | Net | Centre x,y mm | Pad length × width mm | Mating start mm |\n|---|---|---|---|---|---|\n')
    for p in sorted((p for p in rows if p['ref']=='J1'), key=lambda p:int(p['pin'])):
        start = p['x'] - p['w']/2
        f.write("| {pin} | {side} | {net} | {x:.3f},{y:.3f} | {w:.2f} × {h:.2f} | {start:.2f} |\n".format(start=start, **p))
print(len(rows), 'pads;', sum(p['ref'] in want for p in rows), 'review pins')
