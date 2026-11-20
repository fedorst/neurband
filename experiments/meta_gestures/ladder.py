"""Train and evaluate the student ladder on Meta's discrete_gestures data.

Split (primary): each participant has one session, so the held-out set is whole
stages: the 'pinch_release_thumb_swipes_static_arm_in_front' stage (all 9 gestures)
and the 'null' stage closest to 120 s (no prompts), per participant. Training uses
every other part of the pooled recording, with a 4 s margin around held-out stages.
Hard-label loss is masked outside labelled stages (practice stages and gaps have
gestures but no prompts) and kept in the other 'null' stages (all negative).
Split (secondary, --louo): train on two participants, test on the same held-out
stages of the third.
Split (--split meta, for the full data on Modal): Meta's corpus split. Train on the
'train' participants, score the whole pooled recordings of the 'test' participants
and all of their 'null' stages.

Every model runs causally over the whole recording, and only held-out intervals are
scored. Token j covers samples [40j, 40j+40) and is timestamped at sample 40j+39.
"""

from __future__ import annotations

import argparse
import json
import os
import time
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F

import common as C
import models as M
from generic_neuromotor_interface.cler import compute_confusion_matrix

TEST_STAGE = "pinch_release_thumb_swipes_static_arm_in_front"
MARGIN_S = 4.0
WIN = 200  # tokens per training window (4 s)
CKPT_DIR = C.MODEL_DIR / "students"
RES_DIR = Path(os.environ.get("RESULTS", Path(__file__).parent / "results"))
SPLIT = "stages"  # or "meta"
DEVICE = "cpu"
G = C.GESTURES
RELEASE = {"index_release": "index_press", "middle_release": "middle_press"}
REL_IDX = [G.index(r) for r in RELEASE]


# ---------------------------------------------------------------- split and targets


def test_intervals(rec: C.Recording) -> dict[str, list[tuple[float, float]]]:
    if SPLIT == "meta":
        return {"gesture": [(rec.time[0], rec.time[-1] + 1e-3)], "null": C.null_intervals(rec)}
    st = rec.stages
    g = st[st.name == TEST_STAGE].iloc[0]
    nulls = st[st.name == "null"].copy()
    nulls["dur"] = nulls.end - nulls.start
    n = nulls.iloc[(nulls.dur - 120).abs().argmin()]
    return {"gesture": [(g.start, g.end)], "null": [(n.start, n.end)]}


@dataclass
class Prepared:
    rec: C.Recording
    emg: torch.Tensor  # [16, T]
    tok_time: np.ndarray  # [N]
    labels: torch.Tensor  # [9, N] pulses 80-140 ms after each prompt
    hard_mask: torch.Tensor  # [9, N]
    soft: torch.Tensor  # [9, N] teacher probabilities pooled to tokens
    train_ok: np.ndarray  # [N] bool, token may be used for training
    tests: dict


def pool_teacher(lg: np.ndarray, n_tok: int) -> np.ndarray:
    """Teacher output k ends at sample 20+10k, so token j takes k in [4j-2, 4j+1]; max of logits."""
    out = np.full((9, n_tok), -20.0, dtype=np.float32)
    for off in (-2, -1, 0, 1):
        k = 4 * np.arange(n_tok) + off
        ok = (k >= 0) & (k < lg.shape[1])
        out[:, ok] = np.maximum(out[:, ok], lg[:, k[ok]])
    return out


def prepare(dataset: str) -> Prepared:
    rec = C.load_recording(dataset)
    n = len(rec.time) // C.TOKEN
    tt = rec.time[C.TOKEN - 1 :: C.TOKEN][:n]
    lab = np.zeros((9, n), np.float32)
    mask = np.zeros((9, n), np.float32)
    # hard labels count inside labelled stages (with prompts) and all null stages
    for _, s in rec.stages.iterrows():
        has = rec.prompts.time.between(s.start, s.end).any()
        if has or s["name"] == "null":
            mask[:, (tt >= s.start) & (tt < s.end)] = 1.0
    for name, t in zip(rec.prompts.name, rec.prompts.time):
        lab[G.index(name), (tt - t >= 0.08) & (tt - t < 0.14)] = 1.0
    # release channels only count while that finger is pressed
    for rel, press in RELEASE.items():
        pressed = np.zeros(n, bool)
        pr = rec.prompts.sort_values("time")
        tp = pr[pr.name == press].time.values
        trl = pr[pr.name == rel].time.values
        for a in tp:
            nxt = trl[trl > a]
            b = nxt[0] if len(nxt) else a + 2.0
            pressed |= (tt >= a + 0.08) & (tt < b + 0.16)
        mask[G.index(rel)] *= pressed
    soft = C.sigmoid(pool_teacher(C.teacher_cache(rec), n))
    tests = test_intervals(rec)
    ok = np.ones(n, bool)
    if SPLIT == "stages":
        for a, b in (iv for ivs in tests.values() for iv in ivs):
            ok &= ~((tt >= a - MARGIN_S) & (tt < b + MARGIN_S))
    emg = torch.from_numpy(rec.emg[: n * C.TOKEN].T.copy())
    if SPLIT == "meta":
        emg = emg.half()  # 100 participants of float32 would need about 24 GB
        rec.emg = None  # keep only the float16 copy
    return Prepared(rec, emg, tt, torch.from_numpy(lab), torch.from_numpy(mask), torch.from_numpy(soft), ok, tests)


