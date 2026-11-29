"""Command line:  python3 -m analysis <command> ...

  protocols                          list collection protocols and their length
  collect PROTOCOL --out PATH        run a prompted session (see analysis/collect.py)
  report REC.npz [...]               signal-quality report (+ --json)
  train REC.npz REC.npz ...          baseline classifier, leave-one-session-out
  synth OUT_DIR                      write synthetic recordings to try everything
  live-train REC.npz ... --out M.npz train a live (causal) gesture decoder
  live M.npz --replay REC.npz        run the live decoder on a recording (no hardware)
"""
import argparse
import json
import sys

import numpy as np


def cmd_protocols(a):
    from . import protocol as P
    for name in P.PROTOCOLS:
        s = P.build(name)
        print(f"{name:<12} {len(s):>4} steps  ~{P.duration(s) / 60:5.1f} min")


def cmd_collect(a):
    from .collect import main as collect_main
    collect_main(a)


def cmd_report(a):
    from .quality import format_report, report
    from .recording import load
    out = []
    for p in a.files:
        r = report(load(p), mains=a.mains)
        out.append(r)
        if not a.json:
            print(format_report(r) + "\n")
    if a.json:
        print(json.dumps(out, indent=1, default=float))


def cmd_train(a):
    from . import dataset, model
    rot = tuple(float(v) for v in a.rotate_aug.split(",")) if a.rotate_aug else (0.0,)
    classes = a.classes.split(",") if a.classes else None
    test = [dataset.windows(p, a.win_ms, a.hop_ms, mains=a.mains, classes=classes) for p in a.files]
    for s in test:
        print(f"{s['session']}: {len(s['y'])} windows, {s['n_used']}/{s['n_trials']} trials with a detected movement")
    train = None
    if rot != (0.0,):
        train = [dataset.windows(p, a.win_ms, a.hop_ms, mains=a.mains, classes=classes, rotations=rot) for p in a.files]
    if len(test) < 2:
        sys.exit("need at least 2 sessions (separate donnings) for leave-one-session-out")
    r = model.loso(test, a.model, train_sessions=train)
    print(model.format_loso(r))


def cmd_synth(a):
    from . import synth
    faults = {}
    for f in a.fault or []:
        ch, kind = f.split(":")
        faults[int(ch) - 1] = kind
    paths = synth.make_dataset(a.out_dir, a.sessions, a.protocol, a.fs, a.seed, faults=faults or None)
    print("\n".join(paths))


def cmd_live_train(a):
    from . import live
    classes = a.classes.split(",") if a.classes else None
    rot = tuple(float(v) for v in a.rotate_aug.split(",")) if a.rotate_aug else (0.0,)
    m = live.train(a.files, a.model, a.win_ms, a.hop_ms, mains=a.mains, classes=classes, rotations=rot)
    live.save_model(a.out, m)
    print(f"{a.out}: {m['model']} on {m['n_windows']} windows from {len(m['sessions'])} sessions, "
          f"classes {', '.join(m['classes'])}")


