"""Shared data loading, teacher wrapper and metrics for the gesture-decoder ladder.

Data lives in ~/emg_data (Meta's discrete_gestures HDF5 files and corpus CSV).
Meta's code lives in ~/emg_src/generic-neuromotor-interface (commit b6bf250).
Shapes: raw EMG is [T, 16] float32 at 2 kHz. The teacher emits logits [9, T'] at
200 Hz (one every 10 samples after a 20-sample left context). Students emit
logits [9, T/40] at 50 Hz (one per 20 ms token).
"""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass
from pathlib import Path

import h5py
import numpy as np
import pandas as pd
import torch

META_REPO = Path(os.environ.get("META_REPO", Path.home() / "emg_src/generic-neuromotor-interface"))
DATA_DIR = Path(os.environ.get("EMG_DATA", Path.home() / "emg_data"))
MODEL_DIR = Path(os.environ.get("EMG_MODELS", Path.home() / "emg_models"))
CACHE_DIR = Path(os.environ.get("EMG_CACHE", Path.home() / "emg_data/cache"))
sys.path.insert(0, str(META_REPO))

from generic_neuromotor_interface.cler import (  # noqa: E402
    DEBOUNCE,
    THRESHOLD,
    TOLERANCE,
    compute_cler,
    detect_gesture_events,
    map_gestures_to_probabilities,
)
from generic_neuromotor_interface.constants import GestureType  # noqa: E402
from generic_neuromotor_interface.networks import DiscreteGesturesArchitecture  # noqa: E402

FS = 2000
GESTURES = [g.name for g in GestureType]
TOKEN = 40  # samples per student token (20 ms)


@dataclass
class Recording:
    """One participant session: EMG [T, 16], timestamps [T], prompts, stages."""

    name: str
    emg: np.ndarray
    time: np.ndarray
    prompts: pd.DataFrame
    stages: pd.DataFrame

    def slice(self, t0: float, t1: float) -> "Recording":
        i0, i1 = np.searchsorted(self.time, [t0, t1])
        pr = self.prompts[self.prompts.time.between(self.time[i0], self.time[i1 - 1])]
        st = self.stages[(self.stages.end > t0) & (self.stages.start < t1)]
        return Recording(self.name, self.emg[i0:i1], self.time[i0:i1], pr, st)


def corpus() -> pd.DataFrame:
    return pd.read_csv(DATA_DIR / "discrete_gestures_corpus.csv")


def available_datasets() -> list[str]:
    return sorted(p.name for p in DATA_DIR.glob("discrete_gestures_user_*_dataset_*.hdf5"))


def load_recording(dataset: str, pooled: bool = True) -> Recording:
    """Load a dataset restricted to Meta's pooled corpus range (first start to last end)."""
    path = DATA_DIR / dataset
    with h5py.File(path, "r") as f:
        d = f["data"][:]
    prompts = pd.read_hdf(path, "prompts")
    prompts = prompts[prompts["name"].isin(GESTURES)].reset_index(drop=True)
    stages = pd.read_hdf(path, "stages").reset_index(drop=True)
    rec = Recording(dataset, np.ascontiguousarray(d["emg"]), d["time"], prompts, stages)
    if pooled:
        c = corpus()
        c = c[c.dataset == dataset]
        rec = rec.slice(c.start.min(), c.end.max())
    return rec


# ---------------------------------------------------------------- teacher


def load_teacher(n_channels: int = 16) -> DiscreteGesturesArchitecture:
    net = DiscreteGesturesArchitecture()
    ckpt = torch.load(MODEL_DIR / "model_checkpoint.ckpt", map_location="cpu", weights_only=False)
    sd = {k.removeprefix("network."): v for k, v in ckpt["state_dict"].items() if k.startswith("network.")}
    net.load_state_dict(sd)
    net.eval()
    return net


@torch.no_grad()
def teacher_logits(net, emg: np.ndarray, chunk_s: float = 120.0) -> np.ndarray:
    """Run the teacher causally over a whole recording, carrying the LSTM state
    between chunks. Returns logits [9, n] for outputs at sample index 20 + 10 k."""
    lc, st = net.left_context, net.stride
    x = torch.from_numpy(emg.T).float()[None].to(next(net.parameters()).device)  # [1, 16, T]
    T = x.shape[-1]
    n_out = (T - lc - 1) // st + 1
    step = int(chunk_s * FS) // st * st
    outs, state = [], None
    for k0 in range(0, n_out * st, step):
        seg = x[..., k0 : min(T, k0 + step + lc)]
        h = net.compression(seg)
        h = net.conv_layer(h)
        h = net.relu(h).transpose(1, 2)
        h = net.post_conv_layer_norm(h)
        h, state = net.lstm(h, state)
        h = net.post_lstm_layer_norm(h)
        outs.append(net.projection(h)[0].T.cpu())
    out = torch.cat(outs, dim=1)[:, :n_out]
    return out.numpy()


def teacher_cache(rec: Recording, net=None) -> np.ndarray:
    """Teacher logits for a pooled recording, cached on disk ([9, n] float16)."""
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    p = CACHE_DIR / f"teacher_{rec.name}_{len(rec.time)}.npy"
    if p.exists():
        return np.load(p).astype(np.float32)
    net = net or load_teacher()
    lg = teacher_logits(net, rec.emg)
    np.save(p, lg.astype(np.float16))
    return lg


def teacher_times(rec: Recording, n: int) -> np.ndarray:
    return rec.time[20::10][:n]


# ---------------------------------------------------------------- metrics


def cler(probs: np.ndarray, times: np.ndarray, prompts: pd.DataFrame) -> float:
    return compute_cler(probs, times, prompts)


def detect(probs: np.ndarray, times: np.ndarray, threshold: float = THRESHOLD) -> pd.DataFrame:
    return detect_gesture_events(map_gestures_to_probabilities(probs, times), threshold, DEBOUNCE)


def null_intervals(rec: Recording) -> list[tuple[float, float]]:
    """Stages labelled 'null' carry no prompts. They are the non-gesture periods."""
    s = rec.stages[rec.stages.name == "null"]
    t0, t1 = rec.time[0], rec.time[-1]
    return [(max(a, t0), min(b, t1)) for a, b in zip(s.start, s.end) if min(b, t1) > max(a, t0)]


def false_per_min(probs: np.ndarray, times: np.ndarray, rec: Recording) -> tuple[int, float]:
    """Detections inside 'null' stages, and the minutes those stages last."""
    ev = detect(probs, times)
    iv = null_intervals(rec)
    n = sum(int(ev.time.between(a, b).sum()) for a, b in iv) if len(ev) else 0
    minutes = sum(b - a for a, b in iv) / 60
    return n, minutes


def onset_latency(probs: np.ndarray, times: np.ndarray, prompts: pd.DataFrame, threshold: float = THRESHOLD) -> np.ndarray:
    """For each prompt, delay from the prompt time to the first detection of the same
    gesture inside Meta's tolerance window (-50 ms, +250 ms). NaN when missed."""
    ev = detect(probs, times, threshold)
    out = np.full(len(prompts), np.nan)
    for i, (name, t) in enumerate(zip(prompts.name, prompts.time)):
        if not len(ev):
            break
        m = ev[(ev.name == name) & ev.time.between(t + TOLERANCE[0], t + TOLERANCE[1])]
        if len(m):
            out[i] = m.time.iloc[0] - t
    return out


def sigmoid(x):
    return 1.0 / (1.0 + np.exp(-x))
