"""shell_battery.py - battery shell of the rev D devkit wrist module (concept fit model, not a final case).

Tray and lid around the 80 mAh cell (DNK 251522). The tray carries the hinge barrel that turns in
the centre shell's socket, the hollow through the barrel for the cell's three wires, a bay beside
the cell where the wires run, and a strap lug at the outer end. The lug's cheeks hold two sockets
for the wedge spacer's pegs, and the distal end face carries a stud for the fit plate that locks the hinges. The cell sits at the distal end of
the tray, away from the radio module's antenna.
Frame: the hinge axis is the Y axis, the shell extends toward +X when flat, Z points away from the
skin, +Y is toward the elbow. assembly.py folds it about the Y axis. Shared sizes are in wm_params.py.

Run from the repo root:
  flatpak run --env=QT_QPA_PLATFORM=offscreen --filesystem=$PWD org.freecad.FreeCAD mech/rev_d_devkit/wrist_module/shell_battery.py
Writes shell_battery.FCStd, shell_battery.step and logs/shell_battery.log beside this file.
"""
import os
import sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import wm_params as P
import wm_cad as C
import wm_band as B

# ---------------- parameters (mm) ----------------
SIGN = 1                   # the battery shell hangs from the centre shell's +X side
C_CELL = (0.78, 0.79, 0.82)


def cell(log):
    """The cell's envelope in the shell's frame: 15 x 25 x 2.5 mm, lying on the floor at the distal end."""
    c = C.box(P.B_U_CELL0, P.B_U_CELL0 + P.CELL[0], P.B_CELL_Y0, P.B_CELL_Y0 + P.CELL[1], P.B_W_FLOOR, P.B_W_FLOOR + P.CELL[2])
    return C.check(c, 'cell', log)


def build(log):
    tray = C.side_tray(SIGN, P.B_UNDER, P.B_U_IN1, P.B_U_OUT, P.B_W_LID_IN, log, 'battery_tray_body')
    tray = C.fuse([tray, C.stud(SIGN * P.B_STUD[0], P.B_STUD[1])])            # stud for the fit plate that locks the hinges
    for sy in (-1, 1):                                                        # sockets for the wedge spacer's pegs, in the lug's cheeks
        tray = tray.cut(C.socket(SIGN * B.B_PEG_U, sy * B.PEG_Y_SIDE, P.B_UNDER[-1][1], B.SOCKET_DEPTH, B.SOCKET_D))
    tray = C.check(tray.removeSplitter(), 'battery_tray', log)
    lid = C.side_lid(SIGN, P.B_U_OUT, P.B_W_LID_IN, log, 'battery_lid')
    return [('battery_tray', tray, C.C_TRAY), ('battery_lid', lid, C.C_LID)]


if not getattr(sys, 'wm_lib', False):
    log = C.Log('shell_battery')
    try:
        items = build(log)
        C.U.save('shell_battery', items, log, folder=HERE)
        log('done')
    except Exception as e:
        import traceback
        log('ERROR', e, traceback.format_exc())
    finally:
        log.f.close()
        if C.U.GUI:
            os._exit(0)
