"""Build the Trident mounting plate (3x Bitaxe Gamma) with the FreeCAD SheetMetal workbench.

Run headless:
    "C:\\Program Files\\FreeCAD 1.1\\bin\\freecadcmd.exe" build_plate.py

Outputs (next to this script):
    model/trident_plate.FCStd   parametric FreeCAD model (open in the GUI to inspect / edit)
    fab/trident_plate.step    folded 3D part, the file uploaded to JLCCNC sheet metal
    model/trident_plate_flat.dxf  flat pattern (unfolded), for checking
"""

import math
import os
import sys

import FreeCAD as App
import Part
import Sketcher

sys.path.append(os.path.join(os.environ["APPDATA"], "FreeCAD", "v1-1", "Mod", "sheetmetal"))
import SheetMetalBaseCmd  # noqa: E402
import SheetMetalCmd  # noqa: E402
import SheetMetalUnfoldCmd  # noqa: E402

V = App.Vector
HERE = os.path.dirname(os.path.abspath(__file__))

# ---------------------------------------------------------------- parameters (mm)
PLATE_X = 300.0          # outer size along X (incl. flanges)
PLATE_Y = 125.0          # outer size along Y (incl. flanges): PSU + cable holes below the top bend
                         # must fit below the top bend
THK = 1.5                # sheet thickness (aluminium 5052, powder coated)
BEND_R = 1.25            # inner bend radius = JLCCNC outer R (2.75 at t=1.5) - THK, see capabilities.md
DENSITY = 2.68e-3        # g/mm3, aluminium 5052
# The plate is used VERTICALLY (on a desk or on a wall), +Y = up, boards facing the viewer.
# FLANGE_SIDES: "left_right" = flanges on the short sides, top/bottom open (chimney for PSU heat,
# flanges are the feet on a desk / spacers to the wall); "top_bottom" = flanges on the long edges;
# "all" = tray with four flanges (mitred corners), vent slots in top and bottom flange.
FLANGE_SIDES = "all"
CORNER_GAP = 1.5         # gap between neighbouring flanges at the (mitred) corners, = THK: JLCCNC's
                         # bend angle tolerance (+1 deg) tilts a 50 mm flange by up to 0.9 mm; two
                         # tilted flanges close a mitre gap by ~1.2 mm (0.5 mm could clash, 2026-11-21)
RELIEF_W = THK           # bend relief slot width (SheetMetal default 0.8 < JLCCNC's 1 mm minimum)
RELIEF_D = 3.0           # bend relief depth, >= inner R + THK (2.75) so the bend can't tear
VENTS = True             # vent slots in the top/bottom flanges

# Test variants (e.g. to find out what JLCCNC's auto-quote rejects): environment variables
# TRIDENT_FLANGE_SIDES / TRIDENT_CORNER_GAP / TRIDENT_VENTS override the values above, and
# TRIDENT_VARIANT_STEP=<path> writes only that STEP file (main outputs stay untouched).
FLANGE_SIDES = os.environ.get("TRIDENT_FLANGE_SIDES", FLANGE_SIDES)
CORNER_GAP = float(os.environ.get("TRIDENT_CORNER_GAP", CORNER_GAP))
VENTS = os.environ.get("TRIDENT_VENTS", "1" if VENTS else "0") == "1"
VARIANT_STEP = os.environ.get("TRIDENT_VARIANT_STEP")
FLANGE_H = 50.0          # flange depth, bent backwards (room for the PSU behind the plate)
HOLE_D = 3.4             # M3 clearance; +0.2 for powder coating (~60-120 um per side)
# Boards: female M3 standoffs on the front, held by M3 screws from the back (plain holes).

# Bitaxe Gamma PCB (bitaxeorg/bitaxeGamma main, bitaxeGamma.kicad_pcb):
# board 56.54 x 99.76 mm, corner holes H1-H4 (MountingHole_3mm_Pad_Via).
# KiCad's B side is the board's FRONT (heatsink/fan, ESP32, display, barrel jack, USB-C) and faces
# up; KiCad's F side faces the plate and carries the ASIC, inductor L1 and the fan-mount screws
# (~7 mm, see BACK_PARTS_H and BITAXE_BACK_KEEPOUT).
# KiCad shows the board from the back, so X is mirrored here: coordinates below are seen from
# the FRONT, relative to the board's top-left corner, Y pointing down.
BOARD_W = 56.543
BOARD_H = 99.762
_KICAD_HOLES = [         # (x, y) in KiCad view (from the back)
    (3.619, 3.532),    # H2
    (53.046, 3.599),   # H1
    (3.516, 96.309),   # H4
    (53.113, 96.206),  # H3
]
BOARD_HOLES = [(BOARD_W - x, y) for x, y in _KICAD_HOLES]
# Barrel jack J1 (Tensility 54-00164), front side, opening to the board's RIGHT edge,
# centre 19.1 mm below the board top.
JACK_FROM_TOP = 19.1
BOARD_COUNT = 3

# Layout: boards centred vertically; MARGIN left of board 1, and RIGHT_RESERVE (plug + cable)
# right of each board; the three groups are spread evenly over the width.
MARGIN = 10.0
RIGHT_RESERVE = 19.0     # space right of each board for the angled plug and its cable
# Power cables: 30 cm pigtails with an angled 5.5 x 2.5 plug; the bare ends (with ferrules)
# go through the plate, so the hole only has to pass the cable (~4 mm). Estimated plug geometry
# (not measured): barrel axis ~18 mm above the plate (standoff 10 + PCB 1.6 + jack axis ~6.5);
# the elbow points DOWN along the board's right edge, cable leaves ~25 mm below the jack axis
# and bends (~15 mm radius) into the hole.
CABLE_HOLE_D = 8.0       # rubber grommet size "11mm" (hole 7.5-8, DO 6 for the 18 AWG ~6 mm cable, DK 11, panel <= 2 mm)
CABLE_HOLE_X = 7.0       # hole centre right of the board's right edge (elbow/cable axis)
CABLE_HOLE_BELOW_JACK = 40.0   # hole centre below the jack axis (elbow ~25 + bend ~15)
# Board standoffs: the back (facing the plate) carries the inductor and fan mount parts,
# ~7 mm tall (Kiu, measured on the board). 10 mm leaves ~3 mm to the plate.
STANDOFF_H = 10.0        # M3 standoff length between plate and PCB (Kiu: 10 is enough)
BACK_PARTS_H = 7.0       # tallest part on the board's back side
PCB_T = 1.6
PLUG_AXIS_Z = STANDOFF_H + PCB_T + 6.5   # barrel axis above the front plate (preview only)

# ---------------------------------------------------------------- model
doc = App.newDocument("trident_plate")

sk = doc.addObject("Sketcher::SketchObject", "PlateSketch")
# Sketch coordinates run from the plate corner (0,0); the sketch is shifted so the
# plate's centre sits on the model origin (easier to view and rotate in FreeCAD).
sk.Placement = App.Placement(V(-PLATE_X / 2, -PLATE_Y / 2, 0), App.Rotation())

corners = [V(0, 0, 0), V(PLATE_X, 0, 0), V(PLATE_X, PLATE_Y, 0), V(0, PLATE_Y, 0)]
for i in range(4):
    sk.addGeometry(Part.LineSegment(corners[i], corners[(i + 1) % 4]))
for i in range(4):
    sk.addConstraint(Sketcher.Constraint("Coincident", i, 2, (i + 1) % 4, 1))
sk.addConstraint(Sketcher.Constraint("Horizontal", 0))
sk.addConstraint(Sketcher.Constraint("Horizontal", 2))
sk.addConstraint(Sketcher.Constraint("Vertical", 1))
sk.addConstraint(Sketcher.Constraint("Vertical", 3))
sk.addConstraint(Sketcher.Constraint("Coincident", 0, 1, -1, 1))
sk.addConstraint(Sketcher.Constraint("DistanceX", 0, 1, 0, 2, PLATE_X))
sk.addConstraint(Sketcher.Constraint("DistanceY", 1, 1, 1, 2, PLATE_Y))

