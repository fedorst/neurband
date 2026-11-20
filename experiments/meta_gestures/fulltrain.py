"""Full-data run: Meta's 80 train / 10 val / 10 test participants (all cross-person).

Steps (each resumable; outputs go to PREP_DIR and RESULTS):
  prepare  teacher logits for every participant (cached), and one compact file per
           participant: EMG float16 [16, T], token labels, label mask and teacher
           targets [9, N]. Done once.
  probe    a few hundred steps of each model size on a few participants, end to end
           (training, val selection, scoring, saving), timed. It prints seconds per
           step and a projected cost for every row in PLAN.
  row      one row of PLAN: train on GPU with the batch assembled on the GPU, keep the
           checkpoint with the best val loss, then score val and test participants.
           The detection threshold is chosen on val (fewest misses + wrong commands
           at <= 1 phantom per minute) and reported on test.

The decision rule is in RESULTS.md ("Full-data run: decision rule").
"""

from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F

import common as C
import ladder as L
import models as M

PREP_DIR = Path(os.environ.get("PREP_DIR", C.DATA_DIR / "prep"))
WIN = L.WIN  # 200 tokens = 4 s
PRICE_PER_HOUR = float(os.environ.get("PRICE_PER_HOUR", 1.24))  # L4 + 8 cores + 32 GiB on Modal


@dataclass
class Row:
    name: str
    d: int = 96
    channels: int = 16
    alpha: float = 0.5  # teacher-loss weight; 0 = labels only
    n_train: int = 80  # first n of the sorted train participants (nested subsets)
    seed: int = 0
    max_epochs: int = 60
    patience: int = 8  # epochs without a better val loss before stopping


# In priority order: a budget stop keeps the rows that matter most.
PLAN = [
    Row("s_d96_80"),
    Row("s_d96_10", n_train=10),
    Row("s_d96_20", n_train=20),
    Row("s_d96_40", n_train=40),
    Row("s_d192_80", d=192),
    Row("s_d96_80_labels", alpha=0.0),
    Row("s_d96_80_8ch", channels=8),
    Row("s_d96_80_seed1", seed=1),
]


def splits():
    """(train, val, test) dataset names present on disk, train sorted for nested subsets."""
    have = set(C.available_datasets())
    c = C.corpus()
    pick = lambda s: [d for d in sorted(c[c.split == s].dataset.unique()) if d in have]
    return pick("train"), pick("val"), pick("test")


# ---------------------------------------------------------------- prepare


def prepare_all(device="cpu", log=print):
    L.setup("meta", device)
    PREP_DIR.mkdir(parents=True, exist_ok=True)
    tr, va, te = splits()
    net = C.load_teacher().to(device)
    total = dict(train_hours=0.0, emg_bytes=0, tokens=0)
    for ds in tr + va + te:
        out = PREP_DIR / f"{ds}.npz"
        if out.exists():
            z = np.load(out)
            n_tok = z["labels"].shape[1]
        else:
            t0 = time.time()
            C.teacher_cache(C.load_recording(ds), net)
            p = L.prepare(ds)
            np.savez(out, emg=p.emg.numpy().astype(np.float16), labels=p.labels.numpy().astype(np.uint8),
                     hard_mask=p.hard_mask.numpy().astype(np.uint8), soft=p.soft.numpy().astype(np.float16))
            n_tok = p.labels.shape[1]
            log(f"prepared {ds} {n_tok / 50 / 60:.1f} min in {time.time() - t0:.0f}s")
        if ds in tr:
            total["train_hours"] += n_tok / 50 / 3600
            total["emg_bytes"] += n_tok * 40 * 16 * 2
            total["tokens"] += n_tok
    log(f"train set: {total['train_hours']:.1f} h, EMG float16 {total['emg_bytes'] / 1e9:.1f} GB, {total['tokens']} tokens")
    return total


# ---------------------------------------------------------------- GPU-resident data


