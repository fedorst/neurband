"""Measure the protected battery and interface placement inside the existing devkit housing.
Run via QT_QPA_PLATFORM=offscreen freecad mech/rev_d_devkit/floorplan.py from the repo root.
Board origin is its centre. Positive Y points toward the elbow. Z=0 is the intended PCB top.
"""
import csv
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import traceback

import FreeCAD as App
import ImportGui
import Part

V = App.Vector
HERE = Path(__file__).resolve().parent
BOARD = HERE.parents[1] / "boards/neurband_d_devkit/neurband_d_devkit.kicad_pcb"
BOARD_WIDTH, BOARD_LENGTH, BOARD_T = 34.4, 31.7, 1.0
ORIGIN = 100.0
PACK_X, PACK_Y = -7.4, 2.25
PACK_W, PACK_L, PACK_T = 15.0, 25.0, 2.5  # DNK 251522 max drawn length, larger catalogue thickness
MOUNT_T, SWELL, LID_MARGIN = 0.25, 0.30, 0.20
FLEX_W, FLEX_L, FLEX_H = 20.0, 3.2, 1.0  # max width, body depth and closed height
ANT_W, ANT_L = 15.5, 5.95               # KiCad footprint courtyard
WIRE_OD = 0.65                           # trial harness, requires a sample
WIRE_Z = 1.7
CLIP_D = 1.5
LOG = HERE / "logs/floorplan.json"


def box(width, length, height, x, y, z):
    return Part.makeBox(width, length, height, V(x - width/2, y - length/2, z))


def lead(points):
    """Swept-volume envelope with round joints for an insulated lead."""
    pts = [V(*p) for p in points]
    pieces = [Part.makeSphere(WIRE_OD / 2, p) for p in pts[1:-1]]
    for start, end in zip(pts, pts[1:]):
        direction = end - start
        pieces.append(Part.makeCylinder(WIRE_OD / 2, direction.Length, start, direction))
    return pieces[0].multiFuse(pieces[1:]).removeSplitter()