# Power supply Mean Well LRS-100-5 (datasheet drawing, +-1 mm): case 129 x 97 x 30 mm.
# (Previous candidate RS-100-5: 159 x 97 x 38, 2x M3 78 apart at 24 mm / 65 mm.)
# Mounted BEHIND the plate, standing on the bottom flange on its long side with the 3 side M3
# holes (that side is solid; the perforated side then faces up -> chimney). Its base plate faces
# the front plate with a small gap (board screw heads), no screws through the front plate.
# Terminals on the RIGHT end (front view): the 5 V output path to the distribution PCB, which
# goes right of the PSU, stays short; the 230 V wires from the IEC inlet (left flange) are longer.
# Side face, datasheet (3-M3, max. 5 mm deep -> M3 x 6 from below through the 1.5 mm flange):
# one hole 32 mm from the terminal end, 15 mm from the base face; two holes 109 mm from the
# terminal end, 6 and 24 mm from the base face. Check against the real PSU before ordering.
PSU_L, PSU_W, PSU_H = 129.0, 97.0, 30.0
PSU_X0 = 60.0                     # PSU left end from the plate's left edge (terminals at the right
                                  # end); left of it: IEC inlet + mains wiring, right: PCB space
PSU_Y0 = THK                      # stands on the bottom flange's inner face
PSU_FRONT_GAP = 14.0              # base face to the front plate: room for screw heads and wiring;
                                  # back face 3 mm before the back plate's lip plane; it goes in
                                  # straight through the bottom lip's gap
PSU_SIDE_HOLES = [(32.0, 15.0), (109.0, 6.0), (109.0, 24.0)]   # (from terminal end, from base face)
PSU_SCREW_D = HOLE_D              # M3 clearance through the bottom flange
PSU_HOLES = []                    # no PSU holes in the front plate any more
PSU_SPACER = 0.0
# Terminal block (datasheet drawing, Case No. 238A): 7 screws, 9.5 mm pitch, on the face towards
# the back opening, at the terminal end. The block reaches 14.7 mm in from the end and runs from
# 18.7 to 86.8 mm above the side with the 3 M3 holes (= the bottom side here). From the bottom up:
# pins 7/6 +V, 5/4 -V, 3 FG, 2 AC/N, 1 AC/L.
PSU_TERMINAL_W = 14.7
PSU_TERMINAL_Y = (18.7, 86.8)     # from the PSU's bottom side

# Distribution PCB (hardware/trident/trident.kicad_pcb) right of the PSU, parallel to the front
# plate on 2 M3 standoffs, parts facing the back opening (screw terminals reachable from behind).
# Seen from behind (back plate off) the board looks like the KiCad top view, turned by
# DIST_PCB_ROT. Seen from the front it is mirrored:
#   ROT 0:   plate x = A - KiCad x, plate y = B - KiCad y
#   ROT -90: plate x = A + KiCad y, plate y = B - KiCad x  (from behind: KiCad's top edge on the
#            right; J1/J2 (5 V in) face down to the PSU's DC terminals, J3-J5 face the PSU)
# Its 2 front-plate screws sit behind Bitaxe 3, so they can't be seen from the front.
DIST_PCB_ROT = -90
DIST_PCB_KICAD = (97.0, 44.0, 159.0, 121.0)          # Edge.Cuts x0, y0, x1, y1 (KiCad coordinates)
DIST_PCB_KICAD_HOLES = [(148.0, 66.0), (115.0, 66.0)]    # H1, H2 (board saved 2026-11-21, J7 moved)
DIST_PCB_H1_AT = (238.75, 58.0)       # where H1 lands on the plate: best of a 0.25 mm grid search,
                                      # both screw heads >= 6.8 mm from every limit below, board
                                      # clear of the button corner (x > 246.5, y < 44; 2026-11-21)
DIST_PCB_Z = 20.0                     # standoff length: front plate -> PCB
DIST_PCB_PARTS = [                    # KiCad courtyard boxes (x0, x1, y0, y1) and height (estimates)
    ("K1", 128.4, 141.5, 71.7, 101.1, 15.7), ("K2", 113.4, 126.5, 71.7, 101.1, 15.7),
    ("K3", 98.4, 111.5, 71.7, 101.1, 15.7),                       # relays G2RL-2
    ("J1", 143.4, 156.6, 71.9, 86.2, 21.6), ("J2", 143.4, 156.6, 46.9, 61.2, 21.6),
    ("J3", 128.4, 142.7, 46.9, 60.1, 21.6), ("J4", 113.4, 127.7, 46.9, 60.1, 21.6),
    ("J5", 98.4, 112.7, 46.9, 60.1, 21.6),     # screw terminals DORABO DB910-6.35-2P (C395872)
    ("F1", 134.5, 140.5, 61.4, 70.6, 1.0), ("F2", 119.5, 125.5, 61.4, 70.6, 1.0),
    ("F3", 104.5, 110.5, 61.4, 70.6, 1.0),                        # PTC fuses 2920
    ("U3", 114.8, 125.2, 108.3, 115.8, 2.0), ("U2", 147.2, 155.0, 109.5, 116.6, 2.0),
    ("J6", 147.3, 154.9, 96.4, 107.6, 6.0),                       # IDC 2x03 (SWD)
    ("J7", 127.3, 140.8, 107.9, 116.6, 6.6),                       # JST PH B4B-PH-SM4-TB (C160354) to the panel button
]
_h1x, _h1y = DIST_PCB_KICAD_HOLES[0]
if DIST_PCB_ROT == 0:
    DIST_PCB_A, DIST_PCB_B = DIST_PCB_H1_AT[0] + _h1x, DIST_PCB_H1_AT[1] + _h1y
elif DIST_PCB_ROT == -90:
    DIST_PCB_A, DIST_PCB_B = DIST_PCB_H1_AT[0] - _h1y, DIST_PCB_H1_AT[1] + _h1x
else:
    raise ValueError("DIST_PCB_ROT must be 0 or -90")


def dist_map(kx, ky):
    """KiCad point on the distribution PCB -> plate (x, y), seen from the front."""
    if DIST_PCB_ROT == 0:
        return DIST_PCB_A - kx, DIST_PCB_B - ky
    return DIST_PCB_A + ky, DIST_PCB_B - kx


def dist_box(x0, x1, y0, y1):
    """KiCad box -> plate box (x0, x1, y0, y1)."""
    pts = [dist_map(x, y) for x in (x0, x1) for y in (y0, y1)]
    return (min(p[0] for p in pts), max(p[0] for p in pts),
            min(p[1] for p in pts), max(p[1] for p in pts))


DIST_PCB_HOLES = [dist_map(kx, ky) for kx, ky in DIST_PCB_KICAD_HOLES]
# Parts on Bitaxe 3's back (KiCad F side, facing the plate), from bitaxeGamma.kicad_pcb, seen from
# the front relative to the board's top-left corner (x right, y down): a hidden screw head under
# the board has to keep clear of them (only 3 mm between plate and these parts).
BITAXE_BACK_KEEPOUT = [               # (x, y, half width, half height) incl. ~3 mm margin
    (7.64, 47.38, 5.0, 5.0), (49.04, 47.38, 5.0, 5.0),            # fan mounts H5/H8
    (7.64, 88.88, 5.0, 5.0), (49.04, 88.88, 5.0, 5.0),            # fan mounts H7/H6
    (33.44, 37.78, 9.0, 6.8),                                     # inductor L1
    (40.14, 30.08, 6.2, 7.0),                                     # ASIC
]

PSU_TOL = 1.0                     # datasheet tolerance +-1 mm
EARTH_HOLE_D = 4.5                # M4 earth bolt in the left flange (mask from powder coating)
EARTH_Y = 75.0                    # from the plate's bottom edge (above the IEC inlet)

