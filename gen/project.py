#!/usr/bin/env python3
"""hardware/RabbitEars.kicad_pro: the rules KiCad checks the board by. JLCPCB's multilayer limits (jlcpcb.com/capabilities) are
0.09 mm for track and gap and 0.2 mm for drills; these keep a little over them. It asks 0.09 mm from an opening in the solder mask to the next copper too. The contacts reach the edge on purpose."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import board_info as BI                                                 # noqa: E402

# the 50 ohm lines at 5.8 GHz
RF_NETS = ("PAT_P", "PAT_1", "CH_1", "CH_1A", "CH_2", "CH_2A", "CH_3", "CH_3A", "CH_4", "CARRIER", "TX_1", "TX_2", "PA_IN", "PA_OUT", "PA_SW", "ANT_1", "ANT", "RX_1", "RX_2", "RX_3",
           "RX_4", "RX_4A", "RX_5", "RX_5A", "RX_6", "RX_7", "MB_P", "MB_N", "MM_P", "MM_N", "MIX_P", "MIX_N", "LO_P", "LO_N")

RULES = dict(min_clearance=0.1, min_track_width=0.1, min_through_hole_diameter=0.2, min_via_diameter=0.4, min_via_annular_width=0.1,
             min_copper_edge_clearance=0.28, min_hole_clearance=0.2, min_hole_to_hole=0.25, solder_mask_to_copper_clearance=0.09)


def write():
    cls = dict(name="Default", clearance=0.1, track_width=0.15, via_diameter=0.45, via_drill=0.25, diff_pair_gap=0.15, diff_pair_width=0.15,
               microvia_diameter=0.3, microvia_drill=0.1, wire_width=6, bus_width=12, line_style=0, pcb_color="rgba(0, 0, 0, 0.000)",
               schematic_color="rgba(0, 0, 0, 0.000)", priority=2147483647)
    pro = dict(board=dict(design_settings=dict(rules=RULES, rule_severities=dict(courtyards_overlap="ignore", pth_inside_courtyard="ignore"))),
               meta=dict(filename=BI.NAME + ".kicad_pro", version=3), net_settings=dict(classes=[cls], meta=dict(version=4)),
               libraries=dict(pinned_footprint_libs=[], pinned_symbol_libs=[]))
    open(os.path.join(BI.HW, BI.NAME + ".kicad_pro"), "w").write(json.dumps(pro, indent=2) + "\n")
    open(os.path.join(BI.HW, "fp-lib-table"), "w").write('(fp_lib_table\n  (version 7)\n  (lib (name "RabbitEars")(type "KiCad")(uri "${KIPRJMOD}/lib/RabbitEars.pretty")(options "")(descr ""))\n)\n')


if __name__ == "__main__":
    write()
