"""Student models for the band. All are causal and stream one token per 20 ms.

Input  x: [B, C, T] raw EMG at 2 kHz, T a multiple of 40 (C = 16 or 8).
Tokens  : [B, N, C*40] with N = T/40, one per 20 ms patch covering every channel.
Embed   : Reinhard compression, Linear(C*40 -> d), ReLU, Linear(d -> d), LayerNorm -> [B, N, d].
Output  : logits [B, 9, N], one per token, timestamped at the token's last sample.
"""

from __future__ import annotations

import math

import torch
import torch.nn.functional as F
from torch import nn

TOKEN = 40


class Embed(nn.Module):
    def __init__(self, c: int, d: int):
        super().__init__()
        self.c = c
        self.proj = nn.Linear(c * TOKEN, d)  # learned filter bank over the 20 ms patch
        self.mix = nn.Linear(d, d)  # after ReLU, so tokens carry signal amplitude
        self.ln = nn.LayerNorm(d)

    def forward(self, x):  # [B, C, T]
        B, C, T = x.shape
        x = 64.0 * x / (32.0 + x.abs())  # same compression as Meta's model
        x = x.view(B, C, T // TOKEN, TOKEN).permute(0, 2, 1, 3).reshape(B, T // TOKEN, C * TOKEN)
        return self.ln(self.mix(F.relu(self.proj(x))))  # [B, N, d]


class GRUStudent(nn.Module):
    kind = "gru"

    def __init__(self, c=16, d=96, layers=4, n_out=9):
        super().__init__()
        self.d, self.layers = d, layers
        self.embed = Embed(c, d)
        self.gru = nn.GRU(d, d, layers, batch_first=True, dropout=0.1)
        self.ln = nn.LayerNorm(d)
        self.head = nn.Linear(d, n_out)

    def forward(self, x, h=None, return_state=False):
        z, h = self.gru(self.embed(x), h)
        y = self.head(self.ln(z)).transpose(1, 2)
        return (y, h) if return_state else y

    def macs_per_token(self, window=None):
        d, c = self.d, self.embed.c
        return c * TOKEN * d + d * d + self.layers * 3 * d * (2 * d) + d * 9


def alibi_slopes(h):
    return torch.tensor([2 ** (-8 * (i + 1) / h) for i in range(h)])


class Block(nn.Module):
    def __init__(self, d, heads, ff):
        super().__init__()
        self.h = heads
        self.ln1, self.ln2 = nn.LayerNorm(d), nn.LayerNorm(d)
        self.qkv = nn.Linear(d, 3 * d)
        self.o = nn.Linear(d, d)
        self.ff1, self.ff2 = nn.Linear(d, ff), nn.Linear(ff, d)
        self.drop = nn.Dropout(0.1)

    def forward(self, x, bias):  # x [B, N, d], bias [H, N, N] (-inf outside the band)
        B, N, d = x.shape
        q, k, v = self.qkv(self.ln1(x)).view(B, N, 3, self.h, d // self.h).permute(2, 0, 3, 1, 4)
        a = (q @ k.transpose(-1, -2)) / math.sqrt(d // self.h) + bias
        a = self.drop(a.softmax(-1))
        x = x + self.o((a @ v).transpose(1, 2).reshape(B, N, d))
        return x + self.ff2(self.drop(F.relu(self.ff1(self.ln2(x)))))


class TransformerStudent(nn.Module):
    """Causal transformer with banded attention (each token sees the previous
    `window` tokens) and ALiBi relative positions, so a KV cache of `window`
    tokens per layer streams exactly what training saw."""

    kind = "tf"

    def __init__(self, c=16, d=96, layers=4, heads=4, ff=192, window=32, n_out=9):
        super().__init__()
        self.d, self.layers, self.window, self.ff = d, layers, window, ff
        self.embed = Embed(c, d)
        self.blocks = nn.ModuleList(Block(d, heads, ff) for _ in range(layers))
        self.ln = nn.LayerNorm(d)
        self.head = nn.Linear(d, n_out)
        self.register_buffer("slopes", alibi_slopes(heads), persistent=False)

    def bias(self, n, device):
        i = torch.arange(n, device=device)
        dist = (i[:, None] - i[None, :]).float()
        band = (dist >= 0) & (dist < self.window)
        b = -self.slopes.to(device)[:, None, None] * dist[None]
        return b.masked_fill(~band[None], float("-inf"))

    def forward(self, x):
        z = self.embed(x)
        bias = self.bias(z.shape[1], z.device)
        for blk in self.blocks:
            z = blk(z, bias)
        return self.head(self.ln(z)).transpose(1, 2)

    def receptive_tokens(self):
        return self.layers * (self.window - 1) + 1

    def macs_per_token(self, window=None):
        d, c, w = self.d, self.embed.c, self.window
        per_layer = 3 * d * d + d * d + 2 * d * self.ff + 2 * w * d  # projections + QK^T + AV over the cache
        return c * TOKEN * d + d * d + self.layers * per_layer + d * 9


class TCNStudent(nn.Module):
    """Causal dilated conv net over tokens. The body uses only Conv1d, ReLU and
    adds, which are on the Axon NPU's operator list. The embedding's compression
    and LayerNorm, and the dilation, still need checking with the Axon compiler."""

    kind = "tcn"

    def __init__(self, c=16, d=96, dilations=(1, 2, 4, 8, 16, 32), k=3, n_out=9):
        super().__init__()
        self.d, self.k, self.dil = d, k, dilations
        self.embed = Embed(c, d)
        self.convs = nn.ModuleList(nn.Conv1d(d, d, k, dilation=r) for r in dilations)
        self.mix = nn.ModuleList(nn.Conv1d(d, d, 1) for _ in dilations)
        self.drop = nn.Dropout(0.1)
        self.head = nn.Conv1d(d, n_out, 1)

    def forward(self, x):
        z = self.embed(x).transpose(1, 2)  # [B, d, N]
        for conv, mix, r in zip(self.convs, self.mix, self.dil):
            y = F.relu(conv(F.pad(z, ((self.k - 1) * r, 0))))
            z = z + mix(self.drop(y))
        return self.head(F.relu(z))

    def receptive_tokens(self):
        return 1 + (self.k - 1) * sum(self.dil)

    def macs_per_token(self, window=None):
        d, c = self.d, self.embed.c
        return c * TOKEN * d + d * d + len(self.dil) * (self.k * d * d + d * d) + d * 9


def build(kind: str, c: int = 16, d: int | None = None) -> nn.Module:
    cls = {"gru": GRUStudent, "tf": TransformerStudent, "tcn": TCNStudent}[kind]
    return cls(c=c) if d is None else cls(c=c, d=d)


def n_params(m: nn.Module) -> int:
    return sum(p.numel() for p in m.parameters())


@torch.no_grad()
def run_stream(model: nn.Module, emg: torch.Tensor, chunk_tokens: int = 2048) -> torch.Tensor:
    """Run a student over a long recording [C, T] exactly as it would stream on the band.
    GRU: state carried across chunks. TF/TCN: each chunk is preceded by the model's
    receptive field of earlier tokens, so outputs equal those of an unbounded stream.
    Returns logits [9, T // 40]."""
    model.eval()
    C, T = emg.shape
    n = T // TOKEN
    x = emg[:, : n * TOKEN]
    outs = []
    if model.kind == "gru":
        h = None
        for s in range(0, n, chunk_tokens):
            e = min(n, s + chunk_tokens)
            y, h = model(x[None, :, s * TOKEN : e * TOKEN], h, return_state=True)
            outs.append(y[0])
        return torch.cat(outs, 1)
    rf = model.receptive_tokens()
    for s in range(0, n, chunk_tokens):
        e = min(n, s + chunk_tokens)
        s0 = max(0, s - rf)
        y = model(x[None, :, s0 * TOKEN : e * TOKEN])[0]
        outs.append(y[:, s - s0 :])
    return torch.cat(outs, 1)
