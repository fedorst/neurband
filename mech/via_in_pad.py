"""Explainer model: a via inside a module pad (left) against a via beside the pad (right).

Everything is drawn 10 times larger than life, so 1 unit is 0.1 mm. The front half is cut away
to show the inside of the board. Z is up, and the cut face looks toward -Y.
Run from the repo root: QT_QPA_PLATFORM=offscreen freecad mech/via_in_pad.py
"""
import os

import FreeCAD as App
import Part

# ---- parameters, in units of 0.1 mm ----
BOARD_T = 10.0        # 1.0 mm board
BLOCK = (34.0, 22.0)  # piece of board drawn for each case
PAD_D = 4.0           # module pad on the board, 0.4 mm
VIA_PAD_D = 4.5       # via's copper ring, 0.45 mm
HOLE_D = 2.0          # via hole, 0.2 mm
PLATING = 0.25        # copper on the hole wall
CU_T = 0.35           # copper layer thickness
GAP = 1.0             # solder joint height under the module
MOD_T = 6.0           # part of the module body drawn
VIA_OFFSET = 9.0      # right case: via centre this far from the pad centre
TRACK_W = 1.3
SPACING = 46.0        # distance between the two cases

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_STEP = os.path.join(ROOT, "mech", "via_in_pad.step")
OUT_FCSTD = os.path.join(ROOT, "mech", "via_in_pad.FCStd")
V = App.Vector
GREEN, COPPER, SOLDER, MODULE = (0.10, 0.42, 0.22), (0.85, 0.48, 0.18), (0.78, 0.80, 0.84), (0.25, 0.33, 0.50)


def cyl(d, h, x, z):
    return Part.makeCylinder(d / 2, h, V(x, 0, z))


def via(x):
    """Copper of one via at x: top ring, bottom ring and the plated hole wall."""
    wall = cyl(HOLE_D, BOARD_T, x, 0).cut(cyl(HOLE_D - 2 * PLATING, BOARD_T, x, 0))
    top = cyl(VIA_PAD_D, CU_T, x, BOARD_T).cut(cyl(HOLE_D - 2 * PLATING, CU_T, x, BOARD_T))
    bot = cyl(VIA_PAD_D, CU_T, x, -CU_T).cut(cyl(HOLE_D - 2 * PLATING, CU_T, x, -CU_T))
    return wall.fuse(top).fuse(bot)


def case(x0, in_pad):
    pad_x = -VIA_OFFSET / 2 if not in_pad else 0.0
    via_x = pad_x if in_pad else pad_x + VIA_OFFSET
    board = Part.makeBox(BLOCK[0], BLOCK[1], BOARD_T, V(-BLOCK[0] / 2, -BLOCK[1] / 2, 0)).cut(cyl(HOLE_D, BOARD_T, via_x, 0))
    copper = via(via_x)
    inner = Part.makeBox(BLOCK[0] - 6, TRACK_W, CU_T, V(via_x - 3, -TRACK_W / 2, 3.2))       # track on an inner layer
    copper = copper.fuse(inner.cut(cyl(HOLE_D - 2 * PLATING, BOARD_T, via_x, 0)))
    board = board.cut(inner)
    if not in_pad:
        copper = copper.fuse(cyl(PAD_D, CU_T, pad_x, BOARD_T))
        copper = copper.fuse(Part.makeBox(VIA_OFFSET, TRACK_W, CU_T, V(pad_x, -TRACK_W / 2, BOARD_T))
                             .cut(cyl(HOLE_D - 2 * PLATING, CU_T, via_x, BOARD_T)))
    z0 = BOARD_T + CU_T
    solder = Part.makeCone(PAD_D / 2 + 0.3, PAD_D / 2, GAP, V(pad_x, 0, z0))
    if in_pad:   # solder runs down the open hole and leaves less under the module
        solder = Part.makeCone(PAD_D / 2 - 0.6, PAD_D / 2 - 1.0, GAP, V(pad_x, 0, z0))
        solder = solder.fuse(cyl(HOLE_D - 2 * PLATING, 6.5, pad_x, z0 - 6.5))
    mod_pad = cyl(PAD_D, CU_T, pad_x, z0 + GAP)
    module = Part.makeBox(BLOCK[0] - 8, BLOCK[1] - 4, MOD_T, V(-BLOCK[0] / 2 + 4, -BLOCK[1] / 2 + 2, z0 + GAP + CU_T))
    keep = Part.makeBox(200, 100, 100, V(-100, 0, -20))           # keep the back half, y >= 0
    out = []
    for name, shape, colour in (("board", board, GREEN), ("copper", copper, COPPER), ("solder", solder, SOLDER),
                                ("module_pad", mod_pad, COPPER), ("module", module, MODULE)):
        s = shape.common(keep)
        s.translate(V(x0, 0, 0))
        out.append((name, s, colour))
    return out


doc = App.newDocument("via_in_pad")
objs = []
for tag, x0, in_pad in (("in_pad", -SPACING / 2, True), ("beside_pad", SPACING / 2, False)):
    for name, shape, colour in case(x0, in_pad):
        assert shape.isValid(), (tag, name)
        o = doc.addObject("Part::Feature", f"{tag}_{name}")
        o.Shape = shape
        o.ViewObject.ShapeColor = colour
        objs.append(o)
doc.recompute()
doc.saveAs(OUT_FCSTD)
import ImportGui  # noqa: E402
ImportGui.export(objs, OUT_STEP)
os._exit(0)
