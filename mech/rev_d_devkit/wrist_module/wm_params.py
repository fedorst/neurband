"""wm_params.py - shared dimensions and fold geometry of the rev D devkit wrist module (plain Python).

The wrist module is three hinged shells: the centre shell over the centre board, the EMG shell
over the EMG side board (on the -X side) and the battery shell around the cell (on the +X side).
This file is imported by the three shell scripts, by assembly.py and by fit_report.py.

Frames
  World: X across the wrist (+X is KiCad +x, the battery side), Y along the arm (+Y is proximal,
  toward the elbow, which is KiCad -y), Z up, the top of the wrist at z = 0.
  Side shell: u runs from the hinge axis outward along the shell, w is normal to the shell and
  points away from the skin. The hinge axis is the line u = 0, w = 0, parallel to Y.

The wrist outline, the four sizes and the 0.75 mm skin gap come from ../segment_geom.py. That file
holds the gap at the underside of a bare board. Here the same gap is held at the outer underside of
each shell, because a floor of 1.0 mm does not fit under a board that is 0.75 mm off the skin.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import segment_geom as G  # noqa: E402

# ---------------- shared wall and gap sizes (mm) ----------------
CLEAR = G.CLEAR            # least gap between a shell's underside and the skin (0.75)
WALL = 1.0                 # side walls and lids
FLOOR = 1.05               # floor thickness measured along Z, which leaves 1.0 mm normal to a sloped floor
LID = 1.0
EDGE_GAP = 0.3             # board edge to wall
TOP_GAP = 0.3              # tallest part to the lid's inner face
BOARD_T = 1.2              # board thickness the shells leave room for (the target is 1.0)
Y_HALF_BOARD = 15.85       # both boards are 31.7 mm along the arm
Y_HALF_IN = Y_HALF_BOARD + EDGE_GAP          # cavity half-length, 16.15
Y_HALF_OUT = Y_HALF_IN + WALL                # shell half-length, 17.15

# ---------------- centre shell (world frame) ----------------
CB_HALF_W = 17.2           # centre board half-width (34.4 mm across the wrist)
C_X_IN = CB_HALF_W + EDGE_GAP                # cavity half-width, 17.5
C_X_OUT = C_X_IN + WALL                      # outer wall face, 18.5
# underside of the centre shell, (|x|, z): flat in the middle, falling toward the hinges so it
# follows the XL wrist, which is the flattest of the four
C_UNDER = [(0.0, CLEAR), (6.0, CLEAR), (12.0, 0.15), (C_X_OUT, -1.20)]
UNDER_ROOM = 0.2           # board underside to the floor in the flat middle
Z_BOARD = CLEAR + FLOOR + UNDER_ROOM + 0.05  # underside of the centre board, 2.05
MODULE_H = 2.0             # Fanstel BM20BC, the tallest top part
Z_C_LID_IN = Z_BOARD + BOARD_T + MODULE_H + TOP_GAP      # 5.55
Z_C_TOP = Z_C_LID_IN + LID                               # 6.55, the highest point of the module

# ---------------- hinges ----------------
BARREL_R = 3.0             # outer radius of the barrel on each side shell
SOCKET_R = 3.2             # radius of the matching hollow in the centre shell
BARREL_BORE_R = 1.9        # hollow middle of the barrel, where the cable or the wires pass
PIN_D = 1.5                # plastic pin (nylon rod or 1.75 mm filament turned down), no metal
PIN_BORE_D = 1.6
PIN_L = 7.0
X_HINGE = C_X_OUT + SOCKET_R                 # hinge axis at x = +/-21.7
Z_HINGE = Z_BOARD - 0.5                      # 1.55, level with the mouths of J3 and J4
SOCKET_BLOCK_X = X_HINGE - 1.2               # the centre shell's hinge block ends 1.2 mm short of the axis
SOCKET_BLOCK_Z0 = -1.20
EAR_GAP = 0.1
Y_BARREL = 13.9            # barrel half-length; the centre shell's ears fill 14.0 to 17.15
Y_EAR0 = Y_BARREL + EAR_GAP
CABLE_YC = 0.35            # J3 and J4 sit at KiCad y = 99.65
CABLE_W = 16.5             # 32 ways at 0.5 mm pitch
CABLE_T = 0.3
CHANNEL_HALF_W = 9.2       # half-width along Y of the hollow that the cable passes through
CHANNEL_HALF_H = 0.6       # half-height of the slots in the walls
SLOT_ANGLES = (190.0, 268.0)   # opening in the barrel wall toward the centre shell (side frame, degrees)

# ---------------- side shells (side frame: u from the hinge axis, w away from the skin) ----------------
U_WEB0 = 0.3               # the web that joins barrel and tray starts here
U_TRAY0 = BARREL_R + 0.3   # hinge-side wall, outer face, 3.3
U_IN0 = U_TRAY0 + WALL     # cavity starts, 4.3
W_LOW = -1.75              # underside near the hinge (room for J4 on the EMG side)

# EMG shell
E_BOARD_W = 20.0
E_U_BOARD0 = U_IN0 + EDGE_GAP                # hinge edge of the EMG board, 4.6
E_W_BOARD = 0.5            # underside of the EMG board
E_U_IN1 = E_U_BOARD0 + E_BOARD_W + EDGE_GAP  # 24.9
E_U_OUT = E_U_IN1 + WALL                     # 25.9
E_PART_H = 1.0             # converters, J2 and the oscillator
E_W_LID_IN = E_W_BOARD + BOARD_T + E_PART_H + TOP_GAP    # 3.0
E_W_TOP = E_W_LID_IN + LID                               # 4.0
E_UNDER = [(U_WEB0, W_LOW), (8.8, W_LOW), (11.1, -1.35), (E_U_OUT, -1.35)]   # (u, w) of the underside

# battery shell
CELL = (15.0, 25.0, 2.5)   # across the wrist, along the arm, thickness (DNK 251522 envelope)
CELL_SWELL = 0.3
WIRE_BAY = 2.8             # room beside the cell for its three wires
B_U_CELL0 = U_IN0 + WIRE_BAY + 0.2           # 7.3
B_U_IN1 = B_U_CELL0 + CELL[0] + 0.2          # 22.5
B_U_OUT = B_U_IN1 + WALL                     # 23.5
B_W_FLOOR = W_LOW + FLOOR                    # -0.7, the cell lies on this
B_W_LID_IN = B_W_FLOOR + CELL[2] + CELL_SWELL + 0.2      # 2.3
B_W_TOP = B_W_LID_IN + LID                               # 3.3
B_CELL_Y0 = -Y_HALF_IN + 0.2                 # the cell sits at the distal end, away from the antenna
B_UNDER = [(U_WEB0, W_LOW), (B_U_OUT, W_LOW)]

# strap lugs: a loop at the outer end of each side shell for 20 mm webbing, centred on the module (y = 0)
LUG_SLOT = 2.5             # battery lug: opening the strap passes through
LUG_BAR = 2.0              # bar the strap wraps, measured along the shell
LUG_T = 2.5                # bar height, measured normal to the shell
LUG_Y_SLOT = 11.0          # half-length of the strap opening along the arm (22 mm opening)
LUG_Y_OUT = 14.2           # half-length of the lug: 3.2 mm cheeks, which hold the spacer sockets with 1.0 mm round them
WEB_W = 20.0               # strap webbing
WEB_T = 1.2
# EMG lug: the electrode flex comes down through an opening beside the wall, and the strap wraps a bar
# that is raised to the lid's height, so that the lug's footprint on the skin stays short (see lug_tip_points)
E_LUG_FLEX = 2.5           # flex opening, wall to rib: 2.0 mm bend radius, 0.1 mm half flex, the lean of the run and 0.2 mm of air
E_LUG_RIB = 1.0            # wall between the flex and the strap
E_LUG_STRAP = 2.2          # strap opening for 1.2 mm webbing
E_LUG_BAR = 2.0            # strap bar, the same section as the battery lug's
E_LUG_W_BAR = E_W_TOP - LUG_T                # underside of the raised bar, 1.5
E_LUG_Y_FLEX = 11.0        # half-length of the flex opening (the tail is 18.6 mm wide)
FLEX_BEND_R = 2.0          # centre-line radius of both bends of the flex at the outer wall (10 x 0.2 mm)
FLEX_T = 0.20
E_FORMER_R = FLEX_BEND_R - FLEX_T / 2        # rounded bead under the wall slot that the flex bends over
E_W_FLEX_EXIT = E_FORMER_R + FLEX_T / 2      # centre line of the flex where it leaves the wall slot, 2.0
WIRE_OD = 0.8

# hinge lock: one fit plate per wrist size on the distal end faces. Two studs on the centre shell fix the plate,
# and one stud on each side shell sits in a hole of the plate, which holds that shell's fold both ways.
STUD_D = 2.0
STUD_L = 1.3               # shank, which carries the 1.2 mm plate
STUD_HEAD_D = 2.8
STUD_HEAD_T = 0.5
LINK_T = 1.2
LINK_W = 4.0
LINK_HOLE_D = 2.1
LINK_TOL = 0.15            # where a side stud can sit in its hole: 0.05 mm clearance plus 0.1 mm print tolerance of the hole position
C_STUD = (10.0, 3.2)       # centre shell studs at (+/-x, z) on the distal end wall
E_STUD = (22.0, 1.2)       # EMG shell stud at (u, w)
B_STUD = (20.5, 0.6)       # battery shell stud at (u, w)
LOCK_BIAS_DEG = 0.5        # the plate is made for the fitted fold plus this, so that its play never opens a hinge past the fitted fold


def stud_uw(kind):
    return E_STUD if kind == "emg" else B_STUD


def lock_play_deg(kind):
    """Half-range of fold that the plate's hole lets a side shell move through."""
    return math.degrees(LINK_TOL / math.hypot(*stud_uw(kind)))
