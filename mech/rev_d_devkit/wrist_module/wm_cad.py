"""wm_cad.py - FreeCAD helpers shared by the wrist module's shell scripts and assembly.py."""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))     # mech/, for cadutil
import FreeCAD
import Part
import cadutil as U
import wm_params as P

V = FreeCAD.Vector
C_TRAY = (0.27, 0.27, 0.29)       # printed nylon, black
C_LID = (0.52, 0.53, 0.55)        # printed nylon, grey
C_CAP = (0.15, 0.15, 0.16)
C_PIPE = (0.92, 0.92, 0.85)       # clear light pipe
C_PIN = (0.93, 0.93, 0.90)        # nylon pin


class Log:
    def __init__(self, name):
        os.makedirs(os.path.join(HERE, 'logs'), exist_ok=True)
        self.f = open(os.path.join(HERE, 'logs', name + '.log'), 'w')

    def __call__(self, *a):
        msg = ' '.join(str(x) for x in a)
        self.f.write(msg + '\n')
        self.f.flush()
        if not U.GUI:
            print(msg)


def box(x0, x1, y0, y1, z0, z1):
    x0, x1 = min(x0, x1), max(x0, x1)
    y0, y1 = min(y0, y1), max(y0, y1)
    z0, z1 = min(z0, z1), max(z0, z1)
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


def cyl_y(r, y0, y1, x=0.0, z=0.0):
    return Part.makeCylinder(r, y1 - y0, V(x, y0, z), V(0, 1, 0))


def cyl_z(r, z0, z1, x, y):
    return Part.makeCylinder(r, z1 - z0, V(x, y, z0), V(0, 0, 1))


def extrude_xz(pts, y0, y1):
    """Solid from a closed outline [(x, z), ...] in the XZ plane, extruded from y0 to y1."""
    wire = Part.makePolygon([V(x, y0, z) for x, z in pts] + [V(pts[0][0], y0, pts[0][1])])
    return Part.Face(wire).extrude(V(0, y1 - y0, 0))


def fuse(shapes):
    out = shapes[0]
    for s in shapes[1:]:
        out = out.fuse(s)
    return out.removeSplitter()


def check(shape, name, log):
    ok = shape.isValid()
    log(f"  {name}: valid={ok} solids={len(shape.Solids)} volume={shape.Volume / 1000:.3f} cm3")
    if not ok or len(shape.Solids) != 1:
        raise RuntimeError(f"{name}: not one valid solid")
    return shape


def side_tray(sign, under, u_in1, u_out, w_lid_in, log, name, with_lug=True):
    """Tray of a side shell in its own frame, with the hinge barrel, the cable hollow and the strap lug.
    sign is -1 for the EMG shell (it extends toward -X) and +1 for the battery shell. The hinge axis is the Y axis."""
    def m(pts):
        return [(sign * u, w) for u, w in pts]

    def under_at(u):
        return P.lerp_profile(under, u)

    yo, yi = P.Y_HALF_OUT, P.Y_HALF_IN
    knots = [u for u, _ in under if P.U_TRAY0 < u < u_out]
    low = [(u, under_at(u)) for u in [P.U_TRAY0] + knots + [u_out]]
    outer = extrude_xz(m(low + [(u_out, w_lid_in), (P.U_TRAY0, w_lid_in)]), -yo, yo)
    knots = [u for u, _ in under if P.U_IN0 < u < u_in1]
    top = [(u, under_at(u) + P.FLOOR) for u in [P.U_IN0] + knots + [u_in1]]
    cavity = extrude_xz(m(top + [(u_in1, w_lid_in + 1), (P.U_IN0, w_lid_in + 1)]), -yi, yi)
    web = box(sign * P.U_WEB0, sign * (P.U_TRAY0 + 0.1), -P.Y_BARREL, P.Y_BARREL, P.W_LOW, w_lid_in)
    barrel = cyl_y(P.BARREL_R, -P.Y_BARREL, P.Y_BARREL)
    w_lug = under[-1][1]
    lug = box(sign * (u_out - 0.1), sign * (u_out + P.LUG_SLOT + P.LUG_BAR), -P.LUG_Y_OUT, P.LUG_Y_OUT, w_lug, w_lug + P.LUG_T)
    body = fuse([outer, web, barrel] + ([lug] if with_lug else [])).cut(cavity)
    # openings: the hollow in the barrel, the slot toward the centre shell, the slot into the tray, the pin bores, the strap opening
    y0, y1 = P.CABLE_YC - P.CHANNEL_HALF_W, P.CABLE_YC + P.CHANNEL_HALF_W
    a0, a1 = P.SLOT_ANGLES
    wedge = [(0.0, 0.0)] + [(3.8 * math.cos(math.radians(a0 + (a1 - a0) * k / 12)), 3.8 * math.sin(math.radians(a0 + (a1 - a0) * k / 12)))
                            for k in range(13)]
    cuts = [cyl_y(P.BARREL_BORE_R, y0, y1),
            extrude_xz(m(wedge), y0, y1),
            box(0.0, sign * (P.U_IN0 + 0.1), y0, y1, -P.CHANNEL_HALF_H, P.CHANNEL_HALF_H),
            cyl_y(P.PIN_BORE_D / 2, 10.0, P.Y_BARREL + 0.1), cyl_y(P.PIN_BORE_D / 2, -P.Y_BARREL - 0.1, -10.0)]
    if with_lug:
        cuts.append(box(sign * u_out, sign * (u_out + P.LUG_SLOT), -P.LUG_Y_SLOT, P.LUG_Y_SLOT, w_lug - 1, w_lug + P.LUG_T + 1))
    for c in cuts:
        body = body.cut(c)
    return check(body.removeSplitter(), name, log)


def side_lid(sign, u_out, w_lid_in, log, name):
    lid = fuse([box(sign * P.U_TRAY0, sign * u_out, -P.Y_HALF_OUT, P.Y_HALF_OUT, w_lid_in, w_lid_in + P.LID),
                box(sign * P.U_WEB0, sign * (P.U_TRAY0 + 0.1), -P.Y_BARREL, P.Y_BARREL, w_lid_in, w_lid_in + P.LID)])
    lid = lid.cut(cyl_y(P.BARREL_R, -P.Y_BARREL - 1, P.Y_BARREL + 1))      # the barrel belongs to the tray
    return check(lid.removeSplitter(), name, log)


def place_side(shape, sign, fold_deg):
    """Copy of a side-frame shape placed in the world: folded fold_deg below horizontal about its hinge axis."""
    s = shape.copy()
    s.rotate(V(0, 0, 0), V(0, 1, 0), sign * fold_deg)
    s.translate(V(sign * P.X_HINGE, 0, P.Z_HINGE))
    return s


def stud(x, z, y_face=-P.Y_HALF_OUT):
    """Headless stud on a distal end face for the fit plate that locks the hinges: shank, neck for the keeper, cap."""
    y1 = y_face - P.STUD_L
    y2 = y1 - P.STUD_NECK_L
    return fuse([cyl_y(P.STUD_D / 2, y1, y_face + 0.1, x, z), cyl_y(P.STUD_NECK_D / 2, y2 - 0.01, y1 + 0.01, x, z),
                 cyl_y(P.STUD_D / 2, y2 - P.STUD_CAP_L, y2, x, z)])


def socket(x, y, z0, depth, d):
    """Blind hole from below for a spacer's locating peg."""
    return cyl_z(d / 2, z0 - 0.1, z0 + depth, x, y)