# Back plate (separate flat part) closes the box: everything at 230 V is inside earthed metal.
# The top and bottom flanges get an inward lip at their back edge; the back plate screws onto
# the lips with M3 screws into M3 blind rivet nuts (Nietmuttern, body Ø4.8 x 9 mm, flat head),
# set by Kiu after delivery from the back-plate side (JLCCNC's online order offers no inserts).
# Both lips at full length leave only 88 mm between them for the 97 mm PSU (no way in, not even
# tilted). So one lip has a gap in front of the PSU (its width + margin): the BOTTOM lip
# (Kiu, 2026-11-21). The relief notches of the gap are then on the bottom flange, out of sight;
# the top lip (above the lettering) stays one piece, and the PSU goes straight in from behind to
# its place on the bottom flange, below the top lip's free edge.
LIP_L = 17.0                      # lip length (>= 8.5 for a second bend; room for the rivet nut)
LIP_END_GAP = 3.0                 # lip ends stay clear of the side flanges
LIP_PSU_MARGIN = 5.0              # lip gap = PSU width + this on each side
LIP_GAP_CENTRED = True            # gap centred in the lip (looks even); the PSU goes in there and
                                  # then slides sideways to PSU_X0 (its back face clears the lip)
PSU_IN_X = (PLATE_X - PSU_L) / 2 if LIP_GAP_CENTRED else PSU_X0   # where the PSU goes in
LIP_GAP_SIDE = -1                 # which lip has the PSU gap: -1 bottom, +1 top
BACK_SCREW_HOLE_D = 4.0           # back plate holes for the M3 screws: the rivet nut holes sit behind a
                                  # second bend (+-0.3 mm each), so Ø3.4 might not line up; use washers
NUT_HOLE_D = 5.1                  # rivet nut hole: Ø4.8 body + clearance + ~0.1/side powder coating
BACK_SCREW_X = [-120.0, 120.0]    # back plate screws, X from the centre (top + bottom lip each);
                                  # they must sit on the lip pieces left and right of the gap
BACK_T = THK
KEYHOLE_X = [-100.0, 100.0]       # wall-mount keyholes (X from centre), near the top
KEYHOLE_HEAD_D, KEYHOLE_SLOT_W, KEYHOLE_SLOT_L = 8.0, 4.0, 10.0
# Low vent slots in the back plate: air inlet when standing on a desk (bottom flange vents are
# then covered by the desk) -> chimney effect from the back plate up to the top flange vents.
BACK_VENTS = True
BACK_VENT_L = 25.0                # vertical slot length (same 3.5 mm width/pitch as the flanges)
BACK_VENT_GAP = 3.0               # gap above the bottom lip's free edge
# Earth point on the back plate: M4 bolt, short green-yellow jumper to the box's earth bolt
# (left flange). Mask from powder coating like the box's earth hole.
BACK_EARTH_XY = (-135.0, -PLATE_Y / 2 + EARTH_Y)   # near the left flange, same height as the
                                                   # box's earth hole (EARTH_Y from the bottom)

# Vent slots (obround) in the top and bottom flanges; <= 4 mm wide so fingers can't get in.
# Flange features (IEC, button, earth bolt, vents, lettering) are centred on the flange as seen
# from outside: front face of the plate (z = THK) to the back edge (Kiu, 2026-11-21; before,
# they were centred on the flat zone and sat 2 mm towards the back). Vents and lettering are as
# long as JLCCNC's slot-to-bend rule allows there (>= 6.0 mm, + margin).
FLANGE_ZC = (THK - (FLANGE_H - THK)) / 2          # visible middle of a flange's depth
SLOT_BEND_CLEAR = 6.25                             # slot edge -> bend (rule >= 6.0)
SLOT_L_MAX = 2 * (-FLANGE_ZC - (THK + BEND_R) - SLOT_BEND_CLEAR)   # symmetric about FLANGE_ZC
VENT_W, VENT_L, VENT_PITCH = 3.5, SLOT_L_MAX, 8.0

# Optional feet / standoffs for desk use: 4 holes in the bottom flange (2 near each end, one
# near the front bend, one near the lip bend). Lifts the box so the bottom vents work on a desk.
FOOT_HOLE_D = 4.5                 # M4 (rubber feet with M4 stud, or M3/M4 standoffs)
FOOT_X = 128.0                    # +- from the centre (replaces the vent slot there)


def add_hole(p, d):
    g = sk.addGeometry(Part.Circle(p, V(0, 0, 1), d / 2))
    sk.addConstraint(Sketcher.Constraint("Diameter", g, d))
    sk.addConstraint(Sketcher.Constraint("DistanceX", -1, 1, g, 3, p.x))
    sk.addConstraint(Sketcher.Constraint("DistanceY", -1, 1, g, 3, p.y))


GROUP_W = BOARD_W + RIGHT_RESERVE                       # board left edge .. reserve end
BOARD_PITCH = (PLATE_X - 2 * MARGIN - GROUP_W) / (BOARD_COUNT - 1)
top = PLATE_Y / 2 + BOARD_H / 2   # boards centred vertically
holes = []
cable_holes = []
boards = []
for b in range(BOARD_COUNT):
    left = MARGIN + b * BOARD_PITCH
    boards.append((b + 1, left, top))
    for hx, hy in BOARD_HOLES:
        p = V(left + hx, top - hy, 0)
        add_hole(p, HOLE_D)
        holes.append((b + 1, p))
    cable_y = top - JACK_FROM_TOP - CABLE_HOLE_BELOW_JACK
    p = V(left + BOARD_W + CABLE_HOLE_X, cable_y, 0)
    add_hole(p, CABLE_HOLE_D)
    cable_holes.append((b + 1, p))
psu_holes = []
for hx, hy in PSU_HOLES:
    p = V(PSU_X0 + hx, PSU_Y0 + hy, 0)
    add_hole(p, HOLE_D)
    psu_holes.append(p)
# distribution PCB standoff screws: must be hidden behind Bitaxe 3 (checked here)
b3_left, b3_top = boards[-1][1], boards[-1][2]
HEAD_R = 2.75                         # M3 button head radius
for hx, hy in DIST_PCB_HOLES:
    assert b3_left + HEAD_R + 2 < hx < b3_left + BOARD_W - HEAD_R - 2 and         b3_top - BOARD_H + HEAD_R + 2 < hy < b3_top - HEAD_R - 2, ("not hidden behind Bitaxe 3", hx, hy)
    for bx, by in BOARD_HOLES:        # Bitaxe 3's own standoffs
        assert math.hypot(hx - b3_left - bx, hy - b3_top + by) > 2 * HEAD_R + 2, ("Bitaxe standoff", hx, hy)
    for kx, ky, kw, kh in BITAXE_BACK_KEEPOUT:
        assert not (abs(hx - b3_left - kx) < kw + HEAD_R and abs(hy - b3_top + ky) < kh + HEAD_R),             ("Bitaxe back part", hx, hy, kx, ky)
    add_hole(V(hx, hy, 0), HOLE_D)

base = doc.addObject("Part::FeaturePython", "BaseWall")
SheetMetalBaseCmd.SMBaseBend(base, sk)
base.Thickness = THK
base.Radius = BEND_R
doc.recompute()


def flange_edges(shape):
    """The two outer edges on the back face (z=0) that get a flange (see FLANGE_SIDES)."""
    found = []
    for i, e in enumerate(shape.Edges):
        bb = e.BoundBox
        if abs(bb.ZMax) > 1e-6 or abs(bb.ZMin) > 1e-6:
            continue
        tb = (bb.XLength > PLATE_X - 1e-3 and bb.YLength < 1e-6
              and abs(abs(bb.YMin) - PLATE_Y / 2) < 1e-6)
        lr = (bb.YLength > PLATE_Y - 1e-3 and bb.XLength < 1e-6
              and abs(abs(bb.XMin) - PLATE_X / 2) < 1e-6)
        hit = {"top_bottom": tb, "left_right": lr, "all": tb or lr}[FLANGE_SIDES]
        if hit:
            found.append("Edge%d" % (i + 1))
    return found


