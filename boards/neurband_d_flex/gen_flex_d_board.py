"""gen_flex_d_board.py - writes the kicad_edit op lists that place and outline the rev D flex board.

The board itself is only ever changed through Backplane's kicad_edit (KiCad IPC). This script works
out the geometry from flex_d_params.py and writes JSON op lists into build/flex_d/, which are then
sent with kicad_edit. Run: build/flex_d/.venv/bin/python boards/neurband_d_flex/gen_flex_d_board.py
"""
import json
from pathlib import Path

from shapely.geometry import Polygon, box
from shapely.ops import unary_union

import flex_d_params as P

HERE = Path(__file__).resolve().parent
OUT = HERE.parent.parent / "build" / "flex_d"
END_MARGIN = 4.5     # body beyond pod 16's centre
R_BODY = 1.0
R_TIP = 0.2          # connector drawing: R0.20 at the tail tip


def nm(v):
    return str(int(round(v * 1e6)))


def pt(d, y):
    return {"x_nm": nm(P.X0 + d), "y_nm": nm(P.Y0 + y)}


def outline():
    h = P.TAIL_W / 2
    y0, y1 = P.BODY_Y
    bs, ts = P.BODY_START, P.TAPER_START
    end = P.pod_d(P.N_PODS) + END_MARGIN
    n0, n1, blend, _ = P.NOTCH
    a, b = P.POD1_D + n0, P.POD1_D + n1
    body = Polygon([(ts - 3, -h), (ts, -h), (bs, y0), (end, y0), (end, y1), (b + blend, y1), (b, P.TRIM_Y), (a, P.TRIM_Y),
                    (a - blend, y1), (bs, y1), (ts, h), (ts - 3, h)])
    body = body.buffer(R_BODY, quad_segs=8).buffer(-2 * R_BODY, quad_segs=8).buffer(R_BODY, quad_segs=8)
    tail = box(0, -h, ts, h).buffer(-R_TIP).buffer(R_TIP, quad_segs=6)
    shape = unary_union([body, tail])
    assert shape.geom_type == "Polygon" and not shape.interiors
    return shape.simplify(0.002)


def edge_ops(shape):
    pts = list(shape.exterior.coords)[:-1]
    items = []
    for p, q in zip(pts, pts[1:] + pts[:1]):
        items.append({"@type": "type.googleapis.com/kiapi.board.types.BoardGraphicShape", "layer": "BL_Edge_Cuts",
                      "shape": {"attributes": {"stroke": {"width": {"value_nm": "50000"}, "style": "SLS_DEFAULT"},
                                               "fill": {"fill_type": "GFT_UNFILLED"}},
                                "segment": {"start": pt(*p), "end": pt(*q)}}})
    return items


def place_ops():
    ops = [{"move": ["J1"], "to": [P.X0, P.Y0], "rot": 0}]
    for n in range(1, P.N_PODS + 1):
        ops.append({"move": [f"E{n}"], "to": [P.X0 + P.pod_d(n), P.Y0 + P.ROW_Y["B"]], "rot": 0})
    for n in P.SENSOR:
        ops.append({"move": [f"TB{n}"], "to": [P.X0 + P.pod_d(n), P.Y0 + P.LANE_A], "rot": 0})
    return ops


if __name__ == "__main__":
    shape = outline()
    b = shape.bounds
    json.dump(place_ops(), open(OUT / "ops_place.json", "w"))
    json.dump([{"delete": {"kind": "shape", "layer": "Edge.Cuts"}}, {"add": edge_ops(shape)}], open(OUT / "ops_outline.json", "w"))
    json.dump([[round(x, 4), round(y, 4)] for x, y in shape.exterior.coords], open(OUT / "outline_dY.json", "w"))
    print("outline", len(shape.exterior.coords) - 1, "segments; d", round(b[0], 2), "to", round(b[2], 2), "Y", b[1], "to", b[3],
          "; area", round(shape.area, 1), "mm2; length", round(b[2] - b[0], 1))
