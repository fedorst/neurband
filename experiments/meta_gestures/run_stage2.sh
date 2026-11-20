#!/usr/bin/env bash
# Rows d, e, f and the leave-one-participant-out check, after stage 1.
# Two queues of 4 threads each. BEST is the student carried forward (default tcn).
set -u
cd "$(dirname "$0")"
E=${EPOCHS:-60}
BEST=${BEST:-tcn}
q1() {
  uv run python ladder.py student --kind $BEST --alpha 0.5 --channels 8 --epochs $E --name f_${BEST}_8ch > logs/f_${BEST}_8ch.log 2>&1
  uv run python deploy_eval.py int8 --kind $BEST --channels 8 --name f_${BEST}_8ch > logs/d_f_${BEST}_8ch.log 2>&1
  uv run python ladder.py student --kind gru --alpha 0.5 --channels 8 --epochs $E --name f_gru_8ch > logs/f_gru_8ch.log 2>&1
}
q2() {
  uv run python deploy_eval.py int8 --kind tf --name c_tf > logs/d_tf.log 2>&1
  uv run python deploy_eval.py gate --int8 --kind gru --name c_gru --k 0.3 0.5 0.7 --preroll 400 --hang 0.5 > logs/e_gruL.log 2>&1
  uv run python ladder.py student --kind $BEST --alpha 0.5 --epochs $E --louo --name louo_c_${BEST} > logs/louo_c_${BEST}.log 2>&1
}
q1 & q2 & wait
ls results
