"""shell_emg.py - EMG side shell of the rev D devkit wrist module (concept fit model, not a final case).

Tray and lid around the EMG side board (boards/neurband_d_afe). The tray carries the hinge barrel
that turns in the centre shell's socket, the hollow through the barrel for the 32-way flat cable,
the slot where the electrode flex leaves J2 and a strap lug at the outer end.
Frame: the hinge axis is the Y axis, the shell extends toward -X when flat, Z points away from the
skin, +Y is toward the elbow. assembly.py folds it about the Y axis. Shared sizes are in wm_params.py.

Run from the repo root:
  flatpak run --env=QT_QPA_PLATFORM=offscreen --filesystem=$PWD org.freecad.FreeCAD mech/rev_d_devkit/wrist_module/shell_emg.py
Writes shell_emg.FCStd, shell_emg.step and logs/shell_emg.log beside this file.
"""
import os
import sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import wm_params as P
import wm_cad as C

# ---------------- parameters (mm) ----------------
SIGN = -1                  # the EMG shell hangs from the centre shell's -X side
FLEX_SLOT_HALF_Y = 10.7    # J2 is 19.9 mm wide and centred at KiCad y = 100.0
FLEX_SLOT_W0 = P.E_W_BOARD + P.BOARD_T       # the slot starts at the board's top face
FLEX_SLOT_H = 0.8
POST = 2.3                 # corner posts the board rests on


def build(log):
    tray = C.side_tray(SIGN, P.E_UNDER, P.E_U_IN1, P.E_U_OUT, P.E_W_LID_IN, log, 'emg_tray_body')
    posts = []
    for u0, u1 in ((P.U_IN0 - 0.1, P.E_U_BOARD0 + POST), (P.E_U_BOARD0 + P.E_BOARD_W - POST, P.E_U_IN1 + 0.1)):
        for sy in (-1, 1):
            posts.append(C.box(SIGN * u0, SIGN * u1, sy * (P.Y_HALF_BOARD - POST + P.EDGE_GAP), sy * (P.Y_HALF_IN + 0.1), -0.9, P.E_W_BOARD))
    tray = C.fuse([tray] + posts)
    # slot in the outer wall where the electrode flex leaves J2
    tray = tray.cut(C.box(SIGN * (P.E_U_IN1 - 0.1), SIGN * (P.E_U_OUT + 0.1), -FLEX_SLOT_HALF_Y, FLEX_SLOT_HALF_Y,
                          FLEX_SLOT_W0, FLEX_SLOT_W0 + FLEX_SLOT_H))
    tray = C.check(tray.removeSplitter(), 'emg_tray', log)
    lid = C.side_lid(SIGN, P.E_U_OUT, P.E_W_LID_IN, log, 'emg_lid')
    return [('emg_tray', tray, C.C_TRAY), ('emg_lid', lid, C.C_LID)]


if not getattr(sys, 'wm_lib', False):
    log = C.Log('shell_emg')
    try:
        items = build(log)
        C.U.save('shell_emg', items, log, folder=HERE)
        log('done')
    except Exception as e:
        import traceback
        log('ERROR', e, traceback.format_exc())
    finally:
        log.f.close()
        if C.U.GUI:
            os._exit(0)
