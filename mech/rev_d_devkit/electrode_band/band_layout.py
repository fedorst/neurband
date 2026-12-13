"""band_layout.py - where the 16 electrode pods of the rev D devkit sit around the wrist (concept).

The wrist module (three hinged shells, ../wrist_module) covers about half of the wrist, so most
pods lie under it. This script places a chain of 16 pods on the four wrist sizes, says which shell
each pod is under, how much room there is between the skin and that shell, and what carries the
pads there. It also checks the bend radius of the flex between free pods, the gap left at the
strap closure and the height of the sensor boards against the room.

The chain runs one way. The flex leaves J2 through the slot in the EMG shell's outer wall, turns
down round the wall and runs back under the EMG shell, the centre shell and the battery shell, and
then on round the underside of the wrist. Pod 1 is the first pod under the EMG shell and pod 16 is
the free end beside the EMG shell's strap lug.

Frames (as wm_params.py): X across the wrist with the battery shell at +X, Z up with the top of
the wrist at z = 0. Arc position s runs along the skin from the top of the wrist, positive toward
the battery side. Along the arm, +Y is proximal (toward the elbow).

Plain Python plus matplotlib. Run from the repo root:
  uv run --with matplotlib python mech/rev_d_devkit/electrode_band/band_layout.py
Writes band_layout.json, band_layout.md (the tables) and renders/*.png beside this file.
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "wrist_module"))
sys.path.insert(0, os.path.dirname(HERE))
import wm_params as P  # noqa: E402
G = P.G

# ---------------- parameters (mm) ----------------
N_PODS = 16
POD_W = 7.0                 # stiff width of one pod round the wrist (band16.py)
STRAP_POD_W = 7.3           # a strap pod is 0.3 mm wider toward J2, to cover the track that runs 3.6 mm from its centre
PAD_D = 6.5                 # gold pad diameter
PAD_Y = (-10.0, 0.0, 10.0)  # P, bias and N pads along the arm, before the shift below
ROW_SHIFT_Y = -4.5          # the pad rows sit this far from the module's centre line (negative is distal)
FLEX_HALF_L = 15.0          # half-length of the flex along the arm
FLEX_T = 0.20               # four copper layers, the thinnest build the fab lists
BEND_FACTOR = 10            # the fab asks for a bend radius of 10 x thickness on a multilayer flex
FOAM_WORN = 0.55            # compliant backing behind each pad-bearing region, compressed, bond line included
STANDOFF = FLEX_T + FOAM_WORN   # skin to the shell or spacer face behind the backing, 0.75
FLEX_MID = FLEX_T / 2       # the gold pads are part of the flex's skin face, so the flex lies on the skin
STRAIGHT_LUG = 8.3          # the first EMG lug with two openings in a row, kept as the failing closure baseline
DIRECT_MAX = 1.30           # up to this room the pad sits on the shell with a thicker foam dot
SPACER_MIN = 0.6            # thinnest spacer that prints; below it the spacer ends and thicker foam takes over
POD_H = 4.9                 # height of a free pod on the strap (rev C pod)
ROOT_INSET = 4.25           # pod 1 centre, measured inward from the EMG shell's outer wall
CLOSURE_MIN = 8.0           # least clear skin between pod 16 and the EMG strap lug
FLEX_PITCH = {"S": 8.2, "M": 9.5, "L": 9.5, "XL": 9.5}   # pod pitch of the flex drawn for each size
ROOT_BEND_R = P.FLEX_BEND_R # both bends of the flex round the EMG shell's outer wall
TAIL_W = 18.6               # flex width at J2: 61 x 0.3 + 0.3 mm (connector drawing)
TAIL_T = 0.20               # flex thickness J2 accepts, +/- 0.03
TAPER_START_FROM_WALL = 5.0 # the 18.6 mm tail starts to widen this far past the wall face: 0.5 mm below the lug on its way down
TAPER_END_BEFORE_POD1 = 3.55    # the flex is 30 mm wide from this far before pod 1's centre (0.3 mm before the pad edge)
NOTCH_Y = 9.2               # proximal edge of the flex under the centre shell
NOTCH_D = (15.5, 60.5)      # flat part of that notch, measured from pod 1's centre
NOTCH_BLEND = 2.5           # length of the blend outside each end of the flat part
NOTCH_R = 1.0               # radius of both corners of a blend

# sensor boards: pod numbers and the height each needs between the skin and whatever is above it
SENSORS = {"acc": (11, 15), "press": (10, 12, 14, 16), "ppg": (13,)}
BOARD_T = 0.8               # sensor board thickness (the thinnest the fab assembles at its base price)
COVER = 0.4                 # pod body or spacer above the tallest part
STACK = {                   # (what, mm) from the skin outward
    "acc": [("flex and solder", 0.3), ("board", BOARD_T), ("LIS2DW12 and its capacitors", 0.75), ("cover", COVER)],
    "press": [("silicone face", 0.3), ("BMP581", 0.80), ("board", BOARD_T), ("0402 parts", 0.5), ("cover", COVER)],
    "ppg": [("window", 0.2), ("MAXM86161", 1.45), ("board", BOARD_T), ("0402 parts", 0.5), ("cover", COVER)],
}
NEED = {k: round(sum(h for _, h in v), 2) for k, v in STACK.items()}
SENSOR_NAME = {"acc": "LIS2DW12 accelerometer", "press": "BMP581 pressure sensor", "ppg": "MAXM86161 optical module"}
SENSOR_COLOUR = {"acc": "#d6578c", "press": "#2a78d6", "ppg": "#1cae7a"}

# things on the centre board that the proximal pad row must stay clear of (world x0, x1, y0, y1)
ANTENNA_AREA = (-4.0, 17.2, 9.35, 15.85)     # KiCad x 96.0 to 117.2, y 84.15 to 90.65
CLIP_HOLES = [(-13.2, 12.3), (-10.66, 12.3), (-8.12, 12.3), (-5.58, 12.3)]   # shell_centre.py CLIP_PADS
CLIP_HOLE_D = 2.2
SIZES = ("S", "M", "L", "XL")


# ---------------- the wrist as one closed loop ----------------
class Wrist:
    """Closed outline of one wrist size, walked from the top of the wrist toward +X and round."""

    def __init__(self, size, n=6000):
        a, b = G.WRISTS[size]
        top = G.outline(a, b, n)                           # +x end, over the top, to the -x end
        mid = n // 2
        low = [(x, -2 * b - z) for x, z in top[1:-1]]      # the underside, from +x to -x
        self.pts = top[mid::-1] + low + top[n:mid:-1]
        self.s = [0.0]
        for p, q in zip(self.pts, self.pts[1:]):
            self.s.append(self.s[-1] + math.hypot(q[0] - p[0], q[1] - p[1]))
        last, first = self.pts[-1], self.pts[0]
        self.C = self.s[-1] + math.hypot(first[0] - last[0], first[1] - last[1])
        self.size, self.a, self.b = size, a, b
        assert abs(self.C - G.CIRCUMFERENCES[size]) < 0.3, (size, self.C)

    def at(self, s, off=0.0):
        """Point off mm outside the skin at arc position s, with the outward normal and the tangent."""
        s %= self.C
        lo, hi = 0, len(self.s) - 1
        while hi - lo > 1:
            m = (lo + hi) // 2
            lo, hi = (m, hi) if self.s[m] <= s else (lo, m)
        (x0, z0), (x1, z1) = self.pts[lo], self.pts[min(lo + 1, len(self.pts) - 1)]
        if lo + 1 >= len(self.pts):
            x1, z1 = self.pts[0]
        seg = math.hypot(x1 - x0, z1 - z0) or 1e-9
        tx, tz = (x1 - x0) / seg, (z1 - z0) / seg
        f = (s - self.s[lo]) / seg
        nx, nz = -tz, tx                                    # the loop runs clockwise seen from the hand
        return (x0 + f * (x1 - x0) + off * nx, z0 + f * (z1 - z0) + off * nz), (nx, nz), (tx, tz)

    def s_of(self, pt):
        """Signed arc position of the skin point nearest to pt (-C/2 to +C/2)."""
        k = min(range(0, len(self.pts), 3), key=lambda i: (self.pts[i][0] - pt[0]) ** 2 + (self.pts[i][1] - pt[1]) ** 2)
        s = self.s[k]
        return s - self.C if s > self.C / 2 else s


def signed(s, C):
    s %= C
    return s - C if s > C / 2 else s


# ---------------- the module on the wrist ----------------
def to_side(side, fold_deg, x, z):
    """Side-shell coordinates (u, w) of a world point: the inverse of wm_params.side_to_world."""
    a = math.radians(fold_deg)
    xr, zr = side * x - P.X_HINGE, z - P.Z_HINGE
    return xr * math.cos(a) - zr * math.sin(a), xr * math.sin(a) + zr * math.cos(a)


def module(wrist):
    """Fold angles, labelled underside points and outlines of the three shells on one wrist."""
    skin = wrist.pts[::6]                                  # about 0.15 mm between points, as fit_report.py uses
    m = {"fold": {}, "under": [], "poly": {}}
    under = m["under"]                                     # (x, z, zone)
    for k in range(-185, 186):
        x = k / 10
        under.append((x, P.centre_under(x), "centre shell"))
    for kind, side, prof, u_out, w_top in (("emg", -1, P.E_UNDER, P.E_U_OUT, P.E_W_TOP),
                                           ("battery", 1, P.B_UNDER, P.B_U_OUT, P.B_W_TOP)):
        f = P.shell_fold(kind, side, skin)
        m["fold"][kind] = f
        label = "EMG" if kind == "emg" else kind
        hinge = label + " hinge"
        for k in range(0, 21):                              # the centre shell's hinge block
            under.append((side * (P.C_X_OUT + (P.SOCKET_BLOCK_X - P.C_X_OUT) * k / 20), P.SOCKET_BLOCK_Z0, hinge))
        for d in range(180, 361, 3):                        # the barrel, which looks the same at every fold
            under.append((side * (P.X_HINGE + P.BARREL_R * math.cos(math.radians(d))),
                          P.Z_HINGE + P.BARREL_R * math.sin(math.radians(d)), hinge))
        for u, w in P._sample(list(prof), 0.1):
            if u >= P.BARREL_R:
                x, z = P.side_to_world(side, f, u, w)
                under.append((x, z, hinge if u < P.U_IN0 + 2.0 else label + " shell"))
        w_end = prof[-1][1]
        lug = P.lug_polys(kind)
        edge = P._sample(P.lug_under(kind), 0.1)           # the lug's skin-facing edge, wall to tip
        for u, w in edge:
            x, z = P.side_to_world(side, f, u, w)
            under.append((x, z, label + " shell, at the strap lug"))
        tray = [(P.U_TRAY0, P.lerp_profile(prof, P.U_TRAY0))] + [p for p in prof if p[0] > P.U_TRAY0] + \
               [(u_out, w_top), (P.U_TRAY0, w_top)]
        barrel = [(P.BARREL_R * math.cos(math.radians(d)), P.BARREL_R * math.sin(math.radians(d))) for d in range(0, 360, 10)]
        polys = [("tray", tray), ("barrel", barrel)] + [("lug " + n, pl) for n, pl in lug.items() if n != "cheek"]
        for name, poly in polys:
            m["poly"][kind + " " + name] = [P.side_to_world(side, f, u, w) for u, w in poly]
        wall = P.side_to_world(side, f, u_out, w_end)
        # the lug's footprint on the skin: the farthest skin point that any point of the lug is nearest to
        foot = [(side * wrist.s_of(P.side_to_world(side, f, u, w)), (u, w)) for u, w in edge]
        s_far, uw_far = max(foot)
        tip = P.side_to_world(side, f, *uw_far)
        straight = P.side_to_world(side, f, u_out + STRAIGHT_LUG, w_end)
        m[kind] = {"side": side, "fold": f, "u_out": u_out, "w_end": w_end,
                   "s_wall": wrist.s_of(wall), "s_lug": side * s_far, "s_lug_straight": wrist.s_of(straight),
                   "room_wall": G.gap(wall, skin), "room_lug": G.gap(tip, skin)}
    half = list(P.C_UNDER) + [(P.SOCKET_BLOCK_X, P.SOCKET_BLOCK_Z0), (P.SOCKET_BLOCK_X, P.Z_C_TOP)]
    m["poly"]["centre"] = [(-x, z) for x, z in half[::-1]] + half[1:]
    return m


def room_at(wrist, mod, s):
    """Least distance from the skin at s to the module's underside, and the part of the module there."""
    (x, z), _, _ = wrist.at(s)
    d, zone = min(((math.hypot(x - ux, z - uz), zn) for ux, uz, zn in mod["under"]), key=lambda r: r[0])
    return d, zone


