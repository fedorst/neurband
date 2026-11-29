"""Live gesture decoding: causal filters, a sliding feature window, a trained model and
debounced gesture events.

The offline pipeline (filters.bandpass_notch, dataset.windows, model.LDA) looks at the
whole recording at once. This module does the same work one block of samples at a time,
so it can run while the band streams:

  samples [n, C] volts -> CausalFilter (Butterworth band-pass + mains notches, with state)
    -> 200 ms window every 50 ms -> features.window_features with a fixed noise threshold
    -> LDA or logistic-regression class probabilities -> smoothing and hysteresis -> events

Training uses the same causal filter (dataset.windows(feature_filter=...)), so the model
sees the same phase distortion live as in training.

Use:
  python3 -m analysis live-train data/s1.npz data/s2.npz --out model.npz
  python3 -m analysis live model.npz --replay data/s3.npz      (no hardware)
  python3 host/neurband_ble.py --decode model.npz              (with the band)
"""
import json
import time

import numpy as np

from . import dataset, filters, model as M
from .features import FEATURES, feature_matrix, noise_threshold, window_features

try:  # optional, makes training on long recordings fast
    from scipy import signal as _sig
except ImportError:  # pragma: no cover
    _sig = None


# ------------------------------------------------------------------ causal filter
def _butter_q(order):
    """Q of each biquad of an even-order Butterworth filter."""
    return [1.0 / (2.0 * np.sin((2 * k - 1) * np.pi / (2 * order))) for k in range(1, order // 2 + 1)]


def _biquad(kind, fc, fs, q):
    """RBJ cookbook low/high-pass biquad, normalised so a0 = 1. Row [b0 b1 b2 1 a1 a2]."""
    w0 = 2 * np.pi * fc / fs
    c, al = np.cos(w0), np.sin(w0) / (2 * q)
    if kind == "low":
        b = [(1 - c) / 2, 1 - c, (1 - c) / 2]
    else:
        b = [(1 + c) / 2, -(1 + c), (1 + c) / 2]
    a = [1 + al, -2 * c, 1 - al]
    return np.array(b + a) / a[0]


def design_sos(fs, lo=20.0, hi=450.0, mains=50.0, order=4, q=30.0):
    """Second-order sections [S, 6] of the causal band-pass plus mains notches up to `hi`.
    Same corner frequencies and notches as filters.bandpass_notch, run once forward."""
    rows = []
    if lo:
        rows += [_biquad("high", lo, fs, qq) for qq in _butter_q(order)]
    if hi:
        rows += [_biquad("low", hi, fs, qq) for qq in _butter_q(order)]
    for h in filters.mains_harmonics(mains, fs, hi or fs / 2):
        b, a = filters._notch_ba(h, fs, q)
        rows.append(np.concatenate([b / a[0], a / a[0]]))
    return np.array(rows) if rows else np.array([[1.0, 0, 0, 1.0, 0, 0]])


class CausalFilter:
    """Second-order sections applied one block at a time, with state kept per channel."""

    def __init__(self, sos, n_ch, use_scipy=None):
        self.sos = np.asarray(sos, dtype=np.float64)
        self.use_scipy = (_sig is not None) if use_scipy is None else use_scipy
        self.zi = np.zeros((len(self.sos), 2, n_ch))   # direct form II transposed state
        self.started = False

    def __call__(self, x):
        x = np.asarray(x, dtype=np.float64)
        if len(x) == 0:
            return x
        if not self.started:  # start from the first sample's level so the DC step does not ring
            self.started = True
            self.dc = x[0].copy()
            if self.use_scipy:
                self.zi = _sig.sosfilt_zi(self.sos)[:, :, None] * self.dc[None, None, :]
        if self.use_scipy:
            y, self.zi = _sig.sosfilt(self.sos, x, axis=0, zi=self.zi)
            return y
        return self._numpy(x - self.dc)

    def _numpy(self, x):
        y = x.copy()
        for s, (b0, b1, b2, _, a1, a2) in enumerate(self.sos):
            z1, z2 = self.zi[s]
            out = np.empty_like(y)
            for i, v in enumerate(y):
                o = b0 * v + z1
                z1 = b1 * v - a1 * o + z2
                z2 = b2 * v - a2 * o
                out[i] = o
            self.zi[s] = (z1, z2)
            y = out
        return y


def causal_filter_fn(fs, n_ch, **kw):
    """A function emg [N, C] -> causally filtered [N, C] (fresh state each call)."""
    sos = design_sos(fs, **kw)
    return lambda x: CausalFilter(sos, n_ch)(x)


# ------------------------------------------------------------------ training
def train(paths, model="lda", win_ms=200.0, hop_ms=50.0, mains=None, classes=None,
          rotations=(0.0,), lo=20.0, hi=450.0):
    """Fit a live model on recordings with labels. Returns a dict (save with save_model)."""
    from .recording import load
    recs = [load(p) for p in paths]
    fs, n_ch = recs[0].fs, recs[0].n_channels
    mains = mains if mains is not None else recs[0].meta.get("mains", 50.0) or 50.0
    filt = causal_filter_fn(fs, n_ch, lo=lo, hi=hi, mains=mains)
    # one fixed ZC/SSC threshold for every window: the median of each session's noise level
    thr = np.median([noise_threshold(filt(r.emg), fs, win_ms) for r in recs], axis=0)
    sets = [dataset.windows(r, win_ms, hop_ms, mains=mains, classes=classes, rotations=rotations,
                            feature_filter=filt, thr=thr) for r in recs]
    X = np.concatenate([s["X"] for s in sets])
    y = np.concatenate([s["y"] for s in sets])
    if "rest" not in set(y):
        raise ValueError("the recordings need 'rest' windows: the decoder must know when nothing happens")
    clf = M.MODELS[model]().fit(X, y)
    return {"model": model, "params": {k: v for k, v in vars(clf).items() if k.endswith("_") or k in ("shrinkage",)},
            "fs": float(fs), "n_ch": int(n_ch), "win_ms": win_ms, "hop_ms": hop_ms,
            "lo": lo, "hi": hi, "mains": float(mains), "thr": thr, "classes": [str(c) for c in clf.classes_],
            "n_windows": int(len(y)), "sessions": [str(s["session"]) for s in sets]}


def save_model(path, m):
    arrays = {f"p_{k}": np.asarray(v) for k, v in m["params"].items()}
    meta = {k: v for k, v in m.items() if k not in ("params", "thr")}
    np.savez(path, thr=m["thr"], meta=json.dumps(meta), **arrays)


def load_model(path):
    z = np.load(path, allow_pickle=False)
    m = json.loads(str(z["meta"]))
    m["thr"] = z["thr"]
    m["params"] = {k[2:]: z[k] for k in z.files if k.startswith("p_")}
    return m


def _classifier(m):
    clf = M.MODELS[m["model"]]()
    for k, v in m["params"].items():
        setattr(clf, k, v)
    clf.classes_ = np.array(m["classes"])
    return clf


def _proba(clf, X):
    if hasattr(clf, "predict_proba"):
        return clf.predict_proba(X)
    d = clf.decision_function(X)          # LDA: log posterior up to a constant per window
    d = d - d.max(axis=1, keepdims=True)
    e = np.exp(d)
    return e / e.sum(axis=1, keepdims=True)


# ------------------------------------------------------------------ live decoder
class LiveDecoder:
    """Feed it blocks of samples with push(); it returns the gesture events they complete.

    Each event is a dict: {"t": device time of the decision in s, "kind": "start" | "end",
    "label": class, "p": smoothed probability}. `current` holds the class being held.

    smooth: exponential smoothing of the class probabilities, in decisions (hops); 1 = none.
    p_on: smoothed probability a class needs before it starts.
    confirm: number of consecutive decisions a new class must win before it starts.
    """

    def __init__(self, m, smooth=1.0, p_on=0.5, confirm=3, rest="rest"):
        self.m, self.clf = m, _classifier(m)
        self.fs, self.n_ch = m["fs"], m["n_ch"]
        self.L = int(round(m["win_ms"] * self.fs / 1000))
        self.H = int(round(m["hop_ms"] * self.fs / 1000))
        self.filt = CausalFilter(design_sos(self.fs, m["lo"], m["hi"], m["mains"]), self.n_ch)
        self.buf = np.zeros((0, self.n_ch))
        self.buf_start = 0             # sample index of buf[0]
        self.n_in = 0                  # samples received
        self.next_end = self.L         # sample index at which the next window ends
        self.alpha = 1.0 / max(1.0, smooth)
        self.p_on, self.confirm, self.rest = p_on, confirm, rest
        self.classes = list(m["classes"])
        self.p = None
        self.current, self.candidate, self.count = rest, None, 0
        self.last_p = {}
        self.decisions = 0
        self.compute_s = 0.0

    def push(self, x):
        x = np.asarray(x, dtype=np.float64).reshape(-1, self.n_ch)
        self.buf = np.concatenate([self.buf, self.filt(x)])
        self.n_in += len(x)
        events = []
        while self.next_end <= self.n_in:
            s = self.next_end - self.L - self.buf_start
            events += self._decide(self.buf[s:s + self.L], self.next_end / self.fs)
            self.next_end += self.H
        drop = self.next_end - self.L - self.buf_start   # samples no later window needs
        if drop > 0:
            self.buf = self.buf[drop:]
            self.buf_start += drop
        return events

    def _decide(self, w, t):
        t0 = time.perf_counter()
        fe = window_features(w, self.fs, self.m["win_ms"], self.m["win_ms"], thr=self.m["thr"])
        X = feature_matrix(fe, FEATURES)
        p = _proba(self.clf, X)[0]
        self.p = p if self.p is None else (1 - self.alpha) * self.p + self.alpha * p
        self.compute_s += time.perf_counter() - t0
        self.decisions += 1
        k = int(np.argmax(self.p))
        best, pb = self.classes[k], float(self.p[k])
        self.last_p = dict(zip(self.classes, map(float, self.p)))
        if best == self.current or pb < self.p_on:
            self.candidate, self.count = None, 0
            return []
        if best != self.candidate:
            self.candidate, self.count = best, 0
        self.count += 1
        if self.count < self.confirm:
            return []
        ev = []
        if self.current != self.rest:
            ev.append({"t": t, "kind": "end", "label": self.current, "p": pb})
        if best != self.rest:
            ev.append({"t": t, "kind": "start", "label": best, "p": pb})
        self.current, self.candidate, self.count = best, None, 0
        return ev


# ------------------------------------------------------------------ outputs
class EventSink:
    """Prints events, and optionally sends them as JSON over UDP and presses keys."""

    def __init__(self, udp=None, keys=None, quiet=False):
        self.quiet = quiet
        self.sock = self.addr = None
        if udp:
            import socket
            host, port = udp.rsplit(":", 1) if ":" in udp else ("127.0.0.1", udp)
            self.sock, self.addr = socket.socket(socket.AF_INET, socket.SOCK_DGRAM), (host, int(port))
        self.keys, self.kb = {}, None
        if keys:
            self.keys = dict(kv.split("=", 1) for kv in keys.split(","))
            from pynput.keyboard import Controller  # optional dependency, only with --keys
            self.kb = Controller()

    def __call__(self, events):
        for e in events:
            if not self.quiet:
                print(f"{e['t']:8.2f} s  {e['kind']:<5} {e['label']:<14} p={e['p']:.2f}", flush=True)
            if self.sock:
                self.sock.sendto(json.dumps(e).encode(), self.addr)
            if self.kb and e["kind"] == "start" and e["label"] in self.keys:
                key = self.keys[e["label"]]
                self.kb.press(key)
                self.kb.release(key)


# ------------------------------------------------------------------ replay and scoring
def replay(m, rec, block=None, realtime=False, sink=None, **kw):
    """Run a recording through the live decoder in blocks the size of a BLE packet (default
    the samples of 10 ms). Returns the events and the decoder."""
    dec = LiveDecoder(m, **kw)
    block = block or max(1, int(dec.fs / 100))
    events, t_start = [], time.monotonic()
    for i in range(0, len(rec.emg), block):
        ev = dec.push(rec.emg[i:i + block])
        if ev:
            events += ev
            if sink:
                sink(ev)
        if realtime:
            lag = (i + block) / dec.fs - (time.monotonic() - t_start)
            if lag > 0:
                time.sleep(lag)
    return events, dec


def score(events, truth, t0=0.0, tol=0.5, rest="rest"):
    """Match decoded gesture starts to true movements (synthetic truth or labelled onsets).

    truth: list of {"label", "onset", "offset"} on the recording's clock (s, from t0).
    A start counts as a hit when it has the right label and falls between onset - tol and
    offset. Starts that match no movement are false starts; a switch from one gesture to
    another inside a held movement counts as one. Returns hits, misses, wrong labels, false
    starts and the median latency from the true onset.
    """
    truth = [tr for tr in truth if tr["label"] != rest]   # rest trials never start anything
    starts = [e for e in events if e["kind"] == "start"]
    used, hits, wrong, lat = set(), 0, 0, []
    for tr in truth:
        a, b = tr["onset"] - t0 - tol, tr["offset"] - t0
        inside = [i for i, e in enumerate(starts) if a <= e["t"] <= b and i not in used]
        good = [i for i in inside if starts[i]["label"] == tr["label"]]
        if good:
            hits += 1
            used.add(good[0])
            lat.append(starts[good[0]]["t"] - (tr["onset"] - t0))
        elif inside:
            wrong += 1
        used.update(inside)
    false = len(starts) - len(used)
    return {"movements": len(truth), "hits": hits, "wrong_label": wrong,
            "missed": len(truth) - hits - wrong, "false_starts": false,
            "median_latency_ms": float(np.median(lat) * 1000) if lat else None}
