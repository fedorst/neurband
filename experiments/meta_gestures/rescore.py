"""Rescore every saved float student with the final scorer, so all rows of the table
come from one version of ladder.score. Keeps the training log and sizes already stored."""

import json

import torch

import common as C
import ladder as L
import models as M

ROWS = [("b_gru", "gru", 16), ("b_tf", "tf", 16), ("b_tcn", "tcn", 16),
        ("c_gru", "gru", 16), ("c_tf", "tf", 16), ("c_tcn", "tcn", 16),
        ("f_tcn_8ch", "tcn", 8), ("f_gru_8ch", "gru", 8)]


def main():
    L.setup()
    _, sets = L.split_sets()
    for name, kind, ch in ROWS:
        path = L.CKPT_DIR / f"{name}.pt"
        res = L.RES_DIR / f"{name}.json"
        if not path.exists() or not res.exists():
            print("skip", name)
            continue
        m = M.build(kind, ch)
        m.load_state_dict(torch.load(path))
        old = json.load(open(res))
        old.update(L.score(L.student_outputs(m, sets, ch), sets))
        L.save(name, old)
    # leave-one-participant-out: each fold's model scores its own held-out participant
    for kind in ("tcn",):
        name = f"louo_c_{kind}"
        res = L.RES_DIR / f"{name}.json"
        if not res.exists():
            continue
        outs = {}
        for held in sets:
            m = M.build(kind, 16)
            m.load_state_dict(torch.load(L.CKPT_DIR / f"{name}_{held[:28]}.pt"))
            outs.update(L.student_outputs(m, [held], 16))
        old = json.load(open(res))
        old.update(L.score(outs, sets))
        L.save(name, old)


if __name__ == "__main__":
    main()