# ---------------- the chain of pods ----------------
_CACHE = {}


def pod_arcs(wrist, s1, pitch):
    """Arc positions of the 16 pod centres. The pad pitch is made on the flex's neutral line, which lies
    FLEX_MID outside the skin, so on the skin each step is shorter by FLEX_MID times the turn of the skin."""
    def heading(s):
        _, _, t = wrist.at(s)
        return math.atan2(t[1], t[0])
    h1 = heading(s1)
    out = []
    for n in range(N_PODS):
        s = s1 + n * pitch
        for _ in range(4):
            turn = (h1 - heading(s)) % (2 * math.pi) if n else 0.0     # the loop runs clockwise, so the heading falls
            s = s1 + n * pitch - FLEX_MID * turn
        out.append(s)
    return out


def layout(size, pitch=None):
    if size not in _CACHE:                                 # the folds do not depend on the pitch
        w = Wrist(size)
        _CACHE[size] = (w, module(w))
    wrist, mod = _CACHE[size]
    pitch = pitch or FLEX_PITCH[size]
    e, bt = mod["emg"], mod["battery"]
    s1 = e["s_wall"] + ROOT_INSET
    kind_of = {n: k for k, ns in SENSORS.items() for n in ns}
    pods = []
    pos = pod_arcs(wrist, s1, pitch)
    for n in range(1, N_PODS + 1):
        s = pos[n - 1]
        ss = signed(s, wrist.C)
        under = e["s_wall"] <= s and s - PAD_D / 2 < bt["s_wall"]      # a pad that starts under the shell stays with it
        row = {"pod": n, "s_mm": round(ss, 1), "sensor": kind_of.get(n)}
        (x, z), _, _ = wrist.at(s)
        row["x_mm"], row["z_mm"] = round(x, 1), round(z, 1)
        if under:
            rooms = [room_at(wrist, mod, s + d)[0] for d in (-PAD_D / 2, 0.0, PAD_D / 2)]
            room, zone = room_at(wrist, mod, s)
            row["zone"] = zone
            row["room_mm"] = round(room, 2)
            row["room_at_pad_edges_mm"] = [round(rooms[0], 2), round(rooms[2], 2)]
            if max(rooms) <= DIRECT_MAX:
                row["carrier"] = "pad on the shell's underside"
                row["spacer_mm"] = None
            else:
                row["carrier"] = "printed spacer under the shell"
                row["spacer_mm"] = [round(r - STANDOFF, 2) if r - STANDOFF >= SPACER_MIN else 0.0 for r in (rooms[0], rooms[2])]
        else:
            row["zone"] = "free band"
            row["room_mm"] = POD_H
            row["carrier"] = "pod on the strap"
            row["spacer_mm"] = None
        if row["sensor"]:
            need = NEED[row["sensor"]] - (COVER if under else 0.0)      # under a shell the spacer is the cover
            row["sensor_needs_mm"] = round(need, 2)
            row["sensor_fits"] = row["room_mm"] >= need
        pods.append(row)
    # the free links: a flat link between two stiff pods takes the whole turn of the skin between them
    link = pitch - STRAP_POD_W
    radii = []
    for n in range(1, N_PODS):
        if pods[n - 1]["carrier"] != "pod on the strap" and pods[n]["carrier"] != "pod on the strap":
            continue
        _, _, t0 = wrist.at(pos[n - 1])
        _, _, t1 = wrist.at(pos[n])
        turn = abs(math.atan2(t0[0] * t1[1] - t0[1] * t1[0], t0[0] * t1[0] + t0[1] * t1[1]))
        radii.append((link / turn if turn > 1e-6 else 999.0, n))
    r_min, n_min = min(radii)
    closure = (e["s_lug"] + wrist.C) - (pos[-1] + POD_W / 2)
    closure_straight = (e["s_lug_straight"] + wrist.C) - (pos[-1] + POD_W / 2)
    closure_skin_pitch = (e["s_lug"] + wrist.C) - (s1 + (N_PODS - 1) * pitch + POD_W / 2)
    (x16, z16), n16, t16 = wrist.at(pos[-1])
    body = [(x16 + a * t16[0] + b * n16[0], z16 + a * t16[1] + b * n16[1]) for a in (-POD_W / 2, POD_W / 2) for b in (0.0, POD_H)]
    bar = [P.side_to_world(-1, e["fold"], u, w) for u, w in P._sample(P.lug_polys("emg")["bar"] + P.lug_polys("emg")["bar"][:1], 0.1)]
    body_to_bar = min(math.hypot(c[0] - q[0], c[1] - q[1]) for c in body for q in bar)
    fits = [(wrist.C + e["s_lug"] - e["s_wall"] - ROOT_INSET - POD_W / 2 - CLOSURE_MIN) / (N_PODS - 1)]
    out = {
        "size": size, "circumference_mm": wrist.C, "flex_pitch_mm": pitch,
        "pod_arc_positions_mm": [round(v, 3) for v in pos],
        "pod16_nearer_j2_than_skin_pitch_mm": round(s1 + (N_PODS - 1) * pitch - pos[-1], 2),
        "closure_if_pitch_were_on_the_skin_mm": round(closure_skin_pitch, 2),
        "fold_deg": mod["fold"],
        "module_on_skin_mm": {"emg_lug": round(e["s_lug"], 1), "emg_wall": round(e["s_wall"], 1),
                              "battery_wall": round(bt["s_wall"], 1), "battery_lug": round(bt["s_lug"], 1),
                              "covered_wall_to_wall": round(bt["s_wall"] - e["s_wall"], 1)},
        "room_at_outer_walls_mm": {"emg": round(e["room_wall"], 2), "battery": round(bt["room_wall"], 2)},
        "pods": pods,
        "pods_under_module": sum(1 for r in pods if r["carrier"] != "pod on the strap"),
        "pods_on_strap": sum(1 for r in pods if r["carrier"] == "pod on the strap"),
        "link_between_free_pods_mm": round(link, 2),
        "tightest_free_link": {"bend_radius_mm": round(r_min, 2), "between_pods": [n_min, n_min + 1],
                               "limit_mm": BEND_FACTOR * FLEX_T, "ok": r_min >= BEND_FACTOR * FLEX_T},
        "clear_skin_at_closure_mm": round(closure, 2),
        "closure_minimum_mm": CLOSURE_MIN,
        "closure_with_straight_8.3_mm_lug_mm": round(closure_straight, 2),
        "pod16_body_to_emg_strap_bar_mm": round(body_to_bar, 1),
        "emg_lug_length_mm": round(P.lug_length("emg"), 2),
        "covered_by_electrodes_pct": round(100 * (wrist.C - closure - (e["s_wall"] - e["s_lug"])) / wrist.C, 0),
        "largest_pitch_that_closes_mm": round(fits[0], 2),
        "chain_length_pad_edge_to_pad_edge_mm": round((N_PODS - 1) * pitch + PAD_D, 1),
        # a chain centred on the top of the wrist and fed from the same wall: its farthest pod, measured from the wall
        "two_way_farthest_pod_from_emg_wall_mm": round((N_PODS - 1) / 2 * pitch - e["s_wall"], 1),
        "one_way_farthest_pod_from_emg_wall_mm": round(ROOT_INSET + (N_PODS - 1) * pitch, 1),
    }
    return wrist, mod, out


