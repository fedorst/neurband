"""Two checks before the full-data run.

1. Fit: sweep the teacher and the float students c_tcn (d = 96) and g_tcn_d192 on
   stages the students TRAINED on: one stage per person with all 9 gestures and
   that person's 180 s null stage. If the students cannot match the teacher on
   their own training data, the recipe limits them, not the amount of data.
2. Loss: per output channel, the student's BCE against the teacher targets and
   against the labels on training tokens, next to the floor of the teacher term
   (the entropy of the teacher targets, which no student can go below).

Writes results/fit_check.json.
"""

from __future__ import annotations

import json

import numpy as np
import torch
import torch.nn.functional as F

import common as C
import ladder as L
import models as M
from sweep import THRESHOLDS, row

TRAIN_STAGE = {  # a training stage with all 9 gestures, per person
    "discrete_gestures_user_000_dataset_000.hdf5": "pinch_release_thumb_swipes_static_vertical_arm",
    "discrete_gestures_user_001_dataset_000.hdf5": "pinch_release_thumb_swipes_static_arm_hanging",
    "discrete_gestures_user_002_dataset_000.hdf5": "pinch_release_thumb_swipes_static_vertical_arm",
}
STUDENTS = {"tcn_d96": ("c_tcn", None), "tcn_d192": ("g_tcn_d192", 192)}


def load(ckpt, d):
    m = M.build("tcn", 16, d)
    m.load_state_dict(torch.load(L.CKPT_DIR / f"{ckpt}.pt"))
    return m.eval()


def summary(curve):
    a = [r for r in curve if r["phantoms_per_min"] <= 1.0 + 1e-9]
    b = [r for r in curve if r["missed"] <= 0.18 * r["n"]]
    return dict(
        misses_at_1_per_min=min((r["missed"] for r in a), default=None),
        n=curve[0]["n"],
        phantoms_at_18pct=min((r["phantoms_per_min"] for r in b), default=None),
        default_035=next(r for r in curve if abs(r["threshold"] - 0.35) < 1e-9),
    )


def main():
    L.setup()
    _, sets = L.split_sets()
    # 1. swap the scored intervals for training intervals
    for ds in sets:
        p = L.get(ds)
        st = p.rec.stages
        g = st[st.name == TRAIN_STAGE[ds]].iloc[0]
        nulls = st[st.name == "null"].copy()
        nulls["dur"] = nulls.end - nulls.start
        n = nulls.iloc[(nulls.dur - 180).abs().argmin()]
        tt = p.tok_time
        assert p.train_ok[(tt >= g.start) & (tt < g.end)].mean() > 0.95, ds
        assert p.train_ok[(tt >= n.start) & (tt < n.end)].mean() > 0.95, ds
        p.tests = {"gesture": [(g.start, g.end)], "null": [(n.start, n.end)]}
    res = {"fit": {}, "loss": {}}
    outs = {"teacher": L.teacher_outputs(sets)}
    for k, (ck, d) in STUDENTS.items():
        outs[k] = L.student_outputs(load(ck, d), sets, 16)
    for k, o in outs.items():
        curve = [row(L.score(o, sets, t, n_boot=0), t) for t in THRESHOLDS]
        res["fit"][k] = summary(curve)
        s = res["fit"][k]
        print("fit", k, "misses@1/min", s["misses_at_1_per_min"], "of", s["n"], "phantoms@18%", s["phantoms_at_18pct"],
              "default", s["default_035"]["missed"], s["default_035"]["wrong"], round(s["default_035"]["phantoms_per_min"], 2), flush=True)

    # 2. loss per channel on all training tokens (float student, logits from the streaming run)
    for k, (ck, d) in STUDENTS.items():
        tot = {"soft": np.zeros(9), "floor": np.zeros(9), "hard": np.zeros(9), "hard_n": np.zeros(9), "n": 0}
        for ds in sets:
            p = L.get(ds)
            lg = M.run_stream(load(ck, d), p.emg.float())
            n = lg.shape[1]
            ok = torch.from_numpy(p.train_ok[:n])
            s = p.soft[:, :n][:, ok]
            z = lg[:, ok]
            tot["soft"] += F.binary_cross_entropy_with_logits(z, s, reduction="none").sum(1).numpy()
            tot["floor"] += F.binary_cross_entropy(s.clamp(1e-6, 1 - 1e-6), s, reduction="none").sum(1).numpy()
            m = p.hard_mask[:, :n][:, ok]
            tot["hard"] += (F.binary_cross_entropy_with_logits(z, p.labels[:, :n][:, ok], reduction="none") * m).sum(1).numpy()
            tot["hard_n"] += m.sum(1).numpy()
            tot["n"] += int(ok.sum())
        per = {g: dict(soft=tot["soft"][i] / tot["n"], floor=tot["floor"][i] / tot["n"],
                       excess=(tot["soft"][i] - tot["floor"][i]) / tot["n"], hard=tot["hard"][i] / max(1, tot["hard_n"][i]))
               for i, g in enumerate(C.GESTURES)}
        res["loss"][k] = per
        print(f"\nloss {k}: per channel soft / floor / excess over floor / hard(masked)")
        for g, v in per.items():
            print(f"  {g:15s} {v['soft']:.4f} {v['floor']:.4f} {v['excess']:.4f} {v['hard']:.4f}")
        print("  mean soft", np.mean([v["soft"] for v in per.values()]).round(4),
              "mean floor", np.mean([v["floor"] for v in per.values()]).round(4))
    json.dump(res, open(L.RES_DIR / "fit_check.json", "w"), indent=1, default=float)


if __name__ == "__main__":
    main()
