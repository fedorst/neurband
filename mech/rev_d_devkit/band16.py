"""band16.py - rev D devkit, 16-pod layout CONCEPT on the 160 mm wrist (size M).

Electrode geometry from rev A/B (docs/mech/mechanical.md sec. 2): 16 rigid pods 7.0 mm wide at a
9.5 mm pitch (size M, about 148-169 mm wrists), one channel each, with three 6.5 mm pads at
y = -10 / 0 / +10 (P, bias, N). The rigid width is what keeps the flex links at a bend radius of
3 mm or more. The chain is centred so the tail leaves between pods 4 and 5 at the dorsal centre and
the gap falls on the ulnar side.

The module is a compact rev D housing (37 x 34.3 mm, about 11 mm above the skin). Its underside
is a cylinder across the wrist fitted through pods 3 to 6, and it carries those four pods' pads
like rev C's module carries two. Inside, a flat board of about 34 x 32 mm sits above the floor's
highest point, as in rev C. Storage is a soldered
SD NAND chip (6 x 8 mm) in place of a microSD socket. One thin cell (1.5 x 30 x 25 mm) sits above the
board, pushed to the distal end so the proximal 6 mm stay free for the Bluetooth antenna (red
marker). Short parts fill the wedge under the board's edges. The board parts are
placeholder blocks.

Sensors (pod-local: X across the pod, Y along the arm, Z away from the skin):
  - pressure sensor ILPS28QSW (2.8 x 2.8 mm) between the P and bias pads (y = -5) in pods 2, 7, 11, 14;
  - accelerometer LIS2DW12 (2 x 2 mm) between the bias and N pads (y = +5) in pods 1 and 16;
  - optical module MAXM86161 (4.3 across x 2.9 along the arm) between the bias and N pads of pod 9,
    on the volar side, where no module covers it;
  - Qvar pads on the module lid.
Between two pads along the arm there is 3.5 mm, so every sensor fits inside the 7 mm pod.

Run: QT_QPA_PLATFORM=offscreen flatpak run org.freecad.FreeCAD mech/rev_d_devkit/band16.py
Writes devkit16.step (band only) and devkit16_fit.step (on the wrist), and logs/band16.log.
"""
import os, sys, math, json
HERE = os.path.dirname(os.path.abspath(__file__))
MECH = os.path.dirname(HERE)
ROOT = os.path.dirname(MECH)
for p in (os.path.join(MECH, 'rev_c'), MECH, os.path.join(ROOT, 'extra', 'wrists')):
    sys.path.insert(0, p)
sys.neurband_lib = True
sys.neurband_fit_lib = True
import FreeCAD, Part
import cadutil as U
import fitgeom as G
import wrist as W
import rc as R
import module as M

V = FreeCAD.Vector

# ---------------- parameters ----------------
WRIST = 160.0
PITCH = 9.5                 # size M, rev A/B
POD_W = 7.0                 # rigid pod width across the wrist
POD_L = 32.0                # along the arm
PAD_D = 6.5
PAD_Y = (-10.0, 0.0, 10.0)
PAD_PROUD = 0.65            # pad face to shell face when worn (rev C foam, compressed)
SHELL_H = 3.9               # shell height above its face
FLEX_T = 0.2
SPINE_Y = (-7.0, 0.6)       # flex spine between pods, as rev C
STRAP_W, STRAP_T = 20.0, 1.5
N_PODS = 16
PRESS_PODS = (2, 7, 11, 14)
ACC_PODS = (1, 16)
PPG_POD = 9
PRESS = (2.8, 2.8, 1.95)
ACC = (2.0, 2.0, 0.7)
PPG = (4.3, 2.9, 1.4)       # across x along the arm x height
QVAR = (4.0, 14.0, 0.1)
QVAR_X = 5.0

MOD_PODS = (3, 4, 5, 6)     # pods whose pads the module underside carries
MOD_W, MOD_L = 37.0, 34.3   # outside, across the wrist x along the arm
MOD_PAD_PROUD = 1.4         # module pads stand prouder (shallower pockets), as rev C
WALL, FLOOR, LID = 1.0, 1.0, 1.0
CROWN_R = 150.0             # flatter than rev C's 65 so the 30 mm wide cell fits under it
Z_PCB, PCB_T = 1.75, 1.0    # above the underside apex, as rev C
COMP_H = 1.2                # tallest top-side part under the cell (TQFP-64)
BAT = (30.0, 25.0, 1.5)     # one thin pouch cell (about 100 mAh, estimate), pushed to the distal end
BAT_X = (0.0,)
BAT_Y = -3.35               # cell from y = -15.85 + 0.5 to +9.15: the proximal 6.2 mm stay free for the antenna
ANT_ZONE = (12.0, 6.2)      # antenna keep-out on the proximal board edge (x by y), no cell or metal above it
C_ANT = (0.95, 0.35, 0.35)
BOTTOM_PART_H = 0.8          # underside parts in the wedge between the board edges and the curved floor
BAT_SWELL, BAT_CLR = 0.3, 0.2
CORNER_R = 3.4

