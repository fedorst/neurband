"""wm_band.py - cross-section geometry of the electrode band under and beside the wrist module (plain Python).

For one wrist size this file works out, in the plane across the wrist, the printed spacers, the
path of the electrode flex from J2 to pod 16, the compliant backing behind each pad-bearing region,
the strap pods, the path of the webbing and the hinge locks. spacers.py and assembly.py extrude
these outlines. Run as a script it writes band_fit.json. Pod positions and the root of the flex
come from ../electrode_band/band_layout.py (one function, root(), gives every station).

Stack in the worn section, from the skin outward: gold pads on the skin face of the 0.20 mm flex,
the compliant backing with its bond line (0.55 mm in the 0.75 mm gap), then a spacer or the shell.
The flex is not glued to a shell. It lies on the skin and the backing holds it there.

Frames as wm_params.py: world X across the wrist, Z up; side shell (u, w) from its hinge axis.
Along the arm, +Y is proximal. All lengths in mm.
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "electrode_band"))
import wm_params as P  # noqa: E402
import band_layout as BL  # noqa: E402
G = P.G

# ---------------- parameters (mm) ----------------
SIZES = ("M", "L", "XL")       # size S needs its own flex and is deferred
FLEX_T = BL.FLEX_T             # 0.20
BOND_T = 0.05                  # adhesive between the backing and the spacer or shell
STANDOFF = BL.STANDOFF         # skin to the spacer or shell face in the nominal gap, 0.75
SPACER_MIN = BL.SPACER_MIN     # thinnest printed spacer, 0.6
MOVING_CLEAR = 0.2             # a spacer fixed to one shell stays this far from the other shell
SEAT_DEPTH = 0.25              # the lips of a spacer reach this far past its face and locate backing and flex
LIP_W = 0.8
PAD_D = BL.PAD_D               # 6.5
PAD_T = 0.05                   # gold pad drawn as part of the flex's skin face
ROW_Y = [y + BL.ROW_SHIFT_Y for y in BL.PAD_Y]          # pad rows at y = -14.5, -4.5 and +5.5
FLEX_Y = (BL.ROW_SHIFT_Y - BL.FLEX_HALF_L, BL.ROW_SHIFT_Y + BL.FLEX_HALF_L)   # -19.5 to +10.5
TAIL_HALF = BL.TAIL_W / 2      # 9.3
TAPER_STEPS = 6                # the 3D flex widens in this many steps between the two taper stations
BACKING_W = 7.5                # backing region round the wrist: the 6.5 mm pads, 0.4 mm of seated-depth shift and 0.1 mm
BACKING_Y = (ROW_Y[0] - PAD_D / 2 - 0.15, ROW_Y[2] + PAD_D / 2 + 0.15)   # -17.9 to +8.9
BOND_RELIEF = 1.0              # beside a hinge the flex is left unbonded to the backing over this much of the pad region
POD_W = BL.POD_W               # 7.0
POD_H = BL.POD_H               # 4.9
POD_D = (-3.8, 3.5)            # strap pod body round the wrist: 0.3 mm wider toward J2, to cover the P track at -3.6
POD_Y = (-18.5, 11.5)          # strap pod body: the pad rows plus the strap sleeve, which sits 4.5 mm proximal
# Candidate, agreed with the pod sensor board thread (boards/neurband_d_pod_ppg/fit_proposal.json as updated on 13 Dec): the optical board
# sits in a wing on the proximal side of pod 13, beyond the flex edge (y = +10.5) and the webbing (y = +10).
# d runs round the wrist from pod 13's centre, toward pod 14; z is the height above the skin.
WING_POD = 13
WING_TOL = 0.30                # flex cut 0.05, tab soldered to the board 0.10, printed wing 0.15
WING_RELIEF = 0.35             # clearance drawn round the tab, so 0.05 mm is left at full tolerance
BOARD_OUTLINE_TOL = 0.20       # routed outline of the optical board: the fab's regular routing (pod thread, 13 Dec 2026)
WING_BOARD_PLAY = 0.40         # clearance round the 6.2 x 6.4 mm board: 0.05 mm is left with outline and print tolerance against it
BOARD_T_TOL = 0.10             # thickness of a board under 1.0 mm (the fab's figure)
WING_LID_GAP = 0.30            # lid above the board's top: 0.05 mm is left with thickness and print tolerance against it
TAB = (1.65, 4.10, 17.50)      # the routed flex tab: d0, d1 and the Y of its tip
BOARD = (-3.1, 3.1, 11.0, 17.40)
WING_BOARD = (BOARD[0] - WING_BOARD_PLAY, BOARD[1] + WING_BOARD_PLAY, BOARD[2] - WING_BOARD_PLAY, BOARD[3] + WING_BOARD_PLAY, 1.45, 1.85)
WING_TAB = (TAB[0] - WING_RELIEF, TAB[1] + WING_RELIEF, 10.5, 13.4, TAB[2] + WING_RELIEF, 1.07)   # channel d0, d1; open to the skin
                                                      # from y0 to y1 (the rise); from y1 to y2 a floor with its top at the last z
WING_D = (WING_BOARD[0] - 1.0, WING_TAB[1] + 1.0)     # 1.0 mm walls: d -4.2 to +5.45
WING_Y = (10.5, WING_TAB[4] + 1.0)                    # 1.0 mm wall past the tab's tip: Y to +18.85
WING_WALL_FROM_Y = 12.1        # the d+ wall starts here, 0.6 mm proximal of pod 14's body, and the channel is open sideways before it
WING_H = 1.85 + WING_LID_GAP + 1.0   # board top at z 1.85, the gap and a 1.0 mm lid: 3.15
WING_FLOOR = 0.85              # floor top under the board (the pod thread's stack)
WING_FLOOR_LOW = (12.35, 0.55) # up to this Y the floor top is lower, under the two 10 uF capacitors (0.70 mm at most)
WING_LEDGE_Y = 17.1            # the board's proximal edge rests on a ledge from here
WING_POCKET = (-2.45, 0.85, 12.25, 16.95)             # through-pocket for the module, 3.3 x 4.7 mm (0.20 mm a side, the pod thread's choice)
# The finished pod boards as drawn (boards/neurband_d_pod_ppg and boards/neurband_d_pod_acc), for the populated fit.
PPG_BOARD_Z = (1.45, 1.85)                             # 6.2 x 6.4 x 0.4 mm, BOARD above gives d and Y
PPG_MODULE = (-2.25, 0.65, 12.45, 16.75, 0.0, 1.45)   # MAXM86161 body 2.9 x 4.3 mm, face flush with the skin face
PPG_WINDOWS = {"photodiode": (-1.815, 0.215, 14.57, 16.31), "led": (-1.805, 0.205, 12.90, 13.70)}
PPG_CAPS = [(-2.1, 1.3, 11.3, 12.0, 0.70), (-2.9, -2.45, 13.1, 13.7, 0.33), (-2.9, -2.45, 15.1, 15.7, 0.33)]   # d0, d1, y0, y1, tallest
PPG_TAB_T = 0.33                                       # tab at the lands: flex, stiffener and adhesive
ACC_PODS = (11, 15)
ACC_BOARD = (-3.5, 3.5, -11.15, -7.85, 0.25, 1.05)    # 7.0 x 3.3 x 0.8 mm on the land row in the lane at y = -9.5, on flex and solder
ACC_PARTS_TOP = 1.75                                   # LIS2DW12 0.7 mm, 10 uF capacitor 0.70 mm at most
ACC_CAVITY = (-3.6, 3.6, -11.25, -7.75, 2.15)         # cavity drawn in the representative pod body: d, Y and its roof
SLEEVE = (3.2, 4.6)            # strap sleeve in a pod, as heights above the skin
SLEEVE_HALF_Y = 10.5
WEB_MID = (SLEEVE[0] + SLEEVE[1]) / 2
WEB_WRAP = 0.2 + P.WEB_T / 2   # centre line of webbing wrapped on a bar
SPACER_Y = (FLEX_Y[0] - 0.1 - LIP_W, 13.3)              # side spacers: distal lip to the proximal peg
SEAT_Y = (FLEX_Y[0] - 0.1, FLEX_Y[1] + 0.1)
CENTRE_SPACER_Y = (FLEX_Y[0] - 0.1 - LIP_W, BL.NOTCH_Y + 0.1 + LIP_W)
CENTRE_SEAT_Y = (FLEX_Y[0] - 0.1, BL.NOTCH_Y + 0.1)
ARM_Y1 = 16.6                  # the hinge spacers' arm to the proximal ear
ARM_HALF_X = 1.8
PEG_D, PEG_L = 1.0, 1.3
SOCKET_D, SOCKET_DEPTH = 1.1, 1.5
CENTRE_SOCKET_DEPTH = 1.15     # leaves 1.05 mm under the pin bore
PEG_Y_SIDE = 12.6              # in the lug cheeks
PEG_Y_CENTRE = 15.6            # in the centre shell's ears
PEG_X_CENTRE = P.X_HINGE - 1.1 # inboard of the hinge axis: on size M the side tray's corner swings under the axis itself
E_PEG_U = P.E_U_OUT + 1.2
B_PEG_U = P.B_U_OUT + 1.25
EAR_U = (P.B_U_OUT - 0.6, P.B_U_OUT + 2.0)   # the battery spacer's two ears under the lug cheeks
EAR_T = 1.5
EAR_Y = (11.4, 13.3)
ANTENNA_AREA = BL.ANTENNA_AREA
CLIP_HOLES, CLIP_HOLE_D = BL.CLIP_HOLES, BL.CLIP_HOLE_D
# tolerances used in the margins below
TOL_FLEX_OUTLINE = 0.10        # the fab's standard outline tolerance (0.05 on request)
TOL_FLEX_PLACING = 0.30        # where the flex ends up along the arm when it is bonded by hand to a printed seat
TOL_PRINT = 0.15               # printed shell and spacer features
TOL_BOND_EDGE = 0.30           # where a bond edge ends up beside a hinge
LINK_CLEARANCE = 0.05          # radial clearance of a stud in its hole in the fit plate
PIN_PLAY = P.PIN_BORE_D - P.PIN_D + 0.0   # a 1.5 mm pin in 1.6 mm bores lets a side shell shift this far against the centre shell
COPPER_TO_EDGE = 0.30          # copper kept back from a cut edge on all layers


def ray(p, n, polys, t_min=0.02):
    """First hit of the ray p + t n with a set of named closed polygons: (t, name) or (None, None)."""
    best, who = None, None
    for name, poly in polys:
        for a, b in zip(poly, poly[1:] + poly[:1]):
            ex, ez = b[0] - a[0], b[1] - a[1]
            den = n[0] * ez - n[1] * ex
            if abs(den) < 1e-12:
                continue
            t = ((a[0] - p[0]) * ez - (a[1] - p[1]) * ex) / den
            k = ((a[0] - p[0]) * n[1] - (a[1] - p[1]) * n[0]) / den
            if t > t_min and -1e-9 <= k <= 1 + 1e-9 and (best is None or t < best):
                best, who = t, name
    return best, who


def module_polys(mod):
    """The module's solid cross-sections in world coordinates, each named by the body it belongs to."""
    polys = [("centre", mod["poly"]["centre"])]
    for sx in (-1, 1):                                        # the ears at the two ends of each hinge reach lower than the hinge block
        polys.append(("centre", [(sx * (P.C_X_OUT - 0.1), P.Z_HINGE - P.BARREL_R), (sx * P.X_HINGE, P.Z_HINGE - P.BARREL_R),
                                 (sx * P.X_HINGE, P.Z_HINGE + P.BARREL_R), (sx * (P.C_X_OUT - 0.1), P.Z_HINGE + P.BARREL_R)]))
    for kind, side, under, u_out, w_lid in (("emg", -1, P.E_UNDER, P.E_U_OUT, P.E_W_LID_IN), ("battery", 1, P.B_UNDER, P.B_U_OUT, P.B_W_LID_IN)):
        f = mod[kind]["fold"]
        tray = [(P.U_TRAY0, P.lerp_profile(under, P.U_TRAY0))] + [p for p in under if p[0] > P.U_TRAY0] + [(u_out, w_lid), (P.U_TRAY0, w_lid)]
        web = [(P.U_WEB0, P.W_LOW), (P.U_TRAY0 + 0.1, P.W_LOW), (P.U_TRAY0 + 0.1, w_lid), (P.U_WEB0, w_lid)]
        barrel = [(P.BARREL_R * math.cos(math.radians(d)), P.BARREL_R * math.sin(math.radians(d))) for d in range(0, 360, 5)]
        for name, poly in (("tray", tray), ("web", web), ("barrel", barrel), ("cheek", P.lug_polys(kind)["cheek"])):
            polys.append((kind, [P.side_to_world(side, f, u, w) for u, w in poly]))
    return polys


