"""spacers.py - printed spacers between the wrist module's shells and the electrode flex, for sizes M, L and XL.

Four spacers per wrist size, in a soft printed plastic (TPU): a wedge under the outer end of the EMG
shell, whose nose the flex bends round; a wedge under the outer end of the battery shell; and one
under each hinge, fixed to the centre shell. Each spacer's face is 0.75 mm above the skin of its
wrist size, and two lips 0.25 mm high along its ends form the seat that locates the backing and
the flex. Two pegs per spacer go into sockets in the shells. The outlines come from wm_band.py.
The wedges are drawn in the frame of their side shell (hinge axis on Y), the hinge spacers in the
world frame of the centre shell. Concept fit model, not to be ordered.

Run from the repo root:
  flatpak run --env=QT_QPA_PLATFORM=offscreen --filesystem=$PWD org.freecad.FreeCAD mech/rev_d_devkit/wrist_module/spacers.py
Writes spacers_M, spacers_L and spacers_XL (.FCStd and .step) and logs/spacers.log beside this file.
"""
import os
import sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import wm_params as P
import wm_cad as C
import wm_band as B

# ---------------- parameters ----------------
C_SPACER = (0.25, 0.60, 0.56)      # soft printed plastic


def build(size, shells, log, band=None):
    """The four spacers of one wrist size: [(name, owner, shape in the owner's frame, colour)].
    shells maps 'centre', 'emg' and 'battery' to that shell's tray in its own frame."""
    b = band or B.band(size)
    out = []
    for name, sign in (("emg", -1), ("battery", 1)):
        sp = b["spacers"][name]

        def m(poly):
            return [(sign * u, w) for u, w in poly]
        parts = [C.extrude_xz(m(sp["profile"]), B.SPACER_Y[0], B.SPACER_Y[1]),
                 C.extrude_xz(m(sp["lip"]), B.SPACER_Y[0], B.SEAT_Y[0]), C.extrude_xz(m(sp["lip"]), B.SEAT_Y[1], B.SPACER_Y[1])]
        w0 = (P.E_UNDER if name == "emg" else P.B_UNDER)[-1][1]
        peg_u = B.E_PEG_U if name == "emg" else B.B_PEG_U
        if name == "battery":
            for sy in (-1, 1):                               # ears that reach under the lug's cheeks
                parts.append(C.box(sign * (sp["outer_end_u_mm"] - 1.0), sign * B.EAR_U[1], sy * B.EAR_Y[0], sy * B.EAR_Y[1], w0 - B.EAR_T, w0))
        body = C.fuse(parts).cut(shells[name])
        pegs = [C.cyl_z(B.PEG_D / 2, w0 - 0.4, w0 + B.PEG_L, sign * peg_u, sy * B.PEG_Y_SIDE) for sy in (-1, 1)]
        out.append((f"spacer_{name}_{size}", name, C.check(C.fuse([body] + pegs), f"spacer_{name}_{size}", log), C_SPACER))
    for name, sgn in (("centre_emg", -1), ("centre_battery", 1)):
        sp = b["spacers"][name]
        parts = [C.extrude_xz(sp["profile"], B.CENTRE_SPACER_Y[0], B.CENTRE_SPACER_Y[1]),
                 C.extrude_xz(sp["lip"], B.CENTRE_SPACER_Y[0], B.CENTRE_SEAT_Y[0]),
                 C.extrude_xz(sp["lip"], B.CENTRE_SEAT_Y[1], B.CENTRE_SPACER_Y[1]),
                 C.extrude_xz(sp["arm"], B.CENTRE_SPACER_Y[1] - 0.1, B.ARM_Y1)]
        body = C.fuse(parts).cut(shells["centre"])
        # keep clear of the side shell, which turns on this hinge: its barrel, and its tray at the fitted fold and a little past it
        kind = "emg" if sgn < 0 else "battery"
        body = body.cut(C.cyl_y(P.BARREL_R + B.MOVING_CLEAR, -30, 30, sgn * P.X_HINGE, P.Z_HINGE))
        for more in (0.0, 0.7):
            for du, dw in ((0.0, 0.0), (0.0, -B.MOVING_CLEAR), (B.MOVING_CLEAR, -B.MOVING_CLEAR), (-B.MOVING_CLEAR, -B.MOVING_CLEAR)):
                tray = shells[kind].copy()                   # the tray moved toward the spacer by the clearance
                tray.translate(C.V(sgn * du, 0, dw))
                body = body.cut(C.place_side(tray, sgn, b["fold"][kind] + more))
        body = max(body.Solids, key=lambda x: x.Volume)
        z_ear = P.Z_HINGE - P.BARREL_R
        pegs = [C.cyl_z(B.PEG_D / 2, z_ear - 0.8, z_ear + B.PEG_L - 0.3, sgn * B.PEG_X_CENTRE, sy * B.PEG_Y_CENTRE) for sy in (-1, 1)]
        out.append((f"spacer_{name}_{size}", "centre", C.check(C.fuse([body] + pegs), f"spacer_{name}_{size}", log), C_SPACER))
    return out


if not getattr(sys, 'wm_lib', False):
    sys.wm_lib = True
    import shell_centre
    import shell_emg
    import shell_battery
    log = C.Log('spacers')
    try:
        shells = {"centre": shell_centre.build(log)[0][1], "emg": shell_emg.build(log)[0][1], "battery": shell_battery.build(log)[0][1]}
        for size in B.SIZES:
            items = [(n, sh, col) for n, _, sh, col in build(size, shells, log)]
            for n, sh, _ in items:
                bb = sh.BoundBox
                log(f"    {n}: {bb.XLength:.1f} x {bb.YLength:.1f} x {bb.ZLength:.1f} mm, {sh.Volume:.0f} mm3")
            C.U.save(f'spacers_{size}', items, log, folder=HERE)
        log('done')
    except Exception as e:
        import traceback
        log('ERROR', e, traceback.format_exc())
    finally:
        log.f.close()
        if C.U.GUI:
            os._exit(0)
