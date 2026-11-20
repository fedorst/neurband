"""electrode_options.py - a 2D mock-up of the two 16-channel electrode layouts for rev D.

Both options put the 16 three-pad columns (P, bias, N; 6.5 mm pads, 20 mm apart along the arm)
at the same places: a 9 mm pitch round the wrist, the rev C chain length. They differ in how
the columns are grouped into rigid pods:
  A: 16 narrow pods, one column each (pod 8.5 mm wide);
  B: 8 wide pods, two columns each (pod 17.5 mm wide, flat skin face).
The wrist is drawn as an ellipse with a 160 mm circumference (60 x 40 mm), a simplification
of the rev C wrist model. A flat pod touches the skin at its centre; the drawing reports how
far each pad's edge sits off the skin, against the 0.35 mm the rev C foam can take up.

Run: uv run --with matplotlib python mech/rev_d_devkit/electrode_options.py
Writes mech/rev_d_devkit/renders/electrode_options.png.
"""
import math
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Circle, Polygon, Rectangle

HERE = os.path.dirname(os.path.abspath(__file__))

A_HALF, B_HALF = 30.0, 20.0     # wrist ellipse half-axes, mm (circumference about 159 mm)
N_COL = 16
PITCH = 9.0                     # column pitch along the skin, mm
PAD_D = 6.5
PAD_Y = (-10.0, 0.0, 10.0)      # P, bias, N along the arm
POD_H = 4.9                     # pod height, rev C
FOAM_TRAVEL = 0.35              # rev C foam: 1.0 mm proud free, 0.65 mm worn
POD_W = {"A": 8.5, "B": 17.5}
C_POD = "#3a3a3e"
C_PAD = "#d4a017"
C_SKIN = "#e8c4a8"
C_BAD = "#c0392b"
C_INK = "#2b2b28"

# dense ellipse, parametrised by arc length from the dorsal centre (top), going toward the radial side
t = np.linspace(0, 2 * np.pi, 20001)
ex, ey = A_HALF * np.sin(t), B_HALF * np.cos(t)
seg = np.hypot(np.diff(ex), np.diff(ey))
s_arc = np.concatenate([[0], np.cumsum(seg)])
CIRC = s_arc[-1]


def at(s):
    """Point and outward normal on the wrist at arc length s from the dorsal centre."""
    s = s % CIRC
    k = np.searchsorted(s_arc, s)
    k = min(max(k, 1), len(t) - 1)
    x, y = ex[k], ey[k]
    tx, ty = ex[k] - ex[k - 1], ey[k] - ey[k - 1]
    n = math.hypot(tx, ty)
    tx, ty = tx / n, ty / n
    return np.array([x, y]), np.array([tx, ty]), np.array([-ty, tx])  # point, tangent, outward normal


def gap_to_skin(p):
    """Distance from a point outside the wrist to the skin."""
    return float(np.min(np.hypot(ex - p[0], ey - p[1])))


def column_centres():
    # the chain of 16 columns is centred on the dorsal side; the gap is on the palm side
    return [(k - (N_COL - 1) / 2) * PITCH for k in range(N_COL)]