J2_DATUM_TO_WALL = 4.40     # nominal: tip of the flex tail, seated in J2, to the outer face of the EMG shell's wall
J2_DEPTH_RANGE = (4.40, 4.80)   # the seated depth read off the CAX drawing lies in this range (the latest reading is 4.75)
WALL_TO_POD1 = 22.5         # flex length from the wall face to pod 1's centre on every size that shares the flex. The
                            # shortest path is 21.95 mm (size L), and the rest is headroom for the seated depth.
SHARED_TAIL_SIZES = ("M", "L", "XL")   # these sizes share one flex, so one length from the datum to pod 1
_TAIL = {}


def neutral_length(wrist, sa, sb, ds=0.05):
    """Length of the flex's neutral line (FLEX_MID outside the skin) between two arc positions."""
    n = max(1, int(abs(sb - sa) / ds))
    pts = [wrist.at(sa + (sb - sa) * k / n, FLEX_MID)[0] for k in range(n + 1)]
    return sum(math.hypot(q[0] - p[0], q[1] - p[1]) for p, q in zip(pts, pts[1:]))


def root_geometry(wrist, mod, slide=0.0):
    """The flex from the J2 datum to the skin, in the EMG shell's frame.

    It leaves the wall slot along +u, turns over the bend former (centre c1), runs straight, turns
    round the nose of the wedge spacer (centre c2) and meets the skin. c2 is FLEX_MID + radius from
    the skin. With slide = 0 it is straight below the wall face; a positive slide moves it outward
    along the skin, which lengthens the path. Both bends have the same radius and the same sense."""
    e = mod["emg"]
    r, f, u0 = ROOT_BEND_R, e["fold"], e["u_out"]
    c1 = (u0, P.E_W_FLEX_EXIT - r)
    lo, hi = e["s_wall"] - 12.0, e["s_wall"] + 4.0          # arc position of c2 with u = u0
    for _ in range(50):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if to_side(-1, f, *wrist.at(mid, FLEX_MID + r)[0])[0] > u0 else (lo, mid)
    s_c = (lo + hi) / 2 - slide
    c2 = to_side(-1, f, *wrist.at(s_c, FLEX_MID + r)[0])
    a, b = to_side(-1, f, *wrist.at(s_c, FLEX_MID)[0]), to_side(-1, f, *wrist.at(s_c + 0.2, FLEX_MID)[0])
    h_skin = math.atan2(b[1] - a[1], b[0] - a[0])            # heading of the flex once it lies on the skin
    span = math.hypot(c2[0] - c1[0], c2[1] - c1[1])
    h_run = math.atan2(c2[1] - c1[1], c2[0] - c1[0])         # heading of the straight run
    turn1 = (0.0 - h_run) % (2 * math.pi)                    # both bends turn clockwise in (u, w)
    turn2 = (h_run - h_skin) % (2 * math.pi)

    def arc(c, h0, turn, rad, n=24):
        return [(c[0] - rad * math.sin(h0 - turn * k / n), c[1] + rad * math.cos(h0 - turn * k / n)) for k in range(n + 1)]
    uw = [(u0 - J2_DATUM_TO_WALL, P.E_W_FLEX_EXIT)] + arc(c1, 0.0, turn1, r) + arc(c2, h_run, turn2, r)
    st_wall = J2_DATUM_TO_WALL
    st_run0 = st_wall + r * turn1
    st_run1 = st_run0 + span
    st_contact = st_run1 + r * turn2
    return {"uw": uw, "c1": c1, "c2": c2, "h_run": h_run, "h_skin": h_skin, "turn1": turn1, "turn2": turn2, "span": span,
            "s_contact": s_c, "arc": arc, "fold": f,
            "stations": {"wall_face": st_wall, "upper_bend_end": st_run0, "lower_bend_start": st_run1, "skin_contact": st_contact}}


