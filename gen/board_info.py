"""The board's identity and paths, in one place."""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NAME = "RabbitEars"
TAGLINE = "A 5.8 GHz radio in an SFP module, for two-way time transfer between White Rabbit hosts"
REV = "A"
DATE = "2026-12-23"
LICENCE = "Hardware CERN-OHL-P-2.0, software MIT"
HW = os.path.join(ROOT, "hardware")
SCH = os.path.join(HW, NAME + ".kicad_sch")
CHECKS = os.path.join(HW, "checks")
NETLIST = os.path.join(CHECKS, "netlist.net")            # KiCad's netlist of the drawn schematic (gen/draw.py)
PCB = os.path.join(HW, NAME + ".kicad_pcb")
RELEASE = os.path.join(ROOT, "mfg", "release")