class TokenData:
    """All training participants concatenated. EMG [C, T] float16 and token arrays [9, N]
    live on `device`; a batch is gathered by index on that device."""

    def __init__(self, datasets, channels, device, max_gpu_bytes=16e9):
        ch = L.channel_idx(channels)
        ns = [np.load(PREP_DIR / f"{ds}.npz")["labels"].shape[1] for ds in datasets]
        n_tot = sum(ns)
        # EMG on the GPU when it fits, else in CPU RAM with batches copied over
        self.store = device if n_tot * 40 * 16 * 2 <= max_gpu_bytes else "cpu"
        self.emg16 = torch.empty(16, n_tot * 40, dtype=torch.float16, device=self.store)
        self.labels = torch.empty(9, n_tot, dtype=torch.uint8, device=device)
        self.hard_mask = torch.empty(9, n_tot, dtype=torch.uint8, device=device)
        self.soft = torch.empty(9, n_tot, dtype=torch.float16, device=device)
        starts, off = [], 0
        for ds, n in zip(datasets, ns):  # filled in place: CPU memory peaks at one participant
            z = np.load(PREP_DIR / f"{ds}.npz")
            self.emg16[:, off * 40 : (off + n) * 40] = torch.from_numpy(z["emg"][:, : n * 40])
            self.labels[:, off : off + n] = torch.from_numpy(z["labels"])
            self.hard_mask[:, off : off + n] = torch.from_numpy(z["hard_mask"])
            self.soft[:, off : off + n] = torch.from_numpy(z["soft"])
            starts.append(torch.arange(off, off + n - WIN))  # windows never cross participants
            off += n
        self.ch = torch.tensor(ch, device=device)
        self.starts = torch.cat(starts).to(device)
        self.device = device
        self.t_idx = torch.arange(WIN * 40, device=self.store)
        self.k_idx = torch.arange(WIN, device=device)

    def batch(self, bs, gen, augment=True):
        s = self.starts[torch.randint(len(self.starts), (bs,), device=self.device, generator=gen)]
        cols = s.to(self.store)[:, None] * 40 + self.t_idx  # [B, WIN*40]
        x = self.emg16[:, cols].permute(1, 0, 2).to(self.device, non_blocking=True).float()  # [B, 16, WIN*40]
        if augment:  # rotate the band by -2..2 electrodes, then pick channels; random gain
            r = torch.randint(-2, 3, (bs,), device=self.device, generator=gen)
            rows = (torch.arange(16, device=self.device)[None] - r[:, None]) % 16
            x = torch.gather(x, 1, rows[:, :, None].expand(-1, -1, x.shape[2]))
            x = x * torch.exp(0.15 * torch.randn(bs, 1, 1, device=self.device, generator=gen))
        x = x[:, self.ch]
        k = s[:, None] + self.k_idx
        g = lambda a: a[:, k].permute(1, 0, 2).float()
        return x, g(self.labels), g(self.hard_mask), g(self.soft)


def loss_fn(out, y, m, sft, alpha):
    hard = (F.binary_cross_entropy_with_logits(out, y, reduction="none") * m).sum() / m.sum().clamp(min=1)
    sm = torch.ones_like(m)
    sm[:, L.REL_IDX] = m[:, L.REL_IDX]  # teacher loss on release channels only while pressed
    soft = (F.binary_cross_entropy_with_logits(out, sft, reduction="none") * sm).sum() / sm.sum().clamp(min=1)
    return (1 - alpha) * hard + alpha * soft


