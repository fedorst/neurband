"""Full-data run on Modal: Meta's 80 train / 10 val / 10 test participants.

Not launched. Fedor runs it, or asks for it to be run. Steps, cheapest first; each
step is resumable and writes to the volume, so a stop loses nothing finished.

    modal run modal_ladder.py::download            # CPU, about 33 GB into the volume
    modal run modal_ladder.py::prepare             # GPU, teacher outputs + compact training files
    modal run modal_ladder.py::probe               # GPU, well under $1: times every model size,
                                                   #   prints the projected cost of each row
    modal run modal_ladder.py::teacher             # CPU, teacher row (stop if far from published CLER)
    modal run modal_ladder.py::ladder --budget 25  # rows of fulltrain.PLAN in priority order, one at
                                                   #   a time, until the next would pass the budget
    modal volume get neurband-emg results ./results_full

Set a workspace budget in Modal as well; --budget only uses the probe's projections.
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import modal

HERE = Path(__file__).parent
META_COMMIT = "b6bf250e2be5a67b23488104335373cdb87a15c9"
S3 = "https://fb-ctrl-oss.s3.amazonaws.com/neuromotor-data"
GPU = "L4"
GPU_KW = dict(gpu=GPU, cpu=8, memory=32768)  # about $1.24 per hour on Modal's list prices

vol = modal.Volume.from_name("neurband-emg", create_if_missing=True)
image = (
    modal.Image.debian_slim(python_version="3.12")
    .apt_install("git", "curl")
    .pip_install("torch==2.5.1", "numpy<2.1", "pandas>=2.2", "h5py>=3.11", "tables>=3.10",
                 "numba>=0.60", "omegaconf>=2.3", "tqdm", "typing_extensions", "matplotlib")
    .run_commands(f"git clone https://github.com/facebookresearch/generic-neuromotor-interface /root/gni "
                  f"&& cd /root/gni && git checkout {META_COMMIT}")
    .env({"META_REPO": "/root/gni", "EMG_DATA": "/vol/emg_data", "EMG_MODELS": "/vol/emg_models",
          "EMG_CACHE": "/vol/cache", "PREP_DIR": "/vol/prep", "RESULTS": "/vol/results", "THREADS": "8"})
)
for f in ("common.py", "models.py", "ladder.py", "deploy_eval.py", "sweep.py", "fulltrain.py"):
    image = image.add_local_file(HERE / f, f"/root/exp/{f}")
app = modal.App("neurband-meta-gestures", image=image)


def _in_exp():
    import os
    import sys

    os.chdir("/root/exp")
    sys.path.insert(0, "/root/exp")


def _log(s):
    print(s, flush=True)


@app.function(volumes={"/vol": vol}, timeout=6 * 3600, cpu=2, memory=4096, ephemeral_disk=80_000)
def download():
    if Path("/vol/emg_data/discrete_gestures_corpus.csv").exists() and len(list(Path("/vol/emg_data").glob("*.hdf5"))) >= 100:
        return _log("data already in the volume")
    subprocess.run(
        "mkdir -p /vol/emg_data /vol/emg_models /vol/results && cd /vol/emg_data "
        f"&& curl -sSfo discrete_gestures_corpus.csv {S3}/data/discrete_gestures/discrete_gestures_corpus.csv "
        f"&& curl -sSf {S3}/data/discrete_gestures/full_data.tar | tar x "
        f"&& cd /vol/emg_models && curl -sSf {S3}/checkpoints/discrete_gestures/discrete_gestures.tar | tar x "
        "&& ls /vol/emg_data/*.hdf5 | wc -l && du -sh /vol/emg_data", shell=True, check=True)
    vol.commit()


@app.function(volumes={"/vol": vol}, timeout=4 * 3600, **GPU_KW)
def prepare():
    _in_exp()
    import fulltrain as T

    stats = T.prepare_all("cuda", log=_log)
    vol.commit()
    return stats


@app.function(volumes={"/vol": vol}, timeout=3600, **GPU_KW)
def probe_fn():
    _in_exp()
    import fulltrain as T

    res = T.probe("cuda", log=_log)
    vol.commit()
    return res


@app.function(volumes={"/vol": vol}, timeout=2 * 3600, cpu=8, memory=16384)
def teacher_fn():
    _in_exp()
    import fulltrain as T

    res = T.run_teacher(log=_log)
    vol.commit()
    return res["operating_point"], res["test_at_035"]["cler_dataset_mean"]


@app.function(volumes={"/vol": vol}, timeout=10 * 3600, **GPU_KW)
def row_fn(name: str, steps_per_epoch: int):
    _in_exp()
    import fulltrain as T

    row = next(r for r in T.PLAN if r.name == name)
    res = T.run_row(row, "cuda", steps_per_epoch=max(1, int(steps_per_epoch * row.n_train / 80)), log=_log)
    vol.commit()
    return res["int8"]["operating_point"]["test"]


@app.local_entrypoint()
def probe():
    res = probe_fn.remote()
    print(json.dumps({k: v for k, v in res.items() if k != "plan"}, indent=1))


@app.local_entrypoint()
def teacher():
    print(teacher_fn.remote())


@app.local_entrypoint()
def ladder(budget: float = 25.0):
    """Rows in priority order, one at a time, while spend so far plus the probe's projection
    for the next row stays inside the budget. Spend is wall time of each call (start-up,
    loading, training and scoring) at the probe's price per hour, so it is an overestimate."""
    import time

    probe_res = json.loads(b"".join(vol.read_file("results/full_probe.json")))
    spe, price = probe_res["steps_per_epoch_full"], probe_res["price_per_hour"]
    done = {e.path.split("/")[-1] for e in vol.listdir("results")}
    spent = 0.0
    for p in probe_res["plan"]:  # already in priority order
        name = p["row"]
        if f"full_{name}.json" in done:
            print(f"{name}: already done")
            continue
        if spent + p["max_usd"] > budget:
            print(f"stop before {name}: ${spent:.2f} spent + ${p['max_usd']:.2f} projected > ${budget}")
            break
        print(f"running {name} (projected at most ${p['max_usd']:.2f})")
        t0 = time.time()
        test = row_fn.remote(name, spe)
        spent += (time.time() - t0) / 3600 * price
        print(f"{name}: test misses {test['missed']}/{test['n']} at {test['phantoms_per_min']:.2f} phantoms/min; "
              f"about ${spent:.2f} spent so far")
