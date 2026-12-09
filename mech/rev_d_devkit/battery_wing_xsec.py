# Cross-section: the cell on top of the centre board (today) against the cell on its own wing.
# Run from the repo root: uv run --with matplotlib python mech/rev_d_devkit/battery_wing_xsec.py
import json
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import segment_geom as G  # noqa: E402

SIDE_W = 20.0                     # EMG side board
WING_W = 17.0                     # battery wing: 15 mm cell plus 1 mm of case each side
CELL_W, CELL_T = 15.0, 2.5
MODULE = (10.0, 2.0)              # radio module, width across the wrist and height
OUT = "mech/renders/battery_wing.xsec.png"
G.LAYOUTS["today"] = (34.4, [SIDE_W], [], "")
G.LAYOUTS["wing"] = (34.4, [SIDE_W], [WING_W], "")


def box(ax, seg, u0, u1, h0, h1, colour):
    ax.add_patch(plt.Polygon([G.local(seg, u0, h0), G.local(seg, u1, h0), G.local(seg, u1, h1), G.local(seg, u0, h1)], color=colour))


report = {}
fig, axs = plt.subplots(2, 4, figsize=(19, 7.4))
for r, name in enumerate(["today", "wing"]):
    for c, w in enumerate(["S", "M", "L", "XL"]):
        ax = axs[r][c]
        a, b = G.WRISTS[w]
        pts = G.skin(a, b, 400)
        ax.fill([p[0] for p in pts] + [a, -a], [p[1] for p in pts] + [-30, -30], color="#dfa98c", lw=0)
        segs, info = G.build(name, w)
        side, centre = segs[0], segs[1]
        T = G.PCB_T
        for s in (side, centre):
            box(ax, s, 0, G.seg_len(s), 0, T, "#1a7333")
        n = G.seg_len(side)
        box(ax, side, 0.8, 4.8, T, T + 1.0, "#2a2a30")              # J2
        box(ax, side, n - 10.5, n - 2.5, T, T + 1.0, "#2a2a30")      # BGA converter
        if name == "today":
            box(ax, centre, 1.0, 1.0 + CELL_W, T + 0.25, T + 0.25 + CELL_T, "#9aa0a6")
            box(ax, centre, 18.5, 24.5, T, T + 0.9, "#2a2a30")       # radio chip
            top = G.CLEAR + T + 0.25 + CELL_T
        else:
            wing = segs[2]
            box(ax, wing, 0, G.seg_len(wing), 0, 0.6, "#c9c2b4")     # case floor under the cell
            box(ax, wing, 1.0, 1.0 + CELL_W, 0.6, 0.6 + CELL_T, "#9aa0a6")
            box(ax, centre, 3.0, 3.0 + MODULE[0], T, T + MODULE[1], "#3b5b8c")   # radio module
            box(ax, centre, 16.0, 21.0, T, T + 0.9, "#2a2a30")       # power chip
            box(ax, centre, 23.0, 31.0, T, T + 0.9, "#2a2a30")       # other parts
            top = G.CLEAR + T + MODULE[1]
            e = wing[1]
            report[w] = {"wing_outer_end_x_mm": round(e[0], 1), "side_board_outer_end_x_mm": round(side[0][0], 1),
                         "wrist_half_width_mm": a,
                         "wing_fold_between_deg": info["angles_between_boards_deg"],
                         "top_of_stack_above_wrist_mm": round(top, 2)}
        ax.axhline(top, color="crimson", lw=0.8, ls="--")
        ax.text(36, top + 0.4, f"top of the stack {top:.1f} mm", color="crimson", fontsize=9, ha="right")
        for p in {p for s in segs for p in s if sum(p in t for t in segs) > 1}:
            ax.plot(p[0], p[1] + T / 2, "o", color="#f08c1a", ms=6)
        if r == 0:
            ax.set_title(f"{w}: {G.CIRCUMFERENCES[w]:.0f} mm around, {2*a:.0f} mm wide, {2*b:.0f} mm thick", fontsize=11)
        if c == 0:
            ax.set_ylabel(("Today: the cell lies on the centre board" if name == "today"
                           else "Proposed: the cell sits on its own wing") + "\nheight (mm)", fontsize=9)
        ax.set_xlim(-38, 38); ax.set_ylim(-22, 8); ax.set_aspect("equal"); ax.grid(alpha=.25)
fig.text(0.01, 0.005, "Green: boards. Grey: the 2.5 mm cell. Blue: radio module (2.0 mm). Dark: chips and connectors. "
         "Beige: case floor under the cell. Orange: joints. Tan: wrist (superellipse sized from ANSUR II circumferences: women 5th, men 5th, 50th, 95th percentile).", fontsize=9)
fig.tight_layout(rect=(0, 0.02, 1, 1))
fig.savefig(OUT, dpi=105)
print(json.dumps(report))