def pod1_station(wrist, mod, slide=0.0):
    """Station of pod 1's centre on the flex's neutral line, integrated from the J2 datum."""
    g = root_geometry(wrist, mod, slide)
    s1 = mod["emg"]["s_wall"] + ROOT_INSET
    return g["stations"]["skin_contact"] + neutral_length(wrist, g["s_contact"], s1), g


def shared_tail():
    """Tip-to-pod-1 length of the shared flex, and the shortest wall-to-pod-1 path on each size that shares it."""
    if "nat" not in _TAIL:
        nat = {}
        for size in SHARED_TAIL_SIZES:
            w, m, _ = layout(size)
            nat[size] = pod1_station(w, m)[0] - J2_DATUM_TO_WALL
        _TAIL["nat"] = nat
        assert max(nat.values()) <= WALL_TO_POD1, nat
    return J2_DATUM_TO_WALL + WALL_TO_POD1, _TAIL["nat"]


def root(wrist, mod):
    """The root of the flex on one size: geometry, stations and the slide of the spacer's nose that makes
    the datum-to-pod-1 length equal to the shared tail length (sizes outside SHARED_TAIL_SIZES keep slide 0)."""
    target, slide = None, 0.0
    if wrist.size in SHARED_TAIL_SIZES:
        target, _ = shared_tail()
        lo, hi = 0.0, 6.0
        for _ in range(40):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if pod1_station(wrist, mod, mid)[0] < target else (lo, mid)
        slide = (lo + hi) / 2
    st1, g = pod1_station(wrist, mod, slide)
    nat = pod1_station(wrist, mod, 0.0)[0]
    g["slide"], g["pod1_station"], g["natural_pod1_station"], g["target"] = slide, st1, nat, target
    return g


