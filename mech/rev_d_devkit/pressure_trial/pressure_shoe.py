"""Single-pod pressure test shoe. Millimetres, skin at Z=0, hand towards -Y."""

import os
import sys
import traceback
from pathlib import Path

import FreeCAD as App
import ImportGui
import Part
from FreeCAD import Vector as V

HERE = Path(__file__).resolve().parent
WIDTH, LENGTH = 7.0, 32.0
PAD_R, PAD_Y = 3.25, (-10.0, 0.0, 10.0)
SENSOR_Y = -5.0
CORNER_R = 1.0
FACE_Z, BACK_Z = 0.65, 2.05
LAND_R, FILM_T, APERTURE_R = 1.65, 0.25, 1.0
CHAMBER_R, CHAMBER_FLOOR_Z = 2.0, 1.0
BOSS_R, BOSS_Z = 3.0, 3.05
GASKET_T = 0.40  # installed target
SHOE_COLOUR = (0.82, 0.74, 0.55)


def cylinder(radius, z0, z1, y=SENSOR_Y):
    return Part.makeCylinder(radius, z1 - z0, V(0, y, z0))


def shoe():
    base = Part.makeBox(
        WIDTH, LENGTH, BACK_Z - FACE_Z, V(-WIDTH / 2, -LENGTH / 2, FACE_Z)
    )
    verticals = [edge for edge in base.Edges if edge.BoundBox.ZLength > 1]
    base = base.makeFillet(CORNER_R, verticals)
    for y in PAD_Y:
        base = base.fuse(cylinder(PAD_R, 0, FACE_Z, y))
    base = base.fuse(cylinder(LAND_R, FILM_T, FACE_Z))
    base = base.fuse(cylinder(BOSS_R, BACK_Z, BOSS_Z))
    base = base.cut(cylinder(APERTURE_R, FILM_T, BOSS_Z))
    base = base.cut(cylinder(CHAMBER_R, CHAMBER_FLOOR_Z, BOSS_Z))
    base = base.removeSplitter()
    assert base.isValid() and len(base.Solids) == 1
    assert all(abs(y - SENSOR_Y) > PAD_R + LAND_R for y in PAD_Y)
    return base


def feature(doc, name, shape, colour):
    assert shape.isValid() and shape.Volume > 0, name
    obj = doc.addObject("Part::Feature", name)
    obj.Shape = shape
    obj.ViewObject.ShapeColor = colour
    return obj


def export(doc, objects, stem):
    doc.recompute()
    doc.saveAs(str(HERE / (stem + ".FCStd")))
    ImportGui.export(objects, str(HERE / (stem + ".step")))


def build():
    doc = App.newDocument("PressureShoe")
    item = feature(doc, "Shoe", shoe(), SHOE_COLOUR)
    export(doc, [item], "pressure_shoe")


def run(build_fn):
    try:
        build_fn()
    except Exception:
        (HERE / "build").mkdir(exist_ok=True)
        (HERE / "build" / "error.log").write_text(traceback.format_exc())
        os._exit(1)
    os._exit(0)


if any(Path(arg).name == "pressure_shoe.py" for arg in sys.argv[1:]):
    run(build)
