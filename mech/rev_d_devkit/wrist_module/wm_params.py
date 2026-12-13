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
# The studs have no head, so the plate goes on along the arm. Each stud has a neck beyond the plate. A thin
# keeper with four open slots slides down into the necks and holds the plate on; pulling it up frees the plate.
STUD_D = 2.0
STUD_L = 1.3               # shank, which carries the 1.2 mm plate
STUD_NECK_D = 1.3
STUD_NECK_L = 0.7          # the 0.6 mm keeper sits here
STUD_CAP_L = 0.5           # end of the stud beyond the neck, the same 2.0 mm as the shank
KEEPER_T = 0.6
KEEPER_SLOT = 1.4          # slot width in the keeper, on the 1.3 mm necks
KEEPER_THROAT = 1.15       # the two centre slots narrow to this just below the neck, so the keeper snaps on
KEEPER_TRAVEL = 2.6        # how far the keeper slides down to seat
LINK_T = 1.2
LINK_W = 4.0
LINK_HOLE_D = 2.1
LINK_TOL = 0.15            # where a side stud can sit in its hole: 0.05 mm clearance plus 0.1 mm print tolerance of the hole position
C_STUD = (10.0, 3.2)       # centre shell studs at (+/-x, z) on the distal end wall
E_STUD = (22.0, 1.2)       # EMG shell stud at (u, w)
B_STUD = (20.5, 0.6)       # battery shell stud at (u, w)
LOCK_BIAS_DEG = 0.0        # the plate is made for the fitted fold. The pad regions are bonded with each hinge at the open end
                           # of the plate's backlash, so later movement can only add slack to the flex across the hinge.


def stud_uw(kind):
    return E_STUD if kind == "emg" else B_STUD


def lock_play_deg(kind):
    """Half-range of fold that the plate's hole lets a side shell move through."""
    return math.degrees(LINK_TOL / math.hypot(*stud_uw(kind)))


def lerp_profile(profile, t):
    """Height of a polyline profile [(t0, h0), ...] at t."""
    for (t0, h0), (t1, h1) in zip(profile, profile[1:]):
        if t0 <= t <= t1:
            return h0 + (h1 - h0) * (t - t0) / (t1 - t0)
    return profile[-1][1] if t > profile[-1][0] else profile[0][1]


def centre_under(x):
    return lerp_profile(C_UNDER, abs(x))


def side_to_world(side, fold_deg, u, w):
    """World (x, z) of a point (u, w) of a side shell folded fold_deg below horizontal. side is -1 (EMG) or +1."""
    a = math.radians(fold_deg)
    return (side * (X_HINGE + u * math.cos(a) + w * math.sin(a)), Z_HINGE - u * math.sin(a) + w * math.cos(a))


def _sample(poly, step=0.25):
    pts = []
    for (a0, b0), (a1, b1) in zip(poly, poly[1:]):
        n = max(1, int(math.hypot(a1 - a0, b1 - b0) / step))
        pts += [(a0 + (a1 - a0) * k / n, b0 + (b1 - b0) * k / n) for k in range(n + 1)]
    return pts


def lug_length(kind):
    """How far a side shell's strap lug reaches beyond its outer wall, measured along the shell."""
    return E_LUG_FLEX + E_LUG_RIB + E_LUG_STRAP + E_LUG_BAR if kind == "emg" else LUG_SLOT + LUG_BAR


def lug_polys(kind):
    """Cross-sections (u, w) of a strap lug: name -> closed polygon. The cheeks are solid over the whole
    section at the two ends of the lug; rib, bar and former run between the cheeks."""
    if kind == "emg":
        u0, w0, L = E_U_OUT, E_UNDER[-1][1], lug_length("emg")
        u_rib = u0 + E_LUG_FLEX
        n = 9
        former = [(u0, 0.0)] + [(u0 + E_FORMER_R * math.sin(math.radians(90 * k / n)),
                                 E_FORMER_R * math.cos(math.radians(90 * k / n))) for k in range(n + 1)]
        return {"cheek": [(u0, w0), (u_rib + E_LUG_RIB, w0), (u0 + L, E_LUG_W_BAR), (u0 + L, E_W_TOP), (u0, E_W_TOP)],
                "rib": [(u_rib, w0), (u_rib + E_LUG_RIB, w0), (u_rib + E_LUG_RIB, E_W_TOP), (u_rib, E_W_TOP)],
                "bar": [(u0 + L - E_LUG_BAR, E_LUG_W_BAR), (u0 + L, E_LUG_W_BAR), (u0 + L, E_W_TOP), (u0 + L - E_LUG_BAR, E_W_TOP)],
                "former": former}
    u0, w0, L = B_U_OUT, B_UNDER[-1][1], lug_length("battery")
    return {"cheek": [(u0, w0), (u0 + L, w0), (u0 + L, w0 + LUG_T), (u0, w0 + LUG_T)],
            "bar": [(u0 + LUG_SLOT, w0), (u0 + L, w0), (u0 + L, w0 + LUG_T), (u0 + LUG_SLOT, w0 + LUG_T)]}


