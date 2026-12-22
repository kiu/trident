"""Renders preview/trident_wiring_sketch.png: the cable runs inside the box, seen from behind with
the back plate off (crude 2D sketch), with a rough length per cable.

Positions are copied by hand from build_plate.py's RESULT lines (2026-11-21), in front-view plate
coordinates (x from the left edge seen from the front, y up); the sketch mirrors x for the view
from behind. Lengths = polyline length + 25 % slack, rounded up to 5 cm.
Run with FreeCAD's python.exe (matplotlib).
"""
import math
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Rectangle

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "preview", "trident_wiring_sketch.png")
W, H, T, LIP = 300.0, 125.0, 1.5, 17.0
YELLOW = (0.94, 0.78, 0.00)


def bx(x):
    return W - x          # front-view x -> view from behind


# ---- parts (front-view coordinates)
PSU = (60.0, 189.0, 1.5, 98.5)
PSU_TERM = (174.3, 189.0, 20.2, 88.3)
PINS = {"+V": [25.8, 35.2], "-V": [44.8, 54.2], "FG": [63.8], "N": [73.2], "L": [82.8]}   # wires leave at the PSU's right end
PCB = (216.8, 293.8, 47.0, 109.0)
TERMS = {"J1 +5V in": (244.7, 258.9, 49.4, 62.6), "J2 GND in": (219.7, 233.9, 49.4, 62.6),
         "J3 out": (219.65, 232.85, 63.3, 77.6), "J4 out": (219.65, 232.85, 78.3, 92.6),
         "J5 out": (219.65, 232.85, 93.3, 107.6), "J7 button": (280.7, 289.4, 65.2, 78.7)}
IEC = (1.5, 20.0, 17.0, 43.0)          # body inside the left flange
EARTH_BOLT = (3.0, 75.0)               # left flange, inside
BACK_EARTH = (15.0, 75.0)              # on the back plate
BUTTON = (259.5, 298.5, 19.5, 40.5)    # body + wire room, right flange
HOLES = {1: (73.54, 53.28), 2: (175.77, 53.28), 3: (278.0, 53.28)}
BOARDS = [(10.0, 66.54), (112.23, 168.77), (214.46, 271.0)]
GAP_BOTTOM = (80.5, 219.5)             # bottom lip gap

# ---- cables: (name, colour, style, points, note); style "--" = in front of the PSU/PCB (between
# them and the front plate), "-" = behind, reachable with the back plate off
C_L, C_N, C_PE, C_P, C_G, C_BX, C_BT = "#8B4513", "#1f5fd0", "#2e9e2e", "#d62020", "#111111", "#ff8c00", "#8a2be2"
CABLES = [
    ("L 1.0 mm2", C_L, "-", [(189, 82.8), (196, 82.8), (196, 117), (34, 117), (34, 34), (20, 34)], "over the PSU"),
    ("N 1.0 mm2", C_N, "-", [(189, 73.2), (199, 73.2), (199, 113), (30, 113), (30, 26), (20, 26)], "over the PSU"),
    ("PE inlet -> earth bolt", C_PE, "-", [(20, 30), (9, 30), (9, 75), (EARTH_BOLT[0], 75)], ""),
    ("PE earth bolt -> PSU FG", C_PE, "-", [(EARTH_BOLT[0], 75), (26, 75), (26, 121), (202, 121), (202, 63.8), (189, 63.8)], "over the PSU"),
    ("PE jumper -> back plate", C_PE, ":", [EARTH_BOLT, (9, 88), BACK_EARTH], "~30 cm, back plate must come off"),
    ("+V (pin 7) -> J1", C_P, "-", [(189, 25.8), (249, 25.8), (249, 49.4)], ""),
    ("+V (pin 6) -> J1", C_P, "-", [(189, 35.2), (254, 35.2), (254, 49.4)], ""),
    ("-V (pin 5) -> J2", C_G, "-", [(189, 44.8), (224, 44.8), (224, 49.4)], ""),
    ("-V (pin 4) -> J2", C_G, "-", [(189, 54.2), (208, 54.2), (208, 41), (229, 41), (229, 49.4)], ""),
    ("Bitaxe 1 -> J3", C_BX, "--", [(73.54, 53.28), (73.54, 58), (211, 58), (211, 70.5), (219.65, 70.5)], "in the 14 mm gap in front of the PSU"),
    ("Bitaxe 2 -> J4", C_BX, "--", [(175.77, 53.28), (175.77, 61), (205, 61), (205, 85.5), (219.65, 85.5)], "in the gap in front of the PSU"),
    ("Bitaxe 3 -> J5", C_BX, "--", [(278.0, 53.28), (278.0, 100.5), (214, 100.5), (219.65, 100.5)], "under the PCB (18 mm gap)"),
    ("J7 -> button", C_BT, "-", [(285.0, 72.0), (268.0, 72.0), (268.0, 40.5)], "JST PH 4-pin"),
]
# Bitaxe pigtails are 30 cm: in front of the plate the plug elbow to the hole is ~40 mm + ~30 mm slack
FRONT_PART = 70.0


def length(pts):
    return sum(math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1))


fig, (ax, tx) = plt.subplots(1, 2, figsize=(19, 8.5), gridspec_kw={"width_ratios": [2.4, 1]})
ax.set_title("Wiring seen from BEHIND (back plate off). Solid = behind the parts, dashed = between the part and the front plate",
             loc="left", fontsize=11)
