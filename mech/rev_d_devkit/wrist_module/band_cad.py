"""band_cad.py - 3D bodies of the electrode band on the wrist module, for one wrist size (used by assembly.py).

Extrudes the cross-sections of wm_band.py: the four printed spacers, the flex as one strip from the
tail tip in J2 to pod 16 with its gold pads on the skin face, the compliant backing behind each
pad-bearing region under the module, the strap pods 10 to 16, the 20 mm webbing with its returned
end, and the fit plate that locks both hinges. These are representative bodies for fit checks.
World frame: X across the wrist, +Y toward the elbow, Z up, the top of the wrist at z = 0.
"""
import math
import os
import sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import FreeCAD
import Part
import wm_params as P
import wm_cad as C
import wm_band as B
import spacers

V = FreeCAD.Vector
C_FLEX = (0.85, 0.45, 0.10)
C_PAD = (0.85, 0.68, 0.22)
C_BACKING = (0.35, 0.35, 0.40)
C_POD = (0.20, 0.20, 0.22)
C_WEB = (0.12, 0.13, 0.17)
C_PLATE = (0.80, 0.25, 0.20)
TOUCH = 0.05                # mm3: bodies drawn in contact can overlap by this much through their facets


def strip(pts, lo, hi):
    """Outline of a strip along a polyline, from lo to hi to the left of the direction of travel."""
    left, right = [], []
    for i, (x, z) in enumerate(pts):
        (xa, za), (xb, zb) = pts[max(i - 1, 0)], pts[min(i + 1, len(pts) - 1)]
        n = math.hypot(xb - xa, zb - za) or 1e-9
        nx, nz = -(zb - za) / n, (xb - xa) / n
        left.append((x + nx * hi, z + nz * hi))
        right.append((x + nx * lo, z + nz * lo))
    return right + left[::-1]


def ribbon(pts, half_t, y0, y1):
    """A band of constant thickness along a polyline with sharp corners: one slab per segment and a round joint."""
    parts = []
    for a, b in zip(pts, pts[1:]):
        n = math.dist(a, b)
        if n < 1e-6:
            continue
        nx, nz = -(b[1] - a[1]) / n * half_t, (b[0] - a[0]) / n * half_t
        parts.append(C.extrude_xz([(a[0] + nx, a[1] + nz), (b[0] + nx, b[1] + nz), (b[0] - nx, b[1] - nz), (a[0] - nx, a[1] - nz)], y0, y1))
    parts += [C.cyl_y(half_t, y0, y1, p[0], p[1]) for p in pts[1:-1]]
    return C.fuse(parts)