def root_path(wrist, mod, s_first):
    """Centre line of the flex in world coordinates from the J2 datum to arc position s_first, and its figures."""
    g = root(wrist, mod)
    pts = [P.side_to_world(-1, g["fold"], u, w) for u, w in g["uw"]]
    n = max(2, int(abs(s_first - g["s_contact"]) / 0.5))
    pts += [wrist.at(g["s_contact"] + (s_first - g["s_contact"]) * k / n, FLEX_MID)[0] for k in range(1, n + 1)]
    st = g["stations"]
    return pts, {"j2_datum": "tip of the flex tail, %.1f mm inside the outer face of the EMG shell's wall" % J2_DATUM_TO_WALL,
                 "j2_to_pod1_centre_mm": round(g["pod1_station"], 2),
                 "shortest_j2_to_pod1_centre_mm": round(g["natural_pod1_station"], 2),
                 "nose_slide_mm": round(g["slide"], 2),
                 "stations_mm": {k: round(v, 2) for k, v in st.items()},
                 "straight_run_between_bends_mm": round(g["span"], 2),
                 "upper_bend_turn_deg": round(math.degrees(g["turn1"]), 1),
                 "lower_bend_turn_deg": round(math.degrees(g["turn2"]), 1),
                 "bend_radius_mm": ROOT_BEND_R, "flex_meets_skin_at_s_mm": round(signed(g["s_contact"], wrist.C), 2),
                 "lug_opening_mm": P.E_LUG_FLEX}


def row_checks():
    """Does the proximal pad row under the centre shell clear the antenna area and the clip holes?"""
    out = {}
    for name, shift in (("rows centred on the module", 0.0), (f"rows shifted {ROW_SHIFT_Y:+.1f} mm", ROW_SHIFT_Y)):
        y_top = PAD_Y[2] + shift + PAD_D / 2
        out[name] = {
            "proximal_pad_edge_y_mm": round(y_top, 2),
            "clear_of_antenna_area_mm": round(ANTENNA_AREA[2] - y_top, 2),
            "clear_of_clip_holes_mm": round(CLIP_HOLES[0][1] - CLIP_HOLE_D / 2 - y_top, 2),
            "distal_pad_edge_beyond_shell_end_mm": round(max(0.0, -(PAD_Y[0] + shift - PAD_D / 2) - P.Y_HALF_OUT), 2),
            "flex_beyond_shell_end_mm": round(max(0.0, FLEX_HALF_L - shift - P.Y_HALF_OUT), 2),
        }
    return out


