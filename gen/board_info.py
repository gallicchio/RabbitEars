"""The board's identity and paths, in one place."""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NAME = "RabbitEars"
TAGLINE = "A 5.8 GHz radio in an SFP module, for two-way time transfer between White Rabbit hosts"
REV = "A"                                                # the circuit: what the sheets show, and what was ordered on 2026-12-24 (tag RabbitEars-revA)
DATE = "2026-12-23"
BOARD_REV = "A.1"                                        # the board: the same circuit, with the copper corrected after that order (PLAN.md, section 8, item 13)
BOARD_DATE = "2026-12-29"
LICENCE = "Hardware CERN-OHL-P-2.0, software MIT"
HW = os.path.join(ROOT, "hardware")
SCH = os.path.join(HW, NAME + ".kicad_sch")
CHECKS = os.path.join(HW, "checks")
NETLIST = os.path.join(CHECKS, "netlist.net")            # KiCad's netlist of the drawn schematic (gen/draw.py)
PCB = os.path.join(HW, NAME + ".kicad_pcb")
RELEASE = os.path.join(ROOT, "mfg", "release")
