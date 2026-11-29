# Cross-section figure for segment_study.py. Run: uv run --with matplotlib --with numpy python mech/rev_d_devkit/segment_xsec.py
import math, json
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
R, C, T = 37.2, 0.75, 1.0
RC = R + C
L = [("A: today, one flat board 34.4 mm", 1, 34.4, 0, -8.7),
     ("B: two hinged segments of 25 mm (50 mm board)", 2, 25.0, 0, 0.0),
     ("C: three hinged segments of 20 mm (60 mm board)", 3, 20.0, 1, 0.0)]
fig, axs = plt.subplots(3, 1, figsize=(9, 9.5))
for ax, (title, n, w, cs, cu) in zip(axs, L):
    th = np.linspace(-1.1, 1.1, 300)
    ax.fill_between(R*np.sin(th), R*np.cos(th)-R, -12, color="#dfa98c", lw=0)
    ax.plot(R*np.sin(th), R*np.cos(th)-R, color="#a0705a", lw=1)
    phi = 2*math.atan((w/2)/RC)
    def P(u, h, a):  # local (u along segment, h above segment underside) -> global, relative to wrist top
        x = u*math.cos(a) + (RC+h)*math.sin(a); z = -u*math.sin(a) + (RC+h)*math.cos(a)
        return x, z - R
    for i in range(n):
        a = (i-(n-1)/2)*phi
        pts = [P(-w/2,0,a), P(w/2,0,a), P(w/2,T,a), P(-w/2,T,a)]
        ax.add_patch(plt.Polygon(pts, color="#1a7333"))
        if i == cs:
            cp = [P(cu-7.5,T+.25,a), P(cu+7.5,T+.25,a), P(cu+7.5,T+2.75,a), P(cu-7.5,T+2.75,a)]
            ax.add_patch(plt.Polygon(cp, color="#9aa0a6"))
        if i < n-1:
            x, z = P(w/2, T/2, a); ax.plot(x, z, "o", color="#f08c1a", ms=7)
    # gap at the outer ends
    for s in (-1, 1):
        a = s*(n-1)/2*phi
        xe, ze = P(s*w/2, 0, a)
        r = math.hypot(xe, ze+R); xs, zs = xe*R/r, (ze+R)*R/r - R
        ax.annotate("", (xs, zs), (xe, ze), arrowprops=dict(arrowstyle="<->", color="crimson", lw=1.3))
    g = math.hypot(RC, w/2) - R
    xe, ze = P(w/2, 0, (n-1)/2*phi)
    ax.text(xe+1.2, ze-1.6, f"{g:.1f} mm gap\nunder the edge", color="crimson", fontsize=9)
    ax.set_title(title, fontsize=11, loc="left")
    ax.set_xlim(-38, 38); ax.set_ylim(-12, 8); ax.set_aspect("equal")
    ax.set_xlabel("across the wrist (mm)"); ax.set_ylabel("height above the wrist's top (mm)")
    ax.grid(alpha=.25)
axs[0].text(-37, 5.5, "green: board    grey: cell (2.5 mm)    orange: flex joint    tan: wrist", fontsize=9)
fig.tight_layout(); fig.savefig("mech/renders/segment_study.xsec.png", dpi=110)