_CACHE: dict[str, Prepared] = {}


def get(dataset: str) -> Prepared:
    if dataset not in _CACHE:
        _CACHE[dataset] = prepare(dataset)
    return _CACHE[dataset]


# ---------------------------------------------------------------- training


def split_sets() -> tuple[list[str], list[str]]:
    """(training datasets, scored datasets)."""
    have = C.available_datasets()
    if SPLIT == "stages":
        return have, have
    c = C.corpus()
    pick = lambda s: [d for d in sorted(c[c.split == s].dataset.unique()) if d in have]
    return pick("train"), pick("test")


def null_test_mask(p: "Prepared") -> np.ndarray:
    """Tokens of the held-out null stage, kept clear of the held-out gesture stage's margin."""
    tt = p.tok_time
    m = np.zeros(len(tt), bool)
    for a, b in p.tests["null"]:
        m |= (tt >= a) & (tt < b)
    for a, b in p.tests["gesture"]:
        m &= ~((tt >= a - MARGIN_S) & (tt < b + MARGIN_S))
    return m


def channel_idx(n_ch: int) -> list[int]:
    return list(range(16)) if n_ch == 16 else list(range(0, 16, 2))


def train(kind: str, alpha: float, n_ch: int, train_sets: list[str], use_test_users_fully: bool,
          epochs: int, steps: int, seed: int = 0, log=print, bs: int = 32, d: int | None = None,
          extra_ok: dict | None = None, mask_soft_release: bool = False) -> torch.nn.Module:
    """extra_ok[dataset] = token mask added to that dataset's allowed training tokens.
    mask_soft_release: the teacher loss on the two release channels counts only while that
    finger is pressed (the same mask as the labels). Meta's release outputs are untrained
    outside that state, and they dominate the teacher loss otherwise."""
    torch.manual_seed(seed)
    rng = np.random.default_rng(seed)
    data = [get(d) for d in train_sets]
    starts = []
    for i, p in enumerate(data):
        ok = np.ones_like(p.train_ok) if use_test_users_fully else p.train_ok
        if extra_ok and train_sets[i] in extra_ok:
            ok = ok | extra_ok[train_sets[i]]
        # a window start is valid when all WIN tokens are allowed
        c = np.concatenate([[0], np.cumsum(~ok)])
        valid = np.where(c[WIN:] - c[:-WIN] == 0)[0]
        starts += [(i, s) for s in valid]
    log(f"train windows available: {len(starts)} starts, {sum(p.train_ok.sum() for p in data) / 50 / 60:.1f} min of tokens")
    model = M.build(kind, n_ch, d).to(DEVICE)
    ch = channel_idx(n_ch)
    opt = torch.optim.AdamW(model.parameters(), lr=2e-3, weight_decay=1e-2)
    total = epochs * steps
    sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=2e-3, total_steps=total, pct_start=0.1)
    t0 = time.time()
    for ep in range(epochs):
        model.train()
        tot = 0.0
        for _ in range(steps):
            pick = rng.integers(len(starts), size=bs)
            xs, ys, ms, ss = [], [], [], []
            for j in pick:
                i, s = starts[j]
                p = data[i]
                x = p.emg[:, s * 40 : (s + WIN) * 40].float()
                x = torch.roll(x, int(rng.integers(-2, 3)), dims=0)[ch] * float(np.exp(rng.normal(0, 0.15)))
                xs.append(x)
                ys.append(p.labels[:, s : s + WIN])
                ms.append(p.hard_mask[:, s : s + WIN])
                ss.append(p.soft[:, s : s + WIN])
            x, y, m, sft = (torch.stack(v).to(DEVICE) for v in (xs, ys, ms, ss))
            out = model(x)
            hard = (F.binary_cross_entropy_with_logits(out, y, reduction="none") * m).sum() / m.sum().clamp(min=1)
            if mask_soft_release:
                sm = torch.ones_like(m)
                sm[:, REL_IDX] = m[:, REL_IDX]
                soft = (F.binary_cross_entropy_with_logits(out, sft, reduction="none") * sm).sum() / sm.sum().clamp(min=1)
            else:
                soft = F.binary_cross_entropy_with_logits(out, sft)
            loss = (1 - alpha) * hard + alpha * soft
            opt.zero_grad()
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step()
            sched.step()
            tot += loss.item()
        log(f"epoch {ep + 1}/{epochs} loss {tot / steps:.4f} {time.time() - t0:.0f}s")
    model.eval()
    return model.cpu()