def build(size, loc, log, band=None):
    """Bodies of the band on one size: name -> (shape in world, colour). loc holds the shells in their own frames."""
    b = band or B.band(size)
    fe, fb = b["fold"]["emg"], b["fold"]["battery"]
    shells = {"centre": loc["centre"][0][1], "emg": loc["emg"][0][1], "battery": loc["battery"][0][1]}
    out = {}
    for name, owner, sh, col in spacers.build(size, shells, log, band=b):
        key = name.rsplit("_", 1)[0]
        out[key] = (C.place_side(sh, -1, fe) if owner == "emg" else C.place_side(sh, 1, fb) if owner == "battery" else sh, col)
    # the flex: every section is a 0.2 mm strip on the same centre line, with its own width
    film = C.fuse([C.extrude_xz(strip(pts, -B.FLEX_T / 2, B.FLEX_T / 2), y0, y1) for pts, y0, y1 in b["flex"]["sections"] if len(pts) > 1])
    pads = []
    for n, seg, c, nn in b["pads"]:
        for yr in B.ROW_Y:
            slab = C.extrude_xz(seg, yr - B.PAD_D / 2 - 0.2, yr + B.PAD_D / 2 + 0.2)
            disc = Part.makeCylinder(B.PAD_D / 2, 2.0, V(c[0] - nn[0], yr, c[1] - nn[1]), V(nn[0], 0, nn[1]))
            pads.append(slab.common(disc))
    pads = Part.makeCompound(pads)
    film = film.cut(pads)
    log(f"  flex_{size}: valid={film.isValid()} solids={len(film.Solids)} volume={film.Volume:.1f} mm3, pads {len(pads.Solids)}")
    # lighter bodies for the checks: the root of the flex (tail tip to full width) and the part under the module
    secs = b["flex"]["sections"]
    root = C.fuse([C.extrude_xz(strip(pts, -B.FLEX_T / 2, B.FLEX_T / 2), y0, y1) for pts, y0, y1 in secs[:1 + B.TAPER_STEPS]])
    last = B.cut_path(secs[-1][0], 0.0, 18.0)
    under = C.fuse([C.extrude_xz(strip(pts[::2] + pts[-1:], -B.FLEX_T / 2, B.FLEX_T / 2), y0, y1)
                    for pts, y0, y1 in (secs[-3], secs[-2], (last, secs[-1][1], secs[-1][2]))])
    out["_flex_root"], out["_flex_under"] = (root, None), (under, None)
    out["flex"] = (film, C_FLEX)
    out["pads"] = (pads, C_PAD)
    out["backing"] = (Part.makeCompound([C.extrude_xz(poly, B.BACKING_Y[0], B.BACKING_Y[1]) for _, poly in b["backing"]]), C_BACKING)
    pods = []
    for n, body, sleeve, y0, y1 in b["pods"]:
        pod = C.extrude_xz(body, y0, y1).cut(C.extrude_xz(sleeve, -B.SLEEVE_HALF_Y, B.SLEEVE_HALF_Y))
        if n == B.WING_POD:                                   # candidate wing for the optical board, clear of flex and webbing
            (cx, cz), _, (tx, tz) = b["wing"]
            wing = C.box(B.WING_D[0], B.WING_D[1], B.WING_Y[0], B.WING_Y[1], 0.0, B.WING_H)
            d0, d1, y0, y1, z0, z1 = B.WING_BOARD
            t0, t1, ty0, ty1, ty2, tab_z = B.WING_TAB
            pk = B.WING_POCKET
            cuts = [C.box(d0, d1, y0, y1, z0, z1 + B.WING_LID_GAP),                            # the board and the gap under the lid
                    C.box(d0, t0, y0, B.WING_LEDGE_Y, B.WING_FLOOR, z0 + 0.01),               # room under the board
                    C.box(d0, t0, y0, B.WING_FLOOR_LOW[0], B.WING_FLOOR_LOW[1], z0 + 0.01),   # deeper under the tall capacitors
                    C.box(pk[0], pk[1], pk[2], pk[3], -1.0, z0 + 0.01),                       # module pocket, through
                    C.box(pk[1] - 0.01, t0 + 0.01, pk[2], ty1, -1.0, z0 + 0.01),              # the sliver between pocket and channel is left out
                    C.box(t0, t1, ty0 - 0.1, ty1, -1.0, z0 + 0.01),                           # tab channel over the rise, open to the skin
                    C.box(t0, t1, ty1, ty2, tab_z, z0 + 0.01),                                   # tab channel over its floor
                    C.box(t1, B.WING_D[1] + 0.1, B.WING_Y[0] - 0.1, B.WING_WALL_FROM_Y, -1.0, B.WING_H + 1.0)]   # no d+ wall beside pod 14

            def place(sh):
                sh.rotate(V(0, 0, 0), V(0, 1, 0), -math.degrees(math.atan2(tz, tx)))
                sh.translate(V(cx, 0, cz))
                return sh
            pod = pod.fuse(place(wing))
            for c in cuts:
                pod = pod.cut(place(c))
            pod = pod.removeSplitter()
        if n in B.ACC_PODS:                                   # cavity for the accelerometer board, open at both ends round the wrist
            (cx, cz), _, (tx, tz) = b["pod_frames"][n]
            cav = C.box(B.ACC_CAVITY[0] - 1.0, B.ACC_CAVITY[1] + 1.0, B.ACC_CAVITY[2], B.ACC_CAVITY[3], 0.0, B.ACC_CAVITY[4])
            cav.rotate(V(0, 0, 0), V(0, 1, 0), -math.degrees(math.atan2(tz, tx)))
            cav.translate(V(cx, 0, cz))
            pod = pod.cut(cav)
        pods.append(pod)
    out["strap_pods"] = (Part.makeCompound(pods), C_POD)
    # the finished pod boards as drawn, placed in their pods
    def in_pod(n, sh):
        (cx, cz), _, (tx, tz) = b["pod_frames"][n]
        sh.rotate(V(0, 0, 0), V(0, 1, 0), -math.degrees(math.atan2(tz, tx)))
        sh.translate(V(cx, 0, cz))
        return sh
    bd, m = B.BOARD, B.PPG_MODULE
    ppg = [C.box(bd[0], bd[1], bd[2], bd[3], B.PPG_BOARD_Z[0], B.PPG_BOARD_Z[1]), C.box(m[0], m[1], m[2], m[3], m[4], m[5])]
    ppg += [C.box(c[0], c[1], c[2], c[3], B.PPG_BOARD_Z[0] - c[4], B.PPG_BOARD_Z[0]) for c in B.PPG_CAPS]
    ppg.append(C.box(B.TAB[0], B.TAB[1], B.WING_TAB[3], B.TAB[2], B.WING_TAB[5], B.WING_TAB[5] + B.PPG_TAB_T))
    out["optical_board"] = (Part.makeCompound([in_pod(B.WING_POD, s) for s in ppg]), (0.10, 0.45, 0.25))
    a = B.ACC_BOARD
    acc = [in_pod(n, C.box(a[0], a[1], a[2], a[3], a[4], B.ACC_PARTS_TOP)) for n in B.ACC_PODS]
    out["accelerometer_boards"] = (Part.makeCompound(acc), (0.10, 0.35, 0.55))
    out["webbing"] = (ribbon(b["web"]["main"], P.WEB_T / 2, -P.WEB_W / 2, P.WEB_W / 2), C_WEB)
    out["webbing_return"] = (ribbon(b["web"]["return"][1:], P.WEB_T / 2, -P.WEB_W / 2, P.WEB_W / 2), C_WEB)
    # fit plate on the distal end faces: bars from stud to hinge axis to stud, with a hole for each of the four studs
    se, sb = P.side_to_world(-1, fe, *P.E_STUD), P.side_to_world(1, fb, *P.B_STUD)
    # the bars turn at a point beside each hinge axis on the side shell's end face, above its underside
    je, jb = P.side_to_world(-1, fe, 0.3, 0.9), P.side_to_world(1, fb, 0.3, 0.6)
    path = [se, je, (-P.C_STUD[0], P.C_STUD[1]), (P.C_STUD[0], P.C_STUD[1]), jb, sb]
    y1 = -P.Y_HALF_OUT - 0.02
    plate = ribbon(path, P.LINK_W / 2, y1 - P.LINK_T, y1)
    plate = C.fuse([plate, C.cyl_y(P.LINK_W / 2, y1 - P.LINK_T, y1, *path[0]), C.cyl_y(P.LINK_W / 2, y1 - P.LINK_T, y1, *path[-1])])
    for p in (path[0], path[2], path[3], path[5]):
        plate = plate.cut(C.cyl_y(P.LINK_HOLE_D / 2, y1 - P.LINK_T - 1, y1 + 1, *p))
    out["fit_plate"] = (C.check(plate.removeSplitter(), f"fit_plate_{size}", log), C_PLATE)
    # keeper: the plate's outline, 0.6 mm thick, in the studs' necks, with an open slot below each stud
    k1 = -P.Y_HALF_OUT - P.STUD_L - 0.05
    keeper = ribbon(path, P.LINK_W / 2, k1 - P.KEEPER_T, k1)
    keeper = C.fuse([keeper, C.cyl_y(P.LINK_W / 2, k1 - P.KEEPER_T, k1, *path[0]), C.cyl_y(P.LINK_W / 2, k1 - P.KEEPER_T, k1, *path[-1])])
    for p in (path[0], path[2], path[3], path[5]):
        keeper = keeper.cut(C.cyl_y(P.KEEPER_SLOT / 2, k1 - P.KEEPER_T - 1, k1 + 1, *p))
        keeper = keeper.cut(C.box(p[0] - P.KEEPER_SLOT / 2, p[0] + P.KEEPER_SLOT / 2, k1 - P.KEEPER_T - 1, k1 + 1, p[1] - 6.0, p[1]))
    keeper = max(keeper.Solids, key=lambda x: x.Volume)
    out["plate_keeper"] = (C.check(keeper, f"plate_keeper_{size}", log), (0.95, 0.75, 0.20))
    # installation paths: the plate travels along the arm onto the studs, the keeper slides down in its own plane
    full = ribbon(path, P.LINK_W / 2, y1 - P.LINK_T - 6.0, y1 - P.LINK_T)
    for p in (path[0], path[2], path[3], path[5]):             # the studs pass through the plate's holes on the way
        full = full.cut(C.cyl_y(P.LINK_HOLE_D / 2, y1 - P.LINK_T - 7.0, y1, *p))
    out["_plate_path"] = (full, None)
    up = keeper.copy()
    lifted = [up]
    for k in range(1, 5):
        c = keeper.copy()
        c.translate(V(0, 0, P.KEEPER_TRAVEL * k / 4))
        lifted.append(c)
    out["_keeper_path"] = (Part.makeCompound(lifted), None)
    return out, b