def stations(pts):
    acc = [0.0]
    for a, b in zip(pts, pts[1:]):
        acc.append(acc[-1] + math.dist(a, b))
    return acc


def cut_path(pts, d0, d1):
    """The part of a polyline between path lengths d0 and d1."""
    acc = stations(pts)

    def at(d):
        for i in range(len(pts) - 1):
            if acc[i] <= d <= acc[i + 1] + 1e-9:
                k = (d - acc[i]) / ((acc[i + 1] - acc[i]) or 1e-9)
                return (pts[i][0] + k * (pts[i + 1][0] - pts[i][0]), pts[i][1] + k * (pts[i + 1][1] - pts[i][1]))
        return pts[-1]
    d1 = min(d1, acc[-1])
    return [at(d0)] + [p for p, a in zip(pts, acc) if d0 + 1e-6 < a < d1 - 1e-6] + [at(d1)]


def min_radius(pts, span=1.0):
    """Smallest radius of a polyline, from the turn over about span mm of path either side of each point."""
    acc = stations(pts)
    best, where = 1e9, None
    j = k = 0
    for i in range(1, len(pts) - 1):
        while acc[i] - acc[j] > span and j < i - 1:
            j += 1
        k = max(k, i + 1)
        while k < len(pts) - 1 and acc[k] - acc[i] < span:
            k += 1
        a, b, c = pts[max(j - 1, 0)], pts[i], pts[k]
        cross = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        la, lb, lc = math.dist(a, b), math.dist(b, c), math.dist(a, c)
        if abs(cross) > 1e-9 and la > 0.3 and lb > 0.3:
            r = la * lb * lc / (2 * abs(cross))
            if r < best:
                best, where = r, acc[i]
    return best, where


