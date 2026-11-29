"""Rev D devkit: flat board against hinged board segments that follow the wrist.

Three layouts sit side by side, each on its own piece of wrist:
  A  today's flat board, 34.4 mm across the wrist
  B  two hinged segments of 25 mm (50 mm in total)
  C  three hinged segments of 20 mm (60 mm in total)

X runs across the wrist, Y along the arm, Z up. The front view looks along the arm and shows
the cross-section. The wrist is a cylinder of radius R_SEAT (the curved module floor of
band16.py). Each segment touches a circle CLEAR above the floor at its middle, so neighbouring
segments meet at their ends, where a flex joint (orange) bends.

Run: QT_QPA_PLATFORM=offscreen freecad mech/rev_d_devkit/segment_study.py (from the repo root).
"""
import json
import math
import os

import FreeCAD as App
import Part

# ---- parameters (mm) ----
R_SEAT = 37.2          # module floor radius across the wrist (band16.py)
CLEAR = 0.75           # board underside above the floor at a segment's middle
PCB_T = 1.0            # board thickness
BOARD_L = 31.7         # board length along the arm
WRIST_L = 44.0         # length of the wrist piece drawn
WRIST_ARC = 110.0      # degrees of wrist drawn, centred on the top
CELL = (15.0, 25.0, 2.5)   # cell across x along x thick
CELL_GAP = 0.25        # insulation under the cell
HINGE_R = 0.6          # drawn radius of a flex joint
SPACING = 85.0         # distance between the three layouts
LAYOUTS = [            # name, number of segments, segment width, segment carrying the cell, cell offset in it
    ("A flat 34.4 mm", 1, 34.4, 0, -8.7),
    ("B 2 x 25 mm", 2, 25.0, 0, 0.0),
    ("C 3 x 20 mm", 3, 20.0, 1, 0.0),
]

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
OUT_STEP = os.path.join(ROOT, "mech", "segment_study.step")
OUT_FCSTD = os.path.join(ROOT, "mech", "segment_study.FCStd")
LOG = os.path.join(HERE, "logs", "segment_study.json")

V = App.Vector
RC = R_SEAT + CLEAR


def placed(shape, angle_deg, x0):
    """Rotate about the wrist axis (Y through the wrist centre), then shift the layout by x0."""
    s = shape.copy()
    s.rotate(V(0, 0, 0), V(0, 1, 0), -angle_deg)
    s.translate(V(x0, 0, 0))
    return s


def layout(n, w, cell_seg, cell_u, x0):
    phi = 2 * math.degrees(math.atan((w / 2) / RC))           # turn between neighbouring segments
    boards, hinges, cell = [], [], None
    for i in range(n):
        ang = (i - (n - 1) / 2) * phi
        b = Part.makeBox(w, BOARD_L, PCB_T, V(-w / 2, -BOARD_L / 2, RC))
        boards.append(placed(b, ang, x0))
        if i == cell_seg:
            c = Part.makeBox(CELL[0], CELL[1], CELL[2],
                             V(cell_u - CELL[0] / 2, -CELL[1] / 2, RC + PCB_T + CELL_GAP))
            cell = placed(c, ang, x0)
        if i < n - 1:
            h = Part.makeCylinder(HINGE_R, BOARD_L, V(w / 2, -BOARD_L / 2, RC + PCB_T / 2), V(0, 1, 0))
            hinges.append(placed(h, ang, x0))
    # gaps: board underside to floor at the ends of the outer segments
    end_gap = math.hypot(RC, w / 2) - R_SEAT
    # highest point of the cell above the wrist's top line (z = R_SEAT)
    cell_top = cell.BoundBox.ZMax - R_SEAT
    # how far the outer board edge stands out from the skin, measured along the radius
    outer = boards[-1]
    edge_pts = [v.Point for v in outer.Vertexes]
    edge_rad = max(math.hypot(p.x - x0, p.z) for p in edge_pts) - R_SEAT
    span = 2 * max(abs(p.x - x0) for b in boards for p in (v.Point for v in b.Vertexes))
    return boards, hinges, cell, {
        "segments": n, "segment_width_mm": w, "board_width_mm": n * w,
        "angle_between_segments_deg": round(180 - phi, 1) if n > 1 else None,
        "board_to_floor_gap_min_mm": CLEAR,
        "board_to_floor_gap_max_mm": round(end_gap, 2),
        "cell_top_above_wrist_top_mm": round(cell_top, 2),
        "outer_corner_out_from_skin_mm": round(edge_rad, 2),
        "span_across_wrist_mm": round(span, 1),
        "top_area_mm2": round(n * w * BOARD_L, 0),
    }


doc = App.newDocument("segment_study")
objs, report = [], {}
for k, (name, n, w, cs, cu) in enumerate(LAYOUTS):
    x0 = (k - 1) * SPACING
    full = Part.makeCylinder(R_SEAT, WRIST_L, V(0, -WRIST_L / 2, 0), V(0, 1, 0))
    keep_z = R_SEAT * math.cos(math.radians(WRIST_ARC / 2))     # keep the top WRIST_ARC degrees
    cap = Part.makeBox(2 * R_SEAT + 2, WRIST_L + 2, R_SEAT, V(-R_SEAT - 1, -WRIST_L / 2 - 1, keep_z))
    wrist = full.common(cap)
    wrist.translate(V(x0, 0, 0))
    boards, hinges, cell, info = layout(n, w, cs, cu, x0)
    report[name] = info
    tag = name.split()[0]
    for label, shapes, colour in [("wrist", [wrist], (0.87, 0.67, 0.55)),
                                  ("board", boards, (0.10, 0.45, 0.20)),
                                  ("joint", hinges, (0.95, 0.55, 0.10)),
                                  ("cell", [cell], (0.70, 0.72, 0.75))]:
        for j, s in enumerate(shapes):
            assert s.isValid(), (name, label)
            o = doc.addObject("Part::Feature", f"{tag}_{label}{j}")
            o.Shape = s
            o.ViewObject.ShapeColor = colour
            objs.append(o)

doc.recompute()
doc.saveAs(OUT_FCSTD)
import ImportGui  # noqa: E402
ImportGui.export(objs, OUT_STEP)
os.makedirs(os.path.dirname(LOG), exist_ok=True)
with open(LOG, "w") as f:
    json.dump(report, f, indent=2)
os._exit(0)