def vol(a, b):
    if not a.BoundBox.intersect(b.BoundBox):
        return 0.0
    return a.common(b).Volume


def gap(a, b):
    return round(a.distToShape(b)[0], 2)


def check(size, parts, b, shell_items, wrist, loc, log):
    """Collisions and clearances of the band bodies against the shells, the wrist and each other."""
    import time
    t0 = time.time()
    res = {"overlaps_mm3": {}, "contacts_mm3": {}, "clearances_mm": {}}
    S = {k: v[0] for k, v in shell_items.items()}
    Bd = {k: v[0] for k, v in parts.items()}
    S["wrist"] = wrist
    trays, lids = ["centre_tray", "emg_tray", "battery_tray"], ["centre_lid", "emg_lid", "battery_lid"]
    pins = [k for k in S if k.startswith("hinge_pin")]
    sp = ["spacer_emg", "spacer_battery", "spacer_centre_emg", "spacer_centre_battery"]
    own = {"spacer_emg": "emg_tray", "spacer_battery": "battery_tray", "spacer_centre_emg": "centre_tray", "spacer_centre_battery": "centre_tray"}
    pairs = [(a, c) for a in sp for c in trays + lids + pins + ["wrist"] if c != own[a]]
    pairs += [(a, c) for i, a in enumerate(sp) for c in sp[i + 1:]]
    pairs += [("_flex_root", c) for c in ["emg_tray", "emg_lid", "spacer_emg", "wrist"]]
    pairs += [("_flex_under", c) for c in trays + sp + ["backing"]]
    pairs += [("backing", c) for c in trays + sp]
    pairs += [("strap_pods", c) for c in ["emg_tray", "battery_tray", "emg_lid", "battery_lid", "spacer_emg", "spacer_battery"]]
    pairs += [(w, c) for w in ("webbing", "webbing_return") for c in ["emg_tray", "emg_lid", "battery_tray", "battery_lid", "spacer_emg",
                                                                      "spacer_battery", "_flex_root", "strap_pods", "fit_plate"]]
    pairs += [("webbing", "webbing_return")]
    pairs += [("fit_plate", c) for c in trays + lids + pins + sp + ["_flex_root", "_flex_under"]]
    pairs += [(pb, c) for pb in ("optical_board", "accelerometer_boards") for c in ("strap_pods", "webbing", "webbing_return", "flex")]
    touching = {("_flex_root", "spacer_emg"), ("_flex_root", "emg_tray"), ("_flex_under", "backing"), ("_flex_root", "wrist")}

    def body(k):
        return Bd[k] if k in Bd else S[k]
    for a, c in pairs:
        v = vol(body(a), body(c))
        if v > 1e-4:
            key = f"{a.strip('_')} in {c.strip('_')}"
            if v <= TOUCH or ((a, c) in touching and v <= 6 * TOUCH):
                res["contacts_mm3"][key] = round(v, 4)
            else:
                res["overlaps_mm3"][key] = round(v, 3)
    log(f"    {size}: overlaps done {time.time() - t0:.0f} s")
    for a, c in (("_flex_root", "emg_tray"), ("_flex_root", "emg_lid"), ("webbing", "emg_tray"), ("webbing", "battery_tray"), ("webbing", "_flex_root"),
                 ("webbing", "spacer_emg"), ("webbing", "spacer_battery"), ("webbing_return", "webbing"), ("webbing_return", "emg_tray"),
                 ("strap_pods", "emg_tray"), ("strap_pods", "battery_tray"), ("strap_pods", "spacer_battery"),
                 ("spacer_centre_emg", "emg_tray"), ("spacer_centre_battery", "battery_tray"),
                 ("spacer_centre_emg", "spacer_emg"), ("spacer_centre_battery", "spacer_battery"), ("spacer_emg", "wrist"),
                 ("spacer_battery", "wrist"), ("spacer_centre_emg", "wrist"), ("spacer_centre_battery", "wrist"),
                 ("fit_plate", "spacer_centre_emg"), ("fit_plate", "spacer_centre_battery"), ("fit_plate", "_flex_under"), ("fit_plate", "webbing")):
        res["clearances_mm"][f"{a.strip('_')} to {c.strip('_')}"] = gap(body(a), body(c))
    pods_s = Bd["strap_pods"].Solids                          # pods 10 to 16 in order; pod 13 carries the wing
    res["pod13_wing_to_neighbours_mm"] = {"pod12": gap(pods_s[3], pods_s[2]), "pod14": gap(pods_s[3], pods_s[4])}
    others = {k: body(k) for k in trays + lids + sp + ["_flex_root", "_flex_under", "backing", "webbing", "webbing_return", "strap_pods"]}
    res["fit_plate_installation"] = {
        "plate_path_overlap_mm3": round(sum(vol(Bd["_plate_path"], o) for o in others.values()), 4),
        "plate_path_nearest_mm": {k: gap(Bd["_plate_path"], others[k]) for k in ("_flex_under", "spacer_centre_emg", "spacer_centre_battery", "webbing")},
        "keeper_path_overlap_mm3": round(sum(vol(Bd["_keeper_path"], o) for o in list(others.values()) + [Bd["fit_plate"]]), 4),
        "keeper_to_plate_mm": gap(Bd["plate_keeper"], Bd["fit_plate"]),
        "keeper_to_flex_mm": gap(Bd["plate_keeper"], Bd["_flex_under"])}
    res["pod_boards"] = {"optical_board_to_pod_body_mm": gap(Bd["optical_board"], Bd["strap_pods"]),
                         "optical_board_to_webbing_mm": gap(Bd["optical_board"], Bd["webbing"]),
                         "accelerometer_boards_to_pod_bodies_mm": gap(Bd["accelerometer_boards"], Bd["strap_pods"]),
                         "accelerometer_boards_to_webbing_mm": gap(Bd["accelerometer_boards"], Bd["webbing"])}
    log(f"    {size}: clearances done {time.time() - t0:.0f} s")
    # the four clip openings: a pin 2.2 mm across from below the skin line up to the board
    import shell_centre
    cp = Part.makeCompound([C.cyl_z(shell_centre.CLIP_HOLE_D / 2, -6.0, P.Z_BOARD, x, y) for x, y in shell_centre.CLIP_PADS])
    res["clip_openings"] = {k.strip("_"): {"overlap_mm3": round(vol(Bd[k], cp), 4), "clearance_mm": gap(Bd[k], cp)}
                            for k in ("_flex_under", "backing", "spacer_centre_emg", "spacer_centre_battery", "fit_plate")}
    # the antenna end of the radio module against the band
    z0 = P.Z_BOARD + 1.16
    ant = C.box(-0.4, 9.6, 9.35, 15.85, z0, z0 + P.MODULE_H)
    near = Part.makeCompound([p for p in Bd["pads"].Solids if p.BoundBox.YMax > 5 and abs(p.BoundBox.Center.x) < 25 and p.BoundBox.ZMin > -8])
    res["antenna_end_mm"] = {"nearest_pad": round(ant.distToShape(near)[0], 2), "flex_film": round(ant.distToShape(Bd["_flex_under"])[0], 2),
                             "webbing": round(ant.distToShape(Bd["webbing"])[0], 2), "fit_plate": round(ant.distToShape(Bd["fit_plate"])[0], 2)}
    # hinge sweep with the spacers in place, and the most closed fold the fit plate allows
    hl = b["report"]["hinge_locks"]
    sweep, limit = {}, {}
    centre = [loc["centre"][0][1], loc["centre"][1][1], Bd["spacer_centre_emg"], Bd["spacer_centre_battery"]]
    for kind, sign in (("emg", -1), ("battery", 1)):
        fold = b["fold"][kind]
        local = [sh for _, sh, _ in loc[kind]]
        mine = Bd["spacer_" + kind].copy()                    # back into the shell's frame
        mine.translate(V(-sign * P.X_HINGE, 0, -P.Z_HINGE))
        mine.rotate(V(0, 0, 0), V(0, 1, 0), -sign * fold)
        free = []
        hi = hl[kind]["fold_range_held_deg"][1]
        for d in [x * 5.0 for x in range(0, 19)] + [fold, hi, fold + 2.0, fold + 4.0]:
            side = [C.place_side(s, sign, d) for s in local + [mine]]
            if sum(vol(c, s) for c in centre for s in side) < 1e-4:
                free.append(d)
        sweep[kind] = {"free_from_deg": min(free), "free_to_deg": max(free), "free_at_worn_fold": fold in free,
                       "free_at_most_closed_held_fold": hi in free, "free_folds_deg": sorted(free)}
        side = [C.place_side(s, sign, hi) for s in local + [mine]]
        sp_c = Bd["spacer_centre_" + kind]
        g_tray, g_sp = side[0].distToShape(wrist)[0], side[-1].distToShape(wrist)[0]
        limit[kind] = {"fold_deg": hi, "tray_to_skin_mm": round(g_tray, 2),
                       "wedge_spacer_nearest_point_to_skin_mm": round(g_sp, 2),     # the nose (EMG) or a lip (battery), not the pad face
                       "backing_left_under_tray_mm": round(g_tray - B.FLEX_T - B.BOND_T, 2),
                       "hinge_spacer_to_side_shell_mm": gap(sp_c, side[0]), "hinge_spacer_to_wedge_spacer_mm": gap(sp_c, side[-1])}
    res["hinge_sweep_with_spacers"] = sweep
    res["most_closed_held_fold"] = limit
    log(f"    {size}: hinge checks done {time.time() - t0:.0f} s")
    return res
