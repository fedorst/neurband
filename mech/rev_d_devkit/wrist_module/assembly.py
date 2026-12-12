"""assembly.py - rev D devkit wrist module on the M wrist (concept fit model, not a final case).

Places the three shells, both boards, the cell, the flat cable, the cell's wires, the hinge pins and
the electrode band (spacers, flex with pads, backing, strap pods, webbing, fit plate) on the M wrist section, runs the fit checks and writes one STEP. The side shells are folded to the
angles wm_params.shell_fold() gives for the wrist size. The STEP files are written before the checks run.
World frame: X across the wrist (+X is the battery side), +Y toward the elbow, Z up, wrist top at z = 0.

The board STEPs come from kicad-cli pcb export step, run on copies of the board files:
  neurband_d_devkit.board.step and neurband_d_afe.board.step beside this file.
Bodies that the export leaves out, because their footprints have no 3D model, are added here as boxes.

Run from the repo root:
  flatpak run --env=QT_QPA_PLATFORM=offscreen --filesystem=$PWD org.freecad.FreeCAD mech/rev_d_devkit/wrist_module/assembly.py
Writes wrist_module_assembly.FCStd, wrist_module_assembly.step, wrist_module_open.step (lids left off),
wrist_module_band.step (no wrist), the band checks for sizes M, L and XL,
assembly_checks.json and logs/assembly.log.
"""
import json
import math
import os
import sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.wm_lib = True
import FreeCAD
import Part
import wm_params as P
import wm_cad as C
import shell_centre
import shell_emg
import shell_battery
import band_cad

V = FreeCAD.Vector
G = P.G

# ---------------- parameters ----------------
WRIST = "M"
WRIST_LEN = 56.0                       # length of the wrist section drawn along the arm
KICAD_X0, KICAD_Y0 = 100.0, 100.0      # KiCad point that becomes the world origin in X and Y
EMG_HINGE_EDGE_X = 82.8                # KiCad x of the EMG board's hinge edge
# bodies missing from the exported STEPs: name, KiCad x0, x1, y0, y1, height, side
CENTRE_PROXIES = [
    ("U1_radio_module", 99.6, 109.6, 84.15, 100.35, 2.0, "top"),
    ("U2_power", 103.8, 108.8, 108.1, 113.1, 0.9, "top"),
    ("SW1_button", 90.85, 95.95, 110.05, 115.15, 1.5, "top"),
    ("U7_storage", 110.5, 116.5, 91.3, 99.3, 0.8, "top"),
    ("U8_decoder", 88.3, 94.7, 102.4, 106.0, 1.2, "top"),
    ("U5_imu", 90.9, 93.9, 92.15, 94.65, 0.86, "top"),
    ("U6_translator", 111.4, 113.4, 100.45, 102.15, 0.5, "top"),
    ("LD1_led", 103.7, 105.3, 103.2, 104.0, 0.55, "top"),
    ("J3_joint_connector", 82.8, 86.15, 90.65, 108.65, 1.0, "bottom"),
]
EMG_PROXIES = [
    ("U3_converter", 70.6, 78.6, 87.1, 95.1, 1.0, "top"),
    ("U4_converter", 70.6, 78.6, 98.1, 106.1, 1.0, "top"),
    ("Y1_oscillator", 79.15, 81.65, 107.6, 110.8, 1.0, "top"),
    ("J2_electrode_connector", 62.95, 67.9, 89.6, 110.4, 1.0, "top"),
    ("J4_joint_connector", 79.45, 82.8, 90.65, 108.65, 1.0, "bottom"),
]
BOARD_TOP = {"centre": 1.16, "emg": 1.04}     # top of the solder mask in each exported STEP
ANTENNA = (-0.4, 9.6, 9.35, 15.85)            # antenna end of U1 in world x0, x1, y0, y1 (KiCad y 84.15 to 90.65)
J1_PADS_Y = (-5.0, -8.6, -12.2)               # J1 pin 3 (cell +), pin 2 (thermistor), pin 1 (ground); x = 15.8
J1_X = 15.8
WIRE_LANES_X = (None, 14.4, 13.0)             # under the board, the wires step toward the middle before they turn
WIRE_SLOT_Y = (-5.0, -3.6, -2.2)              # where each wire crosses the hinge
WIRE_BAY_U = (6.6, 5.7, 4.8)                  # lanes in the battery shell's wire bay
WIRE_END = ((9.0, 9.6), (11.0, 10.6), (13.0, 11.6))   # (u, y) where each wire meets the cell's lead end
C_WIRE = [(0.75, 0.10, 0.10), (0.90, 0.90, 0.90), (0.08, 0.08, 0.08)]
C_PROXY = (0.10, 0.10, 0.11)
C_MODULE = (0.72, 0.72, 0.75)
C_CABLE = (0.88, 0.47, 0.06)
C_SKIN = (0.89, 0.70, 0.56)
C_CELL = (0.78, 0.79, 0.82)


