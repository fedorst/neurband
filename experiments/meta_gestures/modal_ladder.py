"""Run the same ladder on Meta's full discrete_gestures set (33 GB, 100 participants) on Modal.

Not launched. Ask Fedor before running: it spends GPU money (estimate in RESULTS.md).

Split: Meta's own corpus split. Students train on the 80 train participants and are
scored on the 10 test participants (whole pooled test partitions, as in Meta's
test step), so every row is cross-participant. Distillation targets come from the
released checkpoint, which was trained on the same 80 participants.

Usage (from this folder):
    modal run modal_ladder.py::download          # once, about 33 GB into the volume (CPU only)
    modal run modal_ladder.py::teacher           # step a and the teacher cache (1 GPU)
    modal run modal_ladder.py::ladder            # steps b to f in parallel GPU containers
    modal volume get neurband-emg results ./results_full
"""

from __future__ import annotations

import subprocess
from pathlib import Path

import modal

HERE = Path(__file__).parent
META_COMMIT = "b6bf250e2be5a67b23488104335373cdb87a15c9"
S3 = "https://fb-ctrl-oss.s3.amazonaws.com/neuromotor-data"
GPU = "L4"  # small models; an L4 is enough and costs about $0.80 per hour on Modal
EPOCHS = 60  # 180 steps x 256 windows x 4 s is one pass over the 51 h of training EMG

vol = modal.Volume.from_name("neurband-emg", create_if_missing=True)
image = (
    modal.Image.debian_slim(python_version="3.12")
    .apt_install("git", "curl")
    .pip_install("torch==2.5.1", "numpy<2.1", "pandas>=2.2", "h5py>=3.11", "tables>=3.10",
                 "numba>=0.60", "omegaconf>=2.3", "tqdm", "typing_extensions")
    .run_commands(f"git clone https://github.com/facebookresearch/generic-neuromotor-interface /root/gni "
                  f"&& cd /root/gni && git checkout {META_COMMIT}")
    .env({"META_REPO": "/root/gni", "EMG_DATA": "/vol/emg_data", "EMG_MODELS": "/vol/emg_models",
          "EMG_CACHE": "/vol/cache", "RESULTS": "/vol/results", "THREADS": "8"})
    .add_local_file(HERE / "common.py", "/root/exp/common.py")
    .add_local_file(HERE / "models.py", "/root/exp/models.py")
    .add_local_file(HERE / "ladder.py", "/root/exp/ladder.py")
    .add_local_file(HERE / "deploy_eval.py", "/root/exp/deploy_eval.py")
)
app = modal.App("neurband-meta-gestures", image=image)


def sh(cmd: str):
    print("+", cmd, flush=True)
    subprocess.run(cmd, shell=True, check=True, cwd="/root/exp")
    vol.commit()


@app.function(volumes={"/vol": vol}, timeout=6 * 3600, cpu=4, memory=8192, ephemeral_disk=80_000)
def download():
    sh("mkdir -p /vol/emg_data /vol/emg_models /vol/results && cd /vol/emg_data "
       f"&& curl -sSfo discrete_gestures_corpus.csv {S3}/data/discrete_gestures/discrete_gestures_corpus.csv "
       f"&& curl -sSf {S3}/data/discrete_gestures/full_data.tar | tar x "
       f"&& cd /vol/emg_models && curl -sSf {S3}/checkpoints/discrete_gestures/discrete_gestures.tar | tar x "
       "&& ls /vol/emg_data | wc -l && du -sh /vol/emg_data")


@app.function(volumes={"/vol": vol}, gpu=GPU, timeout=4 * 3600, cpu=8, memory=65536)
def teacher():
    # Teacher logits for all 100 participants are cached on the volume, then step a is scored
    # on the 10 test participants with Meta's protocol and on the null stages.
    sh("python ladder.py teacher --split meta --device cuda --name a_teacher")


ROWS = [
    # name, kind, alpha (teacher-loss weight), channels
    ("b_gru", "gru", 0.0, 16), ("b_tf", "tf", 0.0, 16), ("b_tcn", "tcn", 0.0, 16),
    ("c_gru", "gru", 0.5, 16), ("c_tf", "tf", 0.5, 16), ("c_tcn", "tcn", 0.5, 16),
    ("f_gru_8ch", "gru", 0.5, 8), ("f_tcn_8ch", "tcn", 0.5, 8),
]


@app.function(volumes={"/vol": vol}, gpu=GPU, timeout=10 * 3600, cpu=8, memory=65536)
def train_row(name: str, kind: str, alpha: float, channels: int):
    sh(f"python ladder.py student --split meta --device cuda --kind {kind} --alpha {alpha} "
       f"--channels {channels} --epochs {EPOCHS} --steps 180 --batch 256 --name {name}")
    sh(f"python deploy_eval.py int8 --split meta --kind {kind} --channels {channels} --name {name}")
    sh(f"python deploy_eval.py gate --split meta --int8 --kind {kind} --channels {channels} --name {name} "
       "--k 0.3 0.5 0.7 4 6 8 --preroll 400 --hang 0.5")


@app.local_entrypoint()
def ladder():
    list(train_row.starmap(ROWS))
