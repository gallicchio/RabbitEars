#!/usr/bin/env python3
"""Where every part stands. Millimetres; x = 0 the contacts' edge, x grows toward the antenna; y = 0 the middle, y down;
rotation as KiCad's, counter-clockwise; "B" the underside (there, at 0 degrees, pin 1 is on the left as on top, and top and
bottom of the part are exchanged).

The chain runs to the right along the lower lane, y about 2.75: host's pattern, limiter, filters, amplifiers, attenuator,
power amplifier, switch, antenna. The receiver runs back along the upper lane, y about -3.4. The mixer's LO pins face the
lower lane. Nothing stands under the power amplifier: its heat goes through the board to the shell. The attenuator's land has
ground vias (29.0 to 30.8, 1.1 to 2.9): nothing stands under those either.
"""
# INF-8074i table 1: 9.2 wide at the contacts (Q), 1.0 thick (P), 13.4 outside width (D), the bezel 41.8 + 2.5 from the edge (U, V)
TONGUE = (7.5, 9.2)             # length, width: the part inside the host's connector and the module's open tail
BODY_W = 11.4                   # inside the shell: 13.4 less 1.0 a side
BEZEL = 44.3
NOSE_W = 13.4                   # outside the cage: 15.7 at most (A + 2 E), so a shell wall of 1.0 fits
LENGTH = 53.3
HEAT = (35.0, 1.1, 38.2, 4.4)   # bare on the underside
TALL_UNDER = 1.6                # what fits below the board: 2.25 (N) less a 0.5 floor, less 0.15 [est]