def to_side_pts(side, fold, pts):
    return [BL.to_side(side, fold, x, z) for x, z in pts]


def band(size):
    """Everything this file knows about one wrist size."""
    wrist, mod, lay = BL.layout(size)
    polys = module_polys(mod)
    pitch = lay["flex_pitch_mm"]
    e, bt = mod["emg"], mod["battery"]
    f, fb = e["fold"], bt["fold"]
    s1 = e["s_wall"] + BL.ROOT_INSET
    s_pod = [s1 + (v - lay["pod_arc_positions_mm"][0]) for v in lay["pod_arc_positions_mm"]]   # pads at the pitch of the flex's neutral line
    out = {"size": size, "wrist": wrist, "mod": mod, "layout": lay, "s_pod": s_pod, "fold": mod["fold"], "report": {}}
    rep = out["report"]

    def room(s, owner=None):
        """Height above the skin at s up to the module, less the clearance to bodies the spacer is not fixed to."""
        p, n, _ = wrist.at(s)
        t, who = ray(p, n, polys)
        if t is None:
            return None, None
        return t - (MOVING_CLEAR if owner and who != owner else 0.0), who

    def run(owner, s_from, step, s_stop):
        """Walk along the skin from s_from while a spacer fixed to owner is at least SPACER_MIN thick."""
        s, last = s_from, None
        while (s - s_stop) * step <= 0:
            r, _ = room(s, owner)
            if r is None or r - STANDOFF < SPACER_MIN:
                break
            last, s = s, s + step
        return last

    def face(sa, sb, off=STANDOFF, ds=0.2):
        n = max(2, int(round(abs(sb - sa) / ds)))
        return [wrist.at(sa + (sb - sa) * k / n, off)[0] for k in range(n + 1)]

    def top_at(s, owner):
        p, nn, _ = wrist.at(s)
        r, _ = room(s, owner)
        return (p[0] + nn[0] * r, p[1] + nn[1] * r)

    def lip(sa, sb):
        return face(sa, sb, STANDOFF - SEAT_DEPTH) + face(sb, sa, STANDOFF + 0.1)

    spacers = {}
    # ---- EMG wedge spacer: from the nose the flex bends round, inward to where it would be thinner than SPACER_MIN
    g = BL.root(wrist, mod)
    r_nose = P.FLEX_BEND_R - FLEX_T / 2
    c2, h_run = g["c2"], g["h_run"]
    extra = math.acos((P.FLEX_BEND_R + FLEX_T / 2 - STANDOFF) / r_nose)        # from the skin contact on to the spacer face
    nose = g["arc"](c2, h_run, g["turn2"] + extra, r_nose, 30)                 # from the straight run round to the spacer face
    w0 = P.E_UNDER[-1][1]
    k = (nose[0][1] - w0) / math.sin(h_run)
    top_out = (nose[0][0] - k * math.cos(h_run), w0)                           # the outer face follows the flex up to the lug
    s_in = run("emg", e["s_wall"] + 0.5, 0.2, s_pod[1])
    s_j = wrist.s_of(P.side_to_world(-1, f, *nose[-1]))
    inner_top = BL.to_side(-1, f, *top_at(s_in, "emg"))
    outline = to_side_pts(-1, f, face(s_in, s_j)) + nose[::-1] + [top_out, (inner_top[0], P.lerp_profile(P.E_UNDER, inner_top[0]))]
    spacers["emg"] = {"frame": "emg", "profile": outline, "lip": to_side_pts(-1, f, lip(s_in, s_j)), "s": (s_j, s_in),
                      "nose_centre_uw": [round(c2[0], 2), round(c2[1], 2)], "nose_radius_mm": r_nose,
                      "nose_slide_mm": round(g["slide"], 2), "outer_face_reaches_u_mm": round(max(p[0] for p in nose), 2),
                      "thickness_at_wall_mm": round(room(e["s_wall"] + 0.3, "emg")[0] - STANDOFF, 2)}
    # ---- battery wedge spacer: from where it is thick enough, outward to the outer edge of pod 9's region.
    # Seen along the skin's normal that edge is past the lug, so the outline is closed in the shell's frame.
    s_out = s_pod[8] + BACKING_W / 2
    s_in_b = run("battery", bt["s_wall"] - 0.3, -0.2, s_pod[7] - POD_W / 2)
    in_top = BL.to_side(1, fb, *top_at(s_in_b, "battery"))
    wb = P.B_UNDER[-1][1]
    low = to_side_pts(1, fb, face(s_in_b, s_out))
    u_end = min(low[-1][0], P.B_U_OUT + 0.5)
    spacers["battery"] = {"frame": "battery", "profile": low + [(u_end, wb), (in_top[0], wb)], "lip": to_side_pts(1, fb, lip(s_in_b, s_out)),
                          "s": (s_in_b, s_out), "outer_end_u_mm": round(u_end, 2),
                          "thickness_at_wall_mm": round(room(bt["s_wall"] - 0.3, "battery")[0] - STANDOFF, 2)}
    # ---- hinge spacers, fixed to the centre shell: under pod 3 (EMG hinge) and pod 7 (battery hinge)
    for name, sgn, n_pod in (("centre_emg", -1, 2), ("centre_battery", 1, 6)):
        s_axis = wrist.s_of((sgn * P.X_HINGE, P.Z_HINGE - 6.0))
        s_far = sgn * max(sgn * (s_pod[n_pod] + sgn * BACKING_W / 2), sgn * wrist.s_of((sgn * (P.X_HINGE + ARM_HALF_X), P.Z_HINGE - 6.0)))
        s_outer = run("centre", s_axis, 0.2 * sgn, s_far)
        s_inner = run("centre", s_axis, -0.2 * sgn, s_pod[n_pod] - sgn * BACKING_W / 2)
        n = max(2, int(round(abs(s_outer - s_inner) / 0.2)))
        ss = [s_inner + (s_outer - s_inner) * i / n for i in range(n + 1)]
        bottom, top = [wrist.at(s, STANDOFF)[0] for s in ss], [top_at(s, "centre") for s in ss]
        arm = [(b, t) for b, t in zip(bottom, top) if abs(b[0] - sgn * P.X_HINGE) <= ARM_HALF_X]
        spacers[name] = {"frame": "world", "profile": bottom + top[::-1], "lip": lip(s_inner, s_outer), "s": (s_inner, s_outer),
                         "arm": [b for b, _ in arm] + [t for _, t in arm][::-1],
                         "thickness_under_axis_mm": round(room(s_axis, "centre")[0] - STANDOFF, 2),
                         "thickness_range_mm": [round(min(math.dist(b, t) for b, t in zip(bottom, top)), 2),
                                                round(max(math.dist(b, t) for b, t in zip(bottom, top)), 2)]}
    out["spacers"] = spacers

    def covered(s):
        return any(min(v["s"]) - 1e-6 <= s <= max(v["s"]) + 1e-6 for v in spacers.values())

    # ---- backing behind each pad-bearing region under the module, and what the pads land on
    backing, landing = [], []
    for n in range(9):
        ss = [s_pod[n] - BACKING_W / 2 + BACKING_W * k / 30 for k in range(31)]
        gap = [STANDOFF if covered(s) else room(s)[0] for s in ss]
        gap = [min(gap[max(i - 1, 0):i + 2]) for i in range(len(gap))]      # a step in the carrier is taken at its low side
        lo = [wrist.at(s, FLEX_T)[0] for s in ss]
        hi = [wrist.at(s, gg - BOND_T)[0] for s, gg in zip(ss, gap)]
        backing.append((n + 1, lo + hi[::-1]))
        pad = [gg for s, gg in zip(ss, gap) if abs(s - s_pod[n]) <= PAD_D / 2 + 1e-6]
        who = room(s_pod[n])[1]
        (x, z), _, _ = wrist.at(s_pod[n])
        u = None if who == "centre" else round(BL.to_side(-1 if who == "emg" else 1, mod[who]["fold"], x, z)[0], 2)
        landing.append({"pod": n + 1, "body_above_pad_centre": who, "world_x_mm": round(x, 2), "shell_u_mm": u,
                        "on_spacer_at_pad_edges_and_centre": [covered(s_pod[n] - PAD_D / 2), covered(s_pod[n]), covered(s_pod[n] + PAD_D / 2)],
                        "gap_under_pad_mm": [round(min(pad), 2), round(max(pad), 2)],
                        "backing_thickness_mm": [round(min(pad) - FLEX_T - BOND_T, 2), round(max(pad) - FLEX_T - BOND_T, 2)],
                        "largest_step_in_gap_mm": round(max(abs(a - b) for a, b in zip(gap, gap[1:])), 2)})
    out["backing"], rep["pad_landing"] = backing, landing

    # ---- the flex: one strip from the tail tip to 1 mm past pod 16, lying on the skin
    s_end = s_pod[-1] + POD_W / 2 + 1.0
    n = int(abs(s_end - g["s_contact"]) / 0.25)
    line = [P.side_to_world(-1, f, u, w) for u, w in g["uw"]] + \
           [wrist.at(g["s_contact"] + (s_end - g["s_contact"]) * k / n, BL.FLEX_MID)[0] for k in range(1, n + 1)]
    length = stations(line)[-1]
    d_pod1 = g["pod1_station"]
    st = g["stations"]
    ta, tb = BL.J2_DATUM_TO_WALL + BL.TAPER_START_FROM_WALL, d_pod1 - BL.TAPER_END_BEFORE_POD1
    n0, n1 = d_pod1 + BL.NOTCH_D[0] - BL.NOTCH_BLEND / 2, d_pod1 + BL.NOTCH_D[1] + BL.NOTCH_BLEND / 2
    sections = [(cut_path(line, 0.0, ta), -TAIL_HALF, TAIL_HALF)]
    for i in range(TAPER_STEPS):
        k = (i + 0.5) / TAPER_STEPS
        sections.append((cut_path(line, ta + (tb - ta) * i / TAPER_STEPS, ta + (tb - ta) * (i + 1) / TAPER_STEPS),
                         -TAIL_HALF + (FLEX_Y[0] + TAIL_HALF) * k, TAIL_HALF + (FLEX_Y[1] - TAIL_HALF) * k))
    sections += [(cut_path(line, tb, n0), FLEX_Y[0], FLEX_Y[1]), (cut_path(line, n0, n1), FLEX_Y[0], BL.NOTCH_Y),
                 (cut_path(line, n1, length), FLEX_Y[0], FLEX_Y[1])]
    out["flex"] = {"centre_line": line, "sections": sections}
    pads = []
    for i in range(BL.N_PODS):
        ss = [s_pod[i] - PAD_D / 2 - 0.2 + (PAD_D + 0.4) * k / 16 for k in range(17)]
        seg = [wrist.at(s, 0.0)[0] for s in ss] + [wrist.at(s, PAD_T)[0] for s in ss[::-1]]
        c, nn, _ = wrist.at(s_pod[i])
        pads.append((i + 1, seg, c, nn))
    out["pads"] = pads
    under = cut_path(line, st["skin_contact"] + 0.5, d_pod1 + 8 * pitch + POD_W / 2)
    r_skin, d_r = min_radius(under, 1.5)
    r_root, d_root = min_radius(cut_path(line, 0.0, st["skin_contact"] + 0.5), 0.6)
    rib_u = P.E_U_OUT + P.E_LUG_FLEX
    run_pts = [p for p in g["uw"] if w0 - 0.05 <= p[1] <= P.E_W_TOP]
    neutral_p16 = BL.neutral_length(wrist, s_pod[0], s_pod[15])
    dep = BL.J2_DEPTH_RANGE[1] - BL.J2_DATUM_TO_WALL
    rep["flex"] = {
        "length_mm": round(length, 2),
        "stations_from_tail_tip_mm": {**{k: round(v, 2) for k, v in st.items()}, "pod1_centre": round(d_pod1, 2),
                                      "taper_start": round(ta, 2), "full_width_from": round(tb, 2),
                                      "notch_flat": [round(d_pod1 + BL.NOTCH_D[0], 2), round(d_pod1 + BL.NOTCH_D[1], 2)]},
        "pod1_station_check_mm": round(stations(cut_path(line, 0.0, 1e9))[-1] - (length - d_pod1) - d_pod1, 3),
        "shortest_wall_to_pod1_mm": round(g["natural_pod1_station"] - BL.J2_DATUM_TO_WALL, 2), "wall_to_pod1_mm": BL.WALL_TO_POD1,
        "nose_take_up_mm": round(g["slide"], 2),
        "upper_bend": {"centre_line_radius_mm": P.FLEX_BEND_R, "turn_deg": round(math.degrees(g["turn1"]), 1),
                       "formed_by": "the bead under the wall slot, radius %.1f" % P.E_FORMER_R},
        "lower_bend": {"centre_line_radius_mm": P.FLEX_BEND_R, "turn_deg": round(math.degrees(g["turn2"]), 1),
                       "formed_by": "the nose of the EMG wedge spacer, radius %.1f" % r_nose},
        "straight_run_between_bends_mm": round(g["span"], 2), "run_leans_outward_deg": round(90 - math.degrees(g["turn1"]), 1),
        "flex_to_rib_mm": round(rib_u - max(p[0] for p in run_pts) - FLEX_T / 2, 2),
        "smallest_radius_sampled_at_root_mm": round(r_root, 2),
        "smallest_radius_under_module_mm": round(r_skin, 1), "limit_mm": BL.BEND_FACTOR * FLEX_T,
        "tightest_strap_link": lay["tightest_free_link"],
        "notch_flat_world_x_mm": [round(wrist.at(s_pod[0] + BL.NOTCH_D[0])[0][0], 2), round(wrist.at(s_pod[0] + BL.NOTCH_D[1])[0][0], 2)],
        "pod16_neutral_line_station_minus_15_pitches_mm": round(neutral_p16 - 15 * pitch, 3),
        "pod16_nearer_j2_than_skin_pitch_mm": lay["pod16_nearer_j2_than_skin_pitch_mm"],
        "seated_depth": {"nominal_mm": BL.J2_DATUM_TO_WALL, "deepest_mm": BL.J2_DEPTH_RANGE[1],
                         "with_the_nominal_spacer_at_deepest_seat": "the path round bead and nose is already the shortest, so the whole band sits %.2f mm nearer J2 on the skin" % dep,
                         "pad_edge_to_backing_edge_then_mm": round((BACKING_W - PAD_D) / 2 - dep, 2),
                         "path_headroom_at_deepest_seat_mm": round(BL.WALL_TO_POD1 - dep - (g["natural_pod1_station"] - BL.J2_DATUM_TO_WALL), 2),
                         "nose_take_up_for_a_spacer_made_for_the_deepest_seat_mm": None}}
    lo_, hi_ = 0.0, 6.0
    if BL.WALL_TO_POD1 - dep >= g["natural_pod1_station"] - BL.J2_DATUM_TO_WALL:
        for _ in range(40):
            mid = (lo_ + hi_) / 2
            lo_, hi_ = (mid, hi_) if BL.pod1_station(wrist, mod, mid)[0] - BL.J2_DATUM_TO_WALL < BL.WALL_TO_POD1 - dep else (lo_, mid)
        rep["flex"]["seated_depth"]["nose_take_up_for_a_spacer_made_for_the_deepest_seat_mm"] = round(lo_, 2)

    # ---- margins along the arm: antenna area, clip holes, pads against the cut edge
    y_pad = ROW_Y[2] + PAD_D / 2
    stack = TOL_FLEX_OUTLINE + TOL_FLEX_PLACING + TOL_PRINT
    hole_edge = CLIP_HOLES[0][1] - CLIP_HOLE_D / 2
    flat = rep["flex"]["notch_flat_world_x_mm"]
    rep["proximal_edge"] = {
        "flex_cut_y_mm": BL.NOTCH_Y, "pad_edge_y_mm": y_pad, "pad_to_cut_mm": round(BL.NOTCH_Y - y_pad, 2),
        "pad_to_cut_at_outline_tolerance_mm": round(BL.NOTCH_Y - y_pad - TOL_FLEX_OUTLINE, 2),
        "copper_limit_y_mm": round(BL.NOTCH_Y - COPPER_TO_EDGE, 2),
        "antenna_area_starts_y_mm": ANTENNA_AREA[2],
        "antenna_to_film_mm": round(ANTENNA_AREA[2] - BL.NOTCH_Y, 2), "antenna_to_pad_mm": round(ANTENNA_AREA[2] - y_pad, 2),
        "antenna_to_other_copper_mm": round(ANTENNA_AREA[2] - (BL.NOTCH_Y - COPPER_TO_EDGE), 2),
        "tolerance_stack_mm": round(stack, 2),
        "antenna_to_pad_worst_case_mm": round(ANTENNA_AREA[2] - y_pad - stack, 2),
        "antenna_to_film_worst_case_mm": round(ANTENNA_AREA[2] - BL.NOTCH_Y - stack, 2),
        "clip_hole_edge_y_mm": hole_edge, "clip_hole_to_film_mm": round(hole_edge - BL.NOTCH_Y, 2),
        "clip_hole_to_film_worst_case_mm": round(hole_edge - BL.NOTCH_Y - stack, 2),
        "clip_hole_to_spacer_lip_mm": round(hole_edge - CENTRE_SPACER_Y[1], 2),
        "notch_flat_past_clip_holes_x_mm": [round(CLIP_HOLES[0][0] - CLIP_HOLE_D / 2 - flat[0], 2), round(flat[1] - (CLIP_HOLES[-1][0] + CLIP_HOLE_D / 2), 2)],
        "notch_flat_past_antenna_area_x_mm": [round(ANTENNA_AREA[0] - flat[0], 2), round(flat[1] - ANTENNA_AREA[1], 2)],
        "hinge_spacer_nearest_clip_hole_x_mm": round(abs(-P.X_HINGE + ARM_HALF_X - (CLIP_HOLES[0][0] - CLIP_HOLE_D / 2)), 2)}

    # ---- strap pods 10 to 16 and the webbing
    pods = []
    for i in range(9, BL.N_PODS):
        a, b = s_pod[i] + POD_D[0], s_pod[i] + POD_D[1]
        body = [wrist.at(a, STANDOFF)[0], wrist.at(b, STANDOFF)[0], wrist.at(b, POD_H)[0], wrist.at(a, POD_H)[0]]
        sleeve = [wrist.at(a, SLEEVE[0])[0], wrist.at(b, SLEEVE[0])[0], wrist.at(b, SLEEVE[1])[0], wrist.at(a, SLEEVE[1])[0]]
        pods.append((i + 1, body, sleeve, POD_Y[0], POD_Y[1]))
    out["pod_frames"] = {n: wrist.at(s_pod[n - 1]) for n in (WING_POD,) + ACC_PODS}
    out["pods"] = pods
    out["wing"] = wrist.at(s_pod[WING_POD - 1])               # centre on the skin, outward normal and tangent of pod 13
    pod14_edge = pitch + POD_D[0]
    lane = (ROW_Y[0] + PAD_D / 2, ROW_Y[1] - PAD_D / 2)
    rep["populated_pods"] = {
        "optical_board_pod13": {
            "board_mm": [6.2, round(BOARD[3] - BOARD[2], 2), 0.4],
            "board_to_wing_walls_mm": [WING_BOARD_PLAY, round(WING_BOARD_PLAY - TOL_PRINT - BOARD_OUTLINE_TOL, 2)],
            "board_outline_tolerance_mm": BOARD_OUTLINE_TOL, "board_thickness_tolerance_mm": BOARD_T_TOL,
            "board_is_located_by": "the module in its pocket (0.20 mm a side) and the soldered tab, so it cannot reach the wing walls",
            "board_top_to_lid_mm": [WING_LID_GAP, round(WING_LID_GAP - BOARD_T_TOL - TOL_PRINT, 2)],
            "wing_top_under_webbing_mm": round(SLEEVE[0] - WING_H, 2),
            "board_on_proximal_ledge_mm": round(BOARD[3] - WING_LEDGE_Y, 2), "rigid_edge_y_mm": BOARD[3], "tab_tip_y_mm": TAB[2],
            "module_to_pocket_each_side_mm": [round(PPG_MODULE[0] - WING_POCKET[0], 2), round(PPG_MODULE[0] - WING_POCKET[0] - TOL_PRINT, 2)],
            "window_edge_to_pocket_edge_mm": {"photodiode_d": round(PPG_WINDOWS["photodiode"][0] - WING_POCKET[0], 2),
                                              "photodiode_proximal": round(WING_POCKET[3] - PPG_WINDOWS["photodiode"][3], 2),
                                              "led_distal": round(PPG_WINDOWS["led"][2] - WING_POCKET[2], 2)},
            "led_window_to_flex_edge_mm": round(PPG_WINDOWS["led"][2] - FLEX_Y[1], 2),
            "led_window_to_webbing_with_side_play_mm": round(PPG_WINDOWS["led"][2] - P.LUG_Y_SLOT, 2),
            "tall_capacitors_to_floor_mm": [round(PPG_BOARD_Z[0] - PPG_CAPS[0][4] - WING_FLOOR_LOW[1], 2), round(PPG_BOARD_Z[0] - PPG_CAPS[0][4] - WING_FLOOR_LOW[1] - TOL_PRINT, 2)],
            "small_capacitors_to_floor_mm": [round(PPG_BOARD_Z[0] - PPG_CAPS[1][4] - WING_FLOOR, 2), round(PPG_BOARD_Z[0] - PPG_CAPS[1][4] - WING_FLOOR - TOL_PRINT, 2)],
            "tall_capacitors_to_tab_channel_mm": round(WING_TAB[0] - PPG_CAPS[0][1], 2),
            "tab_on_its_floor_to_board_underside_mm": round(PPG_BOARD_Z[0] - WING_TAB[5] - PPG_TAB_T, 2)},
        "accelerometer_board_pods_11_and_15": {
            "board_mm": [7.0, 3.3, 0.8], "parts_top_above_skin_mm": ACC_PARTS_TOP,
            "to_sleeve_floor_mm": round(SLEEVE[0] - ACC_PARTS_TOP, 2), "roof_left_under_the_sleeve_mm": round(SLEEVE[0] - ACC_CAVITY[4], 2),
            "board_edge_to_pad_rows_along_the_arm_mm": [round(ACC_BOARD[2] - lane[0], 2), round(lane[1] - ACC_BOARD[3], 2)],
            "board_end_to_pod_body_face_mm": {"toward_j2": round(ACC_BOARD[0] - POD_D[0], 2), "away_from_j2": round(POD_D[1] - ACC_BOARD[1], 2)},
            "free_link_to_next_pod_mm": round(pitch - (POD_D[1] - POD_D[0]), 2),
            "free_link_if_the_body_gets_a_1_mm_wall_past_the_board_mm": round(pitch - (ACC_BOARD[1] + 1.0 - POD_D[0]), 2),
            "tightest_link_radius_then_mm": round(lay["tightest_free_link"]["bend_radius_mm"] * (pitch - (ACC_BOARD[1] + 1.0 - POD_D[0])) / lay["link_between_free_pods_mm"], 2)}}
    rep["pod13_wing"] = {
        "wing_d_mm": [round(WING_D[0], 2), round(WING_D[1], 2)], "wing_y_mm": [WING_Y[0], round(WING_Y[1], 2)], "wing_height_mm": WING_H,
        "tolerance_mm": WING_TOL,
        "tab_to_channel_mm": {"inner_side": [round(TAB[0] - WING_TAB[0], 2), round(TAB[0] - WING_TAB[0] - WING_TOL, 2)],
                              "outer_side": [round(WING_TAB[1] - TAB[1], 2), round(WING_TAB[1] - TAB[1] - WING_TOL, 2)],
                              "tip": [round(WING_TAB[4] - TAB[2], 2), round(WING_TAB[4] - TAB[2] - WING_TOL, 2)]},
        "walls_mm": {"d_plus_from_y_%.1f" % WING_WALL_FROM_Y: round(WING_D[1] - WING_TAB[1], 2), "proximal_end": round(WING_Y[1] - WING_TAB[4], 2),
                     "d_minus": round(WING_BOARD[0] - WING_D[0], 2), "lid": 1.0},
        "floors_under_the_board_mm": [WING_FLOOR, WING_FLOOR_LOW[1]],
        "pod14_body": {"near_edge_d_mm": round(pod14_edge, 2), "ends_at_y_mm": POD_Y[1],
                       "gap_round_the_wrist_to_wing_mm": [round(pod14_edge - WING_D[1], 2), round(pod14_edge - WING_D[1] - 2 * TOL_PRINT, 2)],
                       "gap_along_the_arm_to_the_wing_wall_mm": [round(WING_WALL_FROM_Y - POD_Y[1], 2), round(WING_WALL_FROM_Y - POD_Y[1] - 2 * TOL_PRINT, 2)]},
        "pod12_body_gap_mm": round(pitch - POD_D[1] + WING_D[0], 2),
        "webbing_edge_with_side_play_y_mm": P.LUG_Y_SLOT, "tab_top_under_sleeve_floor_mm": round(SLEEVE[0] - 1.45, 2)}
    gw = WEB_WRAP
    ub = P.B_U_OUT + P.LUG_SLOT
    Lb = P.lug_length("battery")
    # battery lug: the end is sewn on the outside of the bar; the strap goes over the bar, down through the opening on
    # the inside of the bar and on to pod 10. Leaving from the outside of the bar would double back into pod 10 on XL.
    bat = [(P.B_U_OUT + Lb + gw, wb - 3.0), (P.B_U_OUT + Lb + gw, wb + P.LUG_T + gw), (ub - gw, wb + P.LUG_T + gw), (ub - gw, wb - 1.0)]
    main = [P.side_to_world(1, fb, u, w) for u, w in bat]
    main.append(wrist.at(s_pod[9] + POD_D[0] - 1.5, WEB_MID)[0])            # the webbing runs straight into and out of a sleeve
    for i in range(9, BL.N_PODS):
        main += [wrist.at(s_pod[i] + POD_D[0], WEB_MID)[0], wrist.at(s_pod[i] + POD_D[1], WEB_MID)[0]]
    main.append(wrist.at(s_pod[15] + POD_D[1] + 1.5, WEB_MID)[0])
    ue = P.E_U_OUT + P.lug_length("emg")
    u_open = ue - P.E_LUG_BAR - gw
    lug = [(u_open, P.E_LUG_W_BAR - 1.5), (u_open, P.E_W_TOP + gw), (ue + gw, P.E_W_TOP + gw), (ue + gw, P.E_LUG_W_BAR - 1.0)]
    main += [P.side_to_world(-1, f, u, w) for u, w in lug]
    over = POD_H + 0.2 + P.WEB_T / 2
    ret = [main[-1], wrist.at(s_pod[15] + POD_W / 2, over)[0]] + \
          [wrist.at(s_pod[15] + POD_W / 2 - k, over)[0] for k in range(1, int(POD_W + pitch) + 1)]
    out["web"] = {"main": main, "return": ret}
    s_lug_b = bt["s_lug"]
    rep["webbing"] = {
        "battery_lug_tip_to_pod10_body_along_skin_mm": round(s_pod[9] + POD_D[0] - s_lug_b, 2),
        "battery_strap_bar_underside_above_skin_mm": round(bt["room_lug"], 2),"width_mm": P.WEB_W, "thickness_mm": P.WEB_T, "lug_opening_along_arm_mm": 2 * P.LUG_Y_SLOT,
                      "side_play_in_lug_mm": round(P.LUG_Y_SLOT - P.WEB_W / 2, 2),
                      "emg_strap_opening_mm": P.E_LUG_STRAP, "battery_strap_opening_mm": P.LUG_SLOT,
                      "sleeve_centre_to_pad_centre_mm": -BL.ROW_SHIFT_Y, "sleeve_opening_along_arm_mm": 2 * SLEEVE_HALF_Y,
                      "pod16_to_emg_bar_free_span_mm": round(math.dist(main[-5], main[-4]) + 1.5, 1)}

    # ---- hinge locks and the flex across each hinge
    def closure_at(fold):
        edge = P._sample(P.lug_under("emg"), 0.1)
        s_far = max(-wrist.s_of(P.side_to_world(-1, fold, u, w)) for u, w in edge)
        return (-s_far + wrist.C) - (s_pod[15] + POD_W / 2)

    skin = wrist.pts[::6]
    hinge = {}
    cases = [(kind, side, a, b, rel) for kind, side, a, b in (("emg", -1, 1, 2), ("battery", 1, 7, 6))
             for rel in (BOND_RELIEF, BOND_RELIEF - TOL_BOND_EDGE, BOND_RELIEF + TOL_BOND_EDGE)]
    for kind, side, n_side, n_centre, relief in cases:
        fold = mod[kind]["fold"]
        # bond edges: the pad regions next to the hinge, less the unbonded relief
        sa = s_pod[n_side] - side * (PAD_D / 2 - relief)
        sc = s_pod[n_centre] + side * (PAD_D / 2 - relief)
        free = BL.neutral_length(wrist, sa, sc)
        a_uw = BL.to_side(side, fold, *wrist.at(sa, BL.FLEX_MID)[0])
        c_xy = wrist.at(sc, BL.FLEX_MID)[0]

        def chord(deg):
            return math.dist(P.side_to_world(side, deg, *a_uw), c_xy)

        def bow(deg):
            """Height and radius of the bow a slack free length takes (circular arc)."""
            c = chord(deg)
            if c >= free:
                return 0.0, None
            lo, hi = 1e-4, math.pi
            for _ in range(60):
                mid = (lo + hi) / 2
                lo, hi = (mid, hi) if math.sin(mid) / mid > c / free else (lo, mid)
            half = (lo + hi) / 2
            rad = free / (2 * half)
            return rad * (1 - math.cos(half)), rad
        play = P.lock_play_deg(kind)
        lo_f, hi_f = fold + P.LOCK_BIAS_DEG - play, fold + P.LOCK_BIAS_DEG + play
        taut = fold
        while chord(taut) < free and taut > 0:
            taut -= 0.01
        tight = fold
        while tight < fold + 30 and (bow(tight + 0.1)[1] is None or bow(tight + 0.1)[1] >= BL.BEND_FACTOR * FLEX_T):
            tight += 0.1
        room_mid = room((sa + sc) / 2)[0]
        outline = P.side_outline(kind)
        near = [p for p in skin if p[0] * side > 0]

        def gap(deg):
            return P.min_gap([P.side_to_world(side, deg, u, w) for u, w in outline], near)
        backlash = math.degrees(2 * LINK_CLEARANCE / math.hypot(*P.stud_uw(kind)))
        if relief != BOND_RELIEF:                           # the bond edges at the two ends of their tolerance
            hinge[kind]["bond_edge_limits"].append({
                "relief_each_side_mm": round(relief, 2), "free_neutral_length_mm": round(free, 3),
                "slack_at_most_open_held_fold_mm": round(free - chord(lo_f), 3),
                "slack_at_most_closed_held_fold_mm": round(free - chord(hi_f), 3),
                "bow_radius_at_most_closed_held_fold_mm": None if bow(hi_f)[1] is None else round(bow(hi_f)[1], 1),
                "bow_height_at_most_closed_held_fold_mm": round(bow(hi_f)[0], 2)})
            continue
        face = []                                           # the wedge spacer's face under its pod, in the shell's frame
        n_wedge = 0 if kind == "emg" else 8
        for k in range(-13, 14):
            sx = s_pod[n_wedge] + k * 0.25
            face.append(BL.to_side(side, fold, *wrist.at(sx, STANDOFF)[0]))

        def face_gap(deg):
            g_ = [G.gap(P.side_to_world(side, deg, u, w), near) for u, w in face]
            return [round(min(g_), 2), round(max(g_), 2)]
        nose_uw = spacers["emg"]["profile"] if kind == "emg" else None
        natural = free - chord(fold)
        hinge[kind] = {
            "slack_as_bonded_mm": round(natural, 3),
            "after_bonding_at_the_open_end_of_the_backlash": {
                "hinge_can_only_close_by_deg": round(backlash, 2), "slack_then_mm": round(natural + chord(fold) - chord(fold + backlash), 3),
                "bow_height_mm": round(bow(fold + backlash)[0], 2), "bow_radius_mm": None if bow(fold + backlash)[1] is None else round(bow(fold + backlash)[1], 1)},
            "hinge_pin_play_mm": round(PIN_PLAY, 2),
            "bonded_with_the_shells_pulled_apart_then_pushed_together_by_pin_play_and_backlash": {
                "slack_then_mm": round(natural + chord(fold) - chord(fold + backlash) + PIN_PLAY, 3),
                "bow_height_mm": round(math.sqrt(3 * (natural + chord(fold) - chord(fold + backlash) + PIN_PLAY) * free / 8), 2),
                "bow_radius_mm": round(free ** 2 / (8 * math.sqrt(3 * (natural + chord(fold) - chord(fold + backlash) + PIN_PLAY) * free / 8)), 1),
                "room_above_flex_mm": round(room_mid - FLEX_T, 2)},
            "if_bonded_with_the_shells_pushed_together": {"flex_would_stretch_by_up_to_mm": round(max(0.0, PIN_PLAY + chord(fold - backlash) - chord(fold) - natural), 3)},
            "if_bonded_at_the_closed_end_instead": {
                "hinge_can_open_by_deg": round(backlash, 2), "flex_would_stretch_by_mm": round(max(0.0, chord(fold - backlash) - chord(fold) - natural), 3)},
            "gap_under_wedge_spacer_face_mm": {"at_fitted_fold": face_gap(fold), "at_most_closed_held_fold": face_gap(hi_f), "at_most_open_held_fold": face_gap(lo_f)},
            "backing_under_wedge_spacer_mm": {"at_most_closed_held_fold": round(face_gap(hi_f)[0] - FLEX_T - BOND_T, 2),
                                              "at_most_open_held_fold": round(face_gap(lo_f)[1] - FLEX_T - BOND_T, 2)},
            "shell_to_skin_mm": {"at_fitted_fold": round(gap(fold), 2), "at_most_closed_held_fold": round(gap(hi_f), 2)},
            "backing_under_plain_shell_at_most_closed_held_fold_mm": round(gap(hi_f) - FLEX_T - BOND_T, 2),
            "bond_edge_limits": [],
            "plate_backlash_deg": round(backlash, 2), "plate_position_accuracy_deg": round(play - backlash / 2, 2),

            "worn_fold_deg": fold, "plate_made_for_fold_deg": round(fold + P.LOCK_BIAS_DEG, 1),
            "side_stud_radius_mm": round(math.hypot(*P.stud_uw(kind)), 1), "stud_position_tolerance_mm": P.LINK_TOL,
            "plate_play_deg": round(play, 2),
            "fold_range_held_deg": [round(lo_f, 2), round(hi_f, 2)],
            "free_neutral_length_between_bond_edges_mm": round(free, 3), "unbonded_relief_each_side_mm": BOND_RELIEF,
            "chord_at_worn_fold_mm": round(chord(fold), 3), "slack_at_worn_fold_mm": round(free - chord(fold), 3),
            "flex_goes_taut_at_fold_deg": round(taut, 2), "opening_allowed_past_worn_fold_deg": round(fold - taut, 2),
            "slack_at_most_open_held_fold_mm": round(free - chord(lo_f), 3),
            "slack_at_most_closed_held_fold_mm": round(free - chord(hi_f), 3),
            "bow_at_most_closed_held_fold_mm": {"height": round(bow(hi_f)[0], 2), "radius": None if bow(hi_f)[1] is None else round(bow(hi_f)[1], 1),
                                                "room_above_flex_mm": round(room_mid - FLEX_T, 2)},
            "closing_allowed_before_2_mm_radius_deg": round(tight - fold, 1),
            "shell_to_skin_at_worn_fold_mm": round(gap(fold), 2), "shell_to_skin_at_most_closed_held_fold_mm": round(gap(hi_f), 2),
            "laid_flat_chord_mm": round(chord(0.0), 2)}
    rep["hinge_locks"] = hinge
    he = hinge["emg"]["fold_range_held_deg"]
    c_nom = closure_at(f)
    dep = BL.J2_DEPTH_RANGE[1] - BL.J2_DATUM_TO_WALL
    len_tol = 0.001 * 15 * pitch                               # 0.1 % on the length of the flex between pods 1 and 16
    lug_tol = TOL_PRINT * 0.5                                  # 0.15 mm on the lug moves its footprint by half of that

    def bar_gap(fold, shift):
        """Straight distance from pod 16's body to the strap bar, with the band shifted along the skin."""
        (x16, z16), n16, t16 = wrist.at(s_pod[15] + shift)
        body = [(x16 + a * t16[0] + b * n16[0], z16 + a * t16[1] + b * n16[1]) for a in (-POD_W / 2, POD_W / 2) for b in (0.0, POD_H)]
        bar = [P.side_to_world(-1, fold, u, w) for u, w in P._sample(P.lug_polys("emg")["bar"] + P.lug_polys("emg")["bar"][:1], 0.1)]
        return min(math.dist(c, q) for c in body for q in bar)
    worst = closure_at(he[1]) - len_tol - lug_tol - TOL_FLEX_PLACING   # most closed held fold, long flex, long lug, shallow seat, band placed 0.30 mm toward the closure
    best = closure_at(he[0]) + len_tol + lug_tol + dep + TOL_FLEX_PLACING   # most open held fold, short flex, short lug, deep seat
    rep["closure"] = {
        "minimum_mm": BL.CLOSURE_MIN, "pads_placed_at": "the 9.5 mm pitch of the flex's neutral line",
        "clear_skin_nominal_mm": round(c_nom, 2), "nominal_margin_mm": round(c_nom - BL.CLOSURE_MIN, 2),
        "if_the_pitch_were_on_the_skin_mm": lay["closure_if_pitch_were_on_the_skin_mm"],
        "with_straight_8.3_mm_lug_mm": lay["closure_with_straight_8.3_mm_lug_mm"],
        "limit_cases_mm": {"emg_hinge_most_open_held_fold": round(closure_at(he[0]), 2), "emg_hinge_most_closed_held_fold": round(closure_at(he[1]), 2),
                           "flex_length_tolerance": round(len_tol, 2), "lug_print_tolerance": round(lug_tol, 2),
                           "band_placement_nose_peg_and_hand": TOL_FLEX_PLACING, "deep_seat_adds": round(dep, 2)},
        "worst_case_terms": "most closed held fold, flex length +0.1 %, lug print, band placement; the deep seat is left out because it only adds",
        "worst_case_mm": round(worst, 2), "worst_case_margin_mm": round(worst - BL.CLOSURE_MIN, 2), "best_case_mm": round(best, 2),
        "smallest_wrist_that_keeps_the_minimum_mm": round(wrist.C - (worst - BL.CLOSURE_MIN), 1),
        "pod16_body_to_strap_bar_mm": {"nominal": round(bar_gap(f, 0.0), 2), "worst_case": round(bar_gap(he[1], len_tol), 2),
                                       "best_case": round(bar_gap(he[0], -len_tol - dep), 2)}}
    rep["hinge_lock_assembly"] = {
        "fastening": "four headless 2.0 mm studs with a 1.3 mm neck; the 1.2 mm fit plate goes on along the arm; a 0.6 mm keeper with four "
                     "open slots slides %.1f mm down into the necks and snaps past the two centre studs" % P.KEEPER_TRAVEL,
        "stud_in_plate_hole_clearance_mm": LINK_CLEARANCE, "hole_position_tolerance_mm": round(P.LINK_TOL - LINK_CLEARANCE, 2),
        "keeper_axial_play_mm": round(P.STUD_NECK_L - P.KEEPER_T, 2), "plate_axial_play_mm": round(P.STUD_L - P.LINK_T, 2),
        "module_length_along_arm_mm": round(2 * P.Y_HALF_OUT + P.STUD_L + P.STUD_NECK_L + P.STUD_CAP_L, 2),
        "sequence": ["1. Pin both side shells to the centre shell and fit the three boards, the cell and the lids.",
                     "2. Peg the four spacers of the wrist size into their sockets and bond them.",
                     "3. Push the fit plate of that size onto the four studs from the distal end and slide the keeper down until it snaps.",
                     "4. Check both folds against the plate's size mark with the shells pulled apart at each hinge.",
                     "5. Feed the flex tail through the lug's flex opening and the wall slot into J2 and close the latch.",
                     "6. Wrap the flex round the wedge spacer's nose and lay it along the underside.",
                     "7. Bond the backing of pods 1 to 9 from the skin side, with each side shell pulled away from the centre shell (pin play taken up "
                     "outward) and each hinge at the open end of the plate's backlash. Leave %.1f mm unbonded at the pad regions beside each hinge." % BOND_RELIEF,
                     "8. Fit the strap. The plate and keeper stay on in use. No bonded hinge is opened at any step."]}
    rep["spacers"] = {k: {kk: ([round(x, 2) for x in vv] if isinstance(vv, tuple) else vv) for kk, vv in v.items()
                          if kk not in ("profile", "lip", "arm", "frame")} for k, v in spacers.items()}
    return out