# ---------------- figures ----------------
def figures(results):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Polygon

    out_dir = os.path.join(HERE, "renders")
    os.makedirs(out_dir, exist_ok=True)
    INK, SKIN, SHELL, FLEX, PAD = "#22262b", "#ecc9ae", "#8d949c", "#c8641b", "#c9a227"
    CARRIER = {"pad on the shell's underside": "#f2f2f2", "printed spacer under the shell": "#7fb7b0",
               "pod on the strap": "#3b3f45"}

    def draw(ax, wrist, mod, res, zoom=None):
        ax.add_patch(Polygon(wrist.pts[::6], closed=True, fc=SKIN, ec="#b98f6f", lw=0.8, zorder=1))
        for name, poly in mod["poly"].items():
            ax.add_patch(Polygon(poly, closed=True, fc=SHELL, ec=INK, lw=0.6, alpha=0.85, zorder=3))
        s1 = mod["emg"]["s_wall"] + ROOT_INSET
        pitch = res["flex_pitch_mm"]
        for row in res["pods"]:
            s = res["pod_arc_positions_mm"][row["pod"] - 1]
            h = POD_H if row["carrier"] == "pod on the strap" else row["room_mm"]
            lo, n, t = wrist.at(s, 0.0)
            w = POD_W if row["carrier"] != "pad on the shell's underside" else PAD_D
            if row["carrier"] == "printed spacer under the shell":
                quad = [wrist.at(s + d, o)[0] for d, o in ((-w / 2, STANDOFF), (w / 2, STANDOFF))]
                e0, e1 = row["room_at_pad_edges_mm"]
                quad += [wrist.at(s + w / 2, e1)[0], wrist.at(s - w / 2, e0)[0]]
            else:
                quad = [(lo[0] + a * t[0] + b * n[0], lo[1] + a * t[1] + b * n[1])
                        for a, b in ((-w / 2, STANDOFF), (w / 2, STANDOFF), (w / 2, h), (-w / 2, h))]
            ax.add_patch(Polygon(quad, closed=True, fc=CARRIER[row["carrier"]], ec=INK, lw=0.5, zorder=4))
            pad = [(lo[0] + a * t[0] + b * n[0], lo[1] + a * t[1] + b * n[1])
                   for a, b in ((-PAD_D / 2, 0.0), (PAD_D / 2, 0.0), (PAD_D / 2, FLEX_T), (-PAD_D / 2, FLEX_T))]
            ax.add_patch(Polygon(pad, closed=True, fc=PAD, ec="none", zorder=6))
            if row["sensor"]:
                c, _, _ = wrist.at(s, min(h, POD_H) * 0.55 if h > 1.5 else 0.5)
                ax.plot([c[0]], [c[1]], "s", ms=5 if not zoom else 9, color=SENSOR_COLOUR[row["sensor"]], mec="white", mew=0.6, zorder=8)
            inside = not zoom and row["carrier"] != "pod on the strap"
            lab, _, _ = wrist.at(s, -3.4 if inside else (POD_H + 2.6 if not zoom else -2.0))
            ax.text(lab[0], lab[1], str(row["pod"]), ha="center", va="center", fontsize=8, color=INK, zorder=9, clip_on=True)
        # the flex: the root round the EMG wall, then the standoff line through all pods
        root, _ = root_path(wrist, mod, s1 - POD_W / 2)
        end = res["pod_arc_positions_mm"][-1] + POD_W / 2
        n = int((end - s1 + POD_W / 2) / 0.5)
        line = root + [wrist.at(s1 - POD_W / 2 + (end - s1 + POD_W / 2) * k / n, FLEX_MID)[0] for k in range(n + 1)]
        ax.plot([p[0] for p in line], [p[1] for p in line], color=FLEX, lw=1.6 if not zoom else 2.4, zorder=7)
        ax.set_aspect("equal")
        ax.axis("off")

    handles = None
    for size, (wrist, mod, res) in results.items():
        fig, ax = plt.subplots(figsize=(9.6, 7.2), dpi=150)
        draw(ax, wrist, mod, res)
        ax.set_xlim(-wrist.a - 16, wrist.a + 16)
        ax.set_ylim(-2 * wrist.b - 11, 13)
        from matplotlib.lines import Line2D
        from matplotlib.patches import Patch
        handles = [Patch(fc=SHELL, ec=INK, label="Module shells"),
                   Patch(fc=CARRIER["pad on the shell's underside"], ec=INK, label="Pad carried on the shell's underside"),
                   Patch(fc=CARRIER["printed spacer under the shell"], ec=INK, label="Pad on a printed spacer under the shell"),
                   Patch(fc=CARRIER["pod on the strap"], ec=INK, label="Pod on the strap"),
                   Line2D([], [], color=FLEX, lw=2, label="Electrode flex"),
                   Patch(fc=PAD, label="Gold pad")] + \
                  [Line2D([], [], marker="s", ls="", color=c, label=SENSOR_NAME[k]) for k, c in SENSOR_COLOUR.items()]
        ax.legend(handles=handles, loc="lower center", ncol=3, fontsize=7.5, frameon=False, bbox_to_anchor=(0.5, -0.06))
        ax.set_title(f"Size {size}: wrist {wrist.C:.0f} mm, pod pitch {res['flex_pitch_mm']} mm, "
                     f"{res['pods_under_module']} pods under the module and {res['pods_on_strap']} on the strap.\n"
                     f"Looking along the arm from the hand. The EMG shell is on the left and the battery shell on the right.",
                     fontsize=9, color=INK)
        ax.text(0, -wrist.b, f"The closure is on the left, between pod 16 and the EMG shell's strap lug.\n"
                f"It leaves {res['clear_skin_at_closure_mm']:.0f} mm of skin without a pod.",
                ha="center", va="center", fontsize=8, color="#6b4a33")
        fig.savefig(os.path.join(out_dir, f"band_xsec_{size}.png"), bbox_inches="tight", facecolor="white")
        plt.close(fig)

    # the flex root on size M, enlarged
    wrist, mod, res = results["M"]
    fig, ax = plt.subplots(figsize=(8.0, 6.4), dpi=150)
    draw(ax, wrist, mod, res, zoom=True)
    e = mod["emg"]
    c = P.side_to_world(-1, e["fold"], e["u_out"] - 2.0, 0.0)
    ax.set_xlim(c[0] - 15, c[0] + 13)
    ax.set_ylim(c[1] - 13, c[1] + 10)
    j2 = [P.side_to_world(-1, e["fold"], u, w) for u, w in
          ((P.E_U_BOARD0 + 15.05, 1.7), (P.E_U_BOARD0 + 20.0, 1.7), (P.E_U_BOARD0 + 20.0, 2.7), (P.E_U_BOARD0 + 15.05, 2.7))]
    board = [P.side_to_world(-1, e["fold"], u, w) for u, w in
             ((P.E_U_BOARD0, 0.5), (P.E_U_BOARD0 + 20.0, 0.5), (P.E_U_BOARD0 + 20.0, 1.7), (P.E_U_BOARD0, 1.7))]
    ax.add_patch(Polygon(board, closed=True, fc="#2f7d4f", ec=INK, lw=0.5, zorder=5))
    ax.add_patch(Polygon(j2, closed=True, fc="#e8e2d0", ec=INK, lw=0.5, zorder=5))

    def note(text, u, w, dx, dz):
        p = P.side_to_world(-1, e["fold"], u, w)
        ax.annotate(text, xy=p, xytext=(p[0] + dx, p[1] + dz), fontsize=8, color=INK, ha="center", va="center",
                    arrowprops=dict(arrowstyle="-", color=INK, lw=0.6), zorder=10)
    note("J2 on the EMG side board", P.E_U_BOARD0 + 17.5, 2.7, -1.0, 5.5)
    note("Slot in the outer wall", e["u_out"] - 0.5, 2.0, -5.5, 2.0)
    note(f"The flex turns down here\nwith a {ROOT_BEND_R:.0f} mm radius.", e["u_out"] + 1.6, 1.2, -6.5, -2.5)
    note("Rib between the flex opening\nand the strap opening", e["u_out"] + P.E_LUG_FLEX + 0.5, -0.5, -7.5, -4.0)
    note("Strap bar, raised to the lid's height", e["u_out"] + P.lug_length("emg") - 1.0, P.E_W_TOP, -9.5, 3.5)
    note("Printed spacer\nunder pod 1", e["u_out"] - 2.0, -3.6, 1.5, -9.5)
    ax.set_title("Size M: the flex from J2 round the EMG shell's outer wall to pod 1 (enlarged).", fontsize=9, color=INK)
    fig.savefig(os.path.join(out_dir, "band_root_M.png"), bbox_inches="tight", facecolor="white")
    plt.close(fig)

    # the flex unrolled flat (the pitch 9.5 flex), seen from the skin side
    _, root = root_path(wrist, mod, mod["emg"]["s_wall"] + ROOT_INSET)
    pitch = res["flex_pitch_mm"]
    L_root = root["j2_to_pod1_centre_mm"]
    fig, ax = plt.subplots(figsize=(13.0, 4.6), dpi=150)
    x_end = L_root + (N_PODS - 1) * pitch + POD_W / 2 + 1.0
    x_neck = J2_DATUM_TO_WALL + TAPER_START_FROM_WALL
    yc = ROW_SHIFT_Y
    x_full = L_root - TAPER_END_BEFORE_POD1
    outline = [(0, -TAIL_W / 2), (x_neck, -TAIL_W / 2), (x_full, yc - FLEX_HALF_L), (x_end, yc - FLEX_HALF_L),
               (x_end, yc + FLEX_HALF_L), (L_root + NOTCH_D[1] + NOTCH_BLEND, yc + FLEX_HALF_L), (L_root + NOTCH_D[1], NOTCH_Y),
               (L_root + NOTCH_D[0], NOTCH_Y), (L_root + NOTCH_D[0] - NOTCH_BLEND, yc + FLEX_HALF_L),
               (x_full, yc + FLEX_HALF_L), (x_neck, TAIL_W / 2), (0, TAIL_W / 2)]
    ax.add_patch(Polygon(outline, closed=True, fc="#f0c58f", ec=FLEX, lw=1.2))
    ax.add_patch(Polygon([(0, -TAIL_W / 2), (3.5, -TAIL_W / 2), (3.5, TAIL_W / 2), (0, TAIL_W / 2)], closed=True, fc="#d9d2c0", ec="none"))
    ax.text(1.75, TAIL_W / 2 + 1.2, "61 contacts\nfor J2, on\nthis face", fontsize=7, ha="center", va="bottom", color=INK)
    ax.add_patch(Polygon([(3.5, -TAIL_W / 2), (x_neck, -TAIL_W / 2), (x_neck, TAIL_W / 2), (3.5, TAIL_W / 2)], closed=True,
                         fc="none", ec=INK, lw=0.6, ls="--"))
    ax.text((3.5 + x_neck) / 2, -TAIL_W / 2 - 1.2, "Bends round the\nouter wall", fontsize=7, ha="center", va="top", color=INK)
    for row in res["pods"]:
        x = L_root + (row["pod"] - 1) * pitch
        for y in PAD_Y:
            ax.add_patch(plt.Circle((x, y + yc), PAD_D / 2, fc=PAD, ec="#8a6d12", lw=0.5))
        ax.text(x, yc + FLEX_HALF_L + 1.3, str(row["pod"]), fontsize=8, ha="center", va="bottom", color=INK)
        if row["sensor"]:
            ys = yc + (-5.0 if row["sensor"] == "press" else 5.0)
            ax.add_patch(plt.Rectangle((x - 1.5, ys - 1.5), 3.0, 3.0, fc=SENSOR_COLOUR[row["sensor"]], ec="white", lw=0.5))
    spans, start = [], 0
    for i in range(1, N_PODS + 1):
        if i == N_PODS or res["pods"][i]["zone"].split(",")[0] != res["pods"][start]["zone"].split(",")[0]:
            spans.append((start + 1, i, res["pods"][start]["zone"].split(",")[0]))
            start = i
    for k, (n0, n1, zone) in enumerate(spans):
        x0, x1 = L_root + (n0 - 1) * pitch - pitch / 2 + 0.4, L_root + (n1 - 1) * pitch + pitch / 2 - 0.4
        y = yc - FLEX_HALF_L - 2.2
        ax.plot([x0, x1], [y, y], color=INK, lw=1.0)
        ax.text((x0 + x1) / 2, y - 1.0 - (2.6 if k % 2 else 0.0), zone, fontsize=7, ha="center", va="top", color=INK)
    ax.set_xlim(-4, x_end + 4)
    ax.set_ylim(yc - FLEX_HALF_L - 9.5, yc + FLEX_HALF_L + 9)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title(f"The pitch {pitch} mm flex unrolled flat, seen from outside the band, so the pads are on the far face: "
                 f"{x_end:.0f} mm long and {2 * FLEX_HALF_L:.0f} mm wide.\nThe proximal side (toward the elbow) is up. The bars show what each pod is under on size M. "
                 f"Coloured squares mark the flex tabs for the sensor boards.", fontsize=9, color=INK)
    fig.savefig(os.path.join(out_dir, "flex_unrolled.png"), bbox_inches="tight", facecolor="white")
    plt.close(fig)
    tail, nat = shared_tail()
    roots = {}
    for size, (w_, m_, _) in results.items():
        roots[size] = root_path(w_, m_, m_["emg"]["s_wall"] + ROOT_INSET)[1]
    return {"flex_length_mm": round(x_end, 1), "flex_width_mm": 2 * FLEX_HALF_L,
            "tip_to_wall_face_mm": J2_DATUM_TO_WALL, "tip_to_wall_face_range_mm": list(J2_DEPTH_RANGE),
            "wall_face_to_pod1_centre_mm": WALL_TO_POD1,
            "path_headroom_at_deepest_seat_mm": {k: round(WALL_TO_POD1 - (J2_DEPTH_RANGE[1] - J2_DATUM_TO_WALL) - v, 2) for k, v in nat.items()},
            "shared_j2_to_pod1_centre_mm": tail, "shortest_wall_to_pod1_per_size_mm": {k: round(v, 2) for k, v in nat.items()},
            "path_headroom_per_size_mm": {k: round(WALL_TO_POD1 - v, 2) for k, v in nat.items()},
            "taper_start_station_mm": J2_DATUM_TO_WALL + TAPER_START_FROM_WALL, "full_width_from_station_mm": round(tail - TAPER_END_BEFORE_POD1, 2),
            "notch": {"edge_y_mm": NOTCH_Y, "flat_from_pod1_centre_mm": list(NOTCH_D), "blend_mm": NOTCH_BLEND, "corner_radius_mm": NOTCH_R},
            "root": roots}


