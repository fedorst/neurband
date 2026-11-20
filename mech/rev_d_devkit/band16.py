"""band16.py - rev D devkit, 16-pod layout CONCEPT on the 160 mm wrist (size M).

Electrode geometry from rev A/B (docs/mech/mechanical.md sec. 2): 16 rigid pods 7.0 mm wide at a
9.5 mm pitch (size M, about 148-169 mm wrists), one channel each, with three 6.5 mm pads at
y = -10 / 0 / +10 (P, bias, N). The rigid width is what keeps the flex links at a bend radius of
3 mm or more. The chain is centred so the tail leaves between pods 4 and 5 at the dorsal centre and
the gap falls on the ulnar side.

The module is rev C's (31.9 x 34.3 x 9.9 mm), resting on the pod tops over the dorsal pods. It is
NOT grown yet for the second ADS1298 and the microSD socket, which waits for the board layout.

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
LID_CROWN_R = 65.0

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
    # module: rev C's, its underside apex resting on the strap over the dorsal pods
    zt = b + TOP + 0.1 + STRAP_T
    base, lid = M.build_base(), M.build_lid()
    lid_top = lid.BoundBox.ZMax
    I = M.internals()

    def mput(sh):
        c = sh.copy()
        c.translate(V(0, Y0, zt))
        return c
    qv = []
    for sx in (-1, 1):
        x = sx * QVAR_X
        qv.append(mput(box_c(*QVAR, x, 0, lid_top - x * x / (2 * LID_CROWN_R) - 0.08)))
    wrist, hand = W.build(WRIST)
    items = [('wrist', wrist, R.C_SKIN),
             ('module_base', mput(base), R.C_HOUSING), ('module_lid', mput(lid), R.C_HOUSING),
             ('main_board', mput(I['pcb']), R.C_PCB), ('lipo', mput(I['bat']), R.C_LIPO),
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
    dorsal_height = zt + lid_top - b
    log(f"module apex above the dorsal skin: {dorsal_height:.1f} mm (rev C: about 10.5 mm)")
    out = dict(fit=res, dorsal_height_mm=round(dorsal_height, 1))
    json.dump({k: v for k, v in out['fit'].items() if not isinstance(v, list)} | {'dorsal_height_mm': out['dorsal_height_mm']},
              open(os.path.join(HERE, 'band16_fit.json'), 'w'), indent=1, default=float)
    U.save('devkit16_fit', items, log, folder=HERE)
    U.save('devkit16', items[1:], log, folder=HERE)
    log("done")
except Exception as e:
    import traceback
    log("ERROR", e, traceback.format_exc())
finally:
    log.f.close()
    if U.GUI:
        os._exit(0)
