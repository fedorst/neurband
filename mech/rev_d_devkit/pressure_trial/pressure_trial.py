"""Trial assembly and longitudinal section, wearer's skin at Z=0."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pressure_shoe as s
from pressure_shoe import App, Part, V

BOARD_W, BOARD_L, BOARD_T = 14.0, 22.0, 1.6
PACKAGE_W, PACKAGE_H = 2.0, 0.75
BOARD_Z = s.BOSS_Z + s.GASKET_T
BOARD_COLOUR = (0.15, 0.44, 0.30)
FILM_COLOUR, SEAL_COLOUR, SENSOR_COLOUR = (
    (0.46, 0.75, 0.77),
    (0.35, 0.38, 0.40),
    (0.62, 0.66, 0.70),
)


def build():
    s.build()
    doc = App.newDocument("PressureTrial")
    film = s.cylinder(s.LAND_R, 0, s.FILM_T)
    gasket = s.cylinder(s.BOSS_R, s.BOSS_Z, BOARD_Z).cut(
        s.cylinder(s.CHAMBER_R, s.BOSS_Z, BOARD_Z)
    )
    chip = Part.makeBox(
        PACKAGE_W,
        PACKAGE_W,
        PACKAGE_H,
        V(-PACKAGE_W / 2, s.SENSOR_Y - PACKAGE_W / 2, BOARD_Z - PACKAGE_H),
    )
    # Outline centres on the trial seal for illustration. Verify U1 offset and adjacent parts on the shuttle.
    board = Part.makeBox(
        BOARD_W, BOARD_L, BOARD_T, V(-BOARD_W / 2, s.SENSOR_Y - BOARD_L / 2, BOARD_Z)
    )
    parts = [
        ("Shoe", s.shoe(), s.SHOE_COLOUR),
        ("Membrane", film, FILM_COLOUR),
        ("Seal", gasket, SEAL_COLOUR),
        ("SensorEnvelope", chip, SENSOR_COLOUR),
        ("ShuttleBoardEnvelope", board, BOARD_COLOUR),
    ]
    for idx, (name, shape, _) in enumerate(parts):
        for other_name, other, _ in parts[:idx]:
            assert shape.common(other).Volume < 1e-7, (name, other_name)
    clearance = BOARD_Z - PACKAGE_H - s.CHAMBER_FLOOR_Z
    assert clearance > 0
    objs = [s.feature(doc, *part) for part in parts]
    s.export(doc, objs, "pressure_trial")
    # Retain x <= 0. The flat sawn face shows the open air path and both seals.
    half = Part.makeBox(25, 50, 12, V(-25, -25, -2))
    section = App.newDocument("PressureSection")
    cuts = [
        s.feature(section, name, shape.common(half), colour)
        for name, shape, colour in parts
    ]
    section.recompute()
    s.ImportGui.export(cuts, str(s.HERE / "pressure_section.step"))
    # Manufacturing measurements and longitudinal section profiles come from the built solids.
    import json
    import drawing

    plane = Part.makePlane(50, 18, V(0, -25, -2), V(1, 0, 0), V(0, 1, 0))
    profiles = []
    for name, shape, _ in parts:
        loops = []
        for group in Part.sortEdges(shape.section(plane).Edges):
            pts = [v.Point for v in Part.Wire(group).OrderedVertexes]
            loops.append([[round(v.y, 3), round(v.z, 3)] for v in pts])
        assert loops and all(len(loop) >= 3 for loop in loops), name
        profiles.append([name, loops])
    drawing.section(profiles)
    drawing.face(parts[0][1])
    solid = parts[0][1]
    fab = {
        "kind": "3dp",
        "name": "Pressure trial shoe",
        "source": "pressure_shoe.step",
        "qty": 1,
        "order": False,
        "options": {"process": "sla", "material": "tough_resin"},
        "features": {
            "volume_cm3": round(solid.Volume / 1000, 5),
            "area_cm2": round(solid.Area / 100, 5),
            "size_x_mm": round(solid.BoundBox.YLength, 3),
            "size_y_mm": round(solid.BoundBox.XLength, 3),
            "size_z_mm": round(solid.BoundBox.ZLength, 3),
        },
    }
    (s.HERE / "pressure_shoe.fab.json").write_text(json.dumps(fab, indent=2) + "\n")


s.run(build)