# ---------------- tables ----------------
def tables(report):
    lines = ["# band_layout.py results", "", "band_layout.py writes this file, and all lengths in it are in mm.", ""]
    for size in SIZES:
        r = report["sizes"][size]
        m = r["module_on_skin_mm"]
        lines += [f"## Size {size}: wrist {r['circumference_mm']:.0f} mm, pod pitch {r['flex_pitch_mm']} mm", "",
                  f"The module covers the skin from {m['emg_wall']} to {m['battery_wall']} mm ({m['covered_wall_to_wall']} mm). "
                  f"{r['pods_under_module']} pods are under it and {r['pods_on_strap']} are on the strap. "
                  f"The closure leaves {r['clear_skin_at_closure_mm']} mm of skin clear. "
                  f"The tightest free link bends at {r['tightest_free_link']['bend_radius_mm']} mm "
                  f"(the limit is {r['tightest_free_link']['limit_mm']} mm).", "",
                  "| Pod | Arc position | Where | Room to the shell | What carries the pads | Spacer thickness at the two pad edges | Sensor | Sensor needs |",
                  "|---|---|---|---|---|---|---|---|"]
        for p in r["pods"]:
            sp = "" if not p["spacer_mm"] else " to ".join("none" if v == 0 else str(v) for v in p["spacer_mm"])
            sen = "" if not p["sensor"] else SENSOR_NAME[p["sensor"]]
            need = "" if not p["sensor"] else f"{p['sensor_needs_mm']} ({'fits' if p['sensor_fits'] else 'does not fit'})"
            room = "open" if p["carrier"] == "pod on the strap" else p["room_mm"]
            lines.append(f"| {p['pod']} | {p['s_mm']} | {p['zone']} | {room} | {p['carrier']} | {sp} | {sen} | {need} |")
        lines.append("")
    lines += ["## Which wrist a flex pitch fits", "",
              "| Flex pitch | " + " | ".join(f"Size {s}" for s in SIZES) + " |", "|---|" + "---|" * len(SIZES)]
    for pitch, row in report["pitch_on_each_size"].items():
        cells = []
        for s in SIZES:
            c = row[s]
            cells.append(f"{c['clear_skin_at_closure_mm']} clear, link radius {c['tightest_link_radius_mm']}"
                         if c["closes"] else "does not close")
        lines.append(f"| {pitch} | " + " | ".join(cells) + " |")
    lines.append("")
    with open(os.path.join(HERE, "band_layout.md"), "w") as f:
        f.write("\n".join(lines))


