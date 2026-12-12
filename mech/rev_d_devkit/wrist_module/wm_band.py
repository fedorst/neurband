"""wm_band.py - cross-section geometry of the electrode band under and beside the wrist module (plain Python).

For one wrist size this file works out, in the plane across the wrist, the printed spacers, the
path of the electrode flex from J2 to pod 16, the compliant backing behind each pad-bearing region,
the strap pods and the path of the webbing. spacers.py and assembly.py extrude these outlines, and
band_fit.py writes the checks. Pod positions come from ../electrode_band/band_layout.py.

Stack in the worn section, from the skin outward: gold pads on the skin face of the 0.20 mm flex,
the compliant backing with its bond line (0.55 mm in the 0.75 mm gap), then a spacer or the shell.
The flex is not glued to a shell. It lies on the skin and the backing holds it there.

Frames as wm_params.py: world X across the wrist, Z up; side shell (u, w) from its hinge axis.
Along the arm, +Y is proximal. All lengths in mm.
"""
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
NOTCH_Y = 9.2                  # proximal flex edge under the centre shell (antenna area and clip holes)
NOTCH_D = (15.5, 60.5)         # flat part of the notch, measured along the flex from the centre of pod 1
NOTCH_BLEND = 2.5              # length of each rounded transition, outside the flat part
NOTCH_R = 1.0                  # radius of both corners of a transition
TAIL_HALF = BL.TAIL_W / 2      # 9.3
NECK_AFTER_BEND = 2.0          # the tail starts to widen this far after the lower bend
BACKING_Y = (ROW_Y[0] - PAD_D / 2 - 0.15, ROW_Y[2] + PAD_D / 2 + 0.15)   # -17.9 to +8.9
POD_W = BL.POD_W               # 7.0
POD_H = BL.POD_H               # 4.9
POD_Y = (-18.5, 11.5)          # strap pod body: the pad rows plus the strap sleeve, which sits 4.5 mm proximal
SLEEVE = (3.2, 4.6)            # strap sleeve in a pod, as heights above the skin
SLEEVE_HALF_Y = 10.5
WEB_MID = (SLEEVE[0] + SLEEVE[1]) / 2
WEB_WRAP = 0.2 + P.WEB_T / 2   # centre line of webbing wrapped on a bar
SPACER_Y = (FLEX_Y[0] - 0.1 - LIP_W, 13.3)              # side spacers: distal lip to the proximal peg
CENTRE_SPACER_Y = (FLEX_Y[0] - 0.1 - LIP_W, NOTCH_Y + 0.1 + LIP_W)
ARM_Y1 = 16.6                  # the hinge spacers' arm to the proximal ear
ARM_HALF_X = 1.5
PEG_D, PEG_L = 1.0, 1.3
SOCKET_D, SOCKET_DEPTH = 1.1, 1.5
CENTRE_SOCKET_DEPTH = 1.15     # leaves 1.05 mm under the pin bore
PEG_Y_SIDE = 12.6              # in the lug cheeks
PEG_Y_CENTRE = 15.6            # in the centre shell's ears
E_PEG_U = P.E_U_OUT + 1.2
B_PEG_U = P.B_U_OUT + 1.25
EAR_U1 = P.B_U_OUT + 2.0       # the battery spacer's two ears under the lug cheeks
EAR_T = 1.5
EAR_Y = (11.4, 13.3)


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
    for kind, side, under, u_out, w_lid in (("emg", -1, P.E_UNDER, P.E_U_OUT, P.E_W_LID_IN), ("battery", 1, P.B_UNDER, P.B_U_OUT, P.B_W_LID_IN)):
        f = mod[kind]["fold"]
        tray = [(P.U_TRAY0, P.lerp_profile(under, P.U_TRAY0))] + [p for p in under if p[0] > P.U_TRAY0] + [(u_out, w_lid), (P.U_TRAY0, w_lid)]
        web = [(P.U_WEB0, P.W_LOW), (P.U_TRAY0 + 0.1, P.W_LOW), (P.U_TRAY0 + 0.1, w_lid), (P.U_WEB0, w_lid)]
        barrel = [(P.BARREL_R * math.cos(math.radians(d)), P.BARREL_R * math.sin(math.radians(d))) for d in range(0, 360, 5)]
        for name, poly in (("tray", tray), ("web", web), ("barrel", barrel), ("cheek", P.lug_polys(kind)["cheek"])):
            polys.append((kind, [P.side_to_world(side, f, u, w) for u, w in poly]))
    return polys


def path_length(pts):
    return sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts, pts[1:]))


