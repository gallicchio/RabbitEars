#!/usr/bin/env python3
import os, collections, pcbnew
D=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
b=pcbnew.LoadBoard(os.path.join(D,"project","hardware","RabbitEars.kicad_pcb"))
mm=pcbnew.ToMM
lengths=collections.defaultdict(float)
for t in b.GetTracks():
    if t.Type()==pcbnew.PCB_VIA_T: continue
    n=t.GetNetname(); L=mm(t.GetLength())
    lengths[(n,b.GetLayerName(t.GetLayer()))]+=L
    if n in ("TD_P","TD_N","TD_PA","TD_NA","RD_P","RD_N","RDL_P","RDL_N"):
        a=t.GetStart(); c=t.GetEnd()
        print(f"SEG {n} {b.GetLayerName(t.GetLayer())} {mm(a.x)-120:.4f},{mm(a.y)-80:.4f} {mm(c.x)-120:.4f},{mm(c.y)-80:.4f} w={mm(t.GetWidth()):.3f} L={L:.4f}")
print("TOTALS")
for (n,l),L in sorted(lengths.items()):
    if n.startswith(("TD","RD")): print(n,l,f"{L:.4f}")