def pods(option):
    cols = column_centres()
    if option == "A":
        return [dict(s=s, cols=[0.0]) for s in cols]
    return [dict(s=(cols[2 * i] + cols[2 * i + 1]) / 2, cols=[-PITCH / 2, PITCH / 2]) for i in range(N_COL // 2)]


def lifts(option):
    """For each column: how far the outer edge of its pad sits off the skin (flat pod face)."""
    out = []
    for p in pods(option):
        c, tg, nm = at(p["s"])
        for off in p["cols"]:
            for edge in (off - PAD_D / 2, off + PAD_D / 2):
                out.append(gap_to_skin(c + tg * edge))
    return np.array(out).reshape(-1, 2).max(1)


def draw_section(ax, option):
    ax.add_patch(Polygon(np.c_[ex, ey], closed=True, fc=C_SKIN, ec="#b08a70", lw=1))
    worst = 0.0
    for p in pods(option):
        c, tg, nm = at(p["s"])
        w = POD_W[option]
        corners = [c - tg * w / 2, c + tg * w / 2, c + tg * w / 2 + nm * POD_H, c - tg * w / 2 + nm * POD_H]
        ax.add_patch(Polygon(corners, closed=True, fc=C_POD, ec="white", lw=0.8))
        for off in p["cols"]:
            a, b = c + tg * (off - PAD_D / 2), c + tg * (off + PAD_D / 2)
            gap = max(gap_to_skin(a), gap_to_skin(b))
            worst = max(worst, gap)
            col = C_BAD if gap > FOAM_TRAVEL else C_PAD
            ax.plot([a[0], b[0]], [a[1], b[1]], color=col, lw=3.2, solid_capstyle="butt")
    # module on the dorsal side (rev C size, over the middle columns)
    ax.add_patch(Rectangle((-16, B_HALF + POD_H - 0.5), 32, 10, fc="#a8a9ad", ec="white", lw=0.8))
    ax.text(0, B_HALF + POD_H + 4.5, "module", ha="center", va="center", fontsize=8, color="white")
    ax.text(0, 0, "wrist\n(cross-section,\nlooking along the arm)", ha="center", va="center", fontsize=8, color="#7a5a45")
    ax.text(0, -B_HALF + 4, "palm side:\nthe gap in the band", ha="center", va="bottom", fontsize=7.5, color="#7a5a45")
    ax.set_aspect("equal")
    ax.set_xlim(-48, 48)
    ax.set_ylim(-40, 42)
    ax.axis("off")
    return worst


def draw_unrolled(ax, option, y0):
    """The band laid flat, seen from the skin side: pads and pod outlines."""
    cols = column_centres()
    for p in pods(option):
        w = POD_W[option]
        ax.add_patch(Rectangle((p["s"] - w / 2, y0 - 16), w, 32, fc="#4a4a50", ec="white", lw=0.8))
    for s in cols:
        for py in PAD_Y:
            ax.add_patch(Circle((s, y0 + py), PAD_D / 2, fc=C_PAD, ec="none"))


def main():
    la, lb = lifts("A"), lifts("B")
    fig = plt.figure(figsize=(11, 9.2), dpi=150, facecolor="white")
    gs = fig.add_gridspec(2, 2, height_ratios=[1.25, 1], hspace=0.12, wspace=0.05)
    for k, opt in enumerate("AB"):
        ax = fig.add_subplot(gs[0, k])
        draw_section(ax, opt)
        l = la if opt == "A" else lb
        n_bad = int((l > FOAM_TRAVEL).sum())
        title = ("Option A: 16 narrow pods, one channel each" if opt == "A"
                 else "Option B: 8 wide pods, two channels each")
        ax.set_title(title, fontsize=11, loc="left", color=C_INK)
        ax.text(-47, -39, f"Pad edge off the skin: up to {l.max():.1f} mm.\n"
                          f"{n_bad} of 16 channels need more than the {FOAM_TRAVEL} mm the foam takes up (red).",
                fontsize=8.5, color=C_INK, va="bottom")
    ax = fig.add_subplot(gs[1, :])
    draw_unrolled(ax, "A", 22)
    draw_unrolled(ax, "B", -22)
    ax.text(-77, 22, "A", fontsize=14, ha="center", va="center", color=C_INK, weight="bold")
    ax.text(-77, -22, "B", fontsize=14, ha="center", va="center", color=C_INK, weight="bold")
    ax.set_title("The same band laid flat, seen from the skin side: the 48 pads sit in the same places, "
                 "and only the pods differ", fontsize=10, loc="left", color=C_INK)
    ax.annotate("", xy=(-67.5 + 9, 44), xytext=(-67.5, 44), arrowprops=dict(arrowstyle="<->", color=C_INK, lw=0.8))
    ax.text(-63, 46, "9 mm pitch", fontsize=8, ha="center", color=C_INK)
    ax.text(74, 22 + 10, "P", fontsize=8, va="center", color=C_INK)
    ax.text(74, 22, "bias", fontsize=8, va="center", color=C_INK)
    ax.text(74, 22 - 10, "N", fontsize=8, va="center", color=C_INK)
    ax.text(82, 22, "along\nthe arm\n(20 mm\nP to N)", fontsize=7.5, va="center", color="#6b6b66")
    ax.set_aspect("equal")
    ax.set_xlim(-82, 92)
    ax.set_ylim(-42, 50)
    ax.axis("off")
    os.makedirs(os.path.join(HERE, "renders"), exist_ok=True)
    out = os.path.join(HERE, "renders", "electrode_options.png")
    fig.savefig(out, facecolor="white", bbox_inches="tight")
    print(out, "A max lift", la.max().round(2), "B max lift", lb.max().round(2),
          "B channels over foam", int((lb > FOAM_TRAVEL).sum()), "A over foam", int((la > FOAM_TRAVEL).sum()),
          "circumference", round(CIRC, 1))


if __name__ == "__main__":
    main()