# ---------------------------------------------------------------- evaluation


def decode(ev):
    """Device-side state machine: a release is accepted only after a press of the
    same finger. Meta's release outputs are untrained outside that state."""
    keep, state = [], None
    for i, (name, t) in enumerate(zip(ev.name, ev.time)):
        if name in RELEASE:
            if state == RELEASE[name]:
                keep.append(i)
                state = None
            continue
        if name in ("index_press", "middle_press"):
            state = name
        keep.append(i)
    return ev.iloc[keep]


def score(outputs: dict[str, tuple[np.ndarray, np.ndarray]], datasets: list[str],
          threshold: float = C.THRESHOLD, n_boot: int = 1000) -> dict:
    """outputs[ds] = (probs [9, n], times [n]). Scores held-out intervals of each dataset."""
    conf: Counter = Counter()
    false_n, null_min, lat, per_class_n = 0, 0.0, [], Counter()
    per_ds = []
    for ds in datasets:
        probs, times = outputs[ds]
        p = get(ds)
        conf_ds: Counter = Counter()
        for a, b in p.tests["gesture"]:
            sel = (times >= a) & (times < b)
            pr = p.rec.prompts[p.rec.prompts.time.between(a, b)].reset_index(drop=True)
            per_class_n.update(pr.name)
            ev = C.detect(probs[:, sel], times[sel], threshold)
            conf_ds.update(compute_confusion_matrix(ev, pr, C.TOLERANCE))
            lat.extend(C.onset_latency(probs[:, sel], times[sel], pr, threshold).tolist())
        conf.update(conf_ds)
        per_ds.append(balanced_cler([k for k, v in conf_ds.items() for _ in range(v)]))
        for a, b in p.tests["null"]:
            sel = (times >= a) & (times < b)
            ev = C.detect(probs[:, sel], times[sel], threshold)
            false_n += len(decode(ev)) if len(ev) else 0
            null_min += (b - a) / 60
    r = summarize(conf, per_class_n, false_n, null_min, np.array(lat), n_boot)
    r["cler_per_dataset"] = per_ds  # Meta's test metric is the mean of these
    r["cler_dataset_mean"] = float(np.nanmean(per_ds))
    return r


def balanced_cler(pairs: list[tuple[str, str | None]]) -> float:
    errs = []
    for g in set(gt for gt, _ in pairs):
        preds = [pd for gt, pd in pairs if gt == g and pd is not None]
        if preds:
            errs.append(1 - sum(pd == g for pd in preds) / len(preds))
    return float(np.mean(errs)) if errs else float("nan")


def summarize(conf, per_class_n, false_n, null_min, lat, n_boot=1000) -> dict:
    pairs = [k for k, v in conf.items() for _ in range(v)]
    rng = np.random.default_rng(0)
    arr = np.array(pairs, dtype=object)
    boots = [float("nan")] if n_boot == 0 else [balanced_cler([tuple(x) for x in arr[rng.integers(len(arr), size=len(arr))]]) for _ in range(n_boot)]
    n_events = len(pairs)
    missed = sum(v for (gt, pd), v in conf.items() if pd is None)
    wrong = sum(v for (gt, pd), v in conf.items() if pd is not None and pd != gt)
    per_class = {}
    for g in G:
        tot = sum(v for (gt, pd), v in conf.items() if gt == g and pd is not None)
        per_class[g] = dict(n=int(per_class_n[g]), err=(1 - conf[(g, g)] / tot) if tot else None,
                            missed=int(conf[(g, None)]), wrong=int(tot - conf[(g, g)]))
    return dict(cler=balanced_cler(pairs), cler_ci95=[float(np.percentile(boots, 2.5)), float(np.percentile(boots, 97.5))],
                n_events=n_events, missed=int(missed), missed_frac=missed / max(1, n_events), wrong_class=int(wrong),
                false=int(false_n), null_min=float(null_min), false_per_min=false_n / max(1e-9, null_min),
                median_latency_ms=float(np.nanmedian(lat) * 1000), per_class=per_class)


