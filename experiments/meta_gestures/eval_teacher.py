"""Step 1: Meta's released discrete_gestures checkpoint on the 3-participant subset.

Follows Meta's test procedure: one pooled partition per dataset (first corpus start
to last corpus end), sigmoid outputs at 200 Hz, compute_cler, mean over datasets.
"""

import json
import time

import numpy as np
import torch

import common as C


def main():
    torch.set_num_threads(8)
    net = C.load_teacher()
    print("teacher params", sum(p.numel() for p in net.parameters()))
    res = {}
    for ds in C.available_datasets():
        rec = C.load_recording(ds)
        t = time.time()
        lg = C.teacher_cache(rec, net)
        probs = C.sigmoid(lg)
        times = C.teacher_times(rec, probs.shape[1])
        c = C.cler(probs, times, rec.prompts)
        nf, mins = C.false_per_min(probs, times, rec)
        lat = C.onset_latency(probs, times, rec.prompts)
        res[ds] = dict(cler=c, false=nf, null_min=mins, minutes=len(rec.time) / C.FS / 60,
                       n_prompts=len(rec.prompts), median_latency_ms=float(np.nanmedian(lat) * 1000),
                       missed=float(np.isnan(lat).mean()))
        print(ds, {k: round(v, 4) if isinstance(v, float) else v for k, v in res[ds].items()},
              f"{time.time() - t:.0f}s", flush=True)
    m = float(np.mean([r["cler"] for r in res.values()]))
    print("mean CLER over datasets", round(m, 4))
    json.dump(dict(per_dataset=res, mean_cler=m), open("results/teacher_full.json", "w"), indent=1)


if __name__ == "__main__":
    main()