edges = flange_edges(base.Shape)
assert len(edges) == (4 if FLANGE_SIDES == "all" else 2), edges

flange = doc.addObject("Part::FeaturePython", "Flanges")
SheetMetalCmd.SMBendWall(flange, base, edges)
flange.radius = BEND_R
flange.length = FLANGE_H
flange.angle = 90.0
flange.BendType = "Material Inside"   # keeps the outer footprint at PLATE_X x PLATE_Y
flange.LengthSpec = "Outer Sharp"     # FLANGE_H = total height incl. sheet
flange.AutoMiter = True               # mitre the corners where flanges meet
flange.minGap = CORNER_GAP
flange.reliefw = RELIEF_W
flange.reliefd = RELIEF_D
doc.recompute()

bb = flange.Shape.BoundBox
if bb.ZMax > THK + 1e-3:              # flanges went up: flip them down
    flange.invert = True
    doc.recompute()
    bb = flange.Shape.BoundBox

# ---------------------------------------------------------------- lips for the back plate
# Inward lips at the back edge of the top and bottom flange (second bend on those flanges),
# one SheetMetal bend per lip piece. gap1/gap2 are measured from the selected edge's first/last
# vertex. Pieces: (name, side +1 top / -1 bottom, x from, x to); None = edge end - LIP_END_GAP.
z_back = bb.ZMin
psu_x0 = -PLATE_X / 2 + PSU_IN_X - LIP_PSU_MARGIN          # lip gap, model x
psu_x1 = -PLATE_X / 2 + PSU_IN_X + PSU_L + LIP_PSU_MARGIN
LIP_PIECES = []
for _side, _n in sorted(((1, "LipTop"), (-1, "LipBottom")), key=lambda t: t[0] != LIP_GAP_SIDE):
    # the gap side first: SheetMetal measures gap1/gap2 wrongly on an edge that an earlier piece
    # on the SAME edge has already split (seen 2026-11-21); the span check below catches it
    if _side == LIP_GAP_SIDE:
        # on a split edge SheetMetal starts the second piece at the split point and only gap1
        # works; with the RIGHT piece first, the left one starts at the edge's original end
        # (bottom edge; the top edge worked left-first)
        _pcs = [(_n + "Left", _side, None, psu_x0), (_n + "Right", _side, psu_x1, None)]
        LIP_PIECES += _pcs[::-1] if _side < 0 else _pcs
    else:
        LIP_PIECES.append((_n, _side, None, None))
for _x in BACK_SCREW_X:               # rivet nuts must land on a lip piece, clear of the gap
    assert not (psu_x0 - NUT_HOLE_D / 2 - 4.5 < _x < psu_x1 + NUT_HOLE_D / 2 + 4.5), ("rivet nut in the lip gap", _x)
lip_feats = []
full_edge = {}                        # side -> x range of the unsplit back edge
sheet = flange
for name, side, xa, xb in LIP_PIECES:
    # the free back edge of the flange that holds this piece's whole range (after earlier pieces
    # the edge is split; take the longest edge that covers [xa, xb])
    cands = []
    for i, e in enumerate(sheet.Shape.Edges):
        eb = e.BoundBox
        if (eb.ZLength < 1e-6 and abs(eb.ZMin - z_back) < 1e-6 and eb.YLength < 1e-6
                and abs(eb.YMin - side * PLATE_Y / 2) < 1e-6 and eb.XLength > 20
                and (xa is None or eb.XMin <= xa <= eb.XMax - 20)
                and (xb is None or eb.XMin + 20 <= xb <= eb.XMax)):
            cands.append((eb.XLength, i, e))
    assert cands, name
    _, i, e = max(cands, key=lambda c: c[0])
    edge = (i, e)
    i, e = edge
    ex0, ex1 = full_edge.setdefault(side, (e.BoundBox.XMin, e.BoundBox.XMax))   # unsplit edge
    sa, sb = e.BoundBox.XMin, e.BoundBox.XMax                                    # this segment
    lo = ex0 + LIP_END_GAP if xa is None else xa
    hi = ex1 - LIP_END_GAP if xb is None else xb
    # SheetMetal (v0.8.27) doesn't measure gap1/gap2 the same way on every edge: on the unsplit
    # edge gap1 runs from its left end to the lip, gap2 from its right end; on an edge an earlier
    # piece has split (seen 2026-11-21) the lip came out as [segment end - gap2, segment start +
    # gap1]. Try the possible readings and keep the first one that puts the lip at [lo, hi].
    gap_tries = [(lo - ex0, ex1 - hi), (lo - sa, sb - hi), (hi - sa, sb - lo)]
    gap_tries += [(g2, g1) for g1, g2 in gap_tries]
    gap1, gap2 = gap_tries[0]
    lip = doc.addObject("Part::FeaturePython", name)
    SheetMetalCmd.SMBendWall(lip, sheet, ["Edge%d" % (i + 1)])
    lip.radius = BEND_R
    lip.reliefw = RELIEF_W
    lip.reliefd = RELIEF_D
    lip.length = LIP_L
    lip.angle = 90.0
    lip.BendType = "Material Inside"
    lip.LengthSpec = "Outer Sharp"
    lip.gap1, lip.gap2 = gap1, gap2
    doc.recompute()
    lb = lip.Shape.BoundBox
    if lb.YMax > PLATE_Y / 2 + 1e-3 or lb.YMin < -PLATE_Y / 2 - 1e-3 or lb.ZMin < z_back - 1e-3:
        lip.invert = True                       # went outwards: flip
        doc.recompute()
        lb = lip.Shape.BoundBox
    assert abs(lb.YMax) <= PLATE_Y / 2 + 1e-3 and lb.ZMin > z_back - 1e-3, (name, lb)

    def _lip_span():
        """x range of the material this piece added (the lip itself, without bend reliefs)."""
        sols = [sl for sl in lip.Shape.cut(sheet.Shape).Solids if sl.Volume > 200]
        return (min(sl.BoundBox.XMin for sl in sols), max(sl.BoundBox.XMax for sl in sols)) if sols else (0, 0)
    span = _lip_span()
    for g1, g2 in gap_tries[1:]:
        if abs(span[0] - lo) <= 0.5 and abs(span[1] - hi) <= 0.5:
            break
        if min(g1, g2) < 0:
            continue
        lip.gap1, lip.gap2 = g1, g2
        doc.recompute()
        span = _lip_span()
    assert abs(span[0] - lo) <= 0.5 and abs(span[1] - hi) <= 0.5, (name, span, lo, hi)
    sheet.Visibility = False
    lip_feats.append(lip)
    sheet = lip                         # last sheet metal feature before the cut-outs
lips = sheet

# ---------------------------------------------------------------- IEC inlet in the left flange
# IEC C14 inlet HCTL DB-14-13P (LCSC C2885801), screw mount. Datasheet panel cut-out:
# 26.9 x 19.2 mm, corners R3, 2x Ø3.5 holes 40 mm apart; flange 49.5 x 22.5, 18.5 deep behind
# the panel. Mounted upright (26.9 along Y = up), near the lower edge, centred in the flat part
# of the flange depth. Cut-out sizes include ~0.2 mm for powder coating.
IEC_CUT_H, IEC_CUT_W = 27.1, 19.4     # along Y (up) x along Z (depth)
IEC_CUT_R = 3.0                       # corner radius
IEC_SCREW_PITCH = 40.0
IEC_SCREW_D = 3.7                     # Ø3.5 + coating
IEC_FLANGE = (49.5, 22.5)             # front flange (preview only)
IEC_CENTRE_Y = 30.0                   # from the plate's bottom edge
IEC_BODY_DEPTH = 18.5                 # inlet body behind the panel (preview only)
iec_z = FLANGE_ZC                                  # depth of all flange features (see FLANGE_ZC)
iec_y = -PLATE_Y / 2 + IEC_CENTRE_Y
fx = -PLATE_X / 2                     # outer face of the left flange
cutter = Part.makeBox(10, IEC_CUT_H, IEC_CUT_W, V(fx - 5, iec_y - IEC_CUT_H / 2, iec_z - IEC_CUT_W / 2))
cutter = cutter.makeFillet(IEC_CUT_R, [e for e in cutter.Edges            # round the corners
                                       if e.BoundBox.XLength > 9 and e.BoundBox.YLength < 1e-6])
