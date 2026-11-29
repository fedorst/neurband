"""Rev D devkit: a flat board against hinged board segments that follow the wrist, in 3D.

The geometry lives in segment_geom.py: the wrist is an ellipse flatter on top than on the sides,
in three assumed sizes (S, M, L), and every side segment folds as far as it can while staying
CLEAR off the skin. This script builds layouts A, C and D on the M wrist side by side, writes
mech/segment_study.step and logs every layout on every wrist size to logs/segment_study.json.

  A  today's flat board, 34.4 mm across the wrist
  C  three segments of 20 mm (60 mm in total)
  D  today's flat board plus one 24 mm side board on the cell side, carrying the two ADS1298s
     (TQFP-64) and the electrode connector J2

X runs across the wrist, Y along the arm, Z up. The front view looks along the arm.
Run: QT_QPA_PLATFORM=offscreen freecad mech/rev_d_devkit/segment_study.py (from the repo root;
on this machine through the FreeCAD flatpak).
"""
import json
import math
import os
import sys

import FreeCAD as App
import Part

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import segment_geom as G  # noqa: E402

# ---- parameters (mm) ----
SHOW_WRIST = "M"       # wrist size drawn in 3D
BOARD_L = 31.7         # board length along the arm
WRIST_L = 44.0         # length of the wrist piece drawn
WRIST_DEPTH = 22.0     # how far below the wrist's top the drawn piece reaches
CELL = (15.0, 25.0, 2.5)   # across, along, thick
CELL_GAP = 0.25
CELL_U = 1.0           # cell's left end, mm from the left end of the segment carrying it (A and D)
TQFP = (10.0, 10.0, 1.2)
TQFP_CY = 13.3
J2 = (4.0, 19.9, 1.0)
HINGE_R = 0.6
SPACING = 90.0

ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
OUT_STEP = os.path.join(ROOT, "mech", "segment_study.step")
OUT_FCSTD = os.path.join(ROOT, "mech", "segment_study.FCStd")
LOG = os.path.join(HERE, "logs", "segment_study.json")
V = App.Vector


def seg_box(seg, u0, u1, y0, y1, h0, h1, x0):
    """A box lying on a segment: u along it from its left end, h above its underside."""
    (xa, za), (xb, zb) = seg
    ang = math.degrees(math.atan2(zb - za, xb - xa))
    b = Part.makeBox(u1 - u0, y1 - y0, h1 - h0, V(u0, y0, h0))
    b.rotate(V(0, 0, 0), V(0, 1, 0), -ang)
    b.translate(V(xa + x0, 0, za))
    return b


def wrist_piece(a, b, x0):
    e = Part.Ellipse(V(0, 0, 0), a, b)
    face = Part.Face(Part.Wire(e.toShape()))
    solid = face.extrude(V(0, 0, WRIST_L))
    solid.rotate(V(0, 0, 0), V(1, 0, 0), 90)           # ellipse into the XZ plane, length along -Y
    solid.translate(V(x0, WRIST_L / 2, -b))            # wrist top at z = 0
    keep = Part.makeBox(2 * a + 2, WRIST_L + 2, WRIST_DEPTH, V(x0 - a - 1, -WRIST_L / 2 - 1, -WRIST_DEPTH))
    return solid.common(keep)


doc = App.newDocument("segment_study")
objs, report = [], {}
for name in G.LAYOUTS:
    for w in G.WRISTS:
        report[f"{name} {w}"] = G.build(name, w)[1]

a, b = G.WRISTS[SHOW_WRIST]
for k, name in enumerate(["A", "C", "D"]):
    x0 = (k - 1) * SPACING
    segs, _ = G.build(name, SHOW_WRIST)
    centre = min(segs, key=lambda s: abs(s[0][0] + s[1][0]))
    shapes = [("wrist", wrist_piece(a, b, x0), (0.87, 0.67, 0.55))]
    for s in segs:
        shapes.append(("board", seg_box(s, 0, G.seg_len(s), -BOARD_L / 2, BOARD_L / 2, 0, G.PCB_T, x0), (0.10, 0.45, 0.20)))
    joints = {p for s in segs for p in s if sum(p in t for t in segs) > 1}
    for (x, z) in joints:
        h = Part.makeCylinder(HINGE_R, BOARD_L, V(x + x0, -BOARD_L / 2, z + G.PCB_T / 2), V(0, 1, 0))
        shapes.append(("joint", h, (0.95, 0.55, 0.10)))
    cu = (G.seg_len(centre) - CELL[0]) / 2 if name == "C" else CELL_U
    shapes.append(("cell", seg_box(centre, cu, cu + CELL[0], -CELL[1] / 2, CELL[1] / 2,
                                    G.PCB_T + CELL_GAP, G.PCB_T + CELL_GAP + CELL[2], x0), (0.70, 0.72, 0.75)))
    if name == "D":
        side = segs[0]                                    # the side board, left of the centre
        n = G.seg_len(side)
        shapes.append(("j2", seg_box(side, 0.8, 0.8 + J2[0], -J2[1] / 2, J2[1] / 2, G.PCB_T, G.PCB_T + J2[2], x0), (0.12, 0.12, 0.12)))
        uc = n - 1.2 - TQFP_CY / 2
        for yc in (-TQFP_CY / 2 - 0.3, TQFP_CY / 2 + 0.3):
            shapes.append(("adc", seg_box(side, uc - TQFP[0] / 2, uc + TQFP[0] / 2, yc - TQFP[1] / 2, yc + TQFP[1] / 2,
                                          G.PCB_T, G.PCB_T + TQFP[2], x0), (0.22, 0.22, 0.25)))
    for j, (label, s, colour) in enumerate(shapes):
        assert s.isValid(), (name, label)
        o = doc.addObject("Part::Feature", f"{name}_{label}{j}")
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
