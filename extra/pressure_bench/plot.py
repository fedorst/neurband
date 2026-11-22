"""Plot a bench CSV against elapsed host time. Run with uv run --with matplotlib."""
import argparse
import csv
from pathlib import Path
from statistics import median

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("session", type=Path)
args = parser.parse_args()
times, pressure, gaps = [], [], []
with (args.session / "samples.csv").open(newline="") as stream:
    for row in csv.DictReader(stream):
        if not row["pressure_pa"]:
            continue
        t = int(row["t_read_us"]) / 1e6
        times.append(t)
        pressure.append(float(row["pressure_pa"]))
        if row["status"] == "long_gap":
            gaps.append(t)
if len(times) < 2:
    parser.exit(1, "At least two pressure readings are required.\n")
baseline = median(p for t, p in zip(times, pressure) if t < times[0] + 1)
intervals = [(b-a)*1000 for a, b in zip(times, times[1:])]
fig, (trace, timing) = plt.subplots(2, 1, figsize=(10, 5.5), sharex=True,
                                     gridspec_kw={"height_ratios": [3, 1]}, layout="constrained")
trace.plot(times, [p-baseline for p in pressure], color="#24685b", linewidth=0.8)
trace.set_ylabel("Pressure change (Pa)")
trace.set_title(f"{args.session.name}  |  first-second median {baseline:,.1f} Pa", loc="left")
for axis in (trace, timing):
    axis.grid(alpha=0.2)
timing.scatter(times[1:], intervals, s=3, color="#365568")
timing.axhline(30, color="#975238", linewidth=0.8, linestyle="--")
timing.set(xlabel="Elapsed host time (s)", ylabel="Read interval (ms)")
fig.savefig(args.session / "pressure.png", dpi=150)
print(f"{len(times)} readings, median interval {median(intervals):.2f} ms, "
      f"largest {max(intervals):.2f} ms, {len(gaps)} long gaps")