T, B = "T", "B"
AT = {
    "J1": (0, 0, 0, T), "J2": (LENGTH, 0, 0, T),
    # lower lane, left to right
    "C101": (6.8, 2.30, 0, T), "C102": (6.8, 3.05, 0, T), "U101": (10.6, 3.0, 0, T), "C103": (13.45, 2.75, 0, T), "C104": (13.45, 3.45, 0, T),
    "R104": (15.1, 4.05, 0, T), "FL101": (15.2, 2.75, 0, T), "U102": (17.6, 2.25, 270, T), "C121": (16.75, 3.45, 270, T), "C122": (19.4, 1.6, 0, T),
    "R121": (15.4, 1.65, 0, T), "FL102": (20.2, 2.75, 0, T), "U103": (22.7, 2.25, 270, T), "C131": (21.85, 3.45, 270, T), "C132": (24.5, 1.6, 0, T),
    "R131": (19.9, 0.7, 0, T), "C105": (24.5, 2.75, 0, T), "R105": (26.1, 2.75, 0, T), "C201": (26.6, 1.3, 180, T), "U201": (29.9, 2.0, 0, T),
    "C202": (33.3, 2.75, 0, T), "U202": (36.6, 2.75, 0, T), "C203": (35.3, -0.3, 0, T), "C204": (36.75, -0.3, 180, T), "C210": (40.0, 2.75, 0, T),
    "U203": (41.7, 2.35, 180, T), "C211": (42.0, 3.75, 270, T), "FL201": (43.3, 2.35, 0, T), "L201": (45.7, 2.9, 270, T),
    # upper lane, right to left
    "U301": (40.7, -3.0, 180, T), "C301": (40.75, -1.85, 180, T), "R301": (39.1, -2.2, 180, T), "C302": (39.4, -3.4, 180, T), "U302": (37.05, -2.9, 90, T),
    "C321": (37.9, -4.1, 90, T), "C322": (35.25, -2.2, 180, T), "R321": (38.65, -1.1, 180, T), "FL301": (34.88, -3.4, 180, T), "U303": (32.6, -2.9, 90, T),
    "C331": (33.45, -4.1, 90, T), "C332": (30.8, -2.2, 180, T), "R331": (34.2, -1.3, 180, T), "C303": (30.8, -3.4, 180, T), "T301": (29.15, -2.9, 180, T),
    "C304": (27.82, -2.9, 90, T), "L301": (26.76, -2.5, 180, T), "L302": (26.76, -3.3, 180, T), "C305": (25.35, -2.5, 180, T), "C306": (25.35, -3.3, 180, T),
    "U304": (22.0, -2.9, 180, T), "C307": (22.33, 0.45, 90, T), "C308": (21.6, 0.45, 270, T),
    "L402": (18.4, -2.55, 180, T), "C402": (18.4, -3.5, 180, T), "L401": (18.4, -1.6, 0, T), "L403": (18.4, -4.45, 0, T), "C401": (17.0, -4.0, 90, T),
    "C403": (16.5, -2.55, 180, T), "L404": (15.4, -4.0, 90, T), "C404": (15.4, -1.1, 270, T), "C410": (13.9, -1.7, 180, T), "C411": (13.9, -2.7, 0, T),
    "R404": (13.9, -3.65, 180, T), "U402": (10.6, -2.2, 180, T), "C412": (6.8, -1.9, 180, T), "C413": (6.8, -2.65, 180, T),
    # underside: the rest of the IF, out and back
    "L405": (15.9, -3.6, 0, B), "C405": (17.8, -3.6, 0, B), "L406": (17.8, -2.6, 180, B), "C406": (17.8, -1.65, 180, B), "C407": (19.7, -3.6, 0, B),
    "U401": (22.4, -3.2, 0, B), "C408": (20.2, -2.5, 180, B), "L407": (24.9, -4.3, 180, B), "C409": (24.8, -2.4, 270, B), "R401": (24.7, -0.6, 0, B),
    "R402": (22.7, -0.6, 180, B), "R403": (20.8, -0.6, 180, B), "C309": (22.8, -5.0, 0, B), "R302": (20.9, -5.0, 0, B), "FB901": (26.8, -3.2, 0, B),
    "C906": (26.8, -4.2, 0, B),
    # underside: supplies at the contacts' end
    "C901": (5.8, 0.4, 0, B), "U901": (8.3, 0.4, 0, B), "C902": (8.3, 2.5, 0, B), "C903": (11.35, 0.2, 0, B), "FB902": (10.9, -3.6, 0, B),
    "C421": (10.9, -4.9, 0, B), "C422": (8.6, -3.6, 0, B), "C423": (8.6, -1.6, 0, B), "C111": (9.9, 4.9, 0, B), "C112": (12.4, 4.3, 0, B),
    "C113": (12.4, 2.0, 0, B), "U902": (15.6, 3.1, 0, B), "C904": (15.0, 0.8, 0, B), "C905": (16.6, 0.8, 0, B),
    # underside: control
    "U503": (20.2, 2.8, 0, B), "C502": (23.1, 1.0, 0, B), "C503": (23.1, 1.9, 0, B), "C907": (23.1, 2.8, 0, B), "FB903": (23.4, 3.9, 0, B),
    "U501": (26.0, 1.6, 0, B), "U502": (26.0, 4.2, 0, B), "C501": (27.9, 2.4, 270, B),
    "R501": (28.55, 3.75, 0, B), "R502": (28.55, 4.75, 0, B), "R503": (30.45, 3.75, 0, B), "R504": (30.45, 4.75, 0, B), "R505": (32.35, 3.75, 0, B),
    "R506": (32.35, 4.75, 0, B), "R507": (28.9, 0.32, 0, B), "R508": (30.8, 0.32, 0, B), "R509": (33.0, 2.6, 0, B),
    "R511": (5.9, -3.2, 180, B), "U504": (31.0, -3.0, 0, B), "R510": (28.2, -0.75, 0, B), "TP501": (34.0, -4.2, 0, B),
    "C205": (36.9, -0.4, 0, B), "C206": (33.6, 0.2, 0, B), "R206": (33.4, 1.1, 0, B), "C207": (39.8, 4.7, 0, B), "C208": (39.5, 3.5, 0, B),
    "R208": (41.2, 3.5, 0, B), "C209": (39.5, 2.6, 0, B), "R209": (41.2, 2.5, 0, B), "U505": (42.4, -2.6, 0, B), "C504": (42.4, -0.8, 0, B),
}
# a shunt capacitor stands on its pin's own pad, inside the amplifier's courtyard: its body must still clear the amplifier's
CLOSE = {("C121", "U102"), ("C131", "U103"), ("C321", "U302"), ("C331", "U303")}