def cut_path(pts, d0, d1):
    """The part of a polyline between path lengths d0 and d1."""
    out, acc = [], 0.0
    for a, b in zip(pts, pts[1:]):
        seg = math.hypot(b[0] - a[0], b[1] - a[1])
        for d in (d0, d1):
            if acc < d < acc + seg or (d == d0 and not out and abs(acc - d) < 1e-9):
                k = (d - acc) / seg
                out.append((a[0] + k * (b[0] - a[0]), a[1] + k * (b[1] - a[1])))
        if d0 < acc + seg <= d1 + 1e-9 and (not out or out[-1] != b):
            out.append(b)
        acc += seg
    return out


def strip(pts, lo, hi):
    """Closed outline of a strip along a polyline, from lo to hi on the left of the direction of travel."""
    left, right = [], []
    for i, (x, z) in enumerate(pts):
        (xa, za), (xb, zb) = pts[max(i - 1, 0)], pts[min(i + 1, len(pts) - 1)]
        n = math.hypot(xb - xa, zb - za) or 1e-9
        nx, nz = -(zb - za) / n, (xb - xa) / n
        left.append((x + nx * hi, z + nz * hi))
        right.append((x + nx * lo, z + nz * lo))
    return right + left[::-1]


def min_radius(pts, span=1.0):
    """Smallest radius of a polyline, from the turn over about span mm of path either side of each point."""
    acc = [0.0]
    for a, b in zip(pts, pts[1:]):
        acc.append(acc[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    best, where = 1e9, None
    for i in range(1, len(pts) - 1):
        j = i
        while j > 0 and acc[i] - acc[j] < span:
            j -= 1
        k = i
        while k < len(pts) - 1 and acc[k] - acc[i] < span:
            k += 1
        a, b, c = pts[j], pts[i], pts[k]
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
    s1 = e["s_wall"] + BL.ROOT_INSET
    s_pod = [s1 + n * pitch for n in range(BL.N_PODS)]
    out = {"size": size, "wrist": wrist, "mod": mod, "layout": lay, "s_pod": s_pod, "fold": mod["fold"], "report": {}}
    rep = out["report"]

    def room(s, owner=None):
        """Height available above the skin at s: to the module, less the clearance to bodies the spacer is not fixed to."""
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

    def profile(owner, sa, sb, ds=0.2):
        """Outline between the spacer face (STANDOFF above the skin) and the module, from sa to sb."""
        n = max(2, int(round(abs(sb - sa) / ds)))
        ss = [sa + (sb - sa) * k / n for k in range(n + 1)]
        bottom = [wrist.at(s, STANDOFF)[0] for s in ss]
        top = []
        for s in ss:
            p, nn, _ = wrist.at(s)
            r, _ = room(s, owner)
            top.append(None if r is None else (p[0] + nn[0] * r, p[1] + nn[1] * r))
        return bottom, top, ss

    def lip(sa, sb):
        pts = [wrist.at(sa + (sb - sa) * k / 40, 0.0)[0] for k in range(41)]
        return [wrist.at(sa + (sb - sa) * k / 40, STANDOFF - SEAT_DEPTH)[0] for k in range(41)] + \
               [wrist.at(sa + (sb - sa) * k / 40, STANDOFF + 0.1)[0] for k in range(40, -1, -1)], pts

    spacers = {}
    # ---- EMG wedge spacer: from the nose the flex bends round, inward to where it would be thinner than SPACER_MIN
    root_pts, root = BL.root_path(wrist, mod, s_pod[-1] + POD_W / 2 + 1.0)
    f = e["fold"]
    u0, w_c = P.E_U_OUT, root["lower_bend_centre_w_mm"]
    r_nose = P.FLEX_BEND_R - FLEX_T / 2
    a_end = -root["lower_bend_turn_deg"]
    a_j = a_end - math.degrees(math.acos((P.FLEX_BEND_R + FLEX_T / 2 - STANDOFF) / r_nose))   # where the nose meets the spacer face
    s_in = run("emg", e["s_wall"] + 0.5, 0.2, s_pod[1])
    junction = P.side_to_world(-1, f, u0 + r_nose * math.cos(math.radians(a_j)), w_c + r_nose * math.sin(math.radians(a_j)))
    s_j = wrist.s_of(junction)
    bottom, top, _ = profile("emg", s_in, s_j)
    nose = [(u0 + r_nose * math.cos(math.radians(a_j + (0 - a_j) * k / 24)), w_c + r_nose * math.sin(math.radians(a_j + (0 - a_j) * k / 24)))
            for k in range(25)]
    w0 = P.E_UNDER[-1][1]
    inner_top = BL.to_side(-1, f, *top[0])
    outline = to_side_pts(-1, f, bottom) + nose + [(u0 + r_nose, w0), (inner_top[0], P.lerp_profile(P.E_UNDER, inner_top[0]))]
    lip_poly, _ = lip(s_in, s_j)
    spacers["emg"] = {"frame": "emg", "profile": outline, "lip": to_side_pts(-1, f, lip_poly), "s": (s_j, s_in),
                      "thickness_at_wall_mm": round(room(e["s_wall"] + 0.3, "emg")[0] - STANDOFF, 2)}
    # ---- battery wedge spacer: from where it is thick enough, outward to the outer edge of pod 9's region
    fb = bt["fold"]
    # Its outer end is the outer edge of pod 9's region. Seen along the skin's normal that edge is past the
    # lug, so the outline is closed in the shell's frame: the end face runs straight up to the underside.
    s_out = s_pod[8] + POD_W / 2
    s_in_b = run("battery", bt["s_wall"] - 0.3, -0.2, s_pod[7] - POD_W / 2)
    bottom, top, _ = profile("battery", s_in_b, s_out)
    in_top = BL.to_side(1, fb, *top[0])
    wb = P.B_UNDER[-1][1]
    low = to_side_pts(1, fb, bottom)
    u_end = min(low[-1][0], P.B_U_OUT + 0.5)
    outline = low + [(u_end, wb), (in_top[0], wb)]
    out_top = (u_end, wb)
    lip_poly, _ = lip(s_in_b, s_out)
    spacers["battery"] = {"frame": "battery", "profile": outline, "lip": to_side_pts(1, fb, lip_poly), "s": (s_in_b, s_out),
                          "outer_end_u_mm": round(out_top[0], 2),
                          "thickness_at_wall_mm": round(room(bt["s_wall"] - 0.3, "battery")[0] - STANDOFF, 2)}
    # ---- hinge spacers, fixed to the centre shell: under pod 3 (EMG hinge) and pod 7 (battery hinge)
    for name, sgn, n_pod in (("centre_emg", -1, 2), ("centre_battery", 1, 6)):
        s_axis = wrist.s_of((sgn * P.X_HINGE, P.Z_HINGE - 6.0))
        s_far = max(sgn * (s_pod[n_pod] + sgn * POD_W / 2), sgn * wrist.s_of((sgn * (P.X_HINGE + ARM_HALF_X), P.Z_HINGE - 6.0))) * sgn
        s_outer = run("centre", s_axis, 0.2 * sgn, s_far)
        s_inner = run("centre", s_axis, -0.2 * sgn, s_pod[n_pod] - sgn * POD_W / 2)
        bottom, top, ss = profile("centre", s_inner, s_outer)
        arm = [(b, t) for b, t in zip(bottom, top) if abs(b[0] - sgn * P.X_HINGE) <= ARM_HALF_X]
        lip_poly, _ = lip(s_inner, s_outer)
        spacers[name] = {"frame": "world", "profile": bottom + top[::-1], "lip": lip_poly, "s": (s_inner, s_outer),
                         "arm": [b for b, _ in arm] + [t for _, t in arm][::-1],
                         "thickness_under_axis_mm": round(room(s_axis, "centre")[0] - STANDOFF, 2)}
    out["spacers"] = spacers

    def covered(s):
        return any(min(v["s"]) - 1e-6 <= s <= max(v["s"]) + 1e-6 for v in spacers.values())

    # ---- backing behind each pad-bearing region under the module, and what the pads land on
    backing, landing = [], []
    for n in range(9):
        ss = [s_pod[n] - POD_W / 2 + POD_W * k / 28 for k in range(29)]
        gap = [STANDOFF if covered(s) else room(s)[0] for s in ss]
        lo = [wrist.at(s, FLEX_T)[0] for s in ss]
        hi = [wrist.at(s, g - BOND_T)[0] for s, g in zip(ss, gap)]
        backing.append((n + 1, lo + hi[::-1]))
        pad = [g for s, g in zip(ss, gap) if abs(s - s_pod[n]) <= PAD_D / 2 + 1e-6]
        who = room(s_pod[n])[1]
        (x, z), _, _ = wrist.at(s_pod[n])
        if who == "centre":
            where = (round(x, 2), None)
        else:
            where = (None, round(BL.to_side(-1 if who == "emg" else 1, mod[who]["fold"], x, z)[0], 2))
        landing.append({"pod": n + 1, "carrier_body": who, "world_x_mm": where[0], "shell_u_mm": where[1],
                        "on_spacer": [covered(s_pod[n] - PAD_D / 2), covered(s_pod[n]), covered(s_pod[n] + PAD_D / 2)],
                        "gap_under_pad_mm": [round(min(pad), 2), round(max(pad), 2)],
                        "backing_thickness_mm": [round(min(pad) - FLEX_T - BOND_T, 2), round(max(pad) - FLEX_T - BOND_T, 2)],
                        "largest_step_in_gap_mm": round(max(abs(a - b) for a, b in zip(gap, gap[1:])), 2)})
    out["backing"], rep["pad_landing"] = backing, landing

    # ---- the flex: one strip from J2 to 1 mm past pod 16, lying on the skin
    acc = path_length(root_pts)
    d_wall = 3.5                                              # J2 contact datum to the wall's outer face
    d_contact = d_wall + root["wall_slot_to_skin_contact_mm"]
    d_pod1 = acc - (s_pod[-1] + POD_W / 2 + 1.0 - s_pod[0])
    d_neck = d_contact + NECK_AFTER_BEND
    n0, n1 = d_pod1 + NOTCH_D[0] - NOTCH_BLEND / 2, d_pod1 + NOTCH_D[1] + NOTCH_BLEND / 2
    out["flex"] = {"centre_line": root_pts,
                   "sections": [(cut_path(root_pts, 0.0, d_neck), -TAIL_HALF, TAIL_HALF),
                                (cut_path(root_pts, d_neck, n0), FLEX_Y[0], FLEX_Y[1]),
                                (cut_path(root_pts, n0, n1), FLEX_Y[0], NOTCH_Y),
                                (cut_path(root_pts, n1, acc), FLEX_Y[0], FLEX_Y[1])]}
    pads = []
    for n in range(BL.N_PODS):
        ss = [s_pod[n] - PAD_D / 2 - 0.2 + (PAD_D + 0.4) * k / 16 for k in range(17)]
        seg = [wrist.at(s, 0.0)[0] for s in ss] + [wrist.at(s, PAD_T)[0] for s in ss[::-1]]
        c, nn, _ = wrist.at(s_pod[n])
        pads.append((n + 1, seg, c, nn))
    out["pads"] = pads
    r_skin, d_r = min_radius(cut_path(root_pts, d_contact + 1.0, d_pod1 + 8 * pitch + POD_W / 2), 1.5)
    rep["flex"] = {
        "length_mm": round(acc, 1), "j2_datum_to_wall_face_mm": d_wall,
        "j2_datum_to_skin_contact_mm": round(d_contact, 2), "j2_datum_to_pod1_centre_mm": round(d_pod1, 2),
        "tail_starts_to_widen_at_mm": round(d_neck, 2), "full_width_needed_by_mm": round(d_pod1 - PAD_D / 2, 2),
        "upper_bend": {"radius_mm": P.FLEX_BEND_R, "turn_deg": 90.0, "formed_by": "the bead under the wall slot, radius %.1f" % P.E_FORMER_R},
        "lower_bend": {"radius_mm": P.FLEX_BEND_R, "turn_deg": root["lower_bend_turn_deg"],
                       "formed_by": "the nose of the EMG wedge spacer, radius %.1f" % r_nose},
        "straight_run_between_bends_mm": root["straight_run_down_the_wall_mm"],
        "smallest_radius_under_module_mm": round(r_skin, 1), "at_mm_from_j2_datum": round(d_r, 1),
        "limit_mm": BL.BEND_FACTOR * FLEX_T,
        "tightest_strap_link": lay["tightest_free_link"],
        "notch": {"edge_y_mm": NOTCH_Y, "flat_from_pod1_centre_mm": list(NOTCH_D), "blend_length_mm": NOTCH_BLEND, "corner_radius_mm": NOTCH_R,
                  "flat_from_j2_datum_mm": [round(d_pod1 + NOTCH_D[0], 2), round(d_pod1 + NOTCH_D[1], 2)],
                  "flat_world_x_mm": [round(wrist.at(s_pod[0] + NOTCH_D[0])[0][0], 2), round(wrist.at(s_pod[0] + NOTCH_D[1])[0][0], 2)]}}

    # ---- strap pods 10 to 16 and the webbing
    pods = []
    for n in range(9, BL.N_PODS):
        a, b = s_pod[n] - POD_W / 2, s_pod[n] + POD_W / 2
        body = [wrist.at(a, STANDOFF)[0], wrist.at(b, STANDOFF)[0], wrist.at(b, POD_H)[0], wrist.at(a, POD_H)[0]]
        sleeve = [wrist.at(a, SLEEVE[0])[0], wrist.at(b, SLEEVE[0])[0], wrist.at(b, SLEEVE[1])[0], wrist.at(a, SLEEVE[1])[0]]
        pods.append((n + 1, body, sleeve))
    out["pods"] = pods
    g = WEB_WRAP
    bw = P.B_UNDER[-1][1]
    ub = P.B_U_OUT + P.LUG_SLOT
    L = P.lug_length("battery")
    bat = [(ub - g, bw - 5.0), (ub - g, bw + P.LUG_T + g), (P.B_U_OUT + L + g, bw + P.LUG_T + g), (P.B_U_OUT + L + g, bw - 1.0)]
    main = [P.side_to_world(1, fb, u, w) for u, w in bat]
    for n in range(9, BL.N_PODS):
        main += [wrist.at(s_pod[n] - POD_W / 2, WEB_MID)[0], wrist.at(s_pod[n] + POD_W / 2, WEB_MID)[0]]
    ue = P.E_U_OUT + P.lug_length("emg")
    u_open = ue - P.E_LUG_BAR - g
    lug = [(u_open, P.E_LUG_W_BAR - 1.5), (u_open, P.E_W_TOP + g), (ue + g, P.E_W_TOP + g), (ue + g, P.E_LUG_W_BAR - 1.0)]
    main += [P.side_to_world(-1, f, u, w) for u, w in lug]
    over = POD_H + 0.2 + P.WEB_T / 2
    ret = [main[-1], wrist.at(s_pod[15] + POD_W / 2, over)[0]] + \
          [wrist.at(s_pod[15] + POD_W / 2 - k, over)[0] for k in range(1, int(POD_W + pitch) + 1)]
    out["web"] = {"main": main, "return": ret}
    rep["webbing"] = {"width_mm": P.WEB_W, "thickness_mm": P.WEB_T, "lug_opening_along_arm_mm": 2 * P.LUG_Y_SLOT,
                      "emg_strap_opening_mm": P.E_LUG_STRAP, "battery_strap_opening_mm": P.LUG_SLOT,
                      "sleeve_centre_to_pad_centre_mm": -BL.ROW_SHIFT_Y, "sleeve_opening_along_arm_mm": 2 * SLEEVE_HALF_Y,
                      "pod16_to_emg_bar_free_span_mm": round(math.dist(main[-5], main[-4]), 1)}

    # ---- the flex across each hinge: free length between the two regions the backing holds, against the fold
    hinge = {}
    for name, side, n_side, n_centre, kind in (("emg", -1, 1, 2, "emg"), ("battery", 1, 7, 6, "battery")):
        fold = mod[kind]["fold"]
        sa = s_pod[n_side] + (PAD_D / 2 if side < 0 else -PAD_D / 2)
        sc = s_pod[n_centre] + (-PAD_D / 2 if side < 0 else PAD_D / 2)
        free = abs(sc - sa)
        a_uw = BL.to_side(side, fold, *wrist.at(sa, FLEX_T / 2)[0])
        c_xy = wrist.at(sc, FLEX_T / 2)[0]

        def chord(deg):
            return math.dist(P.side_to_world(side, deg, *a_uw), c_xy)
        open_deg = fold
        while open_deg > 0 and chord(open_deg - 0.1) < free:
            open_deg -= 0.1
        hinge[name] = {"free_flex_between_pad_regions_mm": round(free, 2), "chord_at_worn_fold_mm": round(chord(fold), 2),
                       "slack_at_worn_fold_mm": round(free - chord(fold), 2),
                       "flex_goes_taut_when_opened_by_deg": round(fold - open_deg, 1),
                       "chord_laid_flat_mm": round(chord(0.0), 2),
                       "chord_folded_5_deg_further_mm": round(chord(fold + 5.0), 2),
                       "skin_side_distance_below_axis_mm": round(P.Z_HINGE - wrist.at((sa + sc) / 2)[0][1], 1)}
    rep["flex_across_hinges"] = hinge
    rep["closure"] = {"clear_skin_mm": lay["clear_skin_at_closure_mm"], "minimum_mm": BL.CLOSURE_MIN,
                      "with_straight_8.3_mm_lug_mm": lay["closure_with_straight_8.3_mm_lug_mm"],
                      "pod16_body_to_strap_bar_mm": lay["pod16_body_to_emg_strap_bar_mm"]}
    rep["spacers"] = {k: {kk: (vv if not isinstance(vv, tuple) else [round(x, 2) for x in vv]) for kk, vv in v.items()
                          if kk not in ("profile", "lip", "arm", "frame")} for k, v in spacers.items()}
    return out


if __name__ == "__main__":
    import json
    for size in SIZES:
        b = band(size)
        print(size, json.dumps(b["report"], indent=1))