def proxies(rows, board):
    """Boxes in the frame of the exported STEP (KiCad x, minus KiCad y, board underside at z = 0)."""
    out = []
    for name, x0, x1, y0, y1, h, side in rows:
        z0, z1 = (BOARD_TOP[board], BOARD_TOP[board] + h) if side == "top" else (-h, 0.0)
        out.append((name, C.box(x0, x1, -y1, -y0, z0, z1)))
    return out


def centre_to_world(shape):
    s = shape.copy()
    s.translate(V(-KICAD_X0, KICAD_Y0, P.Z_BOARD))
    return s


def emg_to_side(shape):
    """EMG board STEP frame to the EMG shell's frame."""
    s = shape.copy()
    s.translate(V(-(EMG_HINGE_EDGE_X + P.E_U_BOARD0), KICAD_Y0, P.E_W_BOARD))
    return s


def wire(points, r):
    parts = []
    for a, b in zip(points, points[1:]):
        d = b.sub(a)
        if d.Length > 1e-6:
            parts.append(Part.makeCylinder(r, d.Length, a, d))
    parts += [Part.makeSphere(r, p) for p in points[1:-1]]
    return C.fuse(parts)


def side_point(sign, fold, u, y, w):
    x, z = P.side_to_world(sign, fold, u, w)
    return V(x, y, z)


_LOCAL = {}


def local_shells(log):
    """The shells in their own frames, built once."""
    if not _LOCAL:
        _LOCAL["centre"] = shell_centre.build(log)
        _LOCAL["emg"] = shell_emg.build(log)
        _LOCAL["battery"] = shell_battery.build(log)
    return _LOCAL


