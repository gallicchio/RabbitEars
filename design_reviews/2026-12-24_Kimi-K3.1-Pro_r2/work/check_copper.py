#!/usr/bin/env python3
"""Independent geometric audit of the exported, filled board copper."""
import json, os
from shapely.geometry import Polygon
from shapely.ops import unary_union
D = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
d = json.load(open(os.path.join(D,"work","field","copper.json")))

def geom(q):
    p=Polygon(q[0],q[1])
    return p if p.is_valid else p.buffer(0)

def union(layer,net=None,what=None):
    return unary_union([geom(q) for la,n,q,w in d["shapes"] if la==layer and (net is None or n==net) and (what is None or w==what)])

gnd1=union("In1.Cu","GND")
rf=("PAT_P","PAT_1","CH_1","CH_1A","CH_2","CH_2A","CH_3","CH_3A","CH_4","CARRIER","TX_1","TX_2","PA_IN","PA_OUT","PA_SW","ANT_1","ANT","RX_1","RX_2","RX_3","RX_4","RX_4A","RX_5","RX_5A","RX_6","RX_7","MB_P","MB_N","MM_P","MM_N","MIX_P","MIX_N","LO_P","LO_N")
print("F.Cu RF track coverage by filled In1 ground (void at ANT is intentional):")
for net in rf:
    g=union("F.Cu",net,"track")
    if g.area:
        print(f"  {net:8s} area {g.area:7.3f} mm2, In1 below {100*g.intersection(gnd1).area/g.area:6.2f}%")
print("In3 non-ground polygons crossing the long RF lanes' x ranges are listed by net extents:")
for la,net,q,w in d["shapes"]:
    if la=="In3.Cu" and net!="GND":
        g=geom(q); b=g.bounds
        if b[2]>20 and b[0]<47:
            print(f"  {net:12s} {w:5s} x {b[0]:.2f}..{b[2]:.2f} y {b[1]:.2f}..{b[3]:.2f}")
