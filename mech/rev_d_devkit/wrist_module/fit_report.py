"""fit_report.py - fold angles, skin gaps and cable length of the wrist module on the four wrist sizes.

Plain Python. Run from the repo root: python3 mech/rev_d_devkit/wrist_module/fit_report.py
Writes mech/rev_d_devkit/wrist_module/fit_report.json and prints it.
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import wm_params as P  # noqa: E402
G = P.G

# the angles battery_wing_xsec.py prints for bare board lines (20 mm side board, 17 mm wing)
REFERENCE_BETWEEN = {"S": 127.1, "M": 136.8, "L": 142.1, "XL": 146.7}

report = {"sizes": {}, "check_against_segment_geom": {}}
for size in ("S", "M", "L", "XL"):
    skin = P.wrist_skin(size)
    a, b = G.WRISTS[size]
    # 1. the walk-down search reproduces segment_geom's bisection on a bare board line
    mine = 180 - P.line_fold((-17.2, P.CLEAR), 20.0, -1, skin)
    report["check_against_segment_geom"][size] = {
        "segment_geom_deg": REFERENCE_BETWEEN[size], "this_search_deg": round(mine, 1),
        "segment_geom_fold_fn_deg": round(180 - G.fold((-17.2, P.CLEAR), 20.0, -1, skin), 1)}
    # 2. the shells
    row = {"circumference_mm": G.CIRCUMFERENCES[size], "wrist_width_mm": round(2 * a, 1), "wrist_thickness_mm": round(2 * b, 1),
           "centre_shell_min_gap_mm": round(P.min_gap(P.centre_outline(), skin), 2)}
    for kind, side in (("emg", -1), ("battery", 1)):
        f = P.shell_fold(kind, side, skin)
        pts = [P.side_to_world(side, f, u, w) for u, w in P.side_outline(kind)]
        tip = pts[-2]                                   # outer lower corner of the strap lug
        row[kind] = {"fold_below_horizontal_deg": f, "angle_to_centre_shell_deg": round(180 - f, 1),
                     "min_gap_mm": round(P.min_gap(pts, skin), 2),
                     "gap_at_hinge_barrel_mm": round(P.min_gap(pts[:37], skin), 2),
                     "gap_at_outer_end_mm": round(G.gap(tip, skin), 2),
                     "outer_end_x_mm": round(tip[0], 1), "outer_end_below_wrist_top_mm": round(-tip[1], 1),
                     "hit_search_limit": f >= 88.9}
    _, length = P.cable_path(row["emg"]["fold_below_horizontal_deg"])
    row["flat_cable_mouth_to_mouth_mm"] = round(length, 2)
    row["span_across_wrist_mm"] = round(row["battery"]["outer_end_x_mm"] - row["emg"]["outer_end_x_mm"], 1)
    report["sizes"][size] = row

lengths = [r["flat_cable_mouth_to_mouth_mm"] for r in report["sizes"].values()]
report["flat_cable"] = {"mouth_to_mouth_min_mm": min(lengths), "mouth_to_mouth_max_mm": max(lengths),
                        "spread_mm": round(max(lengths) - min(lengths), 2),
                        "straight_through_axis_mm": round((P.X_HINGE - P.CB_HALF_W) + P.E_U_BOARD0, 2)}
report["stack_mm"] = {"skin_gap": P.CLEAR, "floor": P.FLOOR, "centre_board_underside_z": P.Z_BOARD,
                      "board_allowance": P.BOARD_T, "module": P.MODULE_H, "gap_over_module": P.TOP_GAP, "lid": P.LID,
                      "top_of_centre_lid_above_skin": round(P.Z_C_TOP, 2),
                      "hinge_axis_x": P.X_HINGE, "hinge_axis_z": P.Z_HINGE}
with open(os.path.join(HERE, "fit_report.json"), "w") as f:
    json.dump(report, f, indent=1)
print(json.dumps(report, indent=1))