def main():
    results = {s: layout(s) for s in SIZES}
    report = {"parameters": {"pods": N_PODS, "pod_width": POD_W, "pad_diameter": PAD_D, "flex_thickness": FLEX_T,
                             "bend_radius_limit": BEND_FACTOR * FLEX_T, "standoff": STANDOFF, "direct_max": DIRECT_MAX, "spacer_min": SPACER_MIN,
                             "root_inset": ROOT_INSET, "closure_min": CLOSURE_MIN, "row_shift_y": ROW_SHIFT_Y,
                             "sensor_pods": SENSORS, "sensor_stack": STACK, "sensor_needs": NEED},
              "sizes": {s: r[2] for s, r in results.items()},
              "pad_row_checks": row_checks(), "pitch_on_each_size": {}}
    for pitch in (8.2, 8.6, 9.0, 9.5, 10.4, 11.3):
        row = {}
        for s in SIZES:
            r = layout(s, pitch)[2]
            row[s] = {"closes": r["clear_skin_at_closure_mm"] >= CLOSURE_MIN,
                      "clear_skin_at_closure_mm": r["clear_skin_at_closure_mm"],
                      "clear_skin_with_straight_8.3_mm_lug_mm": r["closure_with_straight_8.3_mm_lug_mm"],
                     "tightest_link_radius_mm": r["tightest_free_link"]["bend_radius_mm"],
                      "pods_under_module": r["pods_under_module"]}
        report["pitch_on_each_size"][str(pitch)] = row
    try:
        report["flex"] = figures(results)
    except ImportError:
        print("matplotlib is missing, so no figures were written. Run with: uv run --with matplotlib python ...")
    with open(os.path.join(HERE, "band_layout.json"), "w") as f:
        json.dump(report, f, indent=1)
    tables(report)
    for s in SIZES:
        r = report["sizes"][s]
        print(s, r["flex_pitch_mm"], "under", r["pods_under_module"], "strap", r["pods_on_strap"],
              "closure", r["clear_skin_at_closure_mm"], "link R", r["tightest_free_link"], "max pitch", r["largest_pitch_that_closes_mm"])
        for p in r["pods"]:
            print("  ", p["pod"], p["s_mm"], p["zone"], p["room_mm"], p.get("room_at_pad_edges_mm"), p["carrier"], p["sensor"] or "",
                  p.get("sensor_fits", ""))
    print(json.dumps(report["pad_row_checks"], indent=1))
    print(json.dumps(report.get("flex"), indent=1))


if __name__ == "__main__":
    main()
