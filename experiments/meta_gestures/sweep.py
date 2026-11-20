"""Detection-threshold sweep: misses against phantom commands for the teacher, the
distilled int8 TCN, and the int8 TCN behind the learned gate (p > 0.7, 400 ms
pre-roll, 0.5 s hangover).

Same held-out data as the ladder: 468 prompted gestures and 6.0 minutes of 'null'
activity over 3 participants. Only the detection threshold changes (Meta uses 0.35).
A phantom command is a decoded detection in the held-out null stages.

Operating points per model:
  P1  phantoms <= 1 per minute, then the fewest misses + wrong commands;
  P2  the fewest misses + wrong commands, with no limit on phantoms.
Both are chosen on the scored data itself, which flatters them. As a check, P1 is
also chosen on two participants and applied to the third, for each participant.

Writes results/sweep.json and results/sweep.png.
"""

from __future__ import annotations

import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import torch  # noqa: E402

import common as C  # noqa: E402
import deploy_eval as D  # noqa: E402
import ladder as L  # noqa: E402
import models as M  # noqa: E402

THRESHOLDS = [round(float(t), 3) for t in np.arange(0.05, 0.951, 0.025)]
GATE_P, PREROLL_MS, HANG_S = 0.7, 400, 0.5
COLORS = {"teacher": "#2a78d6", "tcn_int8": "#eb6834", "tcn_int8_gated": "#1baf7a"}
LABELS = {"teacher": "Teacher (6.5 M, 200 Hz)", "tcn_int8": "Distilled TCN, int8",
          "tcn_int8_gated": "Distilled TCN, int8, learned gate"}


def model_outputs(sets):
    out = {"teacher": L.teacher_outputs(sets)}
    m = M.build("tcn", 16)
    m.load_state_dict(torch.load(L.CKPT_DIR / "c_tcn.pt"))
    q = D.quantize(m.eval(), D.calibration_windows(sets, L.channel_idx(16)))
    out["tcn_int8"] = L.student_outputs(q, sets, 16, D.int8_runner)
    D.GATE["g"] = D.train_gate(sets, 16)
    g = {}
    for ds in sets:
        pr, tt, _, _ = D.gated_outputs(q, ds, 16, GATE_P, HANG_S, PREROLL_MS, D.int8_runner)
        g[ds] = (pr, tt)
    out["tcn_int8_gated"] = g
    return out


def row(r, thr):
    return dict(threshold=thr, missed=r["missed"], wrong=r["wrong_class"], n=r["n_events"],
                phantoms=r["false"], phantoms_per_min=r["false_per_min"], cler=r["cler"],
                per_class={k: dict(n=v["n"], missed=v["missed"], wrong=v["wrong"]) for k, v in r["per_class"].items()})


def pick(rows, max_phantoms_per_min=None):
    ok = [r for r in rows if max_phantoms_per_min is None or r["phantoms_per_min"] <= max_phantoms_per_min + 1e-9]
    if not ok:
        return None
    return min(ok, key=lambda r: (r["missed"] + r["wrong"], r["phantoms"], r["threshold"]))


