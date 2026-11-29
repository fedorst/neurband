#!/usr/bin/env python3
"""Tests for the live decoder. From the project root:
    python3 -m unittest analysis.tests.test_live -v
The end-to-end test needs scipy (the numpy filter loop is too slow for minutes of data).
"""
import os
import sys
import tempfile
import unittest

import numpy as np

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

from analysis import live, protocol, synth  # noqa: E402
from analysis.recording import save  # noqa: E402

FS = 2000.0


def tone(f, seconds=3.0, n_ch=2):
    t = np.arange(int(FS * seconds)) / FS
    return np.tile(np.sin(2 * np.pi * f * t)[:, None], (1, n_ch))


class CausalFilterTest(unittest.TestCase):
    def gain(self, f, use_scipy=None):
        x = tone(f)
        y = live.CausalFilter(live.design_sos(FS), 2, use_scipy=use_scipy)(x)
        m = slice(int(FS * 1.5), None)  # after the notches have settled
        return np.sqrt(np.mean(y[m, 0] ** 2) / np.mean(x[m, 0] ** 2))

    def test_pass_and_stop_bands(self):
        self.assertGreater(self.gain(125.0, use_scipy=False), 0.9)
        self.assertLess(self.gain(50.0, use_scipy=False), 0.02)    # mains notch
        self.assertLess(self.gain(3.0, use_scipy=False), 0.01)     # motion and drift
        self.assertLess(self.gain(1000.0 * 0.8, use_scipy=False), 0.05)

    def test_blocks_give_the_same_output_as_one_call(self):
        x = np.random.default_rng(0).normal(size=(3000, 3)) + 0.3
        whole = live.CausalFilter(live.design_sos(FS), 3, use_scipy=False)(x)
        f = live.CausalFilter(live.design_sos(FS), 3, use_scipy=False)
        parts = np.concatenate([f(x[i:i + 37]) for i in range(0, len(x), 37)])
        np.testing.assert_allclose(parts, whole, atol=1e-12)

    @unittest.skipUnless(live._sig is not None, "scipy not installed")
    def test_numpy_matches_scipy(self):
        x = np.random.default_rng(1).normal(size=(2000, 2)) + 1.0
        a = live.CausalFilter(live.design_sos(FS), 2, use_scipy=False)(x)
        b = live.CausalFilter(live.design_sos(FS), 2, use_scipy=True)(x)
        np.testing.assert_allclose(a, b, atol=1e-9)

    @unittest.skipUnless(live._sig is not None, "scipy not installed")
    def test_design_matches_scipy_butterworth(self):
        from scipy import signal
        mine = live.design_sos(FS, lo=20, hi=450, mains=0)
        ref = np.vstack([signal.butter(4, 20, "highpass", fs=FS, output="sos"),
                         signal.butter(4, 450, "lowpass", fs=FS, output="sos")])
        f = np.array([5.0, 20.0, 100.0, 450.0, 700.0])
        _, h1 = signal.sosfreqz(mine, worN=f, fs=FS)
        _, h2 = signal.sosfreqz(ref, worN=f, fs=FS)
        np.testing.assert_allclose(np.abs(h1), np.abs(h2), rtol=1e-6, atol=1e-9)


@unittest.skipUnless(live._sig is not None, "scipy not installed")
class EndToEndTest(unittest.TestCase):
    """Train on two synthetic donnings, decode a third as if it streamed live."""

    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.mkdtemp()
        cls.paths = synth.make_dataset(cls.dir, n_sessions=3, protocol="quick", seed=3)
        cls.m = live.train(cls.paths[:2])
        from analysis.recording import load
        cls.rec = load(cls.paths[2])

    def run_live(self, block=None, **kw):
        events, dec = live.replay(self.m, self.rec, block=block, **kw)
        truth = [t for t in self.rec.labels["truth"] if t["label"] in self.m["classes"]]
        return live.score(events, truth, t0=float(self.rec.t[0])), events, dec

    def test_decodes_held_out_session(self):
        r, _, dec = self.run_live()
        self.assertGreaterEqual(r["hits"] / r["movements"], 0.8, r)
        self.assertLessEqual(r["false_starts"], 0.5 * r["movements"], r)
        self.assertLess(r["median_latency_ms"], 450, r)
        self.assertLess(dec.compute_s / dec.decisions, 0.01)   # well under the 50 ms hop

    def test_block_size_does_not_change_events(self):
        _, a, _ = self.run_live(block=7)
        _, b, _ = self.run_live(block=500)
        self.assertEqual([(round(e["t"], 6), e["kind"], e["label"]) for e in a],
                         [(round(e["t"], 6), e["kind"], e["label"]) for e in b])

    def test_model_file_round_trip(self):
        p = os.path.join(self.dir, "m.npz")
        live.save_model(p, self.m)
        m2 = live.load_model(p)
        _, a, _ = self.run_live()
        b, _ = live.replay(m2, self.rec)
        self.assertEqual(len(a), len(b))


if __name__ == "__main__":
    unittest.main()
