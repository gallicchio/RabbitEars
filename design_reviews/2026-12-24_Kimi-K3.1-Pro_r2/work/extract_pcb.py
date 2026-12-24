#!/usr/bin/env python3
"""Extract placed pad geometry and net names without trusting schematic orientation."""
import os
import pcbnew
D = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
b = pcbnew.LoadBoard(os.path.join(D, "project", "hardware", "RabbitEars.kicad_pcb"))
mm = pcbnew.ToMM
print("ref,value,side,angle_deg,center_x_page,center_y_page,pad,net,pad_x_page,pad_y_page,pad_w,pad_h,drill,layers")
for f in b.GetFootprints():
    ref = f.GetReference()
    if not (ref.startswith("U") or ref.startswith("FL") or ref in ("T301", "J1", "J2", "D501")):
        continue
    pos = f.GetPosition()
    side = "B" if f.IsFlipped() else "F"
    angle = f.GetOrientationDegrees()
    for p in f.Pads():
        q = p.GetPosition(); sz = p.GetSize(); dr = p.GetDrillSize()
        layers = ",".join(b.GetLayerName(x) for x in p.GetLayerSet().Seq())
        print(f'{ref},{f.GetValue()},{side},{angle:.3f},{mm(pos.x):.5f},{mm(pos.y):.5f},{p.GetNumber()},{p.GetNetname()},{mm(q.x):.5f},{mm(q.y):.5f},{mm(sz.x):.5f},{mm(sz.y):.5f},{mm(dr.x):.5f},"{layers}"')
