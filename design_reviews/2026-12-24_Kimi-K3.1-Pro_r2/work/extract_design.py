#!/usr/bin/env python3
"""Independent tabulation of model pins; generated PCB geometry is handled by extract_pcb.py."""
import os, sys
D = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = os.path.join(D, "project")
sys.path.insert(0, os.path.join(P, "gen"))
import circuit

c = circuit.build()
for ref, part in c.parts.items():
    if ref.startswith("U") or ref.startswith("FL") or ref == "T301" or ref == "J1":
        print(f"\n### {ref} {part.type.value} ({part.type.cite})")
        print("| Pin | Data-sheet name | Net | Kind |")
        print("|---|---|---|---|")
        for pin in part.type.pins:
            print(f"| {pin.num} | {pin.name} | {part.net.get(pin.num) or 'unconnected'} | {pin.kind} |")