for dy in (-IEC_SCREW_PITCH / 2, IEC_SCREW_PITCH / 2):
    cutter = cutter.fuse(Part.makeCylinder(IEC_SCREW_D / 2, 10, V(fx - 5, iec_y + dy, iec_z), V(1, 0, 0)))

# Panel push button KD2-21 / "K2-22" (Yueqing Daier, square, latching SDPDT, LED), drawing from
# Kiu 2026-11-21: panel cut-out 17.2 x 17.2, bezel 18.8 square ~5 mm in front of the panel, body
# 29 mm behind the panel, 21 mm across its snap springs. In the RIGHT flange at the IEC inlet's
# height and depth (symmetry), wired to J7 on the distribution PCB.
BTN_CUT = 17.4                        # 17.2 + ~0.2 for powder coating
BTN_CUT_R = 0.5                       # small corner radius (laser)
BTN_BEZEL, BTN_FRONT = 18.8, 5.0      # bezel square, height in front of the panel (preview)
BTN_BODY, BTN_DEPTH = 21.0, 29.0      # body incl. snap springs, depth behind the panel (preview)
BTN_WIRES = 10.0                      # room for the soldered tabs and wires behind the body
bx_r = PLATE_X / 2                    # outer face of the right flange
btn_cut = Part.makeBox(10, BTN_CUT, BTN_CUT, V(bx_r - 5, iec_y - BTN_CUT / 2, iec_z - BTN_CUT / 2))
btn_cut = btn_cut.makeFillet(BTN_CUT_R, [e for e in btn_cut.Edges
                                         if e.BoundBox.XLength > 9 and e.BoundBox.YLength < 1e-6])

ox, oy = -PLATE_X / 2, -PLATE_Y / 2   # plate corner in model coordinates
cuts = [cutter, btn_cut]
# earth bolt (M4) in the left flange
cuts.append(Part.makeCylinder(EARTH_HOLE_D / 2, 10, V(fx - 5, oy + EARTH_Y, iec_z), V(1, 0, 0)))
# rivet nut holes in the lips (back plate screws), centred in the lip's flat zone
lip_flat_inner = PLATE_Y / 2 - LIP_L                    # lip's free edge
lip_flat_outer = PLATE_Y / 2 - THK - BEND_R             # where the lip bend starts
lip_hole_y = (lip_flat_inner + lip_flat_outer) / 2
back_screws = [V(x, s * lip_hole_y, 0) for x in BACK_SCREW_X for s in (1, -1)]
for p in back_screws:
    cuts.append(Part.makeCylinder(NUT_HOLE_D / 2, 10, V(p.x, p.y, z_back - 5), V(0, 0, 1)))


def vent_slot(x, y_face):
    """Obround slot through a top/bottom flange, long along the depth (Z)."""
    straight = VENT_L - VENT_W
    s = Part.makeBox(VENT_W, 10, straight, V(x - VENT_W / 2, y_face - 5, iec_z - straight / 2))
    for z in (iec_z - straight / 2, iec_z + straight / 2):
        s = s.fuse(Part.makeCylinder(VENT_W / 2, 10, V(x, y_face - 5, z), V(0, 1, 0)))
    return s


# ---- "TRIDENT" lettering in the top flange (Kiu, 2026-11-21): stencil letters in Bahnschrift,
# cut out whole, the "I" a square-cut trident with pointed prongs; the inside of R and D is held
# by 2 mm bridges. Readable from above with the front towards you. Geometry in lettering.py
# (shared with render_lettering_proposals.py): every part >= ~1 mm wide, >= TEXT_MIN_GAP metal
# between all openings. Bahnschrift comes with Windows (C:\Windows\Fonts, not in the project).
import sys
sys.path.insert(0, HERE)
import lettering

TEXT = "TRIDENT"
TEXT_TRIDENT_AT = 2                   # the "I"
TEXT_FONT = lettering.BAHNSCHRIFT
TEXT_H = SLOT_L_MAX                   # cap height (= the trident's height)
TEXT_BRIDGE = 2.0                     # stencil bridges
TEXT_MIN_GAP = lettering.MIN_WEB      # min metal between any two openings (JLCCNC: 1 mm)
TEXT_MARGIN = 6.0                     # no vent slots this close to the text


class _BB:
    def __init__(self, b):
        self.XMin, self.YMin, self.XMax, self.YMax = b


def text_slots(text, height):
    """Faces (in XY, centred on the origin) of the stencil lettering.
    Returns (faces, text bounding box, narrowest metal web)."""
    letters = lettering.word(text, TEXT_FONT, height, trident_index=TEXT_TRIDENT_AT,
                             tkw=lettering.TRIDENT_F3)
    kept = [p.simplify(0.03) for p in lettering.stencil(letters, bridge=TEXT_BRIDGE)]
    min_web, _ = lettering.metrics(kept)

    def to_face(p):
        def wire(coords):
            v = [V(x, y, 0) for x, y in coords]
            return Part.makePolygon(v if v[0] == v[-1] else v + [v[0]])
        fc = Part.Face(wire(p.exterior.coords))
        for h in p.interiors:
            fc = fc.cut(Part.Face(wire(h.coords)))
        return fc

    return [to_face(p) for p in kept], _BB(letters.bounds), min_web


text_x0 = text_x1 = 0.0
text_pieces = 0
if TEXT:
    z_front = -(THK + BEND_R)                      # end of the front bend
    z_lip = z_back + THK + BEND_R                  # start of the lip bend
    text_zc = FLANGE_ZC
    pcs, tbb, text_min_web = text_slots(TEXT, TEXT_H)
    text_x0, text_x1 = tbb.XMin - TEXT_MARGIN, tbb.XMax + TEXT_MARGIN
    rot = App.Placement(V(0, PLATE_Y / 2 - 5, text_zc), App.Rotation(V(1, 0, 0), -90))  # (x,y)->(x,-z)
    for pf in pcs:
        g = pf.copy(); g.Placement = rot.multiply(g.Placement)
        cuts.append(g.extrude(V(0, 10, 0)))
    text_pieces = len(pcs)

# foot holes: rows as close to the bends as the 4.5 mm hole-to-bend rule allows
z_front_flat = -(THK + BEND_R)                    # end of the front bend (bottom flange)
z_lip_flat = z_back + THK + BEND_R                # start of the lip bend
foot_z = [z_front_flat - 4.5 - FOOT_HOLE_D / 2 - 0.5, z_lip_flat + 4.5 + FOOT_HOLE_D / 2 + 0.5]
feet = [V(s * FOOT_X, -PLATE_Y / 2, z) for s in (-1, 1) for z in foot_z]
for p in feet:
    cuts.append(Part.makeCylinder(FOOT_HOLE_D / 2, 10, V(p.x, p.y - 5, p.z), V(0, 1, 0)))
# PSU screw holes in the bottom flange (M3 x 6 from below into the PSU's side face)
psu_term_x = -PLATE_X / 2 + PSU_X0 + PSU_L          # terminal end (right)
psu_bottom = [V(psu_term_x - hx, -PLATE_Y / 2, -(PSU_FRONT_GAP + hz)) for hx, hz in PSU_SIDE_HOLES]
for p in psu_bottom:
    cuts.append(Part.makeCylinder(PSU_SCREW_D / 2, 10, V(p.x, p.y - 5, p.z), V(0, 1, 0)))

