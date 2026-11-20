"""devkit_concept.py - rev D sensor devkit, CONCEPT: where the new sensors sit on the rev C band.

This is not a buildable design. It reuses the rev C band (8 pods, 160 mm wrist) unchanged and
adds the new sensors as package-sized bodies at their planned places, so the layout can be
judged in 3D. Not modelled yet: the 16-channel electrode layout, the second ADS1298, the
microSD socket and the larger module they need, the pods' silicone skin face and printed
springs. Parts and numbers are in docs/rev_d/devkit_bom.md.

Sensors shown (pod-local frame: Y along the arm, Z away from the skin, pads at y = -10/0/+10):
  - pressure sensor (ILPS28QSW, 2.8 x 2.8 x 1.95 mm) in 4 of the 6 free pods, between the P and
    bias pads (y = -5), its port facing the skin through the pod face;
  - accelerometer (LIS2DW12, 2 x 2 x 0.7 mm) in the first and last free pod, on the flex
    between the bias and N pads (y = +5);
  - optical sensor module (MAXM86161, 2.9 x 4.3 x 1.4 mm) under the module between pods 3 and 4,
    behind a 5 mm clear window in the floor;
  - two Qvar touch pads (4 x 14 mm) on the module lid, for tap and swipe with the other hand.

Run: QT_QPA_PLATFORM=offscreen flatpak run org.freecad.FreeCAD mech/rev_d_devkit/devkit_concept.py
Writes devkit_concept.step (band only) and devkit_concept_fit.step (on the 160 mm wrist).
"""
import os, sys, math
HERE = os.path.dirname(os.path.abspath(__file__))
REV_C = os.path.join(os.path.dirname(HERE), 'rev_c')
sys.path.insert(0, REV_C)
sys.neurband_lib = True
sys.neurband_fit_lib = True
import FreeCAD, Part
import rc as R
import fit as F
import module as M
import cadutil as U

V = FreeCAD.Vector

# ---------------- parameters ----------------
WRIST = 160.0
PRESS = (2.8, 2.8, 1.95)          # ILPS28QSW body (x, y, z)
PRESS_Y = -5.0                    # between the P and bias pads
PRESS_PODS = (0, 2, 3, 5)         # indices among the 6 free pods
ACC = (2.0, 2.0, 0.7)             # LIS2DW12
ACC_Y = 5.0                       # between the bias and N pads
ACC_PODS = (0, 5)                 # first and last free pod
PPG = (2.9, 4.3, 1.4)             # MAXM86161 module
PPG_WINDOW_D = 5.0
QVAR = (4.0, 14.0, 0.1)           # one Qvar pad
QVAR_X = 5.0                      # pad centres at x = +/-5 on the lid crown
LID_CROWN_R = 65.0

C_PRESS = (0.16, 0.47, 0.84)
C_ACC = (0.91, 0.48, 0.64)
C_PPG = (0.11, 0.69, 0.48)
C_WINDOW = (0.80, 0.92, 0.95)
C_QVAR = (0.93, 0.63, 0.00)


class Log:
    def __init__(self, name):
        os.makedirs(os.path.join(HERE, 'logs'), exist_ok=True)
        self.f = open(os.path.join(HERE, 'logs', name + '.log'), 'w')

    def __call__(self, *a):
        self.f.write(' '.join(str(x) for x in a) + '\n')
        self.f.flush()


def box_centred(sx, sy, sz, cx, cy, z0):
    return Part.makeBox(sx, sy, sz, V(cx - sx / 2, cy - sy / 2, z0))


log = Log('devkit_concept')
try:
    res, items, L = F.build_band(WRIST, log, with_wrist=True, cad=False)
    lift = R.STACK_LOADED - R.FLEX_T
    # pod-local bodies: the pressure port sits at the skin-side face of the flex, the body runs up into the pod
    press0 = box_centred(*PRESS, 0.0, PRESS_Y, -lift - R.FLEX_T)
    acc0 = box_centred(*ACC, 0.0, ACC_Y, 0.0)
    placed = F.place_pod_shapes(L, press0, acc0, [], [])
    press = [s for k, s in enumerate(placed['shells']) if k in PRESS_PODS]
    acc = [s for k, s in enumerate(placed['flex']) if k in ACC_PODS]
    log(f"free pods: {len(placed['shells'])}; pressure sensors {len(press)}, accelerometers {len(acc)}")

    # module-frame bodies, placed like the rev C module
    y = R.BAND_Y

    def mplace(s):
        s = s.copy()
        s.translate(V(0, y, L['z0']))
        s.rotate(V(0, y, L['z0']), V(1, 0, 0), math.degrees(L['mod_tilt']))
        return s

    window = Part.makeCylinder(PPG_WINDOW_D / 2, 0.3, V(0, 0, 0.0))
    ppg = box_centred(*PPG, 0.0, 0.0, 0.3)
    lid_top = M.build_lid().BoundBox.ZMax
    qvar = []
    for sx in (-1, 1):
        x = sx * QVAR_X
        sag = x * x / (2 * LID_CROWN_R)          # the crown falls away from the centre line
        qvar.append(box_centred(*QVAR, x, 0.0, lid_top - sag - 0.08))
    log(f"lid top z {lid_top:.2f} (module frame)")

    extra = [('pressure_sensors', Part.makeCompound(press), C_PRESS),
             ('pod_accelerometers', Part.makeCompound(acc), C_ACC),
             ('ppg_window', mplace(window), C_WINDOW),
             ('ppg_module', mplace(ppg), C_PPG),
             ('qvar_pads', Part.makeCompound([mplace(q) for q in qvar]), C_QVAR)]
    for name, sh, _ in extra:
        log(f"{name}: valid={sh.isValid()} volume={sh.Volume:.2f} mm3")
        assert sh.isValid(), name
    U.save('devkit_concept_fit', items + extra, log, folder=HERE)
    U.save('devkit_concept', items[1:] + extra, log, folder=HERE)
    log("done")
except Exception as e:
    import traceback
    log("ERROR", e, traceback.format_exc())
finally:
    log.f.close()
    if U.GUI:
        os._exit(0)