def train_row(row: Row, train, val, device, steps_per_epoch, bs=256, max_steps=None, log=print):
    torch.manual_seed(row.seed)
    gen = torch.Generator(device=device).manual_seed(row.seed)
    data = TokenData(train[: row.n_train], row.channels, device)
    vdata = TokenData(val, row.channels, device)
    vgen = torch.Generator(device=device).manual_seed(1234)
    vbatches = [vdata.batch(bs, vgen, augment=False) for _ in range(8)]  # fixed val windows
    model = M.build("tcn", row.channels, row.d).to(device)
    opt = torch.optim.AdamW(model.parameters(), lr=2e-3, weight_decay=1e-2)
    total = row.max_epochs * steps_per_epoch
    sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=2e-3, total_steps=total, pct_start=0.1)
    amp = dict(device_type="cuda", dtype=torch.bfloat16) if device == "cuda" else dict(device_type="cpu", enabled=False)
    best, best_state, best_ep, history, t0, step = 1e9, None, -1, [], time.time(), 0
    for ep in range(row.max_epochs):
        model.train()
        for _ in range(steps_per_epoch):
            x, y, m, sft = data.batch(bs, gen)
            with torch.autocast(**amp):
                out = model(x)
            loss = loss_fn(out.float(), y, m, sft, row.alpha)
            opt.zero_grad(set_to_none=True)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step()
            sched.step()
            step += 1
            if max_steps and step >= max_steps:
                break
        model.eval()
        with torch.no_grad(), torch.autocast(**amp):
            vl = float(np.mean([loss_fn(model(x).float(), y, m, s, row.alpha).item() for x, y, m, s in vbatches]))
        history.append(dict(epoch=ep + 1, val_loss=vl, train_loss=float(loss.item()), seconds=time.time() - t0))
        log(f"{row.name} epoch {ep + 1} val {vl:.4f} {time.time() - t0:.0f}s")
        if vl < best:
            best, best_ep = vl, ep + 1
            best_state = {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}
        if ep + 1 - best_ep >= row.patience or (max_steps and step >= max_steps):
            break
    model.load_state_dict(best_state)
    still_improving = best_ep == len(history) and len(history) == row.max_epochs
    return model.cpu().eval(), dict(history=history, best_epoch=best_ep, epochs_run=len(history),
                                    still_improving_at_end=still_improving, steps=step,
                                    seconds=time.time() - t0)


# ---------------------------------------------------------------- scoring


def sweep_curve(outputs, sets):
    from sweep import THRESHOLDS, row as srow

    return [srow(L.score(outputs, sets, t, n_boot=0), t) for t in THRESHOLDS]


def operating_point(val_curve, test_curve):
    """Threshold chosen on val (<= 1 phantom per minute, fewest misses + wrong), read on test."""
    ok = [r for r in val_curve if r["phantoms_per_min"] <= 1.0 + 1e-9]
    pick = min(ok, key=lambda r: (r["missed"] + r["wrong"], r["threshold"])) if ok else max(val_curve, key=lambda r: r["threshold"])
    t = pick["threshold"]
    test = next(r for r in test_curve if r["threshold"] == t)
    return dict(threshold=t, val=pick, test=test)


def score_outputs(outs_val, outs_test, val, test):
    vc, tc = sweep_curve(outs_val, val), sweep_curve(outs_test, test)
    meta = L.score(outs_test, test)  # Meta's protocol at 0.35, with bootstrap
    return dict(val_curve=vc, test_curve=tc, operating_point=operating_point(vc, tc),
                test_at_035={k: meta[k] for k in ("cler", "cler_ci95", "cler_dataset_mean", "cler_per_dataset",
                                                  "missed", "wrong_class", "false_per_min", "per_class", "n_events")})


def score_teacher(val, test):
    return score_outputs(L.teacher_outputs(val), L.teacher_outputs(test), val, test)


def score_student(model, row, val, test):
    import deploy_eval as D

    res = dict(float=score_outputs(L.student_outputs(model, val, row.channels), L.student_outputs(model, test, row.channels), val, test))
    q = D.quantize(model, D.calibration_windows(val, L.channel_idx(row.channels)))
    res["int8"] = score_outputs(L.student_outputs(q, val, row.channels, D.int8_runner),
                                L.student_outputs(q, test, row.channels, D.int8_runner), val, test)
    res["int8_bytes"] = D.weight_bytes(model)["total"]
    return res


