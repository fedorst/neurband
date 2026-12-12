"""outline_ops.py - kicad_edit ops for a rounded-rectangle Edge.Cuts outline.
Usage: python outline_ops.py x0 y0 w h r > ops.json  (mm, KiCad board coordinates)"""
import json, math, sys


def pt(x, y):
    return {"x_nm": str(round(x * 1e6)), "y_nm": str(round(y * 1e6))}


def item(kind, **kw):
    return {"@type": "type.googleapis.com/kiapi.board.types.BoardGraphicShape", "layer": "BL_Edge_Cuts",
            "shape": {"attributes": {"stroke": {"width": {"value_nm": "50000"}, "style": "SLS_DEFAULT"},
                                     "fill": {"fill_type": "GFT_UNFILLED"}}, kind: kw}}


def rounded_rect(x0, y0, w, h, r):
    x1, y1 = x0 + w, y0 + h
    out = [item("segment", start=pt(x0 + r, y0), end=pt(x1 - r, y0)),
           item("segment", start=pt(x1, y0 + r), end=pt(x1, y1 - r)),
           item("segment", start=pt(x1 - r, y1), end=pt(x0 + r, y1)),
           item("segment", start=pt(x0, y1 - r), end=pt(x0, y0 + r))]
    k = r * (1 - math.sqrt(0.5))
    for (sx, sy), (mx, my), (ex, ey) in (((x1 - r, y0), (x1 - k, y0 + k), (x1, y0 + r)),
                                         ((x1, y1 - r), (x1 - k, y1 - k), (x1 - r, y1)),
                                         ((x0 + r, y1), (x0 + k, y1 - k), (x0, y1 - r)),
                                         ((x0, y0 + r), (x0 + k, y0 + k), (x0 + r, y0))):
        out.append(item("arc", start=pt(sx, sy), mid=pt(mx, my), end=pt(ex, ey)))
    return out


if __name__ == "__main__":
    x0, y0, w, h, r = map(float, sys.argv[1:6])
    json.dump([{"add": rounded_rect(x0, y0, w, h, r)}], sys.stdout)