ax.add_patch(Rectangle((0, 0), W, H, fc=(0.97, 0.93, 0.80), ec="k", lw=2))
ax.add_patch(Rectangle((0, H - T - LIP), W, LIP + T, fc=YELLOW, ec="none", alpha=0.55))
ax.text(150, H - 8, "top lip", ha="center", fontsize=8, color="dimgray")
for x0, x1 in ((0, GAP_BOTTOM[0]), (GAP_BOTTOM[1], W)):
    ax.add_patch(Rectangle((bx(x1), 0), x1 - x0, LIP + T, fc=YELLOW, ec="none", alpha=0.55))
ax.text(bx(150), 3, "bottom lip gap (PSU goes in here)", ha="center", fontsize=8, color="dimgray")
for b0, b1 in BOARDS:
    ax.add_patch(Rectangle((bx(b1), 12.62), b1 - b0, 99.76, fill=False, ec="purple", ls=":", lw=1))
ax.text(bx(40), 114, "Bitaxe 1 (front)", color="purple", fontsize=7, ha="center")
ax.text(bx(140), 114, "Bitaxe 2 (front)", color="purple", fontsize=7, ha="center")
ax.text(bx(243), 114, "Bitaxe 3 (front)", color="purple", fontsize=7, ha="center")
x0, x1, y0, y1 = PSU
ax.add_patch(Rectangle((bx(x1), y0), x1 - x0, y1 - y0, fc=(0.75, 0.76, 0.78), ec="k"))
ax.text(bx(125), 50, "PSU\nLRS-100-5", ha="center", va="center", fontsize=12)
x0, x1, y0, y1 = PSU_TERM
ax.add_patch(Rectangle((bx(x1), y0), x1 - x0, y1 - y0, fc=(0.25, 0.45, 0.25), ec="k"))
for name, ys in PINS.items():
    for y in ys:
        ax.plot(bx(186), y, "o", ms=4, color="w")
        ax.text(bx(176), y, name, fontsize=7, va="center", ha="left", color="w")
x0, x1, y0, y1 = PCB
ax.add_patch(Rectangle((bx(x1), y0), x1 - x0, y1 - y0, fc=(0.80, 0.91, 0.80), ec="k", lw=1.5))
ax.text(bx(270), 104, "distribution PCB", ha="center", fontsize=8)
for name, (x0, x1, y0, y1) in TERMS.items():
    ax.add_patch(Rectangle((bx(x1), y0), x1 - x0, y1 - y0, fc=(0.72, 0.78, 0.95), ec="k", lw=0.8))
    ax.text(bx((x0 + x1) / 2), (y0 + y1) / 2, name.split()[0], ha="center", va="center", fontsize=7)
x0, x1, y0, y1 = IEC
ax.add_patch(Rectangle((bx(x1), y0), x1 - x0, y1 - y0, fc="k"))
ax.text(bx(10), 47, "IEC inlet", ha="center", fontsize=8)
ax.add_patch(Circle((bx(EARTH_BOLT[0]), EARTH_BOLT[1]), 2.5, fc=C_PE, ec="k"))
ax.text(bx(EARTH_BOLT[0]) - 3, EARTH_BOLT[1] + 4, "earth bolt", fontsize=7, ha="right")
ax.add_patch(Circle((bx(BACK_EARTH[0]), BACK_EARTH[1]), 2.5, fc="none", ec=C_PE, lw=2))
ax.text(bx(BACK_EARTH[0]), BACK_EARTH[1] - 7, "back plate\nearth", fontsize=7, ha="center")
x0, x1, y0, y1 = BUTTON
ax.add_patch(Rectangle((bx(x1), y0), x1 - x0, y1 - y0, fc=(0.85, 0.3, 0.3), ec="k"))
ax.text(bx(279), 30, "button", ha="center", va="center", fontsize=8, color="w")
for b, (x, y) in HOLES.items():
    ax.add_patch(Circle((bx(x), y), 4, fc="w", ec="k", lw=1.2))
    ax.text(bx(x), y - 8, "hole %d" % b, ha="center", fontsize=7)

rows = []
for name, col, style, pts, note in CABLES:
    ax.plot([bx(x) for x, _ in pts], [y for _, y in pts], color=col, ls=style, lw=2.2,
            solid_capstyle="round")
    ln = length(pts)
    if name.startswith("Bitaxe"):
        used = ln + FRONT_PART
        rows.append((name, "%.0f mm behind + %.0f in front = %.0f of 300 mm" % (ln, FRONT_PART, used), note))
    elif "jumper" in name:
        rows.append((name, "~300 mm (removable back plate)", note))
    else:
        cut = math.ceil(ln * 1.25 / 50.0) * 50
        rows.append((name, "%.0f mm -> cut %d mm" % (ln, cut), note))
ax.set_xlim(-25, W + 10)
ax.set_ylim(-8, H + 6)
ax.set_aspect("equal")
ax.axis("off")
ax.text(bx(0) + 3, -6, "left flange (front view) = right here", fontsize=7, ha="left")

tx.axis("off")
tx.set_title("Rough lengths (path + 25 %, rounded up to 5 cm)", loc="left", fontsize=11)
y = 0.97
for name, val, note in rows:
    tx.text(0.0, y, name, fontsize=9, weight="bold", transform=tx.transAxes, va="top")
    tx.text(0.0, y - 0.03, val + ("   (" + note + ")" if note else ""), fontsize=8.5, transform=tx.transAxes, va="top")
    y -= 0.072
fig.tight_layout()
fig.savefig(OUT, dpi=110)
for r in rows:
    print(" | ".join(r))
print(OUT)