def build(log, fold_emg, fold_bat, with_contents=True):
    items = {}
    loc = local_shells(log)
    for name, sh, col in loc["centre"]:
        items[name] = (sh, col)
    for name, sh, col in loc["emg"]:
        items[name] = (C.place_side(sh, -1, fold_emg), col)
    for name, sh, col in loc["battery"]:
        items[name] = (C.place_side(sh, 1, fold_bat), col)
    for k, (sx, sy) in enumerate(((-1, 1), (-1, -1), (1, 1), (1, -1))):
        y0 = P.Y_HALF_OUT - P.PIN_L if sy > 0 else -P.Y_HALF_OUT
        items[f"hinge_pin_{k + 1}"] = (C.cyl_y(P.PIN_D / 2, y0, y0 + P.PIN_L, sx * P.X_HINGE, P.Z_HINGE), C.C_PIN)
    if not with_contents:
        return items
    items["cell"] = (C.place_side(shell_battery.cell(log), 1, fold_bat), C_CELL)
    # flat cable: a 0.3 mm strip along the path from J3's mouth to J4's mouth
    pts, length = P.cable_path(fold_emg)
    left, right = [], []
    for i, (x, z) in enumerate(pts):
        (xa, za), (xb, zb) = pts[max(i - 1, 0)], pts[min(i + 1, len(pts) - 1)]
        n = math.hypot(xb - xa, zb - za)
        nx, nz = -(zb - za) / n, (xb - xa) / n
        left.append((x + nx * P.CABLE_T / 2, z + nz * P.CABLE_T / 2))
        right.append((x - nx * P.CABLE_T / 2, z - nz * P.CABLE_T / 2))
    cable = C.extrude_xz(left + right[::-1], P.CABLE_YC - P.CABLE_W / 2, P.CABLE_YC + P.CABLE_W / 2)
    items["flat_cable"] = (C.check(cable, "flat_cable", log), C_CABLE)
    log(f"  flat cable mouth to mouth {length:.2f} mm at fold {fold_emg}")
    for i in range(3):
        zh = P.Z_HINGE
        p = [V(J1_X, J1_PADS_Y[i], zh)]
        if WIRE_LANES_X[i] is not None:
            p += [V(WIRE_LANES_X[i], J1_PADS_Y[i], zh), V(WIRE_LANES_X[i], WIRE_SLOT_Y[i], zh)]
        p += [V(P.X_HINGE, WIRE_SLOT_Y[i], zh),
              side_point(1, fold_bat, WIRE_BAY_U[i], WIRE_SLOT_Y[i], 0.0),
              side_point(1, fold_bat, WIRE_BAY_U[i], WIRE_END[i][1], 0.0),
              side_point(1, fold_bat, WIRE_END[i][0], WIRE_END[i][1], 0.0)]
        items[f"cell_wire_{i + 1}"] = (wire(p, P.WIRE_OD / 2), C_WIRE[i])
    return items


def wrist_solid(size):
    a, b = G.WRISTS[size]
    top = G.skin(a, b, 120)                                   # from +x to -x over the top
    pts = top + [(x, -2 * b - z) for x, z in reversed(top[1:-1])]   # and back underneath
    return C.extrude_xz(pts, -WRIST_LEN / 2, WRIST_LEN / 2)


def common_volume(a, b):
    if not a.BoundBox.intersect(b.BoundBox):
        return 0.0
    return a.common(b).Volume


