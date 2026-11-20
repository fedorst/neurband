"""Steps d and e on a trained student: simulated int8 quantization and the activity gate.

int8 (simulated): weights symmetric per output channel; the input of every matrix
multiply (Linear, Conv1d, GRU input and hidden state, attention q/k/v) is rounded to
int8 with a per-tensor scale calibrated on training tokens. LayerNorm, softmax,
sigmoid and tanh stay in float (on the band they would be lookup tables or float on
the M33's FPU).

Gate: a per-token energy (mean |x| over 16 channels and 40 samples, 640 adds per
token) is compared with k times the participant's 10th-percentile training energy.
The gate stays awake for `hang` seconds after the last token above threshold. On
wake the student starts from zero state and first reads a pre-roll buffer of
`preroll` ms. Outputs while asleep are zero.
"""

from __future__ import annotations

import argparse
import copy

import numpy as np
import torch
import torch.nn.functional as F
from torch import nn

import common as C
import ladder as L
import models as M


# ---------------------------------------------------------------- int8 simulation


def fq(x: torch.Tensor, amax: float) -> torch.Tensor:
    s = max(amax, 1e-8) / 127.0
    return torch.clamp(torch.round(x / s), -127, 127) * s


def fq_weight(w: torch.Tensor) -> torch.Tensor:
    flat = w.reshape(w.shape[0], -1)
    s = flat.abs().amax(1).clamp(min=1e-8) / 127.0
    return (torch.round(flat / s[:, None]) * s[:, None]).reshape(w.shape)


class Calib:
    def __init__(self):
        self.amax: dict[str, float] = {}

    def see(self, key, x):
        v = float(torch.quantile(x.detach().abs().flatten()[:2_000_000].float(), 0.9999))
        self.amax[key] = max(self.amax.get(key, 0.0), v)


def quantize(model: nn.Module, calib_x: list[torch.Tensor]) -> nn.Module:
    q = copy.deepcopy(model).eval()
    cal = Calib()
    mods = {n: m for n, m in q.named_modules() if isinstance(m, (nn.Linear, nn.Conv1d))}
    hooks = [m.register_forward_pre_hook(lambda m, a, n=n: cal.see(n, a[0])) for n, m in mods.items()]
    if model.kind == "gru":
        hooks.append(q.gru.register_forward_pre_hook(lambda m, a: cal.see("gru_in", a[0])))
        hooks.append(q.gru.register_forward_hook(lambda m, a, o: cal.see("gru_out", o[0])))
    with torch.no_grad():
        for x in calib_x:
            q(x[None])
    for h in hooks:
        h.remove()
    with torch.no_grad():
        for n, m in mods.items():
            m.weight.copy_(fq_weight(m.weight))
            m.register_forward_pre_hook(lambda m, a, n=n: (fq(a[0], cal.amax[n]),))
        if model.kind == "gru":
            for name, p in q.gru.named_parameters():
                if name.startswith("weight"):
                    p.copy_(fq_weight(p))
            q.gru_amax = cal.amax["gru_in"]
        if model.kind == "tf":
            for i, blk in enumerate(q.blocks):  # q, k, v enter matmuls: quantize the qkv output
                key = f"blocks.{i}.qkv.out"
                out = []
                hk = blk.qkv.register_forward_hook(lambda m, a, o: out.append(float(torch.quantile(o.abs().flatten()[:2_000_000], 0.9999))))
                for x in calib_x:
                    q(x[None])
                hk.remove()
                amax = max(out)
                blk.qkv.register_forward_hook(lambda m, a, o, amax=amax: fq(o, amax))
    q.quantized = True
    return q