def lug_under(kind):
    """The skin-facing edge of a lug's cheek, from the outer wall to the tip and up the tip's face."""
    c = lug_polys(kind)["cheek"]
    return c[:4] if kind == "emg" else c[:3]


def side_outline(kind):
    """Sample points (u, w) on the skin-facing outline of a side shell: barrel, floor and strap lug."""
    under = E_UNDER if kind == "emg" else B_UNDER
    arc = [(BARREL_R * math.cos(math.radians(d)), BARREL_R * math.sin(math.radians(d))) for d in range(180, 361, 5)]
    return arc + _sample(list(under) + lug_under(kind)[1:])


def centre_outline():
    """Sample points (x, z) on the skin-facing outline of the centre shell, with its hinge blocks and ears."""
    half = _sample(C_UNDER + [(SOCKET_BLOCK_X, SOCKET_BLOCK_Z0)])
    ear = [(X_HINGE + BARREL_R * math.cos(math.radians(d)), Z_HINGE + BARREL_R * math.sin(math.radians(d)))
           for d in range(180, 361, 5)]
    return [(s * x, z) for s in (-1, 1) for x, z in half + ear]


def min_gap(points, skin):
    return min(G.gap(p, skin) for p in points)


def shell_fold(kind, side, skin, clear=CLEAR, step=0.1, limit=89.0):
    """Steepest fold (degrees below horizontal) at which the whole underside of a side shell stays
    clear of the skin. The search walks down from flat and stops at the first contact."""
    outline = side_outline(kind)
    near = [p for p in skin if p[0] * side > 0]

    def ok(d):
        return min_gap([side_to_world(side, d, u, w) for u, w in outline], near) >= clear

    if not ok(0.0):
        return None
    d = 0.0
    while d + 1.0 <= limit and ok(d + 1.0):       # whole degrees first
        d += 1.0
    while d + step <= limit and ok(d + step):     # then tenths
        d += step
    return round(d, 1)


def line_fold(hinge, width, side, skin, step=0.1):
    """The same walk for a bare board line hinged at a point, to compare with segment_geom.fold()."""
    near = [p for p in skin if p[0] * side > 0]

    def ok(d):
        a = math.radians(d)
        return min_gap([(hinge[0] + side * width * k / 40 * math.cos(a), hinge[1] - width * k / 40 * math.sin(a))
                        for k in range(1, 41)], near) >= CLEAR

    d = 0.0
    while d + 1.0 <= 89.0 and ok(d + 1.0):
        d += 1.0
    while d + step <= 89.0 and ok(d + step):
        d += step
    return round(d, 1)


def cable_path(fold_deg, bend_r=1.5, n=24):
    """Centre line (x, z) of the flat cable from J3's mouth to J4's mouth on the EMG side (x < 0).
    Two straight runs meet at the hinge axis and a bend of radius bend_r rounds the corner."""
    a = math.radians(fold_deg)
    p0 = (-CB_HALF_W, Z_HINGE)
    p1 = side_to_world(-1, fold_deg, E_U_BOARD0, 0.0)
    ax = (-X_HINGE, Z_HINGE)
    t = bend_r * math.tan(a / 2)
    q0 = (ax[0] + t, ax[1])                                         # tangent point on the centre side
    c = (q0[0], q0[1] - bend_r)                                     # bend centre, below the cable
    arc = [(c[0] - bend_r * math.sin(a * k / n), c[1] + bend_r * math.cos(a * k / n)) for k in range(n + 1)]
    pts = [p0] + arc + [p1]
    length = sum(math.hypot(x1 - x0, z1 - z0) for (x0, z0), (x1, z1) in zip(pts, pts[1:]))
    return pts, length


def wrist_skin(size, n=1000):
    """The whole wrist outline. segment_geom.skin() gives the upper half, and the lower half mirrors it,
    because a side shell on the S wrist reaches below the widest point."""
    a, b = G.WRISTS[size]
    top = G.skin(a, b, n)
    return top + [(x, -2 * b - z) for x, z in top[1:-1]]