vents = 0
if VENTS and FLANGE_SIDES in ("all", "top_bottom"):
    n = int((PLATE_X - 24.0) / VENT_PITCH) + 1
    xs = [(i - (n - 1) / 2) * VENT_PITCH for i in range(n)]          # symmetric about the centre
    for x in xs:
        if not (text_x0 - VENT_W / 2 <= x <= text_x1 + VENT_W / 2):   # keep clear of the text
            cuts.append(vent_slot(x, PLATE_Y / 2)); vents += 1
        if all(abs(x - p.x) > VENT_W / 2 + FOOT_HOLE_D / 2 + 1.5 for p in feet + psu_bottom):  # clear of holes
            cuts.append(vent_slot(x, -PLATE_Y / 2)); vents += 1
cutter = cuts[0].fuse(cuts[1:]).removeSplitter()
iec_tool = doc.addObject("Part::Feature", "IecCutTool")
iec_tool.Shape = cutter
iec_tool.Visibility = False
part = doc.addObject("Part::Cut", "Plate")   # the finished part (exported)
part.Base = sheet
part.Tool = iec_tool
doc.recompute()
# GUI colour of the box and back plate: the planned powder coat, JLCCNC Yellow glossy (2026-11-21); the
# grey/dark parts behind the vents, lettering and cut-outs show through
BOX_COLOUR = (0.94, 0.78, 0.00)       # JLCCNC powder coat "Yellow glossy", sampled from their swatch photo
sheet.Visibility = False

# ---------------------------------------------------------------- unfold
front = [(f.Area, i) for i, f in enumerate(part.Shape.Faces)
         if f.BoundBox.ZLength < 1e-6 and abs(f.BoundBox.ZMax - THK) < 1e-6]
top_face = "Face%d" % (max(front)[1] + 1)   # largest face on the front side
unfold = doc.addObject("Part::FeaturePython", "Unfold")
SheetMetalUnfoldCmd.SMUnfold(unfold, part, [top_face])
doc.recompute()

# ---------------------------------------------------------------- back plate (second part)
# Flat sheet, same outline as the box, lies on the lips from behind. 4x M3 screws into the
# rivet nuts in the lips; 2 keyholes for wall mounting (head below the lip, slot upwards).
back = Part.makeBox(PLATE_X, PLATE_Y, BACK_T, V(ox, oy, z_back - BACK_T))
for p in back_screws:
    back = back.cut(Part.makeCylinder(BACK_SCREW_HOLE_D / 2, 10, V(p.x, p.y, z_back - 5), V(0, 0, 1)))
key_y = PLATE_Y / 2 - LIP_L - 5.0 - KEYHOLE_SLOT_L - KEYHOLE_HEAD_D / 2   # head well below the lip
for x in KEYHOLE_X:
    kh = Part.makeCylinder(KEYHOLE_HEAD_D / 2, 10, V(x, key_y, z_back - 5), V(0, 0, 1))
    kh = kh.fuse(Part.makeBox(KEYHOLE_SLOT_W, KEYHOLE_SLOT_L, 10,
                              V(x - KEYHOLE_SLOT_W / 2, key_y, z_back - 5)))
    kh = kh.fuse(Part.makeCylinder(KEYHOLE_SLOT_W / 2, 10, V(x, key_y + KEYHOLE_SLOT_L, z_back - 5), V(0, 0, 1)))
    back = back.cut(kh)
back = back.cut(Part.makeCylinder(EARTH_HOLE_D / 2, 10, V(BACK_EARTH_XY[0], BACK_EARTH_XY[1], z_back - 5), V(0, 0, 1)))
back_vents = 0
if BACK_VENTS:
    vy0 = -PLATE_Y / 2 + LIP_L + BACK_VENT_GAP + VENT_W / 2      # above the bottom lip
    vy1 = vy0 + BACK_VENT_L - VENT_W
    vcuts = []
    for i in range(int((PLATE_X - 24.0) / VENT_PITCH) + 1):
        x = ox + 12.0 + i * VENT_PITCH
        if x > PLATE_X / 2 - 12.0:
            break
        if any(abs(x - kx) < KEYHOLE_HEAD_D for kx in KEYHOLE_X) and vy1 > key_y - KEYHOLE_HEAD_D:
            continue
        s = Part.makeBox(VENT_W, vy1 - vy0, 10, V(x - VENT_W / 2, vy0, z_back - 5))
        for y in (vy0, vy1):
            s = s.fuse(Part.makeCylinder(VENT_W / 2, 10, V(x, y, z_back - 5), V(0, 0, 1)))
        vcuts.append(s)
    back = back.cut(vcuts[0].fuse(vcuts[1:]))
    back_vents = len(vcuts)
back = back.removeSplitter()
back_obj = doc.addObject("Part::Feature", "BackPlate")
back_obj.Shape = back
back_obj.addProperty("App::PropertyColor", "PreviewColor", "Preview", "GUI colour")
back_obj.PreviewColor = BOX_COLOUR
clash = back.common(part.Shape).Volume   # must be 0: back plate only touches the lips

# ---------------------------------------------------------------- Bitaxe stand-ins (preview only)
# Simple boxes so the assembly can be judged in FreeCAD. Not part of the STEP/DXF export.
# Group "BitaxePreview": select it and press Space to hide/show. Colours are applied in the
# GUI by watch_reload.FCMacro from each object's PreviewColor property.
# Positions are seen from the board FRONT, (x0, y0, x1, y1) from the board's top-left corner,
# from the KiCad file (mirrored) and the front photo; heights are estimates.
STANDOFF_D = 5.5
FAKE_PARTS = [
    # name,        (x0,    y0,    x1,    y1),    z0,   height, colour
    ("Heatsink",   (4.15,  43.91, 52.55, 92.31), 0.0,  14.1, (0.80, 0.80, 0.82)),
    ("Fan",        (8.35,  48.11, 48.35, 88.11), 14.1, 10.0, (0.08, 0.08, 0.08)),
    ("BarrelJack", (41.45, 12.35, 56.65, 25.85), 0.0,  11.0, (0.12, 0.12, 0.12)),
    ("UsbC",       (49.20, 31.27, 56.54, 40.21), 0.0,  3.2,  (0.75, 0.75, 0.75)),
    ("Esp32",      (7.50,  15.50, 24.50, 34.00), 0.0,  3.1,  (0.70, 0.70, 0.72)),
    ("Display",    (9.60,  0.50,  45.90, 12.00), 0.0,  10.0, (0.10, 0.20, 0.55)),
]

OFF = V(-PLATE_X / 2, -PLATE_Y / 2, 0)   # sketch frame -> model frame
pcb_z = THK + STANDOFF_H


def fake(name, shapes, colour):
    obj = doc.addObject("Part::Feature", name)
    obj.Shape = Part.makeCompound(shapes)
    obj.addProperty("App::PropertyColor", "PreviewColor", "Preview", "GUI colour")
    obj.PreviewColor = colour
    preview.addObject(obj)


preview = doc.addObject("App::DocumentObjectGroup", "BitaxePreview")
pcbs, standoffs, plugs = [], [], []
parts = {n: [] for n, *_ in FAKE_PARTS}
for b, left, t in boards:
    corner = OFF + V(left, t - BOARD_H, pcb_z)
    pcbs.append(Part.makeBox(BOARD_W, BOARD_H, PCB_T, corner))
    for hx, hy in BOARD_HOLES:
        standoffs.append(Part.makeCylinder(STANDOFF_D / 2, STANDOFF_H, OFF + V(left + hx, t - hy, THK)))
    for n, (x0, y0, x1, y1), z0, h, _ in FAKE_PARTS:
        parts[n].append(Part.makeBox(x1 - x0, y1 - y0, h, OFF + V(left + x0, t - y1, pcb_z + PCB_T + z0)))
    # angled power plug (estimate): housing at the jack, elbow pointing down, cable into the hole
    jx, jy, az = left + BOARD_W, t - JACK_FROM_TOP, THK + PLUG_AXIS_Z
    hx, hy = jx + CABLE_HOLE_X, jy - CABLE_HOLE_BELOW_JACK
    plugs.append(Part.makeBox(12, 10, 10, OFF + V(jx, jy - 5, az - 5)))                       # housing
    plugs.append(Part.makeBox(9, 25, 9, OFF + V(hx - 4.5, jy - 25, az - 4.5)))                # elbow arm
    plugs.append(Part.makeCylinder(2.0, CABLE_HOLE_BELOW_JACK - 25, OFF + V(hx, hy, az), V(0, 1, 0)))
    plugs.append(Part.makeCylinder(2.0, az + 8, OFF + V(hx, hy, -8)))                         # through the hole