@torch.no_grad()
def gru_int8_stream(model, emg: torch.Tensor) -> torch.Tensor:
    """GRU with int8 inputs and hidden state at every matrix multiply, run layer by layer."""
    z = model.embed(emg[None, :, : emg.shape[1] // 40 * 40])[0]  # [N, d] (embed hooks quantize its input)
    g = model.gru
    for l in range(g.num_layers):
        wih, whh = getattr(g, f"weight_ih_l{l}"), getattr(g, f"weight_hh_l{l}")
        bih, bhh = getattr(g, f"bias_ih_l{l}"), getattr(g, f"bias_hh_l{l}")
        gi = F.linear(fq(z, model.gru_amax if l == 0 else 1.0), wih, bih)  # [N, 3d]
        d = whh.shape[1]
        h = torch.zeros(d)
        out = torch.empty(z.shape[0], d)
        for t in range(z.shape[0]):
            gh = F.linear(fq(h, 1.0), whh, bhh)  # h lies in [-1, 1], fixed scale 1/127
            r = torch.sigmoid(gi[t, :d] + gh[:d])
            u = torch.sigmoid(gi[t, d : 2 * d] + gh[d : 2 * d])
            n = torch.tanh(gi[t, 2 * d :] + r * gh[2 * d :])
            h = (1 - u) * n + u * h
            out[t] = h
        z = out
    return model.head(model.ln(z)).T


def int8_runner(model, emg):
    if model.kind == "gru":
        return gru_int8_stream(model, emg)
    return M.run_stream(model, emg)


def weight_bytes(model) -> dict:
    """int8 for every weight matrix, int32 for biases, float32 for LayerNorm."""
    w8 = b32 = ln = 0
    for n, p in model.named_parameters():
        if ".ln" in n or n.startswith("ln") or "embed.ln" in n:
            ln += p.numel() * 4
        elif n.endswith("bias") or "bias_" in n:
            b32 += p.numel() * 4
        else:
            w8 += p.numel()
    return dict(int8_weights=w8, int32_bias=b32, float_layernorm=ln, total=w8 + b32 + ln)


def state_bytes(model, preroll_ms) -> dict:
    d = model.d
    if model.kind == "gru":
        st = model.layers * d
    elif model.kind == "tf":
        st = model.layers * model.window * 2 * d  # K and V cache, int8
    else:
        st = (model.k - 1) * sum(model.dil) * d
    buf = int(preroll_ms / 1000 * C.FS) * 16 * 2  # int16 samples, 16 channels
    return dict(model_state_int8=st, sample_buffer_int16=buf, activations_scratch=4 * 4 * d * 4)


# ---------------------------------------------------------------- gate


def token_energy(emg: torch.Tensor) -> np.ndarray:
    n = emg.shape[1] // 40
    return emg[:, : n * 40].abs().reshape(emg.shape[0], n, 40).mean((0, 2)).numpy()


def gate_mask(e: np.ndarray, thr: float, hang_tok: int) -> np.ndarray:
    above = e > thr
    on = np.zeros_like(above)
    last = -10**9
    for i, a in enumerate(above):
        if a:
            last = i
        on[i] = i - last <= hang_tok
    return on


def segments(on: np.ndarray, pre_tok: int):
    """Awake intervals [start, end) in tokens, each extended back by the pre-roll."""
    segs, i, n = [], 0, len(on)
    while i < n:
        if on[i]:
            j = i
            while j < n and on[j]:
                j += 1
            segs.append((max(0, i - pre_tok), j, i))
            i = j
        else:
            i += 1
    merged = []
    for s, e, w in segs:
        if merged and s <= merged[-1][1]:  # buffer reaches back into the last awake period: keep state
            merged[-1] = (merged[-1][0], e, merged[-1][2])
        else:
            merged.append((s, e, w))
    return merged


def gate_features(emg: torch.Tensor) -> torch.Tensor:
    """Per token: log mean |x| per channel, and its causal mean over the last 5 tokens. [N, 2C]"""
    n = emg.shape[1] // 40
    f = torch.log(1e-2 + emg[:, : n * 40].abs().reshape(emg.shape[0], n, 40).mean(2)).T  # [N, C]
    c = torch.cumsum(F.pad(f, (0, 0, 5, 0)), 0)
    return torch.cat([f, (c[5:] - c[:-5]) / 5], 1)


class LearnedGate(nn.Module):
    """Tiny always-on detector: 2C -> 16 -> 1 MLP on per-channel log energies.
    Trained to be on within 300 ms of any prompt. About 16*40 adds, 16 logs and
    (2C*16 + 16) MACs per token."""

    def __init__(self, c):
        super().__init__()
        self.net = nn.Sequential(nn.Linear(2 * c, 16), nn.ReLU(), nn.Linear(16, 1))

    def forward(self, f):
        return self.net(f)[:, 0]


def train_gate(sets, n_ch, seed=0) -> LearnedGate:
    torch.manual_seed(seed)
    ch = L.channel_idx(n_ch)
    X, Y = [], []
    for ds in sets:
        p = L.get(ds)
        f = gate_features(p.emg[ch].float())
        n = f.shape[0]
        tt = p.tok_time[:n]
        y = np.zeros(n, np.float32)
        for t in p.rec.prompts.time:
            y[(tt >= t - 0.3) & (tt < t + 0.3)] = 1
        use = p.train_ok[:n] & (p.hard_mask[0, :n].numpy() > 0)
        X.append(f[use]); Y.append(torch.from_numpy(y[use]))
    X, Y = torch.cat(X), torch.cat(Y)
    g = LearnedGate(len(ch))
    opt = torch.optim.Adam(g.parameters(), 1e-2)
    for i in range(400):
        idx = torch.randint(len(X), (8192,))
        loss = F.binary_cross_entropy_with_logits(g(X[idx]), Y[idx])
        opt.zero_grad(); loss.backward(); opt.step()
    g.eval()
    return g


GATE = {}


@torch.no_grad()
def gated_outputs(model, ds, n_ch, k, hang_s, preroll_ms, runner):
    """k > 1: energy gate at k x the 10th-percentile training energy.
    k < 1: learned gate, awake while its probability exceeds k."""
    p = L.get(ds)
    emg = p.emg[L.channel_idx(n_ch)].float()
    e = token_energy(emg)
    if k >= 1:
        on = gate_mask(e, k * np.percentile(e[p.train_ok], 10), int(hang_s * 50))
    else:
        on = gate_mask(torch.sigmoid(GATE["g"](gate_features(emg))).numpy(), k, int(hang_s * 50))
    segs = segments(on, int(preroll_ms / 20))
    n = len(e)
    logits = torch.full((9, n), -30.0)
    awake = np.zeros(n, bool)
    for s, en, _ in segs:
        logits[:, s:en] = runner(model, emg[:, s * 40 : en * 40])
        awake[s:en] = True
    return C.sigmoid(logits.numpy()), p.tok_time[:n], awake, len(segs)


def gate_stats(awake_by_ds, nsegs, datasets):
    out = {}
    for key in ("gesture", "null"):
        tot = on = 0
        for ds in datasets:
            p = L.get(ds)
            for a, b in p.tests[key]:
                sel = (p.tok_time >= a) & (p.tok_time < b)
                tot += sel.sum()
                on += awake_by_ds[ds][sel].sum()
        out[f"awake_frac_{key}"] = on / tot
    minutes = sum(len(L.get(ds).tok_time) for ds in datasets) / 50 / 60
    out["awake_frac_all"] = sum(a.sum() for a in awake_by_ds.values()) / sum(len(a) for a in awake_by_ds.values())
    out["wakes_per_min"] = nsegs / minutes
    return out


def calibration_windows(train_sets, ch) -> list[torch.Tensor]:
    """Eight 4 s training windows per participant (at most 12 participants) for int8 scales."""
    calib = []
    for ds in train_sets[:12]:
        p = L.get(ds)
        idx = np.where(p.train_ok)[0]
        for s in idx[:: len(idx) // 8][:8]:
            if p.train_ok[s : s + 200].all():
                calib.append(p.emg[ch, s * 40 : (s + 200) * 40].float())
    return calib


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=["int8", "gate"])
    ap.add_argument("--name", required=True, help="trained student checkpoint name")
    ap.add_argument("--kind", default="gru")
    ap.add_argument("--channels", type=int, default=16)
    ap.add_argument("--int8", action="store_true", help="gate: run the int8 model")
    ap.add_argument("--k", type=float, nargs="+", default=[1.5, 2.0, 3.0])
    ap.add_argument("--hang", type=float, default=1.0)
    ap.add_argument("--preroll", type=int, nargs="+", default=[300, 400, 500])
    ap.add_argument("--split", default="stages", choices=["stages", "meta"])
    a = ap.parse_args()
    L.setup(a.split)
    train_sets, sets = L.split_sets()
    model = M.build(a.kind, a.channels)
    model.load_state_dict(torch.load(L.CKPT_DIR / f"{a.name}.pt"))
    model.eval()
    ch = L.channel_idx(a.channels)
    runner = M.run_stream
    if a.what == "int8" or a.int8:
        model = quantize(model, calibration_windows(train_sets, ch))
        runner = int8_runner
    if a.what == "int8":
        r = L.score(L.student_outputs(model, sets, a.channels, runner), sets)
        L.save(a.name + "_int8", dict(row=a.name + "_int8", params=M.n_params(model),
                                      macs_per_token=model.macs_per_token(), macs_per_s=50 * model.macs_per_token(),
                                      weight_bytes=weight_bytes(model), state_bytes=state_bytes(model, 500), **r))
        return
    if min(a.k) < 1:
        GATE["g"] = train_gate(train_sets, a.channels)
    for k in a.k:
        for pre in a.preroll:
            outs, awake, nseg = {}, {}, 0
            for ds in sets:
                pr, tt, aw, ns = gated_outputs(model, ds, a.channels, k, a.hang, pre, runner)
                outs[ds], awake[ds] = (pr, tt), aw
                nseg += ns
            r = L.score(outs, sets)
            g = gate_stats(awake, nseg, sets)
            L.save(f"{a.name}{'_int8' if a.int8 else ''}_gate{'L' if k < 1 else ''}_k{k}_pre{pre}_hang{a.hang}",
                   dict(row="gate", k=k, hang_s=a.hang, preroll_ms=pre, gate_ops_per_s=640 * 50,
                        macs_per_token=model.macs_per_token(), **g, **r))


if __name__ == "__main__":
    main()