def run_row(row: Row, device="cuda", steps_per_epoch=180, max_steps=None, log=print):
    out = L.RES_DIR / f"full_{row.name}.json"
    if out.exists():
        log(f"{row.name}: already done")
        return json.load(open(out))
    L.setup("meta", device)
    tr, va, te = splits()
    model, info = train_row(row, tr, va, device, steps_per_epoch, max_steps=max_steps, log=log)
    torch.save(model.state_dict(), L.CKPT_DIR / f"full_{row.name}.pt")
    res = dict(row=row.__dict__, params=M.n_params(model), macs_per_s=50 * model.macs_per_token(),
               train=info, **score_student(model, row, va, te))
    L.RES_DIR.mkdir(parents=True, exist_ok=True)
    json.dump(res, open(out, "w"), indent=1, default=float)
    op = res["int8"]["operating_point"]
    log(f"{row.name}: int8 test misses {op['test']['missed']}/{op['test']['n']} at {op['test']['phantoms_per_min']:.2f} "
        f"phantoms/min (threshold {op['threshold']} from val); CLER@0.35 {res['float']['test_at_035']['cler']:.3f}")
    return res


def run_teacher(log=print):
    out = L.RES_DIR / "full_teacher.json"
    if out.exists():
        return json.load(open(out))
    L.setup("meta", "cpu")
    _, va, te = splits()
    res = score_teacher(va, te)
    L.RES_DIR.mkdir(parents=True, exist_ok=True)
    json.dump(res, open(out, "w"), indent=1, default=float)
    op = res["operating_point"]
    log(f"teacher: test misses {op['test']['missed']}/{op['test']['n']} at {op['test']['phantoms_per_min']:.2f} phantoms/min; "
        f"CLER@0.35 per-dataset mean {res['test_at_035']['cler_dataset_mean']:.3f} (published 0.16 to 0.18)")
    return res


def probe(device="cuda", n_train=4, steps=150, log=print):
    """Time each model size on a few participants, end to end, and project the plan's cost."""
    L.setup("meta", device)
    tr, va, te = splits()
    timing = {}
    for d, ch in ((96, 16), (192, 16), (96, 8)):
        row = Row(f"probe_d{d}_{ch}ch", d=d, channels=ch, n_train=n_train, max_epochs=2)
        t0 = time.time()
        model, info = train_row(row, tr, va[:2], device, steps_per_epoch=steps // 2, log=log)
        timing[(d, ch)] = info["seconds"] / info["steps"]
        log(f"probe d={d} {ch}ch: {timing[(d, ch)] * 1000:.0f} ms/step, train {time.time() - t0:.0f}s")
    t0 = time.time()
    score_student(model, row, va[:2], te[:2])
    score_s_per_user = (time.time() - t0) / 4
    full = prepare_stats()
    steps_per_epoch = max(1, int(full["train_hours"] * 3600 / 4 / 256))  # one pass over the training EMG
    plan_cost = []
    for r in PLAN:
        frac = r.n_train / max(1, len(tr))
        spe = max(1, int(steps_per_epoch * frac))
        hours = (timing[(r.d, r.channels)] * spe * r.max_epochs + score_s_per_user * (len(va) + len(te)) * 2) / 3600
        plan_cost.append(dict(row=r.name, steps_per_epoch=spe, max_hours=hours, max_usd=hours * PRICE_PER_HOUR))
        log(f"  {r.name:18s} at most {hours:.2f} h, ${hours * PRICE_PER_HOUR:.2f} (early stopping makes it less)")
    tot = sum(p["max_usd"] for p in plan_cost)
    log(f"plan at most ${tot:.2f} at ${PRICE_PER_HOUR}/h")
    res = dict(price_per_hour=PRICE_PER_HOUR, ms_per_step={f"d{d}_{c}ch": v * 1000 for (d, c), v in timing.items()}, score_s_per_user=score_s_per_user,
               steps_per_epoch_full=steps_per_epoch, plan=plan_cost, plan_max_usd=tot, **full)
    L.RES_DIR.mkdir(parents=True, exist_ok=True)
    json.dump(res, open(L.RES_DIR / "full_probe.json", "w"), indent=1, default=float)
    return res


def prepare_stats():
    tr, _, _ = splits()
    toks = sum(np.load(PREP_DIR / f"{ds}.npz", mmap_mode="r")["labels"].shape[1] for ds in tr)
    return dict(train_hours=toks / 50 / 3600, train_emg_gb=toks * 40 * 16 * 2 / 1e9)