def fit():
    with TemporaryDirectory() as temp:
        step, pos = (Path(temp) / name for name in ("board.step", "positions.csv"))
        # Flatpak FreeCAD cannot execute the host's KiCad binary.
        exported = os.environ.get("NEURBAND_KICAD_EXPORTS")
        if exported:
            step, pos = (Path(exported) / name for name in ("board.step", "positions.csv"))
        else:
            subprocess.run(["kicad-cli", "pcb", "export", "step", "--board-only", "--user-origin",
                            "100x100mm", "-o", str(step), str(BOARD)], check=True)
            subprocess.run(["kicad-cli", "pcb", "export", "pos", "--format", "csv", "--units", "mm",
                            "-o", str(pos), str(BOARD)], check=True)
        with pos.open() as stream:
            places = {r["Ref"]: r for r in csv.DictReader(stream)}
        native = Part.read(str(step))

    def position(ref):
        p = places[ref]
        return float(p["PosX"]) - ORIGIN, float(p["PosY"]) + ORIGIN

    bbox = native.BoundBox
    if abs(bbox.XLength-BOARD_WIDTH) > 0.005 or abs(bbox.YLength-BOARD_LENGTH) > 0.005:
        raise ValueError(f"Board extent changed: {bbox}")
    native.translate(V(0, 0, -bbox.ZMax))
    board = native.common(box(BOARD_WIDTH+2, BOARD_LENGTH+2, BOARD_T, 0, 0, -BOARD_T))
    reference = App.newDocument("BandDatum")
    App.ParamGet("User parameter:BaseApp/Preferences/Mod/Import").SetInt("ImportMode", 0)
    ImportGui.insert(str(HERE / "devkit16.step"), reference.Name)
    reference.recompute()
    datum = reference.getObjectsByLabel("main_board")[0].Shape.BoundBox
    housing = reference.getObjectsByLabel("module")[0].Shape.copy()
    housing.translate(V(-datum.Center.x, -datum.Center.y, -datum.ZMax))
    App.closeDocument(reference.Name)

    doc = App.newDocument("Floorplan")
    objects = []

    def add(name, shape, color):
        if shape.isNull() or not shape.isValid():
            raise ValueError(f"Invalid shape: {name}")
        obj = doc.addObject("Part::Feature", name)
        obj.Shape = shape
        objects.append((obj, color))
        return obj

    enclosure = add("Housing", housing, (0.75, 0.77, 0.79))
    add("PCB", board, (0.12, 0.4, 0.23))
    pack = box(PACK_W, PACK_L, PACK_T, PACK_X, PACK_Y, MOUNT_T)
    swollen = box(PACK_W, PACK_L, PACK_T + SWELL, PACK_X, PACK_Y, MOUNT_T)
    add("Protected_pack_including_tabs", pack, (0.69, 0.70, 0.74))
    add("Pack_insulation", box(PACK_W, PACK_L, MOUNT_T, PACK_X, PACK_Y, 0), (0.85, 0.55, 0.17))
    cx, cy = position("J2")
    connector = box(FLEX_W, FLEX_L, FLEX_H, cx, cy, 0)
    add("Flex_connector_closed", connector, (0.22, 0.19, 0.17))
    ax, ay = position("AE1")
    air = box(ANT_W, ANT_L, 3.4, ax + 4.55, ay + 2.625, 0)
    add("Antenna_courtyard", box(ANT_W, ANT_L, 0.035, ax + 4.55, ay + 2.625, 0), (0.76, 0.49, 0.14))
    for ref in ("TP1", "TP2", "TP3", "TP4"):
        x, y = position(ref)
        add(ref, Part.makeCylinder(CLIP_D/2, 0.035, V(x, y, -BOARD_T-0.035)), (0.89, 0.67, 0.18))
    jx, jy = position("J1")
    # Two shortened leads leave the protected head. Rounded joints bound the trial harness
    # diameter; a physical sample must establish its minimum bend radius and strain relief.
    tail = PACK_Y - PACK_L/2
    neg = lead([(-12.4, tail, WIRE_Z), (-12.4, tail-0.6, WIRE_Z),
                (-13, tail-1.1, WIRE_Z), (jx+0.5, tail-1.1, WIRE_Z),
                (jx, tail-0.6, WIRE_Z), (jx, jy, WIRE_Z), (jx, jy, 0)])
    pos = lead([(-2.4, tail, WIRE_Z), (-2.4, tail-1.1, WIRE_Z),
                (-3.1, tail-2.15, WIRE_Z), (jx+0.8, tail-2.15, WIRE_Z),
                (jx, jy-7.2, WIRE_Z), (jx, jy-7.2, 0)])
    add("Negative_lead", neg, (0.18, 0.18, 0.18))
    add("Positive_lead", pos, (0.77, 0.13, 0.13))

    pairs = {"swollen pack to housing": (swollen, housing), "pack to closed connector": (swollen, connector),
             "pack to antenna courtyard": (swollen, air), "positive lead to closed connector": (pos, connector),
             "negative lead to closed connector": (neg, connector), "lead to lead": (pos, neg),
             "positive lead to housing": (pos, housing), "negative lead to housing": (neg, housing),
             "board to housing": (board, housing)}
    gaps = {name: round(a.distToShape(b)[0], 3) for name, (a, b) in pairs.items()}
    if min(gaps.values()) <= 0 or gaps["swollen pack to housing"] < LID_MARGIN:
        raise ValueError(gaps)
    doc.recompute()
    for o, color in objects:
        o.ViewObject.ShapeColor = color
    enclosure.ViewObject.Transparency = 85
    # The editable assembly includes the shell. The STEP is an open view of its contents.
    doc.saveAs(str(HERE / "floorplan.FCStd"))
    ImportGui.export([o for o, _ in objects if o != enclosure], str(HERE / "floorplan.step"))
    return {"minimum_distances_mm": gaps, "model_board_thickness_mm": BOARD_T,
            "exported_board_thickness_mm": round(bbox.ZLength, 3),
            "protected_pack_mm": [PACK_W, PACK_L, PACK_T], "swelling_allowance_mm": SWELL,
            "lead_diameter_assumed_mm": WIRE_OD}


try:
    LOG.parent.mkdir(parents=True, exist_ok=True)
    LOG.write_text(json.dumps(fit(), indent=2) + "\n")
except Exception:
    LOG.write_text(traceback.format_exc())
    os._exit(1)
os._exit(0)