log = C.Log('assembly')
try:
    report = json.load(open(os.path.join(HERE, 'fit_report.json')))
    folds = {s: (r["emg"]["fold_below_horizontal_deg"], r["battery"]["fold_below_horizontal_deg"]) for s, r in report["sizes"].items()}
    fe, fb = folds[WRIST]
    log(f"wrist {WRIST}: EMG shell folded {fe}, battery shell folded {fb} degrees below horizontal")
    items = build(log, fe, fb)
    wrist = C.check(wrist_solid(WRIST), "wrist", log)

    centre_step = Part.read(os.path.join(HERE, 'neurband_d_devkit.board.step'))
    emg_step = Part.read(os.path.join(HERE, 'neurband_d_afe.board.step'))
    centre_px = [(n, centre_to_world(s)) for n, s in proxies(CENTRE_PROXIES, "centre")]
    emg_px = [(n, C.place_side(emg_to_side(s), -1, fe)) for n, s in proxies(EMG_PROXIES, "emg")]
    contents = {"centre_board": Part.makeCompound([centre_to_world(centre_step)] + [s for _, s in centre_px]),
                "emg_board": Part.makeCompound([C.place_side(emg_to_side(emg_step), -1, fe)] + [s for _, s in emg_px]),
                "cell": items["cell"][0], "flat_cable": items["flat_cable"][0],
                "cell_wires": Part.makeCompound([items[f"cell_wire_{i}"][0] for i in (1, 2, 3)])}
    shells = {k: v[0] for k, v in items.items() if k not in contents and not k.startswith("cell_wire")}

    # the electrode band on the drawn size is built here, so that the milestone STEP below does not wait for the checks
    band_parts, band_drawn = band_cad.build(WRIST, local_shells(log), log)

    # ---------------- document, FCStd and STEP ----------------
    doc = FreeCAD.newDocument('wrist_module_assembly')
    objs = []

    def add(name, shape, colour):
        o = doc.addObject('Part::Feature', name)
        o.Shape = shape
        objs.append((o, colour))

    add('wrist_' + WRIST, wrist, C_SKIN)
    for name, (sh, col) in items.items():
        add(name, sh, col)
    for name, sh in centre_px + emg_px:
        add(name, sh, C_MODULE if name.startswith('U1') else C_PROXY)
    for name, (sh, col) in band_parts.items():
        if not name.startswith("_"):
            add(name, sh, col)
    doc.recompute()
    step = os.path.join(HERE, 'wrist_module_assembly.step')
    if C.U.GUI:
        import ImportGui
        for o, col in objs:
            o.ViewObject.ShapeColor = col
        FreeCAD.ParamGet("User parameter:BaseApp/Preferences/Mod/Import").SetInt("ImportMode", 0)
        emg_pl = FreeCAD.Placement(V(-P.X_HINGE, 0, P.Z_HINGE), FreeCAD.Rotation(V(0, 1, 0), -fe)).multiply(
            FreeCAD.Placement(V(-(EMG_HINGE_EDGE_X + P.E_U_BOARD0), KICAD_Y0, P.E_W_BOARD), FreeCAD.Rotation()))
        for fname, pl in (('neurband_d_devkit.board.step', FreeCAD.Placement(V(-KICAD_X0, KICAD_Y0, P.Z_BOARD), FreeCAD.Rotation())),
                          ('neurband_d_afe.board.step', emg_pl)):
            before = set(o.Name for o in doc.Objects)
            ImportGui.insert(os.path.join(HERE, fname), doc.Name)
            doc.recompute()
            new = [o for o in doc.Objects if o.Name not in before]
            roots = [o for o in new if not any(p.Name not in before for p in o.InList)]
            log(f"  {fname}: {len(new)} objects, {len(roots)} placed")
            for o in roots:
                o.Placement = pl.multiply(o.Placement)
                objs.append((o, None))
        doc.recompute()
        doc.saveAs(os.path.join(HERE, 'wrist_module_assembly.FCStd'))
        ImportGui.export([o for o, _ in objs], step)
        # the same assembly with the three lids left off, to show what sits inside
        ImportGui.export([o for o, _ in objs if not o.Name.endswith('_lid')], os.path.join(HERE, 'wrist_module_open.step'))
        # the module and band without the wrist, seen from the skin side
        ImportGui.export([o for o, _ in objs if not o.Name.startswith('wrist_')], os.path.join(HERE, 'wrist_module_band.step'))
    else:
        import Import
        add('centre_board', centre_to_world(centre_step), (0.05, 0.42, 0.16))
        add('emg_board', C.place_side(emg_to_side(emg_step), -1, fe), (0.05, 0.42, 0.16))
        doc.recompute()
        doc.saveAs(os.path.join(HERE, 'wrist_module_assembly.FCStd'))
        Import.export([o for o, _ in objs], step)
    log('saved wrist_module_assembly.FCStd and wrist_module_assembly.step before the checks')

    checks = {"wrist": WRIST, "fold_deg": {"emg": fe, "battery": fb}, "intersections_mm3": {}, "clearances_mm": {}}
    # 1. nothing inside a shell cuts into it
    worst = 0.0
    for cn, cs in contents.items():
        for sn, ss in shells.items():
            vol = common_volume(ss, cs)
            worst = max(worst, vol)
            box_a, box_b = ss.BoundBox, cs.BoundBox
            box_a.enlarge(2.0)
            if box_a.intersect(box_b):
                d = ss.distToShape(cs)[0]
                if d < 3.0:
                    checks["clearances_mm"][f"{cn} to {sn}"] = round(d, 2)
            if vol > 1e-6:
                checks["intersections_mm3"][f"{cn} in {sn}"] = round(vol, 4)
    names = list(shells)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            vol = common_volume(shells[a], shells[b])
            worst = max(worst, vol)
            if vol > 1e-6:
                checks["intersections_mm3"][f"{a} in {b}"] = round(vol, 4)
    for a, b in (("centre_board", "flat_cable"), ("centre_board", "cell_wires"), ("emg_board", "flat_cable"), ("cell", "cell_wires")):
        vol = common_volume(contents[a], contents[b])
        checks["clearances_mm"][f"{a} to {b}"] = round(contents[a].distToShape(contents[b])[0], 2)
        if vol > 1e-6:
            checks["intersections_mm3"][f"{a} in {b}"] = round(vol, 4)
    checks["largest_intersection_mm3"] = round(worst, 4)

    # 1b. named parts against the shell faces nearest to them
    named = checks["named_clearances_mm"] = {}
    for n, sh, tgt in ([(n, s, ("centre_tray", "centre_lid")) for n, s in centre_px]
                       + [(n, s, ("emg_tray", "emg_lid")) for n, s in emg_px]):
        named[n] = {t: round(sh.distToShape(shells[t])[0], 2) for t in tgt}
    emg_world = C.place_side(emg_to_side(emg_step), -1, fe)
    big = max(emg_step.Solids, key=lambda x: x.Volume).Volume
    under = [w for l, w in zip(emg_step.Solids, emg_world.Solids) if l.BoundBox.ZMin < -0.05 and l.Volume < big]
    named["emg_board_underside_parts"] = {"emg_tray": round(min(u.distToShape(shells["emg_tray"])[0] for u in under), 2),
                                          "count": len(under)}
    c_world = centre_to_world(centre_step)
    named["centre_board_tallest_exported_part"] = {"centre_lid": round(c_world.distToShape(shells["centre_lid"])[0], 2)}
    named["cell"] = {"battery_lid": round(contents["cell"].distToShape(shells["battery_lid"])[0], 2)}

    # 2. the skin
    device = Part.makeCompound(list(shells.values()))
    checks["skin"] = {n: round(s.distToShape(wrist)[0], 2) for n, s in shells.items() if "tray" in n}
    checks["skin"]["device_cuts_into_wrist_mm3"] = round(common_volume(device, wrist), 4)
    bb = device.BoundBox
    checks["size_mm"] = {"across_wrist": round(bb.XLength, 1), "along_arm": round(bb.YLength, 1),
                         "highest_point_above_wrist_top": round(bb.ZMax, 2),
                         "lowest_point_below_wrist_top": round(-bb.ZMin, 1)}
    flat = Part.makeCompound([v[0] for v in build(log, 0.0, 0.0, with_contents=False).values()])
    checks["size_mm"]["across_when_laid_flat"] = round(flat.BoundBox.XLength, 1)

    # 3. the antenna end of the radio module
    z0 = P.Z_BOARD + BOARD_TOP["centre"]
    ant = C.box(ANTENNA[0], ANTENNA[1], ANTENNA[2], ANTENNA[3], z0, z0 + P.MODULE_H)
    px = dict(centre_px)
    metal = {"cell": contents["cell"], "cell_wires": contents["cell_wires"], "flat_cable": contents["flat_cable"],
             "J1_solder_pads": Part.makeCompound([Part.makeSphere(0.5, V(J1_X, y, P.Z_BOARD)) for y in J1_PADS_Y]),
             "SW1_button": px["SW1_button"], "J3_joint_connector": px["J3_joint_connector"], "U7_storage": px["U7_storage"]}
    checks["antenna_end_to_metal_mm"] = {n: round(ant.distToShape(s)[0], 1) for n, s in metal.items()}
    checks["antenna_end_to_shell_mm"] = {n: round(ant.distToShape(s)[0], 2) for n, s in shells.items()
                                         if ant.distToShape(s)[0] < 8.0}

    # 4. the hinges: shells against each other at every wrist size and over the whole swing
    def clash(fold, sign):
        loc = local_shells(log)
        side = [C.place_side(sh, sign, fold) for _, sh, _ in loc["emg" if sign < 0 else "battery"]]
        return sum(common_volume(c, s) for _, c, _ in loc["centre"][:2] for s in side)
    checks["hinge"] = {"clash_mm3_at_wrist_folds": {}, "free_swing_deg": {}}
    for size, (a, b) in folds.items():
        checks["hinge"]["clash_mm3_at_wrist_folds"][size] = {"emg": round(clash(a, -1), 4), "battery": round(clash(b, 1), 4)}
    for name, sign in (("emg", -1), ("battery", 1)):
        free = [d for d in range(0, 91, 5) if clash(float(d), sign) < 1e-6]
        checks["hinge"]["free_swing_deg"][name] = [min(free), max(free)] if free else None
    # 5. the cable, the wires and the cell against the shells at the other three wrist sizes
    checks["contents_at_other_folds_mm3"] = {}
    for size, (a, b) in folds.items():
        it = build(log, a, b)
        sh = [k for k in it if k.endswith("_tray") or k.endswith("_lid") or k.startswith("hinge_pin")]
        row = {}
        for cn in ("flat_cable", "cell_wire_1", "cell_wire_2", "cell_wire_3", "cell"):
            row[cn] = round(sum(common_volume(it[cn][0], it[k][0]) for k in sh), 4)
            row[cn + "_gap_mm"] = round(min(it[cn][0].distToShape(it[k][0])[0] for k in sh if "tray" in k), 2)
        checks["contents_at_other_folds_mm3"][size] = row
    # 6. the electrode band: spacers, flex, pads, backing, strap pods, webbing and fit plate on sizes M, L and XL
    checks["band"] = {}
    for size in os.environ.get("WM_BAND_SIZES", ",".join(band_cad.B.SIZES)).split(","):
        a, b = folds[size]
        parts, bd = (band_parts, band_drawn) if size == WRIST else band_cad.build(size, local_shells(log), log)
        assert abs(bd["fold"]["emg"] - a) < 1e-6 and abs(bd["fold"]["battery"] - b) < 1e-6
        sh_items = items if size == WRIST else build(log, a, b)
        sh_only = {k: v for k, v in sh_items.items() if k.endswith("_tray") or k.endswith("_lid") or k.startswith("hinge_pin")}
        w_solid = wrist if size == WRIST else wrist_solid(size)
        checks["band"][size] = band_cad.check(size, parts, bd, sh_only, w_solid, local_shells(log), log)
        if size == WRIST:
            extra = {}
            for cn in ("flat_cable", "cell", "cell_wires", "centre_board", "emg_board"):
                for bn in ("spacer_emg", "spacer_battery", "spacer_centre_emg", "spacer_centre_battery", "fit_plate"):
                    v = band_cad.vol(contents[cn], parts[bn][0])
                    if v > 1e-4:
                        extra[f"{cn} in {bn}"] = round(v, 4)
            checks["band"][size]["contents_overlaps_mm3"] = extra
            others = Part.makeCompound([emg_world] + [sh for n, sh in emg_px if not n.startswith("J2")])
            checks["band"][size]["flex_root_in_emg_board_and_parts_other_than_j2_mm3"] = round(band_cad.vol(parts["_flex_root"][0], others), 4)
            checks["band"][size]["flex_root_to_emg_board_and_parts_other_than_j2_mm"] = band_cad.gap(parts["_flex_root"][0], others)
            checks["band"][size]["flex_tail_inside_j2_envelope_mm3"] = round(band_cad.vol(parts["_flex_root"][0], dict(emg_px)["J2_electrode_connector"]), 3)
        log(f"band {size}: " + json.dumps(checks["band"][size]))
    json.dump(checks, open(os.path.join(HERE, 'assembly_checks.json'), 'w'), indent=1)
    log(json.dumps(checks, indent=1))

    log('done')
except Exception as e:
    import traceback
    log('ERROR', e, traceback.format_exc())
finally:
    log.f.close()
    if C.U.GUI:
        os._exit(0)