psu_front = -PSU_FRONT_GAP                  # PSU base face (plate's inner face at z=0)
psu_box = Part.makeBox(PSU_L, PSU_W, PSU_H, OFF + V(PSU_X0, PSU_Y0, psu_front - PSU_H))
# terminal block: right end, on the face towards the back opening (screws reachable from behind)
terminals = Part.makeBox(PSU_TERMINAL_W, PSU_TERMINAL_Y[1] - PSU_TERMINAL_Y[0], 4,
                         OFF + V(PSU_X0 + PSU_L - PSU_TERMINAL_W, PSU_Y0 + PSU_TERMINAL_Y[0],
                                 psu_front - PSU_H - 0.5))
# distribution PCB: board outline from KiCad (mirrored), parts towards the back opening
kx0, ky0, kx1, ky1 = DIST_PCB_KICAD
dist_x0, dist_x1, dist_y0, dist_y1 = dist_box(kx0, kx1, ky0, ky1)
pcb_space = Part.makeBox(dist_x1 - dist_x0, dist_y1 - dist_y0, 1.6,
                         OFF + V(dist_x0, dist_y0, -DIST_PCB_Z - 1.6))
for hx, hy in DIST_PCB_HOLES:
    pcb_space = pcb_space.cut(Part.makeCylinder(1.6, 5, OFF + V(hx, hy, -DIST_PCB_Z - 3)))
    standoffs.append(Part.makeCylinder(STANDOFF_D / 2, DIST_PCB_Z, OFF + V(hx, hy, -DIST_PCB_Z)))
dist_parts = []
for _, x0, x1, y0, y1, h in DIST_PCB_PARTS:
    px0, px1, py0, py1 = dist_box(x0, x1, y0, y1)
    dist_parts.append(Part.makeBox(px1 - px0, py1 - py0, h, OFF + V(px0, py0, -DIST_PCB_Z - 1.6 - h)))
iec_body = Part.makeBox(IEC_BODY_DEPTH, IEC_CUT_H - 2, IEC_CUT_W - 2,
                        V(fx + THK, iec_y - (IEC_CUT_H - 2) / 2, iec_z - (IEC_CUT_W - 2) / 2))
iec_flange = Part.makeBox(3, IEC_FLANGE[0], IEC_FLANGE[1],
                          V(fx - 3, iec_y - IEC_FLANGE[0] / 2, iec_z - IEC_FLANGE[1] / 2))
fake("IecInlet", [iec_body, iec_flange], (0.12, 0.12, 0.12))
btn_bezel = Part.makeBox(BTN_FRONT, BTN_BEZEL, BTN_BEZEL,
                         V(bx_r, iec_y - BTN_BEZEL / 2, iec_z - BTN_BEZEL / 2))
btn_body = Part.makeBox(BTN_DEPTH, BTN_BODY, BTN_BODY,
                        V(bx_r - THK - BTN_DEPTH, iec_y - BTN_BODY / 2, iec_z - BTN_BODY / 2))
btn_wires = Part.makeBox(BTN_WIRES, BTN_BODY, BTN_BODY,
                         V(bx_r - THK - BTN_DEPTH - BTN_WIRES, iec_y - BTN_BODY / 2, iec_z - BTN_BODY / 2))
fake("Button", [btn_bezel, btn_body], (0.75, 0.10, 0.10))
fake("Button_WireRoom", [btn_wires], (1.0, 0.75, 0.75))
fake("PSU_LRS100", [psu_box], (0.62, 0.64, 0.66))
fake("DistributionPCB", [pcb_space], (0.20, 0.55, 0.30))
fake("DistributionPCB_Parts", dist_parts, (0.25, 0.30, 0.60))
fake("PSU_Terminals", [terminals], (0.15, 0.35, 0.15))
fake("Standoffs", standoffs, (0.85, 0.68, 0.30))
fake("PCBs", pcbs, (0.10, 0.10, 0.16))
fake("PowerPlugs", plugs, (0.15, 0.15, 0.15))
for n, _, _, _, colour in FAKE_PARTS:
    fake(n, parts[n], colour)
doc.recompute()

# ---------------------------------------------------------------- export
out_fcstd = os.path.join(HERE, "model", "trident_plate.FCStd")
out_step = os.path.join(HERE, "fab", "trident_plate.step")
out_dxf = os.path.join(HERE, "model", "trident_plate_flat.dxf")

if VARIANT_STEP:                      # test variant: only the STEP, nothing else touched
    part.Shape.exportStep(VARIANT_STEP)
    fb = max(unfold.Shape.Faces, key=lambda f: f.Area).BoundBox
    print("RESULT variant %s: flanges=%s gap=%.1f vents=%d flat %.1f x %.1f valid %s"
          % (os.path.basename(VARIANT_STEP), FLANGE_SIDES, CORNER_GAP, vents,
             fb.XLength, fb.YLength, part.Shape.isValid()))
    sys.stdout.flush()
    sys.exit(0)
if os.path.exists(out_fcstd):
    os.remove(out_fcstd)  # no .FCBak backup files; the script is the master copy
# Flat pattern for viewing: a static copy of the unfold, placed below the folded plate (the Unfold
# object itself lies exactly on the plate and stays hidden).
flat_view = doc.addObject("Part::Feature", "FlatPatternView")
# below the box with a 40 mm gap, measured from the real extents (the old fixed offset of
# PLATE_Y + 40 ignored the flat pattern's size, so it overlapped the box)
_fb = unfold.Shape.BoundBox
flat_view.Shape = unfold.Shape.translated(V(0, -PLATE_Y / 2 - 40 - _fb.YMax, 0))
flat_view.addProperty("App::PropertyColor", "PreviewColor", "Preview", "GUI colour")
flat_view.PreviewColor = (0.55, 0.70, 0.85)

# What Kiu looks at: a static copy of the finished box ("Box", with all cut-outs) and of the flat
# pattern. All parametric steps (each one a complete box, the earlier ones without cut-outs) go
# into the hidden group "Construction": shown together with the finished part they lie exactly
# on it and fill its holes, and SheetMetal's view providers switch them on and off by themselves
# (Kiu, 2026-11-21). Exports still come from Plate / Unfold.
box_view = doc.addObject("Part::Feature", "Box")
box_view.Shape = part.Shape.copy()
box_view.addProperty("App::PropertyColor", "PreviewColor", "Preview", "GUI colour")
box_view.PreviewColor = BOX_COLOUR
construction = doc.addObject("App::DocumentObjectGroup", "Construction")
for obj in [sk, base, flange] + lip_feats + [iec_tool, part, unfold]:
    construction.addObject(obj)
    obj.Visibility = False
construction.Visibility = False
# Default visibility in the GUI (the reload macro keeps what Kiu toggles on the display objects).
for obj in [box_view, preview] + list(preview.Group):     # same as DEFAULT_VISIBLE in the macro
    obj.Visibility = True
for obj in [flat_view, back_obj]:
    obj.Visibility = False
doc.saveAs(out_fcstd)
part.Shape.exportStep(out_step)
back.exportStep(os.path.join(HERE, "fab", "trident_backplate.step"))
# cover STL for printing: back wall on the bed (open side up), moved to the origin

flat = unfold.Shape
flat_face = max(flat.Faces, key=lambda f: f.Area)
try:
    import importDXF
    tmp = doc.addObject("Part::Feature", "FlatOutline")
    tmp.Shape = Part.Compound(flat_face.Edges)
    importDXF.export([tmp], out_dxf)
    doc.removeObject(tmp.Name)
