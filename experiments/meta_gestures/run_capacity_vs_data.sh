#!/usr/bin/env bash
# Data or capacity? Two variants of the distilled TCN, trained in parallel (4 threads each).
#  null-rotation: d = 96, one model per person, also trained on the other two people's held-out null stages.
#  wide:          d = 124 (the widest TCN under 500 KB int8), original split.
set -u
cd "$(dirname "$0")"
uv run python ladder.py student --kind tcn --alpha 0.5 --epochs 60 --null-rotation --name g_tcn_nullrot > logs/g_tcn_nullrot.log 2>&1 &
uv run python ladder.py student --kind tcn --alpha 0.5 --epochs 60 --d 124 --name g_tcn_d124 > logs/g_tcn_d124.log 2>&1 &
wait
ls results/g_*