def teacher_outputs(datasets, pooled50=False):
    out = {}
    for ds in datasets:
        p = get(ds)
        lg = C.teacher_cache(p.rec)
        if pooled50:
            out[ds] = (C.sigmoid(pool_teacher(lg, len(p.tok_time))), p.tok_time)
        else:
            out[ds] = (C.sigmoid(lg), C.teacher_times(p.rec, lg.shape[1]))
    return out


def student_outputs(model, datasets, n_ch, runner=None):
    runner = runner or M.run_stream
    out = {}
    for ds in datasets:
        p = get(ds)
        lg = runner(model, p.emg[channel_idx(n_ch)].float())
        out[ds] = (C.sigmoid(lg.numpy()), p.tok_time[: lg.shape[1]])
    return out


def save(name, d):
    RES_DIR.mkdir(exist_ok=True)
    json.dump(d, open(RES_DIR / f"{name}.json", "w"), indent=1, default=float)
    print(name, {k: v for k, v in d.items() if k not in ("per_class", "log")}, flush=True)


def setup(split: str = "stages", device: str = "cpu"):
    global SPLIT, DEVICE
    SPLIT, DEVICE = split, device
    torch.set_num_threads(int(os.environ.get("THREADS", 4)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=["teacher", "student"])
    ap.add_argument("--kind", default="gru")
    ap.add_argument("--alpha", type=float, default=0.5, help="weight of the teacher loss (0 = labels only)")
    ap.add_argument("--channels", type=int, default=16)
    ap.add_argument("--epochs", type=int, default=30)
    ap.add_argument("--steps", type=int, default=100)
    ap.add_argument("--louo", action="store_true")
    ap.add_argument("--name", required=True)
    ap.add_argument("--split", default="stages", choices=["stages", "meta"])
    ap.add_argument("--device", default="cpu")
    ap.add_argument("--batch", type=int, default=32)
    ap.add_argument("--d", type=int, default=None, help="student width (default 96)")
    ap.add_argument("--mask-soft-release", action="store_true",
                    help="teacher loss on release channels only while the finger is pressed")
    ap.add_argument("--null-rotation", action="store_true",
                    help="one model per person, also trained on the other people's held-out null stages")
    a = ap.parse_args()
    setup(a.split, a.device)
    train_sets, sets = split_sets()
    if a.what == "teacher":
        net = C.load_teacher().to(DEVICE)
        for ds in sorted(set(train_sets) | set(sets)):  # fill the teacher cache once, on the GPU if there is one
            C.teacher_cache(C.load_recording(ds), net)
        save(a.name + "_200hz", dict(row=a.name, **score(teacher_outputs(sets), sets)))
        save(a.name + "_50hz", dict(row=a.name, **score(teacher_outputs(sets, pooled50=True), sets)))
        return
    CKPT_DIR.mkdir(parents=True, exist_ok=True)
    log_lines = []

    def log(s):
        print(s, flush=True)
        log_lines.append(s)

    if a.null_rotation:
        outs = {}
        for held in sets:
            extra = {ds: null_test_mask(get(ds)) for ds in sets if ds != held}
            model = train(a.kind, a.alpha, a.channels, train_sets, False, a.epochs, a.steps, log=log,
                          bs=a.batch, d=a.d, extra_ok=extra)
            torch.save(model.state_dict(), CKPT_DIR / f"{a.name}_{held[:28]}.pt")
            outs.update(student_outputs(model, [held], a.channels))
    elif not a.louo:
        model = train(a.kind, a.alpha, a.channels, train_sets, False, a.epochs, a.steps, log=log, bs=a.batch, d=a.d,
                      mask_soft_release=a.mask_soft_release)
        torch.save(model.state_dict(), CKPT_DIR / f"{a.name}.pt")
        outs = student_outputs(model, sets, a.channels)
    else:
        outs = {}
        for held in sets:
            model = train(a.kind, a.alpha, a.channels, [s for s in sets if s != held], True, a.epochs, a.steps, log=log)
            torch.save(model.state_dict(), CKPT_DIR / f"{a.name}_{held[:28]}.pt")
            outs.update(student_outputs(model, [held], a.channels))
    r = score(outs, sets)
    save(a.name, dict(row=a.name, kind=a.kind, alpha=a.alpha, channels=a.channels, d=a.d, mask_soft_release=a.mask_soft_release, params=M.n_params(model),
                      macs_per_token=model.macs_per_token(), macs_per_s=model.macs_per_token() * 50, log=log_lines, **r))


if __name__ == "__main__":
    main()