def cmd_live(a):
    from . import live
    from .recording import load
    m = live.load_model(a.model)
    rec = load(a.replay)
    sink = live.EventSink(udp=a.udp, keys=a.keys, quiet=a.quiet)
    kw = dict(smooth=a.smooth, p_on=a.p_on, confirm=a.confirm)
    events, dec = live.replay(m, rec, realtime=a.realtime, sink=sink, **kw)
    per = dec.compute_s / max(1, dec.decisions) * 1000
    print(f"{dec.decisions} decisions, {per:.2f} ms of computing each, {len(events)} events")
    truth = (rec.labels or {}).get("truth")
    if truth:
        keep = set(m["classes"])
        r = live.score(events, [t for t in truth if t["label"] in keep], t0=float(rec.t[0]))
        print("against the synthetic truth:", json.dumps(r))


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python3 -m analysis", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("protocols").set_defaults(fn=cmd_protocols)

    c = sub.add_parser("collect", help="prompted collection session")
    c.add_argument("protocol")
    c.add_argument("--out", required=True, help="base path; writes OUT.labels.json, record to OUT.npz")
    c.add_argument("--gui", action="store_true", help="tkinter window (best for typing)")
    c.add_argument("--reps", type=int)
    c.add_argument("--seed", type=int, default=0)
    c.add_argument("--session", help="session id (default: basename of --out)")
    c.add_argument("--subject", default="u1")
    c.add_argument("--donning", type=int, default=1, help="donning number this day")
    c.add_argument("--posture", default="seated, forearm on table")
    c.add_argument("--arm", default="right")
    c.add_argument("--notes", default="")
    c.add_argument("--mark-udp", metavar="HOST:PORT")
    c.add_argument("--scale", type=float, default=1.0, help="time scale for all durations (testing)")
    c.add_argument("--force", action="store_true")
    c.set_defaults(fn=cmd_collect)

    r = sub.add_parser("report", help="signal-quality report")
    r.add_argument("files", nargs="+")
    r.add_argument("--mains", type=float, help="50 or 60 (default: from the recording, else 50)")
    r.add_argument("--json", action="store_true")
    r.set_defaults(fn=cmd_report)

    t = sub.add_parser("train", help="baseline classifier, leave-one-session-out")
    t.add_argument("files", nargs="+", help="one .npz per session (with .labels.json)")
    t.add_argument("--model", choices=("lda", "logreg"), default="lda")
    t.add_argument("--win-ms", type=float, default=200.0)
    t.add_argument("--hop-ms", type=float, default=50.0)
    t.add_argument("--mains", type=float)
    t.add_argument("--classes", help="comma-separated subset of labels")
    t.add_argument("--rotate-aug", help="training rotations in pods, e.g. -0.5,0,0.5")
    t.set_defaults(fn=cmd_train)

    s = sub.add_parser("synth", help="synthetic recordings")
    s.add_argument("out_dir")
    s.add_argument("--sessions", type=int, default=3)
    s.add_argument("--protocol", default="basic")
    s.add_argument("--fs", type=int, default=2000)
    s.add_argument("--seed", type=int, default=0)
    s.add_argument("--fault", action="append", help="CH:KIND, kind in flat/leadoff/clip/noisy/line (1-based ch)")
    s.set_defaults(fn=cmd_synth)

    lt = sub.add_parser("live-train", help="train a live (causal) gesture decoder")
    lt.add_argument("files", nargs="+", help="recordings with .labels.json")
    lt.add_argument("--out", required=True, help="model file, .npz")
    lt.add_argument("--model", choices=("lda", "logreg"), default="lda")
    lt.add_argument("--win-ms", type=float, default=200.0)
    lt.add_argument("--hop-ms", type=float, default=50.0)
    lt.add_argument("--mains", type=float)
    lt.add_argument("--classes", help="comma-separated subset of labels (keep rest)")
    lt.add_argument("--rotate-aug", help="training rotations in pods, e.g. -0.5,0,0.5")
    lt.set_defaults(fn=cmd_live_train)

    lv = sub.add_parser("live", help="run the live decoder on a recording")
    lv.add_argument("model")
    lv.add_argument("--replay", required=True, help="recording .npz")
    lv.add_argument("--realtime", action="store_true", help="play at the recorded speed")
    lv.add_argument("--udp", metavar="[HOST:]PORT", help="also send each event as JSON over UDP")
    lv.add_argument("--keys", help="press keys on gesture starts, e.g. fist=space,open=enter (needs pynput)")
    lv.add_argument("--smooth", type=float, default=1.0, help="probability smoothing, in decisions (1 = none)")
    lv.add_argument("--p-on", type=float, default=0.5, help="smoothed probability needed to start a gesture")
    lv.add_argument("--confirm", type=int, default=3, help="decisions a new class must win in a row")
    lv.add_argument("--quiet", action="store_true", help="do not print each event")
    lv.set_defaults(fn=cmd_live)

    a = ap.parse_args(argv)
    np.set_printoptions(suppress=True)
    a.fn(a)


if __name__ == "__main__":
    main()