C_PRESS = (0.16, 0.47, 0.84)
C_ACC = (0.91, 0.48, 0.64)
C_PPG = (0.11, 0.69, 0.48)
C_QVAR = (0.93, 0.63, 0.00)

Y0 = G.BAND_Y
FACE = PAD_PROUD            # shell face above the skin at a pad
TOP = FACE + SHELL_H        # pod top above the skin


class Log:
    def __init__(self, name):
        os.makedirs(os.path.join(HERE, 'logs'), exist_ok=True)
        self.f = open(os.path.join(HERE, 'logs', name + '.log'), 'w')

    def __call__(self, *a):
        self.f.write(' '.join(str(x) for x in a) + '\n')
        self.f.flush()


def box_c(sx, sy, sz, cx, cy, z0):
    return Part.makeBox(sx, sy, sz, V(cx - sx / 2, cy - sy / 2, z0))


def pod_local():
    """One pod in its local frame: z = 0 is the skin (pad faces), +Z outward."""
    shell = box_c(POD_W, POD_L, SHELL_H, 0, 0, FACE)
    try:
        shell = shell.makeFillet(0.8, [e for e in shell.Edges if abs(e.Vertexes[0].Point.z - (FACE + SHELL_H)) < 1e-6
                                       and abs(e.Vertexes[1].Point.z - (FACE + SHELL_H)) < 1e-6])
    except Exception:
        pass
    pads = [Part.makeCylinder(PAD_D / 2, 0.05, V(0, y, 0)) for y in PAD_Y]
    flex = box_c(POD_W, POD_L - 2, FLEX_T, 0, 0, PAD_PROUD - FLEX_T)
    foam = [Part.makeCylinder(3.0, PAD_PROUD - FLEX_T - 0.05, V(0, y, 0.05)) for y in PAD_Y]
    return shell, pads, flex, foam


def ring(curve, s0, s1, t, y0, y1, step=0.5):
    """A strip following `curve` from arc length s0 to s1, thickness t outward, from y0 to y1."""
    n = max(2, int(abs(s1 - s0) / step))
    inner, outer = [], []
    for k in range(n + 1):
        x, z, ang = curve.at(s0 + (s1 - s0) * k / n)
        nx, nz = -math.sin(ang), math.cos(ang)
        inner.append(V(x, y0, z))
        outer.append(V(x + t * nx, y0, z + t * nz))
    pts = inner + outer[::-1] + [inner[0]]
    face = Part.Face(Part.makePolygon(pts))
    return face.extrude(V(0, y1 - y0, 0))


