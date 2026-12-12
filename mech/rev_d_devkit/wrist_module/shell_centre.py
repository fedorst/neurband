"""shell_centre.py - centre shell of the rev D devkit wrist module (concept fit model, not a final case).

Tray, lid, button cap and light pipe around the centre board (boards/neurband_d_devkit). The tray
carries the hollow half of both hinges: a socket for each side shell's barrel and two ears per side
that hold the plastic pins. Each ear has a socket underneath for a hinge spacer's peg, and the distal
end wall carries two studs for the fit plate that locks the hinges. World frame: X across the wrist, +Y toward the elbow, Z up, the top of
the wrist at z = 0. Shared sizes are in wm_params.py.

Run from the repo root:
  flatpak run --env=QT_QPA_PLATFORM=offscreen --filesystem=$PWD org.freecad.FreeCAD mech/rev_d_devkit/wrist_module/shell_centre.py
Writes shell_centre.FCStd, shell_centre.step and logs/shell_centre.log beside this file.
"""
import os
import sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import wm_params as P
import wm_cad as C
import wm_band as B

# ---------------- parameters (mm) ----------------
BOARD_TOP = 1.16           # top of the board's solder mask above its underside in the exported STEP (1.2 mm stack)
SW1_XY = (-6.6, -12.6)     # button SW1, KiCad (93.4, 112.6)
SW1_H = 1.5
BUTTON_HOLE_D = 4.2
BUTTON_CAP_D = 3.8
BUTTON_FLANGE_D = 5.2
LD1_XY = (4.5, -3.6)       # status LED LD1, KiCad (104.5, 103.6)
LD1_H = 0.55
LED_HOLE_D = 1.6
LIGHT_PIPE_D = 1.5
CLIP_PADS = [(-13.2, 12.3), (-10.66, 12.3), (-8.12, 12.3), (-5.58, 12.3)]   # TP1 to TP4, KiCad y = 87.7
CLIP_HOLE_D = 2.2          # 1.5 mm pads, spring pins of the charge clip
POST = 2.3                 # corner posts the board rests on


def build(log):
    yo, yi = P.Y_HALF_OUT, P.Y_HALF_IN
    under = [(-x, z) for x, z in reversed(P.C_UNDER[1:])] + P.C_UNDER[1:]
    outer = C.extrude_xz(under + [(P.C_X_OUT, P.Z_C_LID_IN), (-P.C_X_OUT, P.Z_C_LID_IN)], -yo, yo)
    xs = [-P.C_X_IN, -12.0, -6.0, 6.0, 12.0, P.C_X_IN]
    cavity = C.extrude_xz([(x, P.centre_under(x) + P.FLOOR) for x in xs] + [(P.C_X_IN, P.Z_C_LID_IN + 1), (-P.C_X_IN, P.Z_C_LID_IN + 1)], -yi, yi)
    parts, cuts = [outer], []
    y0, y1 = P.CABLE_YC - P.CHANNEL_HALF_W, P.CABLE_YC + P.CHANNEL_HALF_W
    for s in (-1, 1):
        xh = s * P.X_HINGE
        block = C.box(s * (P.C_X_OUT - 0.1), s * P.SOCKET_BLOCK_X, -yo, yo, P.SOCKET_BLOCK_Z0, P.Z_C_LID_IN)
        parts.append(block.cut(C.cyl_y(P.SOCKET_R, -P.Y_EAR0 + 0.05, P.Y_EAR0 - 0.05, xh, P.Z_HINGE)))
        for ya, yb in ((P.Y_EAR0, yo), (-yo, -P.Y_EAR0)):                      # ears that hold the pins
            parts.append(C.cyl_y(P.BARREL_R, ya, yb, xh, P.Z_HINGE))
            parts.append(C.box(s * (P.C_X_OUT - 0.1), xh, ya, yb, P.Z_HINGE - P.BARREL_R, P.Z_HINGE + P.BARREL_R))
            cuts.append(C.cyl_y(P.PIN_BORE_D / 2, ya - 0.1, yb + 0.1, xh, P.Z_HINGE))
        # slot for the flat cable (-X side) and for the cell's wires (+X side)
        cuts.append(C.box(s * (P.C_X_IN - 0.1), s * (P.C_X_OUT + 1.0), y0, y1, P.Z_HINGE - P.CHANNEL_HALF_H, P.Z_HINGE + P.CHANNEL_HALF_H))
        for sy in (-1, 1):                                                      # corner posts under the board
            parts.append(C.box(s * (P.CB_HALF_W - POST + P.EDGE_GAP), s * (P.C_X_IN + 0.1),
                               sy * (P.Y_HALF_BOARD - POST + P.EDGE_GAP), sy * (yi + 0.1), 0.2, P.Z_BOARD))
    tray = C.fuse([outer.cut(cavity)] + parts[1:])
    tray = C.fuse([tray] + [C.stud(sx * P.C_STUD[0], P.C_STUD[1]) for sx in (-1, 1)])   # studs for the fit plate that locks the hinges
    for sx in (-1, 1):                                                         # sockets for the hinge spacers' pegs, in the ears
        for sy in (-1, 1):
            cuts.append(C.socket(sx * B.PEG_X_CENTRE, sy * B.PEG_Y_CENTRE, P.Z_HINGE - P.BARREL_R, B.CENTRE_SOCKET_DEPTH, B.SOCKET_D))
    for c in cuts + [C.cyl_z(CLIP_HOLE_D / 2, -3.0, P.Z_BOARD, x, y) for x, y in CLIP_PADS]:
        tray = tray.cut(c)
    tray = C.check(tray.removeSplitter(), 'centre_tray', log)

    lid = C.box(-P.SOCKET_BLOCK_X, P.SOCKET_BLOCK_X, -yo, yo, P.Z_C_LID_IN, P.Z_C_TOP)
    lid = lid.cut(C.cyl_z(BUTTON_HOLE_D / 2, 0, 10, *SW1_XY)).cut(C.cyl_z(LED_HOLE_D / 2, 0, 10, *LD1_XY))
    lid = C.check(lid, 'centre_lid', log)

    sw_top = P.Z_BOARD + BOARD_TOP + SW1_H
    cap = C.fuse([C.cyl_z(BUTTON_CAP_D / 2, sw_top + 0.05, P.Z_C_TOP, *SW1_XY),
                  C.cyl_z(BUTTON_FLANGE_D / 2, sw_top + 0.05, sw_top + 0.55, *SW1_XY)])
    cap = C.check(cap, 'button_cap', log)
    led_top = P.Z_BOARD + BOARD_TOP + LD1_H
    pipe = C.fuse([C.cyl_z(LIGHT_PIPE_D / 2, led_top + 0.25, P.Z_C_TOP, *LD1_XY),
                   C.cyl_z(LIGHT_PIPE_D / 2 + 0.6, P.Z_C_LID_IN - 0.6, P.Z_C_LID_IN - 0.05, *LD1_XY)])
    pipe = C.check(pipe, 'light_pipe', log)
    return [('centre_tray', tray, C.C_TRAY), ('centre_lid', lid, C.C_LID),
            ('button_cap', cap, C.C_CAP), ('light_pipe', pipe, C.C_PIPE)]


if not getattr(sys, 'wm_lib', False):
    log = C.Log('shell_centre')
    try:
        items = build(log)
        C.U.save('shell_centre', items, log, folder=HERE)
        log('done')
    except Exception as e:
        import traceback
        log('ERROR', e, traceback.format_exc())
    finally:
        log.f.close()
        if C.U.GUI:
            os._exit(0)
