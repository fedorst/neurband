"""Data or capacity? Threshold sweeps for four models on the same held-out data:
the teacher, the current distilled int8 TCN (d = 96), the null-rotation TCN (d = 96,
one model per person, also trained on the other two people's held-out null stages)
and the wide TCN (d = 124, the widest under 500 KB int8, original split).

For each model it reports:
  misses at <= 1 phantom per minute: the fewest misses among thresholds with at most
      1 phantom per minute (6 phantoms in the 6 null minutes);
  phantoms at <= 18 % misses: the fewest phantoms per minute among thresholds that miss
      at most 84 of the 468 prompts.
Writes results/sweep_capacity.json and results/sweep_capacity.png.
"""

from __future__ import annotations

import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import torch  # noqa: E402

import deploy_eval as D  # noqa: E402
import ladder as L  # noqa: E402
import models as M  # noqa: E402
from sweep import THRESHOLDS, row  # noqa: E402

MISS_LIMIT = 84  # 18 % of 468
SPECS = {
    "teacher": dict(label="Teacher (6.5 M parameters)", color="#2a78d6"),
    "tcn_int8": dict(label="TCN d = 96, int8 (current)", color="#eb6834", ckpt="c_tcn", d=None),
    "tcn_int8_nullrot": dict(label="TCN d = 96, int8, other people's null added", color="#1baf7a",
                             ckpt="g_tcn_nullrot", d=None, folds=True),
    "tcn_int8_d124": dict(label="TCN d = 124, int8 (1.6x parameters)", color="#eda100", ckpt="g_tcn_d124", d=124),
    "tcn_int8_d192": dict(label="TCN d = 192, int8 (3.6x parameters, 1.06 MB)", color="#e87ba4", ckpt="g_tcn_d192", d=192),
}


def int8_outputs(spec, sets):
    calib = D.calibration_windows(sets, L.channel_idx(16))
    out = {}
    for ds in sets:
        name = f"{spec['ckpt']}_{ds[:28]}" if spec.get("folds") else spec["ckpt"]
        m = M.build("tcn", 16, spec["d"])
        m.load_state_dict(torch.load(L.CKPT_DIR / f"{name}.pt"))
        q = D.quantize(m.eval(), calib)
        out.update(L.student_outputs(q, [ds], 16, D.int8_runner))
    return out


def summary(curve):
    a = [r for r in curve if r["phantoms_per_min"] <= 1.0 + 1e-9]
    b = [r for r in curve if r["missed"] <= MISS_LIMIT]
    best_a = min(a, key=lambda r: (r["missed"], r["wrong"])) if a else None
    best_b = min(b, key=lambda r: (r["phantoms_per_min"], r["missed"])) if b else None
    return dict(at_1_per_min=best_a, at_18pct_misses=best_b,
                lowest_misses=min(curve, key=lambda r: r["missed"]))


def main():
    L.setup()
    _, sets = L.split_sets()
    res = {}
    for name, spec in SPECS.items():
        o = L.teacher_outputs(sets) if name == "teacher" else int8_outputs(spec, sets)
        curve = [row(L.score(o, sets, t, n_boot=0), t) for t in THRESHOLDS]
        default = L.score(o, sets, 0.35)
        res[name] = dict(curve=curve, **summary(curve), default=row(default, 0.35), cler_ci95_default=default["cler_ci95"],
                         params=None if name == "teacher" else M.n_params(M.build("tcn", 16, spec["d"])),
                         int8_bytes=None if name == "teacher" else D.weight_bytes(M.build("tcn", 16, spec["d"]))["total"])
        s = res[name]
        print(name, "1/min:", s["at_1_per_min"] and (s["at_1_per_min"]["threshold"], s["at_1_per_min"]["missed"]),
              "18%:", s["at_18pct_misses"] and (s["at_18pct_misses"]["threshold"], round(s["at_18pct_misses"]["phantoms_per_min"], 2)),
              "default:", s["default"]["missed"], s["default"]["wrong"], round(s["default"]["phantoms_per_min"], 2), flush=True)
    json.dump(res, open(L.RES_DIR / "sweep_capacity.json", "w"), indent=1, default=float)
    plot(res)


def plot(res):
    plt.rcParams.update({"font.size": 10, "axes.edgecolor": "#8a8a85", "axes.labelcolor": "#2b2b28",
                         "xtick.color": "#5c5c57", "ytick.color": "#5c5c57"})
    fig, ax = plt.subplots(figsize=(8.4, 5.4), dpi=150, facecolor="white")
    ax.set_facecolor("white")
    for name, r in res.items():
        col, lab = SPECS[name]["color"], SPECS[name]["label"]
        x = [p["phantoms_per_min"] for p in r["curve"]]
        y = [100 * p["missed"] / p["n"] for p in r["curve"]]
        ax.plot(x, y, color=col, lw=2, label=lab, zorder=2)
        ax.scatter(x, y, s=10, color=col, zorder=3, edgecolor="white", linewidth=0.5)
        if name == "teacher":  # the three student curves end together, so they are named by the legend only
            ax.annotate(lab, (x[0], y[0]), textcoords="offset points", xytext=(6, 0), fontsize=8, color="#2b2b28", va="center")
    ax.axvline(1.0, color="#8a8a85", lw=1, ls=(0, (3, 3)), zorder=1)
    ax.axhline(100 * MISS_LIMIT / 468, color="#8a8a85", lw=1, ls=(0, (3, 3)), zorder=1)
    ax.text(1.08, 2, "1 phantom per minute", fontsize=8, color="#5c5c57", va="bottom")
    ax.text(0.02, 100 * MISS_LIMIT / 468 + 1, "18 % missed", fontsize=8, color="#5c5c57", va="bottom")
    ax.set_xscale("symlog", linthresh=1.0)
    ax.set_xlim(-0.1, 160)
    ax.set_xticks([0, 0.5, 1, 2, 5, 10, 20, 50, 100])
    ax.set_xticklabels(["0", "0.5", "1", "2", "5", "10", "20", "50", "100"])
    ax.set_ylim(0, 100)
    ax.set_xlabel("Phantom commands per minute in held-out null activity (linear below 1, log above)")
    ax.set_ylabel("Prompted gestures missed (%)")
    ax.set_title("Data or capacity: misses against phantom commands as the threshold varies (0.05 to 0.95)",
                 fontsize=10.5, loc="left", color="#2b2b28")
    ax.grid(True, color="#e6e6e1", lw=0.8, zorder=0)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.legend(loc="upper right", frameon=True, facecolor="white", edgecolor="#e6e6e1", fontsize=8)
    fig.tight_layout()
    fig.savefig(L.RES_DIR / "sweep_capacity.png", facecolor="white")


if __name__ == "__main__":
    main()