log = Log('band16')
try:
    res = G.fit(WRIST, PITCH, POD_W)
    log(json.dumps({k: (round(v, 2) if isinstance(v, float) else v) for k, v in res.items()
                    if k in ('c', 'pitch', 'pod_w', 'link', 'chain', 'gap', 'gap_deg', 'cover_frac', 'rmin', 'overlap')}))
    a, b = G.section(WRIST, Y0)
    skin = G.Curve(a, b, 0.0)
    ss = [G.pod_s(i, PITCH) for i in range(1, N_PODS + 1)]
    shell0, pads0, flex0, foam0 = pod_local()
    shells, pads, flexes, foams, press, accs, ppg = [], [], [], [], [], [], []
    for i, s in enumerate(ss, start=1):
        x, z, ang = skin.at(s)
        pl = U.pod_placement(x, z, ang, Y0)

        def put(sh):
            c = sh.copy()
            c.Placement = pl.multiply(c.Placement)
            return c
        shells.append(put(shell0))
        pads += [put(p) for p in pads0]
        flexes.append(put(flex0))
        foams += [put(f) for f in foam0]
        if i in PRESS_PODS:
            press.append(put(box_c(*PRESS, 0, -5.0, 0.15)))
        if i in ACC_PODS:
            accs.append(put(box_c(*ACC, 0, 5.0, PAD_PROUD)))
        if i == PPG_POD:
            ppg.append(put(box_c(*PPG, 0, 5.0, 0.15)))
    # flex spine between the pods, following the skin at the flex height
    fcurve = G.Curve(a, b, PAD_PROUD - FLEX_T)
    spine = ring(fcurve, ss[0] - POD_W / 2, ss[-1] + POD_W / 2, FLEX_T, Y0 + SPINE_Y[0], Y0 + SPINE_Y[1])
    # strap: a closed loop over the pod tops
    scurve = G.Curve(a, b, TOP + 0.1)
    strap = ring(scurve, 0.0, scurve.P, STRAP_T, Y0 - STRAP_W / 2, Y0 + STRAP_W / 2, step=1.0)
    # ---- compact module: underside cylinder fitted through the pads of pods 4 and 3 (1.4 mm proud) ----
    def pad_point(i):
        x, z, ang = skin.at(G.pod_s(i, PITCH))
        return x - math.sin(ang) * MOD_PAD_PROUD, z + math.cos(ang) * MOD_PAD_PROUD
    (x4, z4), (x3, z3) = pad_point(4), pad_point(3)
    # circle centred on the Z axis through both points
    zc = (x3 ** 2 + z3 ** 2 - x4 ** 2 - z4 ** 2) / (2 * (z3 - z4))
    R_U = math.hypot(x4, z4 - zc)
    z_apex = zc + R_U                                    # underside apex in the wrist frame
    log(f"module seat radius {R_U:.1f} mm, apex {z_apex - b:.2f} mm above the dorsal skin")
    z_bat = Z_PCB + PCB_T + COMP_H + 0.1
    x_cell = max(abs(x) for x in BAT_X) + BAT[0] / 2         # outer edge of the cells
    drop = (CROWN_R - LID) - math.sqrt((CROWN_R - LID) ** 2 - x_cell ** 2)   # inner crown falls this much there
    z_top = z_bat + BAT[2] + BAT_SWELL + BAT_CLR + LID + drop   # module top above the underside apex
    H = z_top - (-R_U + math.sqrt(R_U ** 2 - (MOD_W / 2) ** 2)) + 1

    def ycyl(r, zc_):
        return Part.makeCylinder(r, MOD_L + 20, V(0, -MOD_L / 2 - 10, zc_), V(0, 1, 0))

    def body(w, l, r_under, r_crown, top):
        bx = box_c(w, l, H + 2, 0, 0, top - H - 1)
        bx = bx.common(ycyl(r_crown, top - r_crown))
        return bx.cut(ycyl(r_under, -R_U))
    outer = body(MOD_W, MOD_L, R_U, CROWN_R, z_top)
    try:
        vert = [e for e in outer.Edges if abs(e.BoundBox.XLength) < 1e-6 and abs(e.BoundBox.YLength) < 1e-6]
        outer = outer.makeFillet(CORNER_R, vert)
    except Exception as ex:
        log("corner fillet skipped:", ex)
    cavity = body(MOD_W - 2 * WALL, MOD_L - 2 * WALL, R_U + FLOOR, CROWN_R - LID, z_top - LID)
    housing = outer.cut(cavity)
    pcb = box_c(MOD_W - 2 * WALL - 0.6, MOD_L - 2 * WALL - 0.6, PCB_T, 0, 0, Z_PCB)
    zp = Z_PCB + PCB_T
    parts = [box_c(12, 12, 1.2, -8.3, -7.5, zp), box_c(12, 12, 1.2, 8.3, -7.5, zp),   # 2 x ADS1298 TQFP-64
             box_c(6, 6, 0.85, -9.0, 7.5, zp),                                         # nRF54LM20B QFN52
             box_c(6, 8, 1.0, 1.0, 8.0, zp),                                            # SD NAND
             box_c(2.5, 3.0, 0.83, 9.5, 5.0, zp),                                       # IMU
             box_c(3.2, 2.5, 1.0, 9.5, 10.0, zp),                                       # 2.048 MHz clock
             box_c(22.5, 3.9, 1.0, 0.0, -13.8, zp)]                                     # 61-contact flex connector
    bat = Part.makeCompound([box_c(BAT[0], BAT[1], BAT[2], x, BAT_Y, z_bat) for x in BAT_X])
    board_l = MOD_L - 2 * WALL - 0.6
    ant = box_c(ANT_ZONE[0], ANT_ZONE[1], 0.3, 8.0, board_l / 2 - ANT_ZONE[1] / 2, Z_PCB + PCB_T)   # antenna zone marker
    # underside parts in the wedge: wherever the floor has dropped far enough below the board
    zf = lambda x: -R_U + math.sqrt(R_U ** 2 - x * x) + FLOOR       # floor top at x (module frame)
    x_in = next(x / 10 for x in range(0, 170) if zf(x / 10) + BOTTOM_PART_H + 0.2 <= Z_PCB)
    w_edge = (MOD_W - 2 * WALL - 0.6) / 2 - 0.5
    bottom = [box_c(w_edge - x_in, MOD_L - 2 * WALL - 1.6, BOTTOM_PART_H, sx * (x_in + w_edge) / 2, 0.0, Z_PCB - BOTTOM_PART_H)
              for sx in (-1, 1)]
    log(f"underside parts fit where |x| >= {x_in:.1f} mm: two strips {w_edge - x_in:.1f} mm wide")
    lid_top = z_top

    def mput(sh):
        c = sh.copy()
        c.translate(V(0, Y0, z_apex))
        return c
    qv = []
    for sx in (-1, 1):
        x = sx * QVAR_X
        qv.append(mput(box_c(*QVAR, x, 0, lid_top - x * x / (2 * CROWN_R) - 0.08)))
    # pods under the module lose their shells (the module carries their pads)
    shells = [sh for i, sh in enumerate(shells, start=1) if i not in MOD_PODS]
    # strap: outside the module only (it enters the module's end faces, as in rev C)
    s_end = next(s_ for s_ in [k * 0.25 for k in range(400)] if scurve.at(s_)[0] >= MOD_W / 2)
    strap = ring(scurve, s_end, scurve.P - s_end, STRAP_T, Y0 - STRAP_W / 2, Y0 + STRAP_W / 2, step=1.0)
    I = dict(pcb=pcb, parts=Part.makeCompound(parts + bottom), bat=bat, ant=ant)
    wrist, hand = W.build(WRIST)
    items = [('wrist', wrist, R.C_SKIN),
             ('module', mput(housing), R.C_HOUSING),
             ('main_board', mput(I['pcb']), R.C_PCB), ('board_parts', mput(I['parts']), (0.15, 0.15, 0.15)),
             ('lipo', mput(I['bat']), R.C_LIPO), ('antenna_zone', mput(I['ant']), C_ANT),
             ('pod_shells', Part.makeCompound(shells), R.C_POD),
             ('flex', Part.makeCompound(flexes + [spine]), R.C_FLEX),
             ('pads', Part.makeCompound(pads), R.C_GOLD),
             ('foam', Part.makeCompound(foams), R.C_FOAM),
             ('strap', strap, R.C_STRAP),
             ('pressure_sensors', Part.makeCompound(press), C_PRESS),
             ('pod_accelerometers', Part.makeCompound(accs), C_ACC),
             ('ppg_module', Part.makeCompound(ppg), C_PPG),
             ('qvar_pads', Part.makeCompound(qv), C_QVAR)]
    for name, sh, _ in items:
        log(f"{name}: valid={sh.isValid()}")
    byname = {n: sh for n, sh, _ in items}
    inter = {}
    for p1, p2 in (('module', 'main_board'), ('module', 'lipo'), ('module', 'board_parts'), ('lipo', 'board_parts'),
                   ('module', 'pod_shells'), ('module', 'wrist'), ('pod_shells', 'wrist'), ('module', 'strap'),
                   ('strap', 'pod_shells')):
        inter[f"{p1}_vs_{p2}"] = round(byname[p1].common(byname[p2]).Volume, 3)
    log("interference mm3:", json.dumps(inter))
    dorsal_height = z_apex + lid_top - b
    log(f"module apex above the dorsal skin: {dorsal_height:.1f} mm (rev C: about 10.5 mm)")
    out = dict(fit=res, dorsal_height_mm=round(dorsal_height, 1))
    json.dump({k: v for k, v in out['fit'].items() if not isinstance(v, list)} | {'dorsal_height_mm': out['dorsal_height_mm']},
              open(os.path.join(HERE, 'band16_fit.json'), 'w'), indent=1, default=float)
    U.save('devkit16_fit', items, log, folder=HERE)
    U.save('devkit16', items[1:], log, folder=HERE)
    # cut-away at the band centre line (proximal half kept) to show the stack inside the module
    half = Part.makeBox(400, 200, 400, V(-200, Y0, -200))   # proximal half: the front view looks at the cut
    sec = [(n, sh.common(half), c) for n, sh, c in items[1:]]
    U.save('devkit16_section', [(n, sh, c) for n, sh, c in sec if sh.Volume > 1e-6], log, folder=HERE)
    log(f"module {MOD_W} x {MOD_L} mm, board {MOD_W - 2 * WALL - 0.6:.1f} x {MOD_L - 2 * WALL - 0.6:.1f} mm")
    log("done")
except Exception as e:
    import traceback
    log("ERROR", e, traceback.format_exc())
finally:
    log.f.close()
    if U.GUI:
        os._exit(0)
