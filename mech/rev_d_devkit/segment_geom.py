"""Geometry for the board-segment study, in plain Python (used by segment_study.py and segment_xsec.py).

The wrist is an ellipse across the arm, flatter on top than on the sides: semi-axis A across the
wrist and B from the centre to the top. The sizes are assumptions to adjust, not measurements:
the circumferences come out at about 150, 165 and 181 mm.

Coordinates of the cross-section: x across the wrist, z up, the wrist's top at z = 0.
A layout is a chain of flat board segments. The centre segment lies flat CLEAR above the top.
Each side segment hangs from the end of the one before it at a hinge and folds down as far as it
can while its underside stays at least CLEAR from the skin everywhere.
"""
import math

WRISTS = {          # name: (A half-width, B half-depth) in mm
    "S": (28.0, 19.0),
    "M": (31.0, 21.0),
    "L": (34.0, 23.0),
}
CLEAR = 0.75        # least gap between a board's underside and the skin
PCB_T = 1.0
LAYOUTS = {         # name: (centre width, [side widths to the left], [side widths to the right], title)
    "A": (34.4, [], [], "A: today, one flat board 34.4 mm"),
    "C": (20.0, [20.0], [20.0], "C: three segments of 20 mm"),
    "D": (34.4, [24.0], [], "D: today's board plus a 24 mm side board"),
}


def skin(a, b, n=1500):
    """Points on the upper part of the wrist outline, with the top at z = 0."""
    return [(a * math.cos(math.pi * k / n), b * math.sin(math.pi * k / n) - b) for k in range(n + 1)]


def gap(p, pts):
    return min(math.hypot(p[0] - x, p[1] - z) for x, z in pts)


def fold(hinge, width, side, pts):
    """Steepest fold (degrees below horizontal) that keeps a side segment CLEAR off the skin.
    Folding further only brings the segment closer to the skin, so a bisection finds it."""
    def ok(deg):
        a = math.radians(deg)
        return all(gap((hinge[0] + side * width * k / 40 * math.cos(a),
                        hinge[1] - width * k / 40 * math.sin(a)), pts) >= CLEAR for k in range(1, 41))
    lo, hi = 0.0, 89.0
    if not ok(lo):
        return 0.0
    for _ in range(16):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if ok(mid) else (lo, mid)
    return round(lo, 1)


def build(layout, wrist):
    """Segments as (left underside point, right underside point), left to right, plus a summary."""
    a, b = WRISTS[wrist]
    pts = skin(a, b)
    cw, left, right, _ = LAYOUTS[layout]
    centre = ((-cw / 2, CLEAR), (cw / 2, CLEAR))
    segs, folds = [centre], {}
    for side, widths in ((-1, left), (1, right)):
        hinge = centre[0] if side < 0 else centre[1]
        prev = 0.0
        for i, w in enumerate(widths):
            f = max(fold(hinge, w, side, pts), prev)
            end = (hinge[0] + side * w * math.cos(math.radians(f)), hinge[1] - w * math.sin(math.radians(f)))
            segs.append((end, hinge) if side < 0 else (hinge, end))
            folds[(side, i)] = round(180 - (f - prev), 1)
            hinge, prev = end, f
    segs.sort(key=lambda s: s[0][0])
    ends = [segs[0][0], segs[-1][1]]
    edge_gaps = [round(gap(p, pts), 2) for p in ends]
    top_of_cell = CLEAR + PCB_T + 0.25 + 2.5
    return segs, {
        "wrist": wrist, "wrist_half_axes_mm": [a, b],
        "board_width_mm": round(cw + sum(left) + sum(right), 1),
        "angles_between_boards_deg": sorted(folds.values()),
        "gap_under_outer_edges_mm": edge_gaps,
        "span_across_wrist_mm": round(ends[1][0] - ends[0][0], 1),
        "lowest_board_edge_below_wrist_top_mm": round(-min(p[1] for p in ends), 1),
        "cell_top_above_wrist_top_mm": round(top_of_cell, 2),
    }


def local(seg, u, h):
    """A point u mm along a segment from its left end and h mm above its underside."""
    (x0, z0), (x1, z1) = seg
    L = math.hypot(x1 - x0, z1 - z0)
    ux, uz = (x1 - x0) / L, (z1 - z0) / L
    return x0 + u * ux - h * uz, z0 + u * uz + h * ux


def seg_len(seg):
    (x0, z0), (x1, z1) = seg
    return math.hypot(x1 - x0, z1 - z0)