except Exception as exc:  # pragma: no cover
    print("DXF export failed:", exc)

fb = flat_face.BoundBox
print("RESULT folded bbox  %.2f x %.2f x %.2f  (z %.2f..%.2f)" % (bb.XLength, bb.YLength, bb.ZLength, bb.ZMin, bb.ZMax))
print("RESULT flat bbox    %.2f x %.2f" % (fb.XLength, fb.YLength))
print("RESULT volume %.1f mm3, mass ~ %.0f g" % (part.Shape.Volume, part.Shape.Volume * DENSITY))
print("RESULT holes", len(holes), "valid", part.Shape.isValid())
print("RESULT flange features centred at depth %.2f; vents/lettering %.2f mm long: %.2f mm to the front bend, %.2f mm to the lip bend (>= 6.0)"
      % (-FLANGE_ZC, SLOT_L_MAX, -FLANGE_ZC - SLOT_L_MAX / 2 - (THK + BEND_R),
         (FLANGE_H - THK) - (THK + BEND_R) - (-FLANGE_ZC + SLOT_L_MAX / 2)))
print("RESULT text pieces %d (narrowest web %.2f mm, >= %.1f), back plate vents %d" % (text_pieces, text_min_web if TEXT else 0, TEXT_MIN_GAP, back_vents))
print("RESULT vents %d, back plate clash with box %.3f mm3, valid %s, mass ~ %.0f g"
      % (vents, clash, back.isValid(), back.Volume * DENSITY))
print("RESULT standoffs %.1f mm, back parts %.1f mm -> clearance to plate %.1f mm" % (STANDOFF_H, BACK_PARTS_H, STANDOFF_H - BACK_PARTS_H))
print("RESULT board pitch %.2f, gap between boards %.2f" % (BOARD_PITCH, BOARD_PITCH - BOARD_W))
for b, left, t in boards:
    print("RESULT board%d  x %.2f..%.2f  y %.2f..%.2f (from plate corner)" % (b, left, left + BOARD_W, t - BOARD_H, t))
for b, p in holes:
    print("RESULT hole board%d  x=%.3f y=%.3f (from plate corner)" % (b, p.x, p.y))
for b, p in cable_holes:
    print("RESULT cable hole board%d  x=%.2f y=%.2f d=%.1f" % (b, p.x, p.y, CABLE_HOLE_D))
for p in psu_bottom:
    print("RESULT psu screw (bottom flange) x=%.2f z=%.2f (model)" % (p.x, p.z))
print("RESULT PSU x %.1f..%.1f y %.1f..%.1f (from plate corner), gap behind it %.1f mm, PCB space right: %.1f mm wide"
      % (PSU_X0, PSU_X0 + PSU_L, PSU_Y0, PSU_Y0 + PSU_W, FLANGE_H - THK - PSU_FRONT_GAP - PSU_H,
         PLATE_X - THK - (PSU_X0 + PSU_L)))
# fitting the PSU (before the distribution PCB): straight in from behind through the lip gap at
# PSU_IN_X, then sideways at its final depth to PSU_X0. The swept volumes must not touch the box
# (the PSU may rest on the bottom flange's inner face).
_sweep_in = Part.makeBox(PSU_L, PSU_W - 0.02, PSU_H + 80,
                         OFF + V(PSU_IN_X, PSU_Y0 + 0.01, psu_front - PSU_H - 80))
_xa, _xb = min(PSU_IN_X, PSU_X0), max(PSU_IN_X, PSU_X0)
_sweep_side = Part.makeBox(_xb - _xa + PSU_L, PSU_W - 0.02, PSU_H,
                           OFF + V(_xa, PSU_Y0 + 0.01, psu_front - PSU_H))
_top_lip_edge = PLATE_Y - THK - LIP_L if LIP_GAP_SIDE < 0 else None
print("RESULT PSU fitting: in from behind at x %.1f..%.1f, clash %.1f mm3; slide %.1f mm to x %.1f, clash %.1f mm3%s"
      % (PSU_IN_X, PSU_IN_X + PSU_L, _sweep_in.common(part.Shape).Volume, PSU_IN_X - PSU_X0, PSU_X0,
         _sweep_side.common(part.Shape).Volume,
         "" if _top_lip_edge is None else "; %.1f mm below the top lip's edge" % (_top_lip_edge - PSU_Y0 - PSU_W)))

# distribution PCB: placement, gaps, terminal heights next to the PSU's, collisions
nuts = [Part.makeCylinder(2.4, 9 + THK, V(nx, ny, -(FLANGE_H - THK)), V(0, 0, 1))
        for nx in BACK_SCREW_X for ny in (lip_hole_y, -lip_hole_y)]
dist_all = Part.makeCompound([pcb_space] + dist_parts)
coll = {n: sum(dist_all.common(sh).Volume for sh in shs) for n, shs in
        (("box", [part.Shape]), ("PSU", [psu_box]), ("back plate", [back]), ("rivet nuts", nuts))}
print("RESULT dist PCB x %.1f..%.1f y %.1f..%.1f: gap to PSU %.1f, right flange %.1f, bottom flange %.1f, top lip %.1f mm"
      % (dist_x0, dist_x1, dist_y0, dist_y1, dist_x0 - PSU_X0 - PSU_L, PLATE_X - THK - dist_x1,
         dist_y0 - THK, PLATE_Y - THK - LIP_L - dist_y1))
print("RESULT dist PCB holes " + ", ".join("(%.1f, %.1f)" % h for h in DIST_PCB_HOLES) + " hidden behind Bitaxe 3")
print("RESULT dist PCB collisions " + ", ".join("%s %.1f mm3" % kv for kv in coll.items()))
btn_all = Part.makeCompound([btn_body, btn_wires])
btn_coll = {n: btn_all.common(sh).Volume for n, sh in
            (("box", part.Shape), ("PSU", psu_box), ("dist PCB", dist_all), ("back plate", back))}
_bc_y0, _bc_z0 = iec_y - BTN_CUT / 2 + PLATE_Y / 2, iec_z - BTN_CUT / 2
print("RESULT button cut-out %.1f square at y=%.1f, depth %.1f..%.1f: to front bend %.1f, to flange edge %.1f mm (>=4.5); "
      "body+wires reach x=%.1f, gap to dist PCB %.1f mm (y)"
      % (BTN_CUT, IEC_CENTRE_Y, -_bc_z0 - BTN_CUT, -_bc_z0, -(_bc_z0 + BTN_CUT) - (THK + BEND_R),
         (FLANGE_H - THK) + _bc_z0, PLATE_X - THK - BTN_DEPTH - BTN_WIRES, dist_y0 - (IEC_CENTRE_Y + BTN_BODY / 2)))
print("RESULT button collisions " + ", ".join("%s %.1f mm3" % kv for kv in btn_coll.items()))
for ref, x0, x1, y0, y1, _ in DIST_PCB_PARTS:
    if ref in ("J1", "J2"):
        print("RESULT %s at x=%.1f..%.1f y=%.1f..%.1f" % ((ref,) + dist_box(x0, x1, y0, y1)), end="; ")
print("PSU pins 7..1 at y=" + "/".join("%.1f" % (PSU_Y0 + PSU_TERMINAL_Y[0] + 0.8 + 4.75 + 9.5 * i) for i in range(7)))

# No order drawing needed: JLCCNC installs no hardware (rivet nuts are set after delivery) and
# doesn't mask powder coating (earth spots are ground free after delivery).
hb = lip_hole_y + NUT_HOLE_D / 2
print("RESULT rivet nut holes d%.1f at y=+-%.2f: edge to bend %.2f mm (>=4.5), centre to free edge %.2f mm"
      % (NUT_HOLE_D, lip_hole_y, lip_flat_outer - hb, lip_hole_y - lip_flat_inner))