def main():
    L.setup()
    _, sets = L.split_sets()
    outs = model_outputs(sets)
    res = {}
    for name, o in outs.items():
        curve = [row(L.score(o, sets, t, n_boot=0), t) for t in THRESHOLDS]
        p1, p2 = pick(curve, 1.0), pick(curve)
        points = {}
        for key, p in (("P1", p1), ("P2", p2)):
            if p is not None:  # rescore with the bootstrap interval at the chosen threshold
                full = L.score(o, sets, p["threshold"])
                points[key] = dict(row(full, p["threshold"]), cler_ci95=full["cler_ci95"])
        # P1 chosen on two participants, applied to the third
        fold = dict(missed=0, wrong=0, phantoms=0, n=0, null_min=0.0, thresholds={})
        for held in sets:
            rest = [d for d in sets if d != held]
            cr = [row(L.score(o, rest, t, n_boot=0), t) for t in THRESHOLDS]
            p = pick(cr, 1.0) or min(cr, key=lambda r: r["phantoms_per_min"])
            r = L.score(o, [held], p["threshold"], n_boot=0)
            fold["missed"] += r["missed"]; fold["wrong"] += r["wrong_class"]; fold["phantoms"] += r["false"]
            fold["n"] += r["n_events"]; fold["null_min"] += r["null_min"]; fold["thresholds"][held[:26]] = p["threshold"]
        fold["phantoms_per_min"] = fold["phantoms"] / fold["null_min"]
        res[name] = dict(curve=curve, points=points, p1_chosen_on_other_participants=fold)
        print(name, {k: (v["threshold"], v["missed"], v["wrong"], round(v["phantoms_per_min"], 2)) for k, v in points.items()},
              "cross-participant P1", fold, flush=True)
    json.dump(res, open(L.RES_DIR / "sweep.json", "w"), indent=1, default=float)
    plot(res)


def plot(res):
    plt.rcParams.update({"font.size": 10, "axes.edgecolor": "#8a8a85", "axes.labelcolor": "#2b2b28",
                         "xtick.color": "#5c5c57", "ytick.color": "#5c5c57"})
    fig, ax = plt.subplots(figsize=(8.0, 5.2), dpi=150, facecolor="white")
    ax.set_facecolor("white")
    for name, r in res.items():
        c = r["curve"]
        x = [p["phantoms_per_min"] for p in c]
        y = [100 * p["missed"] / p["n"] for p in c]
        col = COLORS[name]
        ax.plot(x, y, color=col, lw=2, label=LABELS[name], zorder=2)
        ax.scatter(x, y, s=10, color=col, zorder=3, edgecolor="white", linewidth=0.5)
        for key, mk in (("P1", "o"), ("P2", "s")):
            p = r["points"].get(key)
            if p:
                ax.scatter([p["phantoms_per_min"]], [100 * p["missed"] / p["n"]], s=80, marker=mk, color=col,
                           edgecolor="white", linewidth=2, zorder=4)
                ax.annotate(f"{key} t={p['threshold']:.2f}", (p["phantoms_per_min"], 100 * p["missed"] / p["n"]),
                            textcoords="offset points", xytext=(8, 6 if key == "P1" else -12), fontsize=8, color="#2b2b28")
        # direct label at the low-threshold end of each curve
        ax.annotate(LABELS[name], (x[0], y[0]), textcoords="offset points", xytext=(6, 0), fontsize=8.5,
                    color="#2b2b28", va="center")
    ax.axvline(1.0, color="#8a8a85", lw=1, ls=(0, (3, 3)), zorder=1)
    ax.text(1.08, 2, "1 phantom per minute", fontsize=8, color="#5c5c57", va="bottom")
    ax.set_xscale("symlog", linthresh=1.0)
    ax.set_xlim(-0.1, 120)
    ax.set_xticks([0, 0.5, 1, 2, 5, 10, 20, 50, 100])
    ax.set_xticklabels(["0", "0.5", "1", "2", "5", "10", "20", "50", "100"])
    ax.set_ylim(0, 100)
    ax.set_xlabel("Phantom commands per minute in held-out null activity (linear below 1, log above)")
    ax.set_ylabel("Prompted gestures missed (%)")
    ax.set_title("Misses against phantom commands as the detection threshold varies (0.05 to 0.95)",
                 fontsize=10.5, loc="left", color="#2b2b28")
    ax.grid(True, color="#e6e6e1", lw=0.8, zorder=0)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    leg = ax.legend(loc="upper right", frameon=True, facecolor="white", edgecolor="#e6e6e1", fontsize=8)
    leg.set_title("Circle: P1, at most 1 phantom per minute\nSquare: P2, fewest misses + wrong", prop={"size": 7.5})
    leg._legend_box.align = "left"
    fig.tight_layout()
    fig.savefig(L.RES_DIR / "sweep.png", facecolor="white")


if __name__ == "__main__":
    main()