if __name__ == "__main__":
    report = {"parameters": {"flex_t": FLEX_T, "bond_t": BOND_T, "standoff": STANDOFF, "spacer_min": SPACER_MIN, "seat_depth": SEAT_DEPTH,
                             "backing_region_w": BACKING_W, "bond_relief": BOND_RELIEF, "emg_lug": {"flex_opening": P.E_LUG_FLEX, "rib": P.E_LUG_RIB,
                             "strap_opening": P.E_LUG_STRAP, "bar": [P.E_LUG_BAR, P.LUG_T], "length": P.lug_length("emg"), "bar_raised_by": P.E_LUG_W_BAR - P.E_UNDER[-1][1]},
                             "tolerances": {"flex_outline": TOL_FLEX_OUTLINE, "flex_placing": TOL_FLEX_PLACING, "print": TOL_PRINT, "copper_to_edge": COPPER_TO_EDGE,
                                            "fit_plate_stud_position": P.LINK_TOL, "lock_bias_deg": P.LOCK_BIAS_DEG}},
              "sizes": {s: band(s)["report"] for s in SIZES}}
    with open(os.path.join(HERE, "band_fit.json"), "w") as fh:
        json.dump(report, fh, indent=1)
    for s in SIZES:
        r = report["sizes"][s]
        print(s, json.dumps({k: r[k] for k in ("flex", "hinge_locks", "closure", "proximal_edge", "spacers")}))
