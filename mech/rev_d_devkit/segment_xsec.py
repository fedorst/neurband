# Cross-section figure for the board-segment study: layouts A, C and D on wrist sizes S, M and L.
# Run from the repo root: uv run --with matplotlib python mech/rev_d_devkit/segment_xsec.py
import math
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import segment_geom as G  # noqa: E402

OUT = "mech/renders/segment_study.xsec.png"
CELL_W, CELL_T, CELL_GAP = 15.0, 2.5, 0.25
fig, axs = plt.subplots(3, 3, figsize=(15, 9.6))
for r, name in enumerate(["A", "C", "D"]):
    for c, w in enumerate(["S", "M", "L"]):
        ax = axs[r][c]
        a, b = G.WRISTS[w]
        pts = G.skin(a, b, 400)
        ax.fill([p[0] for p in pts] + [a, -a], [p[1] for p in pts] + [-30, -30], color="#dfa98c", lw=0)
        ax.plot([p[0] for p in pts], [p[1] for p in pts], color="#a0705a", lw=1)
        segs, info = G.build(name, w)
        centre = min(segs, key=lambda s: abs(s[0][0] + s[1][0]))
        for s in segs:
            n = G.seg_len(s)
            ax.add_patch(plt.Polygon([G.local(s, 0, 0), G.local(s, n, 0), G.local(s, n, G.PCB_T), G.local(s, 0, G.PCB_T)], color="#1a7333"))
        cu = (G.seg_len(centre) - CELL_W) / 2 if name == "C" else 1.0
        h0 = G.PCB_T + CELL_GAP
        ax.add_patch(plt.Polygon([G.local(centre, cu, h0), G.local(centre, cu + CELL_W, h0),
                                  G.local(centre, cu + CELL_W, h0 + CELL_T), G.local(centre, cu, h0 + CELL_T)], color="#9aa0a6"))
        if name == "D":
            side = segs[0]
            n = G.seg_len(side)
            for u0, u1, hh in ((0.8, 4.8, 1.0), (n - 12.85, n - 2.85, 1.2)):
                ax.add_patch(plt.Polygon([G.local(side, u0, G.PCB_T), G.local(side, u1, G.PCB_T),
                                          G.local(side, u1, G.PCB_T + hh), G.local(side, u0, G.PCB_T + hh)], color="#2a2a30"))
        for p in {p for s in segs for p in s if sum(p in t for t in segs) > 1}:
            ax.plot(p[0], p[1] + G.PCB_T / 2, "o", color="#f08c1a", ms=6)
        ang = info["angles_between_boards_deg"]
        txt = f"edge gap {max(info['gap_under_outer_edges_mm']):.1f} mm"
        if ang:
            txt += f"\nfold {ang[0]:.0f}° between boards"
        ax.text(0.98, 0.04, txt, transform=ax.transAxes, ha="right", va="bottom", fontsize=9, color="crimson")
        if r == 0:
            ax.set_title(f"wrist {w}: {2*a:.0f} mm wide, {2*b:.0f} mm deep", fontsize=11)
        if c == 0:
            ax.set_ylabel(G.LAYOUTS[name][3] + "\nheight (mm)", fontsize=9)
        ax.set_xlim(-38, 38)
        ax.set_ylim(-22, 7)
        ax.set_aspect("equal")
        ax.grid(alpha=.25)
fig.text(0.01, 0.005, "Green: board. Grey: cell (2.5 mm). Dark: the two ADS1298s and J2. Orange: flex joint. "
         "Tan: wrist, an assumed ellipse flatter on top. Each side board folds until it is 0.75 mm off the skin.", fontsize=9)
fig.tight_layout(rect=(0, 0.02, 1, 1))
fig.savefig(OUT, dpi=105)
print(OUT)
