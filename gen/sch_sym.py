#!/usr/bin/env python3
"""How each chip's symbol is arranged: which pin numbers on which side, None for an empty place. What comes in is on the left,
what goes out on the right, supplies on top, grounds below. Names and electrical types come from gen/lib.py, and gen/sch.py's
define() stops if a pin is missing here or stands twice."""
import sch
from kisch import _poly

N = None
A = sch.ARR


def gap(n):
    return [N] * n


def _amp(hw, y):
    """A triangle inside the box: this chip amplifies, left to right."""
    return [_poly([(-2.54, y(0) + 2.54), (3.05, y(0)), (-2.54, y(0) - 2.54), (-2.54, y(0) + 2.54)])]


# the contacts in the order a reader wants them, each with a line of words beside it (gen/sheets.py, host)
A["SFP plug"] = dict(w=20.32, right=["18", N, "19"] + gap(2) + ["13", N, "12"] + gap(2) + ["3", N, "2", N, "8", N, "6"] + gap(2) + ["5", N, "4"] + gap(2) + ["7", N, "9"], top=["16", "15"],
                     bottom=["1", "10", "11", "14", "17", "20"])
A["ONET8501P"] = dict(w=27.94, left=["2", N, N, "3", N, N, N, "5", N, N, "6", N, N, "7", "13", "14"], right=["11", N, N, "10", N, N, N, "8", N, "15", "16"],
                      top=["9", "12"], bottom=["1", "4", "17"])
for _v in ("DEA165538BT-2236B1-H", "DEA165538BT-2263A1-H"):
    A[_v] = dict(w=12.7, left=["1"], right=["3"], bottom=["2"])
A["SKY65404-31"] = dict(w=20.32, left=["3", N, N], right=["4", N, N], top=["1", "6"], top_x=[-5.08, 5.08], bottom=["2", "5", "7"], art=_amp)
A["PE43711"] = dict(w=50.8, left=["5", N, N, "17", "18", "16"], right=["14"], top=["2", "3"], top_x=[-2.54, 2.54],
                    bottom=["1", "24", "23", "22", "21", "20", "19", "4", "6", "7", "8", "9", "10", "11", "12", "13", "15", "25"], bottom_pitch=2.54)
A["TQP5525"] = dict(w=33.02, left=["3", N, N, "5"], right=["13", N, N, N, "10"], top=["20", "19", "18", "9"], hide="nc",
                    bottom=["1", "2", "4", "6", "8", "11", "12", "14", "15", "16", "17", "21"])
A["BGS12SN6"] = dict(w=15.24, left=["5", N, N, N, "6"], right=["1", N, N, N, "3"], top=["4"], bottom=["2"])
A["HHM1752A2"] = dict(w=12.7, left=["1"], right=["4", N, N, "3"], bottom=["2", "5"], hide="nc")
A["LTC5510"] = dict(w=27.94, left=["2", N, N, "3"] + gap(4) + ["15", N, N, N, "14", N, N, N, "5"], right=["11", N, N, "10"] + gap(6) + ["8"], hide="nc",
                    top=["6", "7"], bottom=["4", "9", "12", "13", "16", "17"])
A["TRF37D73"] = dict(w=25.4, left=["2", N, N, N, "5", N], right=["7"], top=["1"], top_x=[-5.08], bottom=["3", "4", "6", "8", "9"], art=_amp)
A["74LVC1G57GW"] = dict(w=15.24, left=["3", N, N, "6"], right=[N, "4"], top=["5"], bottom=["1", "2"])
A["SN74LVC1G14DCKR"] = dict(w=15.24, left=["2"], right=["4"], top=["5"], bottom=["3"], hide="nc")
# IO2 IO1 | IO6 IO0 | IO3 IO4 IO5 | IO7: six rows between two lines that carry a resistor, so that it stands or hangs between them; seven where its supply's name stands there too
A["ADS7128"] = dict(w=22.86, left=["13", "14"] + gap(5) + ["8"], right=["1"] + gap(6) + ["16", N, "5", N, "15", N, "2"] + gap(5) + ["3"] + gap(5) + ["4"] + gap(5) + ["6"],
                    top=["10", "7"], bottom=["9", "17"], hide="nc")
A["AT24C02"] = dict(w=15.24, left=["1", "3", N, N, "5"], top=["4"], bottom=["2"])
A["TMP117"] = dict(w=15.24, left=["1", "6", N, "4"], right=["3"], top=["5"], bottom=["2", "7"])
A["TPS22965"] = dict(w=17.78, left=["1", "2", N, "3", "4"], right=["7", "8", N, N, N, "6"], bottom=["5", "9"])
A["TPS7A2030"] = dict(w=15.24, left=["1", N, "3"], right=["5"], bottom=["2"], hide="nc")
