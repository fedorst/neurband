"""shell_emg.py - EMG side shell of the rev D devkit wrist module (concept fit model, not a final case).

Tray and lid around the EMG side board (boards/neurband_d_afe). The tray carries the hinge barrel
that turns in the centre shell's socket, the hollow through the barrel for the 32-way flat cable,
the slot where the electrode flex leaves J2, and a strap lug with two openings: the flex comes down
through the one beside the wall, over a rounded bead, and the strap wraps a bar raised to the lid's
height. The lug's cheeks hold two sockets for the wedge spacer's pegs, and the distal end face
carries a stud for the fit plate that locks the hinges.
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
import wm_band as B

# ---------------- parameters (mm) ----------------
SIGN = -1                  # the EMG shell hangs from the centre shell's -X side
FLEX_SLOT_HALF_Y = 10.7    # J2 is 19.9 mm wide and centred at KiCad y = 100.0
FLEX_SLOT_W0 = P.E_W_BOARD + P.BOARD_T       # the slot starts at the board's top face
FLEX_SLOT_H = 0.8
POST = 2.3                 # corner posts the board rests on


def build(log):
    tray = C.side_tray(SIGN, P.E_UNDER, P.E_U_IN1, P.E_U_OUT, P.E_W_LID_IN, log, 'emg_tray_body', with_lug=False)
    lug = P.lug_polys('emg')
    w0, u0, L = P.E_UNDER[-1][1], P.E_U_OUT, P.lug_length('emg')
    yf = P.E_LUG_Y_FLEX

    def m(poly):
        return [(SIGN * u, w) for u, w in poly]
    cheek = [(u0 - 0.1, w0)] + lug['cheek'][1:-1] + [(u0 - 0.1, P.E_W_TOP)]
    former = [(u0 - 0.1, 0.0)] + lug['former'][1:] + [(u0 - 0.1, P.E_FORMER_R)]
    parts = [C.extrude_xz(m(cheek), yf, P.LUG_Y_OUT), C.extrude_xz(m(cheek), -P.LUG_Y_OUT, -yf),
             C.extrude_xz(m(lug['rib']), -yf - 0.05, yf + 0.05), C.extrude_xz(m(lug['bar']), -yf - 0.05, yf + 0.05),
             C.extrude_xz(m(former), -yf - 0.05, yf + 0.05),
             C.stud(SIGN * P.E_STUD[0], P.E_STUD[1])]
    tray = C.fuse([tray] + parts)
    for sy in (-1, 1):                                       # sockets for the wedge spacer's pegs, in the cheeks
        tray = tray.cut(C.socket(SIGN * B.E_PEG_U, sy * B.PEG_Y_SIDE, w0, B.SOCKET_DEPTH, B.SOCKET_D))
    posts = []
    for pu0, pu1 in ((P.U_IN0 - 0.1, P.E_U_BOARD0 + POST), (P.E_U_BOARD0 + P.E_BOARD_W - POST, P.E_U_IN1 + 0.1)):
        for sy in (-1, 1):
            posts.append(C.box(SIGN * pu0, SIGN * pu1, sy * (P.Y_HALF_BOARD - POST + P.EDGE_GAP), sy * (P.Y_HALF_IN + 0.1), -0.9, P.E_W_BOARD))
    tray = C.fuse([tray] + posts)
    # slot in the outer wall where the electrode flex leaves J2
    tray = tray.cut(C.box(SIGN * (P.E_U_IN1 - 0.1), SIGN * (P.E_U_OUT + 0.1), -FLEX_SLOT_HALF_Y, FLEX_SLOT_HALF_Y,
                          FLEX_SLOT_W0, FLEX_SLOT_W0 + FLEX_SLOT_H))
    tray = C.check(tray.removeSplitter(), 'emg_tray', log)
    lid = C.side_lid(SIGN, P.E_U_OUT, P.E_W_LID_IN, log, 'emg_lid_body')
    # hood over the flex opening, so the bend of the flex is covered from outside
    hood = C.box(SIGN * (u0 - 0.1), SIGN * (u0 + P.E_LUG_FLEX - 0.1), -yf + 0.1, yf - 0.1, P.E_W_LID_IN, P.E_W_TOP)
    lid = C.check(C.fuse([lid, hood]), 'emg_lid', log)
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
