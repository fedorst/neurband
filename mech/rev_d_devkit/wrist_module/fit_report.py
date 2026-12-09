"""fit_report.py - fold angles, skin gaps and cable length of the wrist module on the four wrist sizes.

Plain Python. Run from the repo root: python3 mech/rev_d_devkit/wrist_module/fit_report.py
Writes mech/rev_d_devkit/wrist_module/fit_report.json and prints it.
"""
import json
import math
import os
import re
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
        under = P.E_UNDER if kind == "emg" else P.B_UNDER
        u_out, w_top = (P.E_U_OUT, P.E_W_TOP) if kind == "emg" else (P.B_U_OUT, P.B_W_TOP)
        tip = P.side_to_world(side, f, u_out + P.LUG_SLOT + P.LUG_BAR, under[-1][1])     # outer lower corner of the strap lug
        lid_corner = P.side_to_world(side, f, u_out, w_top)                              # outer top corner of the lid
        near = [q for q in skin if q[0] * side > 0]
        gaps = [G.gap(q, near) for q in pts]
        touch = P.side_outline(kind)[gaps.index(min(gaps))]
        u_wall = P.E_U_OUT if kind == "emg" else P.B_U_OUT
        wall = P.side_to_world(side, f, u_wall, (P.E_UNDER if kind == "emg" else P.B_UNDER)[-1][1])
        row[kind] = {"fold_below_horizontal_deg": f, "angle_to_centre_shell_deg": round(180 - f, 1),
                     "min_gap_mm": round(P.min_gap(pts, skin), 2),
                     "gap_at_hinge_barrel_mm": round(P.min_gap(pts[:37], skin), 2),
                     "nearest_point_to_skin_u_mm": round(touch[0], 1),
                     "gap_at_outer_wall_mm": round(G.gap(wall, skin), 2),
                     "gap_at_outer_end_mm": round(G.gap(tip, skin), 2),
                     "lid_outer_corner_above_skin_mm": round(G.gap(lid_corner, skin), 2),
                     "outer_end_x_mm": round(tip[0], 1), "outer_end_below_wrist_top_mm": round(-tip[1], 1),
                     "hit_search_limit": f >= 88.9}
    _, length = P.cable_path(row["emg"]["fold_below_horizontal_deg"])
    row["flat_cable_mouth_to_mouth_mm"] = round(length, 2)
    row["span_across_wrist_mm"] = round(row["battery"]["outer_end_x_mm"] - row["emg"]["outer_end_x_mm"], 1)
    edge = (P.SOCKET_BLOCK_X, P.Z_C_TOP)
    row["lid_edge_above_skin_mm"] = round(G.gap(edge, skin), 2)
    report["sizes"][size] = row

lengths = [r["flat_cable_mouth_to_mouth_mm"] for r in report["sizes"].values()]
report["flat_cable"] = {"mouth_to_mouth_min_mm": min(lengths), "mouth_to_mouth_max_mm": max(lengths),
                        "spread_mm": round(max(lengths) - min(lengths), 2),
                        "straight_through_axis_mm": round((P.X_HINGE - P.CB_HALF_W) + P.E_U_BOARD0, 2)}
report["stack_mm"] = {"skin_gap": P.CLEAR, "floor": P.FLOOR, "centre_board_underside_z": P.Z_BOARD,
                      "board_allowance": P.BOARD_T, "module": P.MODULE_H, "gap_over_module": P.TOP_GAP, "lid": P.LID,
                      "top_of_centre_lid_above_skin": round(P.Z_C_TOP, 2),
                      "hinge_axis_x": P.X_HINGE, "hinge_axis_z": P.Z_HINGE}

# 3. copper inside the antenna area of the centre board (KiCad x 96.0 to 117.2, y 84.15 to 90.65).
# This is a coarse count of track ends, vias and zone outline points. KiCad's DRC on the board is the full check.
BOARD = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "..", "..", "boards", "neurband_d_devkit", "neurband_d_devkit.kicad_pcb")
AREA = (96.0, 117.2, 84.15, 90.65)
text = open(BOARD).read()


def inside(x, y, margin=0.0):
    return AREA[0] + margin < x < AREA[1] - margin and AREA[2] + margin < y < AREA[3] - margin


num = r"(-?[\d.]+)"
found = {"track_ends": 0, "vias": 0, "zone_fill_points": 0, "track_ends_tested": 0, "vias_tested": 0, "zone_fill_points_tested": 0}
for m in re.finditer(r"\((?:segment|arc)\s+\(start " + num + " " + num + r"\)\s+(?:\(mid [^)]*\)\s+)?\(end " + num + " " + num, text):
    x0, y0, x1, y1 = map(float, m.groups())
    found["track_ends"] += inside(x0, y0) + inside(x1, y1)
    found["track_ends_tested"] += 2
for m in re.finditer(r"\(via\s+(?:\([a-z_]+ [^)]*\)\s+)*?\(at " + num + " " + num, text):
    found["vias"] += inside(float(m.group(1)), float(m.group(2)))
    found["vias_tested"] += 1
for block in re.findall(r"\(filled_polygon(.*?)\n\t\t\)", text, re.S):
    xy = re.findall(r"\(xy " + num + " " + num + r"\)", block)
    found["zone_fill_points"] += sum(inside(float(x), float(y), 0.05) for x, y in xy)
    found["zone_fill_points_tested"] += len(xy)
found["tracks_total"] = len(re.findall(r"\(segment\s", text))
found["vias_total"] = len(re.findall(r"\(via\s", text))
found["zone_fills_total"] = len(re.findall(r"\(filled_polygon", text))
report["antenna_area_copper"] = found
with open(os.path.join(HERE, "fit_report.json"), "w") as f:
    json.dump(report, f, indent=1)
print(json.dumps(report, indent=1))
