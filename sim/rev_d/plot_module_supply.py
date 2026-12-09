# Plots for sim/rev_d/module_supply.cir. Run: uv run --with matplotlib --with numpy python sim/rev_d/plot_module_supply.py
import json
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

O = "sim/rev_d/out/"
ac = np.loadtxt(O + "module_supply_ac.txt", skiprows=1)
tr = np.loadtxt(O + "module_supply_tran.txt", skiprows=1)
tn = np.loadtxt(O + "module_supply_nofilter_tran.txt", skiprows=1)
f, att = ac[:, 0], ac[:, 1] - ac[:, 2]
fig, (a1, a2) = plt.subplots(1, 2, figsize=(13, 4.6))
a1.semilogx(f, att, color="#1f5fa8")
a1.axvspan(1e6, 4e6, color="#f0c36d", alpha=.35, label="1 to 4 MHz, where a small buck converter switches (assumed range)")
a1.axhline(0, color="grey", lw=.6)
a1.set_xlabel("frequency (Hz)"); a1.set_ylabel("ripple at the module relative to VOUT1 (dB)")
a1.set_title("Supply filter FB2 + C13: how much ripple reaches the module"); a1.grid(alpha=.3, which="both"); a1.legend(fontsize=8, loc="lower left")
t = tr[:, 0] * 1e3
a2.plot(tn[:, 0] * 1e3, (tn[:, 1] - 1.8) * 1e3, color="#b0b0b0", label="without FB2 and C13")
a2.plot(t, (tr[:, 1] - 1.8) * 1e3, color="#1f5fa8", label="with FB2 and C13 (as built)")
a2.set_xlabel("time (ms)"); a2.set_ylabel("module supply minus 1.8 V (mV)")
a2.set_title("Module supply during a 10 mA, 1 ms radio burst"); a2.grid(alpha=.3); a2.legend(fontsize=8)
fig.tight_layout(); fig.savefig(O + "module_supply.png", dpi=110)
def at(x): return float(np.interp(x, f, att))
pk = int(np.argmax(att))
res = {"peaking_db": round(float(att[pk]), 2), "peaking_at_hz": round(float(f[pk])),
       "attenuation_db_at_1MHz": round(at(1e6), 1), "at_2MHz": round(at(2e6), 1), "at_4MHz": round(at(4e6), 1),
       "burst_droop_mv_with_filter": round(float((tr[:, 1].min() - tr[:50, 1].mean()) * 1e3), 2),
       "burst_overshoot_mv_with_filter": round(float((tr[:, 1].max() - tr[:50, 1].mean()) * 1e3), 2),
       "burst_droop_mv_without": round(float((tn[:, 1].min() - tn[:50, 1].mean()) * 1e3), 2)}
json.dump(res, open(O + "module_supply.json", "w"), indent=1); print(json.dumps(res))
